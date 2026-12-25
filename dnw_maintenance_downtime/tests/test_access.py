from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import DowntimeCase


@tagged("post_install", "-at_install")
class TestAccess(DowntimeCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.worker = cls._user("dnw_worker")
        cls.stranger = cls._user("dnw_stranger")

    def test_own_request_buttons(self):
        """Owner, technician and follower can do everything, without following the machine."""
        machine = self._machine()
        for field in ("owner_user_id", "user_ids", "follower"):
            vals = {"owner_user_id": {field: self.worker.id}, "user_ids": {field: self.worker.ids}}.get(field, {})
            request = self._request(machine, **vals)
            if field == "follower":
                request.message_subscribe(partner_ids=self.worker.partner_id.ids)
            mine = request.with_user(self.worker)
            mine.action_dnw_stopped()
            stop = mine.dnw_stop_ids
            self.assertIn(machine.name, stop.display_name)
            mine.action_dnw_working()
            stop.date_start = "2026-12-20 08:00:00"
            self.assertEqual(stop.read(["hours"])[0]["hours"], 124)
            stop.unlink()
            mine.action_dnw_stopped()
            mine.state = "done"
            self.assertTrue(mine.dnw_stop_ids.auto_closed)

    def test_stranger(self):
        request = self._request(self._machine(), owner_user_id=self.worker.id)
        stop = self._stop(request, "2026-12-20 08:00:00")
        theirs = stop.with_user(self.stranger)
        Stop = self.env["dnw.maintenance.stop"].with_user(self.stranger)
        self.assertFalse(Stop.search([]))
        for call in (
            lambda: theirs.read(["date_start"]),
            lambda: theirs.write({"date_end": "2026-12-20 09:00:00"}),
            lambda: theirs.unlink(),
            lambda: Stop.create({"request_id": request.id, "date_start": "2026-12-21 08:00:00", "date_end": "2026-12-21 09:00:00"}),
            lambda: request.with_user(self.stranger).action_dnw_working(),
        ):
            with self.assertRaises(AccessError), self.cr.savepoint():
                call()

    def test_move_to_hidden_request(self):
        machine = self._machine()
        mine = self._request(machine, owner_user_id=self.worker.id)
        hidden = self._request(machine)
        stop = self._stop(mine, "2026-12-20 08:00:00", "2026-12-20 09:00:00")
        with self.assertRaises(AccessError), self.cr.savepoint():
            stop.with_user(self.worker).request_id = hidden

    def test_manager(self):
        stop = self._stop(self._request(self._machine(), owner_user_id=self.worker.id), "2026-12-20 08:00:00")
        stop.with_user(self.manager).date_end = "2026-12-20 09:00:00"
        stop.with_user(self.manager).unlink()

    def test_portal(self):
        portal = self._user("dnw_portal", "base.group_portal")
        with self.assertRaises(AccessError):
            self._dashboard("2026-12-01", "2026-12-25", user=portal)

    def test_dashboard_of_normal_user(self):
        """Refused: figures from only the own requests would be wrong."""
        self._stop(self._request(self._machine(), owner_user_id=self.worker.id), "2026-12-20 08:00:00", "2026-12-20 09:00:00")
        with self.assertRaises(AccessError):
            self._dashboard("2026-12-01", "2026-12-25", user=self.worker)

    def test_two_companies(self):
        other = self.env["res.company"].create({"name": "Other Downtime Test"})
        self.env.user.company_ids += other
        self.env = self.env(context=dict(self.env.context, allowed_company_ids=(self.company | other).ids))
        mine = self._stop(self._machine("Mine"), "2026-12-20 08:00:00")
        theirs = self._stop(self._machine("Theirs", company=other), "2026-12-10 08:00:00", "2026-12-10 10:00:00")
        both = self._user("dnw_both", "maintenance.group_equipment_manager", self.company | other)
        Stop = self.env["dnw.maintenance.stop"].with_user(both)
        self.assertEqual(Stop.with_context(allowed_company_ids=self.company.ids).search([]), mine)
        self.assertEqual(Stop.with_context(allowed_company_ids=other.ids).search([]), theirs)
        data = self._dashboard("2026-12-01", "2026-12-25", user=both)
        self.assertEqual([row["name"] for row in data["equipment"]], ["Mine"])
        self.assertEqual(data["records_since"], "2026-12-20")
        data = self._dashboard("2026-12-01", "2026-12-25", user=both, companies=self.company | other)
        self.assertEqual(sorted(row["name"] for row in data["equipment"]), ["Mine", "Theirs"])
        self.assertEqual(data["records_since"], "2026-12-10")
        with self.assertRaises(AccessError), self.cr.savepoint():
            theirs.with_user(self.manager).write({"date_end": "2026-12-10 11:00:00"})
