/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { deserializeDateTime, formatDate } from "@web/core/l10n/dates";
import { localization } from "@web/core/l10n/localization";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { KeepLast } from "@web/core/utils/concurrency";
import { useService } from "@web/core/utils/hooks";
import { useSetupAction } from "@web/webclient/actions/action_hook";
import { Layout } from "@web/search/layout";
import { formatFloat } from "@web/views/fields/formatters";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

const { DateTime } = luxon;

export class DowntimeDashboard extends Component {
    static template = "dnw_maintenance_downtime.Dashboard";
    static components = { Layout };
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.keepLast = new KeepLast();
        this.display = { controlPanel: {} };
        this.periods = [
            { id: "week", label: _t("This Week") },
            { id: "month", label: _t("This Month") },
            { id: "last_month", label: _t("Last Month") },
            { id: "year", label: _t("This Year") },
        ];
        // props.state is set when the user comes back from the list of stops
        this.filters = useState({
            ...(this.props.state?.filters || { period: "month", categoryId: false, ...this.getDates("month") }),
        });
        this.state = useState({ data: null });
        useSetupAction({ getLocalState: () => ({ filters: { ...this.filters } }) });
        onWillStart(() => this.load());
    }

    async load() {
        const { from, to, categoryId } = this.filters;
        this.state.data = await this.keepLast.add(
            // The time zone of this screen, also when the user has none in the preferences.
            this.orm.call("dnw.maintenance.stop", "get_dashboard", [from, to, categoryId], {
                context: { tz: DateTime.local().zoneName },
            })
        );
    }

    /** Load with other filters. After an error the old ones stay, they belong to the figures shown. */
    async update(values) {
        const old = { ...this.filters };
        Object.assign(this.filters, values);
        try {
            await this.load();
        } catch (error) {
            Object.assign(this.filters, old);
            throw error;
        }
    }

    /** First and last day of a period, in the time zone of the user. */
    getDates(period) {
        const today = DateTime.local().startOf("day");
        let from = today.startOf(period === "year" ? "year" : "month");
        let to = today;
        if (period === "week") {
            from = today.minus({ days: (today.weekday - localization.weekStart + 7) % 7 });
        } else if (period === "last_month") {
            to = from.minus({ days: 1 });
            from = to.startOf("month");
        }
        return { from: from.toISODate(), to: to.toISODate() };
    }

    setPeriod(period) {
        return this.update({ period, ...this.getDates(period) });
    }

    setDate(field, value) {
        const dates = { from: this.filters.from, to: this.filters.to, [field]: value };
        // While somebody types the year, the browser sends years such as 0002.
        if (!value || value < "2000" || value > this.today) {
            return;
        }
        // the other date follows, so the period never ends before it starts
        if (dates.from > dates.to) {
            dates.from = dates.to = value;
        }
        return this.update({ period: false, ...dates });
    }

    setCategory(value) {
        return this.update({ categoryId: Number(value) || false });
    }

    get today() {
        return DateTime.local().toISODate();
    }

    get machinesStopped() {
        return new Set(this.state.data.stopped_now.map((stop) => stop.equipment_id)).size;
    }

    get tiles() {
        const { total, previous } = this.state.data;
        const tile = (field, label, help, format) => ({
            field, label, help,
            value: format(total[field]),
            before: previous ? format(previous[field]) : false,
        });
        const hours = (value) => this.hours(value);
        return [
            tile("downtime", _t("Downtime"), _t("Hours that the machines stood still. Overlapping stops of one machine count once."), hours),
            tile("availability", _t("Availability"), _t("Part of the time in which the machines were not stopped."), (value) => this.percent(value)),
            tile("failures", _t("Breakdowns"), _t("Stops for corrective work that started in this period."), String),
            tile("mttr", _t("Average Repair (MTTR)"), _t("Average time from the stop until the machine worked again, waiting for parts included."), hours),
            tile("mtbf", _t("Between Breakdowns (MTBF)"), _t("Average running time per breakdown."), hours),
        ];
    }

    get previousPeriod() {
        const { previous_from, previous_to } = this.state.data;
        return `${this.date(previous_from)} - ${this.date(previous_to)}`;
    }

    number(value) {
        return formatFloat(value, { digits: [16, 1] });
    }

    hours(value) {
        return value === false ? "-" : _t("%s h", this.number(value));
    }

    percent(value) {
        if (value === false) {
            return "-";
        }
        // Never show 100.0% when there was a stop.
        return `${this.number(value < 100 ? Math.min(value, 99.9) : value)}%`;
    }

    date(value) {
        return formatDate(DateTime.fromISO(value));
    }

    since(value) {
        return deserializeDateTime(value).toLocaleString(DateTime.DATETIME_MED);
    }

    /** Width of a bar, compared with the machine that stood still the longest. */
    width(hours) {
        const longest = Math.max(...this.state.data.equipment.map((line) => line.downtime));
        return `width: ${longest ? (100 * hours) / longest : 0}%`;
    }

    openStops(line) {
        const domain = [...this.state.data.domain];
        if (line) {
            domain.push(["equipment_id", "=", line.id]);
        }
        return this.action.doAction({
            type: "ir.actions.act_window",
            name: line ? _t("Stops of %s", line.name) : _t("Machine Stops"),
            res_model: "dnw.maintenance.stop",
            views: [[false, "list"], [false, "pivot"], [false, "graph"]],
            domain,
        });
    }

    openRequest(stop) {
        return this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "maintenance.request",
            res_id: stop.request_id,
            views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("dnw_maintenance_downtime.dashboard", DowntimeDashboard);
