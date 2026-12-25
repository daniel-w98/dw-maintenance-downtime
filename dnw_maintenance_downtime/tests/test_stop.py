from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tools import format_datetime

from .common import DowntimeCase


@tagged("post_install", "-at_install")
class TestStop(DowntimeCase):

    def test_two_stops_one_request(self):
        request = self._request(self._machine())
        first = self._stop(request, "2026-12-20 08:00:00", "2026-12-20 09:30:00")
        self.assertEqual(first.hours, 1.5)
        second = self._stop(request, "2026-12-21 08:00:00")
        self.assertEqual(second.hours, 0)
        self.assertTrue(request.dnw_is_stopped)
        second.date_end = "2026-12-21 10:00:00"
        self.assertEqual(second.hours, 2)
        self.assertFalse(request.dnw_is_stopped)
        self.assertEqual(second.company_id, self.company)
        self.assertEqual(second.category_id, self.category)

    def test_bad_times(self):
        request = self._request(self._machine())
        for start, end in (
            ("2026-12-20 08:00:00", "2026-12-20 07:59:00"),
            ("2026-12-25 12:02:00", False),
            ("2026-12-25 08:00:00", "2026-12-25 12:02:00"),
        ):
            with self.assertRaises(ValidationError), self.cr.savepoint():
                self._stop(request, start, end)
        stop = self._stop(request, "2026-12-25 12:00:50")
        request.action_dnw_working()
        self.assertEqual(stop.date_end, stop.date_start, "A small clock difference must not block")
        with self.assertRaises(ValidationError), self.cr.savepoint():
            stop.date_end = "2026-12-24 08:00:00"

    def test_one_open_stop(self):
        request = self._request(self._machine())
        first = self._stop(request, "2026-12-20 08:00:00")
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self._stop(request, "2026-12-21 08:00:00")
        first.date_end = "2026-12-20 09:00:00"
        second = self._stop(request, "2026-12-21 08:00:00")
        with self.assertRaises(ValidationError), self.cr.savepoint():
            first.date_end = False
        other = self._request(second.equipment_id)
        self._stop(other, "2026-12-21 08:00:00")

    def test_no_open_stop_on_finished_request(self):
        """A forgotten stop can be added later, but only with its end."""
        request = self._request(self._machine())
        request.stage_id = self.done_stage
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self._stop(request, "2026-12-20 08:00:00")
        stop = self._stop(request, "2026-12-20 08:00:00", "2026-12-20 10:00:00")
        self.assertEqual(stop.hours, 2)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            stop.date_end = False

    def test_equipment_needed(self):
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self._stop(self._request(None), "2026-12-20 08:00:00")
        stop = self._stop(self._machine(), "2026-12-20 08:00:00")
        with self.assertRaises(ValidationError), self.cr.savepoint():
            stop.request_id.equipment_id = False
            self.env.flush_all()

    def test_request_changes_follow(self):
        stop = self._stop(self._machine("One"), "2026-12-20 08:00:00")
        other = self._machine("Two", category_id=False)
        stop.request_id.write({"equipment_id": other.id, "maintenance_type": "preventive"})
        self.assertEqual(stop.equipment_id, other)
        self.assertFalse(stop.category_id)
        self.assertEqual(stop.maintenance_type, "preventive")

    def test_buttons(self):
        request = self._request(self._machine())
        with self.assertRaises(UserError):
            request.action_dnw_working()
        request.action_dnw_stopped()
        stop = request.dnw_stop_ids
        self.assertEqual(stop.date_start, self._time("2026-12-25 12:00:00"))
        self.assertTrue(request.dnw_is_stopped)
        with self.assertRaises(UserError):
            request.action_dnw_stopped()
        request.action_dnw_working()
        self.assertEqual(stop.date_end, self._time("2026-12-25 12:00:00"))
        self.assertFalse(stop.auto_closed)
        self.assertFalse(request.dnw_is_stopped)
        with self.assertRaises(UserError):
            self._request(None).action_dnw_stopped()
        with self.assertRaises(UserError):
            self._request(stop.equipment_id, stage_id=self.done_stage.id).action_dnw_stopped()
        with self.assertRaises(UserError):
            self._request(stop.equipment_id, archive=True).action_dnw_stopped()

    def test_done_stage_closes(self):
        request = self._request(self._machine())
        stop = self._stop(request, "2026-12-20 08:00:00")
        request.stage_id = self.done_stage
        self.assertEqual(stop.date_end, self._time("2026-12-25 12:00:00"))
        self.assertTrue(stop.auto_closed)
        self.assertFalse(request.dnw_is_stopped)
        self.assertEqual(str(request.close_date), "2026-12-25")
        request.stage_id = self.new_stage
        self.assertEqual(stop.date_end, self._time("2026-12-25 12:00:00"), "Reopen changes no stop")
        self.assertEqual(len(request.dnw_stop_ids), 1)
        stop.date_end = "2026-12-20 10:00:00"
        self.assertFalse(stop.auto_closed, "Changed by hand")

    def test_other_writes_keep_open(self):
        request = self._request(self._machine())
        stop = self._stop(request, "2026-12-20 08:00:00")
        request.write({"name": "New name", "stage_id": self.new_stage.id, "archive": False})
        self.assertFalse(stop.date_end)

    def test_cancel_closes(self):
        request = self._request(self._machine())
        stop = self._stop(request, "2026-12-20 08:00:00")
        request.archive_equipment_request()
        self.assertTrue(stop.date_end)
        self.assertTrue(stop.auto_closed)
        request.reset_equipment_request()
        self.assertTrue(stop.date_end)

    def test_recurring(self):
        machine = self._machine()
        request = self._request(
            machine, "preventive", recurring_maintenance=True, repeat_interval=1, repeat_unit="week",
            schedule_date="2026-12-25 08:00:00")
        stop = self._stop(request, "2026-12-25 08:00:00")
        before = self.env["maintenance.request"].search([("equipment_id", "=", machine.id)])
        request.stage_id = self.done_stage
        new = self.env["maintenance.request"].search([("equipment_id", "=", machine.id)]) - before
        self.assertEqual(len(new), 1)
        self.assertFalse(new.dnw_stop_ids)
        self.assertFalse(new.dnw_is_stopped)
        self.assertTrue(stop.auto_closed)

    def test_delete_request(self):
        stop = self._stop(self._machine(), "2026-12-20 08:00:00")
        stop.request_id.unlink()
        self.assertFalse(stop.exists())

    def test_display_name(self):
        stop = self._stop(self._machine("Press 9"), "2026-12-20 20:00:00")
        self.assertIn("Press 9", stop.with_context(tz="UTC").display_name)
        jakarta = stop.with_context(tz="Asia/Jakarta", lang="en_US")
        self.assertIn(format_datetime(jakarta.env, stop.date_start, tz="Asia/Jakarta"), jakarta.display_name)
        self.assertIn("21", jakarta.display_name)

    def test_hours_30(self):
        machine = self._machine()
        self._stop(machine, "2026-12-20 08:00:00", "2026-12-20 12:00:00")
        self._stop(machine, "2026-12-20 10:00:00", "2026-12-20 14:00:00")
        # 30 days before now is 25 November 12:00: half of this one counts
        self._stop(machine, "2026-11-25 10:00:00", "2026-11-25 14:00:00")
        self._stop(machine, "2026-11-01 10:00:00", "2026-11-01 14:00:00")
        self._stop(machine, "2026-12-25 11:00:00")
        cancelled = self._request(machine, archive=True)
        self._stop(cancelled, "2026-12-22 10:00:00", "2026-12-22 14:00:00")
        self.assertAlmostEqual(machine.with_user(self.manager).dnw_hours_30, 6 + 2 + 1)
        other = self._machine("Idle")
        self.assertEqual((machine | other).mapped("dnw_hours_30")[1], 0)

    def test_equipment_action(self):
        machine = self._machine()
        action = machine.with_user(self.manager).action_dnw_open_stops()
        self.assertEqual(action["res_model"], "dnw.maintenance.stop")
        self.assertEqual(action["domain"], [("equipment_id", "=", machine.id)])
