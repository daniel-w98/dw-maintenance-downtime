# Requirements: Equipment Downtime

Module `dnw_maintenance_downtime`, Odoo 20, Community and Enterprise.

## The problem

A maintenance manager wants to know: **which machine is stopped now, how many hours did we lose, on which machines, and is it getting better?**

Standard Odoo shows part of the answer:

| Standard Odoo | What is missing for the manager |
|---|---|
| Maintenance request | No field for when the machine stopped and when it worked again. |
| MTTR and MTBF on the equipment | Counted in whole calendar days, from the planned date to the close date. |
| A repair on the same day | Counts as 0 days. |
| Preventive maintenance | Never counted, also if the machine stood still. |

## What the module does

Two buttons on the maintenance request record the stop. One screen under **Maintenance > Reporting > Equipment Downtime** shows the figures.

| Nr | Requirement |
|---|---|
| R1 | A request with equipment has the buttons **Machine Stopped** and **Working Again**. |
| R2 | One request can have several stops. The times can be changed in the list **Machine Stops**. |
| R3 | Refuse a restart before the stop, a time in the future, and a second open stop on one request. |
| R4 | A request that is Done or cancelled ends its open stop and marks it **Closed Automatically**. |
| R5 | The screen shows the machines that are stopped now. |
| R6 | It shows downtime, availability, breakdowns, MTTR and MTBF, with the period before: the same days of the month before, or the same number of days. |
| R7 | It shows one row and a bar for each machine, split in breakdown and planned work. |
| R8 | A click opens the stops. The stops have a list, pivot, graph and export. |
| R9 | The equipment has the button **Hours Down, 30 Days**. |
| R10 | The screen is for Equipment Managers. |
| R11 | Users record stops on requests that they can see. Company rules apply. |
| R12 | Odoo's own close date, MTBF and MTTR stay unchanged. |

## Rules

- **Hours:** clock hours, 24 hours a day.
- **Downtime:** the time in which the machine was stopped. Overlapping stops of one machine count once.
- **Breakdown:** stops of corrective requests. **Planned work:** stops of preventive requests. Where both overlap, the time is breakdown.
- **Time of a machine:** from the start of the period to the end of the period or now. It starts later if the equipment has a later **Effective Date**, or if no stop was recorded yet. It ends at the end of the scrap date.
- **Availability:** (time minus downtime) divided by time.
- **Breakdowns:** corrective stops that start in the period. Overlapping or touching ones count as one.
- **MTTR:** average full length of the breakdowns that ended in the period. A dash if none.
- **MTBF:** (time minus downtime) divided by breakdowns. A dash if none.
- **All machines together:** hours and counts are added first, then the ratios are calculated.
- **Cancelled requests:** not counted on the screen or on the equipment button.

## Not in this version

- Working schedules and shifts.
- Work center requests in Enterprise, because they have no equipment.
- History from before installation.
- Export of the machine table on the screen.
