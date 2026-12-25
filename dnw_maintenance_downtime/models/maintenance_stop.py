from datetime import datetime, time, timedelta

import pytz
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import format_datetime

# Cancelled requests are not counted anywhere.
COUNTED = [("request_id.archive", "=", False)]
CLOCK_DIFFERENCE = timedelta(minutes=1)


def _merge(intervals):
    """Join intervals that overlap or touch."""
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def _hours_between(episodes, start, end):
    """Hours of merged episodes that lie between start and end."""
    return sum(max((min(e, end) - max(s, start)).total_seconds(), 0) for s, e in episodes) / 3600.0


def _figures(sums):
    """Turn [time, downtime, breakdown, failures, repair hours, repairs] into the shown figures."""
    planned_time, downtime, breakdown, failures, repair_hours, repairs = sums
    uptime = planned_time - downtime
    return {
        "planned_time": round(planned_time, 4),
        "downtime": round(downtime, 4),
        "breakdown": round(breakdown, 4),
        "planned": round(downtime - breakdown, 4),
        "availability": round(uptime / planned_time * 100, 4) if planned_time else False,
        "failures": failures,
        "mttr": round(repair_hours / repairs, 4) if repairs else False,
        "mtbf": round(uptime / failures, 4) if failures else False,
    }


def _total(rows):
    """Figures of all machines together: sums first, ratios after."""
    return _figures([sum(column) for column in zip(*(sums for _equipment, sums in rows))] or [0] * 6)


class DnwMaintenanceStop(models.Model):
    _name = "dnw.maintenance.stop"
    _description = "Machine Stop"
    _order = "date_start desc, id desc"

    request_id = fields.Many2one("maintenance.request", required=True, ondelete="cascade", index=True)
    equipment_id = fields.Many2one(related="request_id.equipment_id", store=True, index=True)
    category_id = fields.Many2one(related="request_id.category_id", store=True)
    company_id = fields.Many2one(related="request_id.company_id", store=True)
    maintenance_type = fields.Selection(related="request_id.maintenance_type", store=True)
    date_start = fields.Datetime("Stopped", required=True, default=fields.Datetime.now)
    date_end = fields.Datetime("Working Again")
    hours = fields.Float("Hours Stopped", compute="_compute_hours", store=True)
    auto_closed = fields.Boolean("Closed Automatically", readonly=True, copy=False)

    @api.depends("date_start", "date_end")
    def _compute_hours(self):
        """Clock hours. Nothing is stored while the machine is still stopped."""
        for stop in self:
            done = stop.date_start and stop.date_end
            stop.hours = (stop.date_end - stop.date_start).total_seconds() / 3600.0 if done else 0

    @api.depends("equipment_id", "date_start")
    @api.depends_context("tz", "lang")
    def _compute_display_name(self):
        tz = self._dnw_timezone().zone
        for stop in self:
            start = stop.date_start and format_datetime(self.env, stop.date_start, tz=tz)
            # A technician may see the request without following the equipment.
            stop.display_name = " - ".join(filter(None, [stop.equipment_id.sudo().name, start]))

    @api.constrains("request_id", "equipment_id")
    def _check_request(self):
        for stop in self:
            if not stop.equipment_id:
                raise ValidationError(_(
                    "This request has machine stops. Delete them before you remove the equipment."))

    @api.constrains("date_start", "date_end")
    def _check_dates(self):
        latest = fields.Datetime.now() + CLOCK_DIFFERENCE
        for stop in self:
            if stop.date_end and stop.date_end < stop.date_start:
                raise ValidationError(_("The machine cannot work again before it stopped."))
            if stop.date_start > latest or (stop.date_end and stop.date_end > latest):
                raise ValidationError(_("A stop cannot be in the future."))

    @api.constrains("request_id", "date_end")
    def _check_one_open(self):
        requests = self.filtered(lambda stop: not stop.date_end).request_id
        if any(request.stage_id.done or request.archive for request in requests):
            raise ValidationError(_("This request is finished or cancelled. Enter when the machine worked again."))
        if requests and self.sudo()._read_group(
            [("request_id", "in", requests.ids), ("date_end", "=", False)],
            ["request_id"], having=[("__count", ">", 1)],
        ):
            raise ValidationError(_("This request already has a stop that is not finished."))

    def write(self, vals):
        """An end time changed by hand is no longer an automatic one."""
        if vals.get("request_id") and not self.env.su:
            # The write rule looks at the old request only, so check the new one here.
            request = self.env["maintenance.request"].browse(vals["request_id"])
            request.check_access_rights("read")
            request.check_access_rule("read")
        if "date_end" in vals and "auto_closed" not in vals:
            vals = dict(vals, auto_closed=False)
        return super().write(vals)

    def _dnw_close(self, auto_closed):
        """End these open stops now."""
        now = fields.Datetime.now()
        for stop in self:
            # max(): a start inside the allowed clock difference must not block the closing.
            stop.write({"date_end": max(now, stop.date_start), "auto_closed": auto_closed})

    # Period calculation. Everything is naive UTC.

    @api.model
    def _dnw_timezone(self):
        try:
            return pytz.timezone(self.env.context.get("tz") or self.env.user.tz or "UTC")
        except pytz.UnknownTimeZoneError:
            # The browser may know a zone that the server does not know.
            return pytz.utc

    @api.model
    def _dnw_midnight(self, day):
        """Start of a day in the user's time zone, as UTC."""
        local = self._dnw_timezone().localize(datetime.combine(day, time()))
        return local.astimezone(pytz.utc).replace(tzinfo=None)

    @api.model
    def _dnw_previous(self, first_day, last_day):
        """Days to compare with. From the first of a month: the same days of the month before,
        otherwise the same number of days directly before."""
        if first_day.day != 1:
            return first_day - (last_day - first_day) - timedelta(days=1), first_day - timedelta(days=1)
        months = (last_day.year - first_day.year) * 12 + last_day.month - first_day.month + 1
        whole_months = (last_day + timedelta(days=1)).day == 1
        previous_to = first_day - timedelta(days=1) if whole_months else last_day - relativedelta(months=months)
        return first_day - relativedelta(months=months), previous_to

    @api.model
    def _dnw_episodes(self, domain):
        """One query: {equipment id: (merged stops, merged breakdown stops)}. An open stop never ends."""
        stops = {}
        for equipment, kind, starts, ends in self._read_group(
            COUNTED + domain,
            ["equipment_id", "maintenance_type"], ["date_start:array_agg", "date_end:array_agg"],
        ):
            every, breakdown = stops.setdefault(equipment.id, ([], []))
            intervals = [(start, end or datetime.max) for start, end in zip(starts, ends)]
            every += intervals
            if kind != "preventive":
                breakdown += intervals
        return {key: (_merge(every), _merge(breakdown)) for key, (every, breakdown) in stops.items()}

    @api.model
    def _dnw_scrap_end(self, equipment):
        """The machine counts until the end of its scrap date."""
        if not equipment.scrap_date:
            return datetime.max
        return self._dnw_midnight(equipment.scrap_date + timedelta(days=1))

    @api.model
    def _dnw_period(self, equipments, episodes, first_record, p0, p1):
        """[(equipment, sums)] of the machines that have time between p0 and p1."""
        rows = []
        if not first_record:
            return rows
        for equipment in equipments:
            every, breakdown = episodes.get(equipment.id, ([], []))
            # Time before anyone recorded stops is never counted as running time.
            machine_start = max(self._dnw_midnight(equipment.effective_date), first_record)
            if every:
                machine_start = min(machine_start, every[0][0])
            start = max(p0, machine_start)
            end = min(p1, self._dnw_scrap_end(equipment))
            if end <= start:
                continue
            if not equipment.active and not any(s < end and (e > p0 or s >= p0) for s, e in every):
                continue
            # Episodes are not cut to the period: MTTR uses their full length.
            repairs = [
                (e - s).total_seconds() / 3600.0 for s, e in breakdown
                if s < end and e <= p1 and (e > p0 or s >= p0)
            ]
            rows.append((equipment, [
                (end - start).total_seconds() / 3600.0,
                _hours_between(every, start, end),
                _hours_between(breakdown, start, end),
                sum(1 for s, _e in breakdown if p0 <= s < end),
                sum(repairs),
                len(repairs),
            ]))
        return rows

    @api.model
    def get_dashboard(self, date_from, date_to, category_id=False):
        """All data of the Downtime screen. Both days are included."""
        if not self.env.user.has_group("maintenance.group_equipment_manager"):
            # Other users see only their own requests, so the figures would be wrong.
            raise AccessError(_("Only equipment managers can open this screen."))
        first_day, last_day = fields.Date.to_date(date_from), fields.Date.to_date(date_to)
        if first_day > last_day:
            raise UserError(_("The first day of the period is after the last day."))
        now = fields.Datetime.now()
        p0 = self._dnw_midnight(first_day)
        p1 = min(self._dnw_midnight(last_day + timedelta(days=1)), now)
        if p0 >= now:
            raise UserError(_("This period has not started yet."))

        [(first_record,)] = self._read_group(COUNTED, aggregates=["date_start:min"])
        records_since = False
        if first_record:
            records_since = pytz.utc.localize(first_record).astimezone(self._dnw_timezone()).date()
        previous_from, previous_to = self._dnw_previous(first_day, last_day)
        has_previous = bool(records_since) and previous_from >= records_since

        Equipment = self.env["maintenance.equipment"].with_context(active_test=False)
        equipments = Equipment.search([("category_id", "=", category_id)] if category_id else [])
        episodes = self._dnw_episodes([("equipment_id", "in", equipments.ids), ("date_start", "<=", p1)])
        rows = self._dnw_period(equipments, episodes, first_record, p0, p1)
        previous = False
        if has_previous:
            previous = _total(self._dnw_period(
                equipments, episodes, first_record, self._dnw_midnight(previous_from),
                self._dnw_midnight(previous_to + timedelta(days=1))))

        machines = [
            dict(
                id=equipment.id,
                name=equipment.name,
                category=equipment.category_id.sudo().name or False,
                **_figures(sums),
            )
            for equipment, sums in rows
        ]
        machines.sort(key=lambda row: (-row["downtime"], (row["name"] or "").lower()))

        return {
            "stopped_now": self._dnw_stopped_now(category_id, now),
            "records_since": fields.Date.to_string(records_since) if records_since else False,
            "total": _total(rows),
            "previous": previous,
            "previous_from": fields.Date.to_string(previous_from) if has_previous else False,
            "previous_to": fields.Date.to_string(previous_to) if has_previous else False,
            "equipment": machines,
            "categories": self._dnw_categories(),
            "domain": self._dnw_domain([equipment for equipment, _sums in rows], p0, p1),
        }

    @api.model
    def _dnw_stopped_now(self, category_id, now):
        """All open stops, the longest first."""
        domain = COUNTED + [("date_end", "=", False)]
        if category_id:
            domain.append(("category_id", "=", category_id))
        return [{
            "id": stop.id,
            "request_id": stop.request_id.id,
            "request": stop.request_id.name,
            "equipment_id": stop.equipment_id.id,
            "equipment": stop.equipment_id.sudo().name,
            "date_start": fields.Datetime.to_string(stop.date_start),
            "hours": round(max((now - stop.date_start).total_seconds(), 0) / 3600.0, 4),
            "maintenance_type": stop.maintenance_type,
        } for stop in self.search(domain, order="date_start, id")]

    @api.model
    def _dnw_categories(self):
        groups = self.env["maintenance.equipment"]._read_group(
            [("category_id", "!=", False)], ["category_id"])
        categories = self.env["maintenance.equipment.category"].union(*(group[0] for group in groups))
        return sorted(
            ({"id": category.id, "name": category.name} for category in categories.sudo()),
            key=lambda category: category["name"].lower())

    @api.model
    def _dnw_domain(self, equipments, p0, p1):
        """Domain of the stops behind the figures of the period."""
        start, end = fields.Datetime.to_string(p0), fields.Datetime.to_string(p1)
        scrapped = [e for e in equipments if self._dnw_scrap_end(e) < p1]
        domain = COUNTED + [
            ("date_start", "<", end),
            "|", "|", ("date_end", "=", False), ("date_end", ">", start), ("date_start", ">=", start),
        ]
        domain += ["|"] * len(scrapped)
        domain.append(("equipment_id", "in", [e.id for e in equipments if e not in scrapped]))
        for equipment in scrapped:
            scrap_end = fields.Datetime.to_string(self._dnw_scrap_end(equipment))
            domain += ["&", ("equipment_id", "=", equipment.id), ("date_start", "<", scrap_end)]
        return domain
