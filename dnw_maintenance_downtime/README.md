# Equipment Downtime

Record when a machine stops and works again, and see downtime, availability, MTTR and MTBF in hours. Odoo 18, Community and Enterprise. Needs only the Maintenance app.

It adds its own records. It does not change Odoo's MTBF and MTTR.

## What it does

- Buttons **Machine Stopped** and **Working Again** on a maintenance request.
- A list **Machine Stops** on the request, with times that you can change.
- Finishing or cancelling the request ends an open stop and marks it **Closed Automatically**.
- A badge and a filter **Machine Stopped** on the requests.
- A button **Hours Down, 30 Days** on the equipment.
- A screen **Maintenance > Reporting > Equipment Downtime**.
- A list, pivot and graph **Maintenance > Reporting > Machine Stops**, with Odoo's export.

## Set up

Install **Equipment Downtime**. There is nothing to configure. The screen, the menu **Machine Stops** and the equipment button need the right **Equipment Manager**. Other users record stops on requests that they can see.

## How to read the screen

Choose **This Week**, **This Month**, **Last Month**, **This Year** or two dates, and a category if you want.

| Figure | Meaning |
|---|---|
| Stopped Now | Machines with a stop that is not finished. It does not depend on the period |
| Downtime | Hours in which the machines were stopped. Overlapping stops of one machine count once |
| Availability | Part of the time in which the machines were not stopped |
| Breakdowns | Stops for corrective work that started in the period |
| Average Repair (MTTR) | Average time from the stop until the machine worked again, waiting for parts included |
| Between Breakdowns (MTBF) | Average running time per breakdown |
| before | The same figure for the period before. For a period that starts on the first day of a month these are the same days of the month before. Otherwise it is the same number of days directly before. The dates are shown under the table, and only if records go back that far |

The table has one row per machine, the longest downtime first. The bar is orange for breakdown and blue for planned work. Click a row to open its stops. On a phone the table shows fewer columns.

## Limits

- Hours count 24 hours a day, nights and weekends included. Working schedules and shifts are not used.
- The numbers are only as good as the taps on the two buttons.
- Work center requests in Enterprise have no equipment and are not used.
- The list of stops shows the full length of each stop, so adding its lines can give more than the screen. The pivot counts overlapping stops twice. The screen is the correct total.
- A machine for which nobody records stops looks 100% available.
- If you change the equipment of a request, its stops move to the other machine, also in past months.
- Everybody who may record a stop on a request may also change or delete it. Changes are not logged.
- For equipment without a company, a manager sees only the stops of the companies that they may see.
- The list **Machine Stops** also shows stops of cancelled requests. The screen does not count them.
- There is no history from before installation.
- The machine table on the screen has no own export.
- Odoo's own MTBF and MTTR, in days, stay unchanged.

## Technical notes

- One model, `dnw.maintenance.stop`, linked to the maintenance request. Deleting a request deletes its stops.
- The figures are calculated in one method, `get_dashboard`. The screen only shows them.
- Access follows the maintenance request: owner, responsible and followers. Equipment Managers see all stops of their companies.

## Tests

```
odoo-bin -d TEST_DATABASE -i dnw_maintenance_downtime --test-tags /dnw_maintenance_downtime --stop-after-init
```

The tests use the Python package `freezegun`.

## Support and licence

[hello@danielwidjojo.dev](mailto:hello@danielwidjojo.dev), https://danielwidjojo.dev

LGPL-3. Author: Daniel Widjojo.
