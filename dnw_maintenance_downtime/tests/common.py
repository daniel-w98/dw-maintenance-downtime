from freezegun import freeze_time

from odoo import Command, fields
from odoo.tests import TransactionCase, new_test_user

NOW = "2026-12-25 12:00:00"


class DowntimeCase(TransactionCase):

    @classmethod
    def setUpClass(cls):
        """Own company, so that other data in the database does not matter."""
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True, mail_create_nolog=True, tz="UTC"))
        cls.company = cls.env["res.company"].create({"name": "Downtime Test"})
        cls.env.user.write({"company_ids": [Command.link(cls.company.id)]})
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=cls.company.ids))
        cls.manager = cls._user("dnw_manager", "maintenance.group_equipment_manager")
        cls.category = cls.env["maintenance.equipment.category"].create({"name": "Presses", "company_id": cls.company.id})
        cls.team = cls.env["maintenance.team"].create({"name": "Team", "company_id": cls.company.id})
        cls.done_stage = cls.env["maintenance.stage"].search([("done", "=", True)], limit=1)
        cls.new_stage = cls.env["maintenance.stage"].search([("done", "=", False)], limit=1)

    def setUp(self):
        super().setUp()
        self.startPatcher(freeze_time(NOW))

    @classmethod
    def _user(cls, login, groups="base.group_user", companies=None):
        companies = companies or cls.company
        return new_test_user(
            cls.env, login, groups, tz="UTC",
            company_id=companies[0].id, company_ids=[Command.set(companies.ids)])

    def _machine(self, name="Press", effective="2026-01-01", company=None, **vals):
        company = company or self.company
        vals.setdefault("category_id", self.category.id if company == self.company else False)
        return self.env["maintenance.equipment"].create(
            dict(vals, name=name, effective_date=effective, company_id=company.id))

    def _request(self, machine, kind="corrective", **vals):
        company = machine.company_id if machine else self.company
        team = self.team
        if company != team.company_id:
            team = self.env["maintenance.team"].create({"name": "Team", "company_id": company.id})
        vals = dict({"name": "Broken", "owner_user_id": self.manager.id, "user_id": False}, **vals)
        owner = vals.pop("owner_user_id")
        request = self.env["maintenance.request"].create(dict(
            vals, equipment_id=machine.id if machine else False, maintenance_type=kind,
            company_id=company.id, maintenance_team_id=team.id))
        # Written after: hr_maintenance, when installed, computes the owner on create.
        request.owner_user_id = owner
        return request

    def _stop(self, request, start, end=False):
        """Times are UTC. A machine record stands for a new request on it."""
        if request._name == "maintenance.equipment":
            request = self._request(request)
        return self.env["dnw.maintenance.stop"].create(
            {"request_id": request.id, "date_start": start, "date_end": end})

    def _dashboard(self, date_from, date_to, category_id=False, tz="UTC", user=None, companies=None):
        self.env.flush_all()
        return self.env["dnw.maintenance.stop"].with_user(user or self.manager).with_context(
            tz=tz, allowed_company_ids=(companies or self.company).ids,
        ).get_dashboard(date_from, date_to, category_id)

    def _row(self, data, machine):
        rows = [row for row in data["equipment"] if row["id"] == machine.id]
        return rows[0] if rows else None

    def _assert_figures(self, figures, **expected):
        for key, value in expected.items():
            if value is False:
                self.assertIs(figures[key], False, key)
            else:
                self.assertIsNot(figures[key], False, key)
                self.assertAlmostEqual(figures[key], value, 3, key)

    def _used_stops(self, data):
        return self.env["dnw.maintenance.stop"].with_user(self.manager).search(data["domain"])

    def _time(self, text):
        return fields.Datetime.to_datetime(text)
