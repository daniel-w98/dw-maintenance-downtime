from odoo import _, api, fields, models
from odoo.exceptions import UserError


class MaintenanceRequest(models.Model):
    _inherit = "maintenance.request"

    dnw_stop_ids = fields.One2many("dnw.maintenance.stop", "request_id", string="Stops", copy=False)
    dnw_is_stopped = fields.Boolean("Machine Is Stopped", compute="_compute_dnw_is_stopped", store=True)

    @api.depends("dnw_stop_ids.date_end")
    def _compute_dnw_is_stopped(self):
        for request in self:
            request.dnw_is_stopped = any(not stop.date_end for stop in request.dnw_stop_ids)

    def action_dnw_stopped(self):
        """Button Machine stopped."""
        for request in self:
            if not request.equipment_id:
                raise UserError(_("Choose the equipment first."))
            if request.stage_id.done or request.archive:
                raise UserError(_("This request is finished or cancelled."))
            if request.dnw_is_stopped:
                raise UserError(_("The machine is already marked as stopped."))
        self.env["dnw.maintenance.stop"].create([{"request_id": request.id} for request in self])
        return True

    def action_dnw_working(self):
        """Button Working again."""
        stops = self.dnw_stop_ids.filtered(lambda stop: not stop.date_end)
        if not stops:
            raise UserError(_("The machine is not marked as stopped."))
        stops._dnw_close(auto_closed=False)
        return True

    def write(self, vals):
        """A finished or cancelled request ends its open stop."""
        result = super().write(vals)
        if "stage_id" in vals or "archive" in vals:
            finished = self.filtered(lambda request: request.stage_id.done or request.archive)
            # sudo: automatic result of a change the user was allowed to make.
            finished.sudo().dnw_stop_ids.filtered(lambda stop: not stop.date_end)._dnw_close(auto_closed=True)
        return result
