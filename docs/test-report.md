# Equipment Downtime: test report for Odoo 18

Date: 25 December 2026. Odoo 18.0, Community and Enterprise. Module version 18.0.1.0.0.

**Result: no serious problem is open.** No maintenance manager outside our team has reviewed the screen yet.

## Automatic tests

There are 43 tests. They cover the two buttons, times, overlapping stops, periods, time zones, scrapped and archived machines, cancelled and recurring requests, companies and access. One test makes random stops and compares every figure with a separate calculation.

| Database | Failed | Skipped |
|---|---|---|
| Community with the related apps | 0 | 0 |
| Enterprise with the related apps | 0 | 0 |
| Only this module and what it needs | 0 | 0 |

The module was also removed again after each run, without errors.

## A month in a factory

A tester worked out by hand the figures of 6 machines and about 25 requests, with overlaps, a night stop, a stop over the end of the month, a scrapped machine and a cancelled request, before running the module on Odoo 19. All figures agreed, per machine and in total.

## Screens

Tested in the browser with scripts on the demo company, pictures checked.

| Case | Community | Enterprise |
|---|---|---|
| The screen, all four periods, category filter | Pass | Pass |
| A click on a machine opens its stops, back keeps the filters | Pass | Pass |
| **Working Again**, **Machine Stopped**, finish and reopen a request, as a technician | Pass | Pass |
| Badge on the request card, button on the equipment | Pass | Pass |
| Typing a year, a date in the future | Pass | Pass |
| Phone width, no sideways scroll | Pass | Pass |
| A user without the right **Equipment Manager** cannot open the screen | Pass | Pass |

## Other checks, on Odoo 19

- Odoo's own MTBF, MTTR, close dates, activities and mails are the same with and without the module.
- 500 machines and 50,000 stops: the figures load in 0.14 seconds.
- 20,000 existing requests: installs without a problem.

## Found and fixed before release

- Typing a year in a date field gave an error.
- "Before" was not the month before.
- The list of stops showed a total that did not agree with the screen.
- The message when equipment is removed from a request with stops was not clear.
- A user without a time zone could get an error on the first day of a month.
- A user without manager rights could open the screen and saw figures from only their own requests.

## Points found, not changed

- A machine for which nobody records stops looks 100% available.
- If the equipment of a request is changed, its stops move to the other machine.
- Changes of stop times are not logged.

## Not tested

- Right to left languages.
- A real company database with years of history.
