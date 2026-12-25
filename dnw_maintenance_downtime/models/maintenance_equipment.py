from datetime import timedelta

from odoo import api, fields, models

from .maintenance_stop import _hours_between


class MaintenanceEquipment(models.Model):
    _inherit = "maintenance.equipment"

    dnw_stop_ids = fields.One2many("dnw.maintenance.stop", "equipment_id", string="Stops")
    dnw_hours_30 = fields.Float("Downtime, Last 30 Days", compute="_compute_dnw_hours_30")

    @api.depends("scrap_date", "dnw_stop_ids.date_start", "dnw_stop_ids.date_end", "dnw_stop_ids.request_id.archive")
    @api.depends_context("uid", "allowed_company_ids", "tz")
    def _compute_dnw_hours_30(self):
        """Overlapping stops count once, as on the Downtime screen."""
        Stop = self.env["dnw.maintenance.stop"]
        now = fields.Datetime.now()
        since = now - timedelta(days=30)
        episodes = Stop._dnw_episodes([
            ("equipment_id", "in", self.ids),
            "|", ("date_end", "=", False), ("date_end", ">", since),
        ])
        for equipment in self:
            every = episodes.get(equipment._origin.id, ([], []))[0]
            equipment.dnw_hours_30 = _hours_between(every, since, min(now, Stop._dnw_scrap_end(equipment)))

    def action_dnw_open_stops(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "dnw_maintenance_downtime.action_maintenance_stop")
        action["domain"] = [("equipment_id", "=", self.id)]
        return action
