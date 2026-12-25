# Equipment Downtime: user guide

For Odoo 20, Community and Enterprise. Free, LGPL-3.

## What it does

A maintenance manager wants to know which machine is stopped, how many hours were lost and on which machines. This module records each stop on the maintenance request and shows the answer on one screen.

The screen is under **Maintenance > Reporting > Equipment Downtime**. You need the right **Equipment Manager** to see it. To record a stop you only need to see the maintenance request.

## Record a stop

![A maintenance request with the button Working Again and the list Machine Stops](../dnw_maintenance_downtime/static/description/02_request_ee.png)

1. Open the maintenance request of the machine. It needs an **Equipment**.
2. Press **Machine Stopped**. The stop time is now.
3. Fix the machine. Press **Working Again**.

The tab **Machine Stops** shows each stop. If you pressed late, change the time there. You can also add a stop by hand. A request can have more than one stop.

If you set the state of the request to **Done** (next to the priority) or press **Cancel**, an open stop ends at that moment. Moving the request to another stage, for example Repaired, does not end it. It is marked **Closed Automatically**. Check these times, because the machine may have started earlier. If you change the end time by hand, the mark goes away. **Reopen Request** does not change old stops.

A request with a stopped machine has the red badge **Machine Stopped** on its card. The filter **Machine Stopped** shows only these requests.

## The weekly routine

The example is the demo company Blue Harbor Supply on 25 December.

### 1. Open the screen

![The screen Equipment Downtime with figures and one row per machine](../dnw_maintenance_downtime/static/description/01_dashboard_ee.png)

At the top, **Stopped Now** shows the Hydraulic Press with an oil leak and the Pump Test Bench. Click a line to open the request.

### 2. Read the figures

This month: 56.3 hours of downtime, before 48.5 hours. Availability 98.6%, before 98.8%. 8 breakdowns, before 5.

"Before" is 1 to 25 November, the same days of the month before. A period that does not start on the first day of a month is compared with the same number of days directly before. The dates are under the table. "Before" is shown only if your records go back that far.

### 3. Look at the worst machines

The machine with the most hours is at the top. The Hydraulic Press has 25.0 hours and 3 breakdowns. Orange is breakdown, blue is planned work. Click the row to see its stops and why they happened.

### 4. Check one machine

Open the equipment. The button **Hours Down, 30 Days** shows its downtime of the last 30 days. Click it to open all stops of this machine.

## On a phone

<img src="../dnw_maintenance_downtime/static/description/03_phone_ce.png" alt="The screen on a phone" width="260"/>

The figures stack in two columns. The table shows fewer columns.

## The figures, with an example

One machine, November: 30 days x 24 hours = **720 hours**. Three stops:

| Stop | Request type | Hours |
|---|---|---|
| 3 November 08:00 to 12:00 | Corrective | 4 |
| 10 November 14:00 to 11 November 00:00 | Corrective | 10 |
| 20 November 08:00 to 14:00 | Preventive | 6 |

| Figure | Calculation | Result |
|---|---|---|
| Downtime | 4 + 10 + 6 | 20.0 h |
| Breakdown hours | 4 + 10 | 14.0 h |
| Planned hours | 20 - 14 | 6.0 h |
| Availability | (720 - 20) / 720 | 97.2% |
| Breakdowns | two corrective stops | 2 |
| MTTR, average repair | (4 + 10) / 2 | 7.0 h |
| MTBF, between breakdowns | (720 - 20) / 2 | 350.0 h |

Planned work lowers availability. It does not count as a breakdown and not in MTTR.

### Stops that overlap

Two corrective stops, 08:00 to 12:00 and 10:00 to 14:00, and one preventive stop, 13:00 to 16:00, on the same machine and day. The machine stood still from 08:00 to 16:00, so downtime is **8 hours**: 6 breakdown and 2 planned. It is **1** breakdown of 6 hours.

The list of stops shows each line in full: 4 + 4 + 3 = 11 hours. Use the screen for the correct total.

### Good to know about the figures

- All hours count 24 hours a day. A stop from 17:00 to 08:00 the next day is 15 hours.
- A stop that starts before the period is cut at its start. A stop that is still open counts until now.
- **Breakdowns** counts the breakdowns that started in the period. **MTTR** uses the full length of the breakdowns that ended in it.
- A dash (-) means there is nothing to calculate, for example MTBF without a breakdown.
- A machine is counted from its **Effective Date**, and not before the first recorded stop.

## Questions and answers

**The machine kept running. Must I record a stop?**
No. Then the request adds no downtime and is not a breakdown.

**Do cancelled requests count?**
Not on the screen and not on the equipment button. Their stops stay in the list **Machine Stops**.

**Why is Odoo's MTTR on the equipment different?**
Odoo counts whole days from the planned date to the close date, and only corrective requests that are Done. This module counts the hours of the stops.

**Why can I not see last year?**
There are no records from before you installed the module.

**Can I export?**
Yes, the stops. Open **Maintenance > Reporting > Machine Stops** or click a machine, and use Odoo's normal export. The machine table on the screen has no own export.

## Contact

Free help by email with a problem in the module: hello@danielwidjojo.dev. Website: https://danielwidjojo.dev
