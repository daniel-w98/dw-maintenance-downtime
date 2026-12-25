import json
import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import NOW, DowntimeCase


@tagged("post_install", "-at_install")
class TestDashboard(DowntimeCase):

    def test_overlap(self):
        """Breakdown 08-12 and 10-14, preventive 13-16: 8 h = 6 + 2, one failure."""
        machine = self._machine()
        self._stop(machine, "2026-11-10 08:00:00", "2026-11-10 12:00:00")
        self._stop(machine, "2026-11-10 10:00:00", "2026-11-10 14:00:00")
        self._stop(self._request(machine, "preventive"), "2026-11-10 13:00:00", "2026-11-10 16:00:00")
        data = self._dashboard("2026-11-10", "2026-11-10")
        # first record ever is 08:00, so the machine has 16 h that day
        expected = dict(planned_time=16, downtime=8, breakdown=6, planned=2, availability=50,
                        failures=1, mttr=6, mtbf=8)
        self._assert_figures(self._row(data, machine), **expected)
        self._assert_figures(data["total"], **expected)
        self.assertEqual(json.loads(json.dumps(data))["total"], data["total"])

    def test_period_limits(self):
        """Stops crossing the start and the end of November."""
        machine = self._machine()
        first = self._stop(machine, "2026-10-31 20:00:00", "2026-11-01 06:00:00")
        second = self._stop(machine, "2026-11-30 22:00:00", "2026-12-01 05:00:00")
        outside = self._stop(machine, "2026-12-01 06:00:00", "2026-12-01 07:00:00")
        data = self._dashboard("2026-11-01", "2026-11-30")
        self._assert_figures(data["total"], planned_time=720, downtime=8, failures=1, mttr=10, mtbf=712)
        self.assertEqual(self._used_stops(data), first | second)
        self.assertNotIn(outside, self._used_stops(data))

    def test_stop_at_midnight(self):
        """A stop that ends at midnight belongs to the day before, one that starts there to the day after."""
        machine = self._machine()
        before = self._stop(machine, "2026-11-01 22:00:00", "2026-11-02 00:00:00")
        after = self._stop(machine, "2026-11-03 00:00:00", "2026-11-03 01:00:00")
        data = self._dashboard("2026-11-02", "2026-11-02")
        self._assert_figures(data["total"], downtime=0, failures=0, mttr=False, mtbf=False, availability=100)
        self.assertFalse(self._used_stops(data))
        self.assertEqual(self._used_stops(self._dashboard("2026-11-01", "2026-11-01")), before)
        self.assertEqual(self._used_stops(self._dashboard("2026-11-03", "2026-11-03")), after)

    def test_episode_across_limits(self):
        """Stops that touch are one episode, also when a part lies outside the period."""
        machine = self._machine()
        self._stop(machine, "2026-11-01 08:00:00", "2026-11-02 08:00:00")
        self._stop(machine, "2026-11-02 08:00:00", "2026-11-03 08:00:00")
        self._stop(machine, "2026-11-03 07:00:00", "2026-11-04 08:00:00")
        data = self._dashboard("2026-11-04", "2026-11-04")
        self._assert_figures(data["total"], downtime=8, failures=0, mttr=72)
        data = self._dashboard("2026-11-02", "2026-11-02")
        self._assert_figures(data["total"], downtime=24, failures=0, mttr=False, availability=0)
        data = self._dashboard("2026-11-01", "2026-11-01")
        self._assert_figures(data["total"], failures=1, mttr=False)

    def test_open_stop(self):
        machine = self._machine()
        stop = self._stop(machine, "2026-12-25 08:00:00")
        data = self._dashboard("2026-12-25", "2026-12-31")
        self._assert_figures(data["total"], planned_time=4, downtime=4, failures=1, mttr=False, mtbf=0, availability=0)
        self.assertEqual(data["stopped_now"], [{
            "id": stop.id, "request_id": stop.request_id.id, "request": "Broken", "equipment_id": machine.id,
            "equipment": "Press", "date_start": "2026-12-25 08:00:00", "hours": 4, "maintenance_type": "corrective",
        }])

    def test_open_stop_over_start(self):
        machine = self._machine()
        older = self._stop(machine, "2026-12-20 00:00:00")
        newer = self._stop(machine, "2026-12-24 00:00:00")
        data = self._dashboard("2026-12-24", "2026-12-25")
        self._assert_figures(data["total"], planned_time=36, downtime=36, failures=0, mttr=False)
        self.assertEqual(self._used_stops(data), older | newer)
        # does not depend on the period, longest first
        data = self._dashboard("2026-11-01", "2026-11-02")
        self.assertEqual([stop["id"] for stop in data["stopped_now"]], [older.id, newer.id])

    def test_type_and_cancelled(self):
        machine = self._machine()
        self._stop(self._request(machine, False), "2026-11-10 00:00:00", "2026-11-10 02:00:00")
        cancelled = self._request(machine, state="cancelled")
        self._stop(cancelled, "2026-11-01 00:00:00", "2026-11-10 12:00:00")
        data = self._dashboard("2026-11-10", "2026-11-10")
        self._assert_figures(data["total"], downtime=2, breakdown=2, planned=0, failures=1)
        self.assertEqual(data["records_since"], "2026-11-10")
        self.assertFalse(data["stopped_now"])
        self.assertEqual(len(self._used_stops(data)), 1)

    def test_records_since_and_previous(self):
        machine, idle = self._machine("A"), self._machine("B")
        data = self._dashboard("2026-11-01", "2026-11-30")
        self.assertEqual(data["records_since"], False)
        self.assertEqual(data["previous"], False)
        self.assertFalse(data["equipment"])
        self._assert_figures(data["total"], planned_time=0, availability=False, mttr=False, mtbf=False)

        self._stop(machine, "2026-11-10 12:00:00", "2026-11-10 14:00:00")
        data = self._dashboard("2026-11-01", "2026-11-30")
        self.assertEqual(data["records_since"], "2026-11-10")
        self._assert_figures(self._row(data, idle), planned_time=20 * 24 + 12, downtime=0, availability=100)
        self.assertEqual([row["name"] for row in data["equipment"]], ["A", "B"])
        self.assertEqual((data["previous"], data["previous_from"], data["previous_to"]), (False, False, False))
        self.assertFalse(self._dashboard("2026-11-01", "2026-11-05")["equipment"])

        data = self._dashboard("2026-11-17", "2026-11-23")
        self.assertEqual((data["previous_from"], data["previous_to"]), ("2026-11-10", "2026-11-16"))
        self._assert_figures(data["previous"], downtime=2, failures=1, planned_time=2 * (7 * 24 - 12))
        self.assertIs(self._dashboard("2026-11-16", "2026-11-22")["previous"], False)

    def test_previous_days(self):
        """From the first of a month: the month before. Otherwise the same number of days before."""
        for first, last, expected_first, expected_last in (
            ("2026-11-01", "2026-11-30", "2026-10-01", "2026-10-31"),
            ("2026-12-01", "2026-12-25", "2026-11-01", "2026-11-25"),
            ("2026-03-01", "2026-03-30", "2026-02-01", "2026-02-28"),
            ("2026-01-01", "2026-12-25", "2025-01-01", "2025-12-25"),
            ("2026-07-01", "2026-09-30", "2026-04-01", "2026-06-30"),
            ("2026-12-20", "2026-12-25", "2026-12-14", "2026-12-19"),
        ):
            result = self.env["dnw.maintenance.stop"]._dnw_previous(
                fields.Date.to_date(first), fields.Date.to_date(last))
            self.assertEqual([str(day) for day in result], [expected_first, expected_last], first)

    def test_previous_month(self):
        """A stop on the 26th is not in the days compared with 1 to 25 December."""
        machine = self._machine()
        self._stop(machine, "2026-11-01 08:00:00", "2026-11-01 10:00:00")
        self._stop(machine, "2026-11-25 22:00:00", "2026-11-26 03:00:00")
        data = self._dashboard("2026-12-01", "2026-12-25")
        self.assertEqual((data["previous_from"], data["previous_to"]), ("2026-11-01", "2026-11-25"))
        self._assert_figures(data["previous"], downtime=4, failures=2, mttr=2)

    def test_unknown_time_zone(self):
        self._stop(self._machine(), "2026-12-20 08:00:00", "2026-12-20 10:00:00")
        self._assert_figures(self._dashboard("2026-12-01", "2026-12-25", tz="Mars/Base")["total"], downtime=2)

    def test_machine_start(self):
        """Effective date after the first stop, and before the first record."""
        late = self._machine("Late", effective="2026-11-20")
        early = self._machine("Early", effective="2026-01-01")
        new = self._machine("New", effective="2026-11-05")
        self._stop(early, "2026-11-02 00:00:00", "2026-11-02 01:00:00")
        self._stop(late, "2026-11-10 00:00:00", "2026-11-10 01:00:00")
        data = self._dashboard("2026-11-01", "2026-11-30")
        self._assert_figures(self._row(data, early), planned_time=29 * 24)
        self._assert_figures(self._row(data, late), planned_time=21 * 24, downtime=1)
        self._assert_figures(self._row(data, new), planned_time=26 * 24)

    def test_scrap_date(self):
        machine = self._machine("Old", scrap_date="2026-11-10")
        keep = self._machine("Keep")
        used = self._stop(machine, "2026-11-10 22:00:00", "2026-11-11 03:00:00")
        after = self._stop(machine, "2026-11-12 00:00:00", "2026-11-12 03:00:00")
        kept = self._stop(keep, "2026-11-12 00:00:00", "2026-11-12 01:00:00")
        data = self._dashboard("2026-11-10", "2026-11-20")
        self._assert_figures(self._row(data, machine), planned_time=2, downtime=2, failures=1)
        self.assertEqual(self._used_stops(data), used | kept)
        self.assertNotIn(after, self._used_stops(data))
        self.assertIsNone(self._row(self._dashboard("2026-11-11", "2026-11-20"), machine))

    def test_archived_equipment(self):
        machine = self._machine("Gone")
        self._stop(machine, "2026-11-10 00:00:00", "2026-11-10 01:00:00")
        machine.active = False
        self._assert_figures(self._row(self._dashboard("2026-11-10", "2026-11-20"), machine), downtime=1)
        data = self._dashboard("2026-11-13", "2026-11-15")
        self.assertIsNone(self._row(data, machine))
        self.assertEqual(data["previous"]["downtime"], 1)

    def test_totals_and_order(self):
        """Sum over sum, never an average of percentages. Highest downtime first, then name."""
        small = self._machine("B small")
        big = self._machine("C big")
        idle = self._machine("A idle", effective="2026-11-10")
        self._stop(small, "2026-11-01 00:00:00", "2026-11-01 01:00:00")
        self._stop(big, "2026-11-10 00:00:00", "2026-11-10 12:00:00")
        self._stop(big, "2026-11-10 14:00:00", "2026-11-10 20:00:00")
        data = self._dashboard("2026-11-10", "2026-11-10")
        self.assertEqual([row["id"] for row in data["equipment"]], [big.id, idle.id, small.id])
        self._assert_figures(data["total"], planned_time=72, downtime=18, availability=75, failures=2, mttr=9, mtbf=27)

    def test_category(self):
        other = self.env["maintenance.equipment.category"].create({"name": "Cranes", "company_id": self.company.id})
        press = self._machine("Press")
        crane = self._machine("Crane", category_id=other.id)
        self._stop(press, "2026-12-01 00:00:00")
        self._stop(crane, "2026-12-02 00:00:00")
        data = self._dashboard("2026-12-01", "2026-12-25", category_id=other.id)
        self.assertEqual([row["id"] for row in data["equipment"]], crane.ids)
        self.assertEqual(data["equipment"][0]["category"], "Cranes")
        self.assertEqual([stop["equipment_id"] for stop in data["stopped_now"]], crane.ids)
        self.assertEqual(data["records_since"], "2026-12-01", "Not limited to the category")
        self.assertEqual(self._used_stops(data).equipment_id, crane)
        names = [category["name"] for category in data["categories"]]
        self.assertIn("Cranes", names)
        self.assertIn("Presses", names)

    def test_bad_period(self):
        with self.assertRaises(UserError):
            self._dashboard("2026-12-02", "2026-12-01")
        with self.assertRaises(UserError):
            self._dashboard("2026-12-26", "2026-12-31")
        with self.assertRaises(UserError):
            # it is still 25 December 12:00 UTC in Jakarta
            self._dashboard("2026-12-26", "2026-12-26", tz="Asia/Jakarta")

    def test_time_zones(self):
        machine = self._machine()
        stop = self._stop(machine, "2026-11-09 16:00:00", "2026-11-09 18:00:00")
        # Jakarta, UTC+7: 9 November 23:00 to 10 November 01:00
        data = self._dashboard("2026-11-10", "2026-11-10", tz="Asia/Jakarta")
        self._assert_figures(data["total"], planned_time=24, downtime=1, failures=0, mttr=2)
        self.assertEqual(data["records_since"], "2026-11-09")
        self.assertEqual(self._used_stops(data), stop)
        # New York, UTC-5: 9 November 11:00 to 13:00
        data = self._dashboard("2026-11-09", "2026-11-09", tz="America/New_York")
        self._assert_figures(data["total"], planned_time=13, downtime=2, failures=1)
        data = self._dashboard("2026-11-10", "2026-11-10", tz="America/New_York")
        self._assert_figures(data["total"], planned_time=24, downtime=0)

    def test_daylight_saving(self):
        self._stop(self._machine(), "2026-03-01 00:00:00", "2026-03-01 01:00:00")
        for day, hours in (("2026-03-08", 23), ("2026-11-01", 25), ("2026-11-02", 24)):
            data = self._dashboard(day, day, tz="America/New_York")
            self._assert_figures(data["total"], planned_time=hours)

    def test_query_count(self):
        def count(number):
            for index in range(number):
                machine = self._machine(f"M{number}.{index}")
                self._stop(machine, "2026-11-10 00:00:00", "2026-11-10 01:00:00")
                self._stop(machine, "2026-12-20 00:00:00")
            self.env.flush_all()
            self.env.invalidate_all()
            before = self.cr.sql_log_count
            self._dashboard("2026-12-01", "2026-12-25")
            return self.cr.sql_log_count - before

        few = count(2)
        self.env.transaction.invalidate_ormcache()
        count(1)
        self.env.transaction.invalidate_ormcache()
        self.assertLessEqual(count(20), few)

    def test_random(self):
        """300 random stops, compared with a slow count minute by minute."""
        rng = random.Random(7)
        now = datetime.fromisoformat(NOW)
        origin = datetime(2026, 10, 1)

        def minute(moment):
            return int((moment - origin).total_seconds() // 60)

        specs = [
            {"effective": "2026-01-01"}, {"effective": "2026-11-15"}, {"effective": "2026-12-10"},
            {"effective": "2026-01-01", "scrap_date": "2026-11-20"}, {"effective": "2026-01-01", "active": False},
        ]
        machines = [self._machine(f"R{index}", **spec) for index, spec in enumerate(specs)]
        stops = []
        for number in range(300):
            index = rng.randrange(5)
            kind = rng.choice(["corrective", "corrective", "preventive", False])
            cancelled = rng.random() < 0.1
            start = datetime(2026, 10, 5) + timedelta(minutes=rng.randrange(80 * 24 * 60))
            end = min(start + timedelta(minutes=rng.choice([rng.randint(1, 120), rng.randint(1, 2000)])), now)
            if rng.random() < 0.02:
                end = False
            request = self._request(machines[index], kind)
            stop = self._stop(request, start, end)
            request.state = "cancelled" if cancelled else "normal"
            if cancelled and not end:
                end = now
            stops.append((stop.id, index, kind, cancelled, start, end))
        first_record = min(start for _id, _i, _k, cancelled, start, _e in stops if not cancelled)

        periods = [("2026-10-01", "2026-12-25"), ("2026-11-01", "2026-11-30"), ("2026-11-20", "2026-11-20"),
                   ("2026-12-25", "2026-12-25")]
        for _number in range(8):
            first = datetime(2026, 10, 1) + timedelta(days=rng.randrange(80))
            last = min(first + timedelta(days=rng.randrange(20)), now)
            periods.append((str(first.date()), str(last.date())))

        for date_from, date_to in periods:
            for tz in ("UTC", "Asia/Jakarta", "America/New_York"):
                zone = ZoneInfo(tz)

                def midnight(day, zone=zone):
                    local = datetime.fromisoformat(day).replace(tzinfo=zone)
                    return minute(local.astimezone(ZoneInfo("UTC")).replace(tzinfo=None))

                def next_day(day):
                    return str((datetime.fromisoformat(day) + timedelta(days=1)).date())

                p0, p1 = midnight(date_from), min(midnight(next_day(date_to)), minute(now))
                data = self._dashboard(date_from, date_to, tz=tz)
                totals = [0, 0, 0, 0, 0, 0]
                used = set()
                for index, spec in enumerate(specs):
                    down, breakdown, running = set(), set(), set()
                    own = []
                    for _id, i, kind, cancelled, start, end in stops:
                        if i != index or cancelled or minute(start) > p1:
                            continue
                        minutes = range(minute(start), minute(end or now))
                        down.update(minutes)
                        own.append(minute(start))
                        if kind != "preventive":
                            breakdown.update(minutes)
                            if not end:
                                running.update(minutes)
                    machine_start = max(midnight(spec["effective"]), minute(first_record))
                    machine_start = min([machine_start] + own)
                    machine_end = midnight(next_day(spec["scrap_date"])) if "scrap_date" in spec else p1
                    start, end = max(p0, machine_start), min(p1, machine_end)
                    in_period = {s_id for s_id, i, _k, cancelled, s, e in stops
                                 if i == index and not cancelled and minute(s) < end
                                 and (not e or minute(e) > p0 or minute(s) >= p0)}
                    row = self._row(data, machines[index])
                    if end <= start or (not spec.get("active", True) and not in_period):
                        self.assertIsNone(row)
                        continue
                    used |= in_period
                    runs = []
                    for value in sorted(breakdown):
                        if runs and value == runs[-1][1]:
                            runs[-1][1] += 1
                        else:
                            runs.append([value, value + 1])
                    ended = [e - s for s, e in runs if s < end and p0 < e <= p1 and not running & set(range(s, e))]
                    sums = [
                        (end - start) / 60, len(down & set(range(start, end))) / 60,
                        len(breakdown & set(range(start, end))) / 60,
                        sum(1 for s, _e in runs if p0 <= s < end), sum(ended) / 60, len(ended),
                    ]
                    totals = [a + b for a, b in zip(totals, sums)]
                    with self.subTest(period=(date_from, date_to, tz), machine=index):
                        self._check(row, sums)
                with self.subTest(period=(date_from, date_to, tz)):
                    self._check(data["total"], totals)
                    self.assertEqual(set(self._used_stops(data).ids), used)

    def _check(self, figures, sums):
        time, down, breakdown, failures, repair, repairs = sums
        self._assert_figures(
            figures, planned_time=time, downtime=down, breakdown=breakdown, planned=down - breakdown,
            availability=(time - down) / time * 100 if time else False, failures=failures,
            mttr=repair / repairs if repairs else False, mtbf=(time - down) / failures if failures else False)
