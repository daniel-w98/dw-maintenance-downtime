# Equipment Downtime: functional tests

These tests show that the module does its job. Use a test database, never your real one.

## Before you start

1. Use an empty test company with no machine stops. Install **Equipment Downtime**.
2. "You" means a user with the right **Equipment Manager**.
3. **Start marker:** create the equipment "Start Marker" without category. Make one request for it and add the stop 01/10/2026 08:00 to 09:00. Records now start on 1 October, so November counts in full.
4. **For each test, make a new equipment category and a new machine** in it. On the tab **Product Information** of the machine set **Effective Date** to 01/01/2026.
5. **Request:** create a maintenance request for the machine, type **Corrective** unless the test says otherwise.
6. **Add a stop:** on the request, tab **Machine Stops**, **Add a line**, enter **Stopped** and **Working Again**, save.

**How to check:** open **Maintenance > Reporting > Equipment Downtime**, set the dates 01/11/2026 to 30/11/2026 (720 hours) and choose the category of the test. Reload after every change.

## Tests

### FT-EDT-01 Two buttons
Requirements: R1
- Steps: make a request. Press **Machine Stopped**. Wait two minutes. Press **Working Again**.
- Expected: after the first press the button **Working Again** shows, the card has the badge **Machine Stopped** and the tab has one red line. After the second press the line has both times and about 0.03 hours. **Closed Automatically** is not ticked.

### FT-EDT-02 No equipment (negative)
Requirements: R1
- Steps: start a new request and do not choose equipment. Look at the form, then save.
- Expected: no button **Machine Stopped** and no tab **Machine Stops**. Odoo 20 does not save the form without equipment.

### FT-EDT-03 Worked example
Requirements: R2, R6, R7
- Steps: add 03/11 08:00 to 12:00 and 10/11 14:00 to 11/11 00:00 on corrective requests. Add 20/11 08:00 to 14:00 on a preventive request. Check.
- Expected: Downtime 20.0 h, Availability 97.2%, Breakdowns 2, MTTR 7.0 h, MTBF 350.0 h. The row shows 14.0 breakdown and 6.0 planned. Before: 0.0 h, 100.0%, 0, -, -.

### FT-EDT-04 Overlapping stops count once
Requirements: R7, R8
- Steps: on 05/11 add 08:00 to 12:00 (corrective request), 10:00 to 14:00 (second corrective request) and 13:00 to 16:00 (preventive request). Check. Click the machine.
- Expected: Downtime 8.0 h, Breakdown 6.0, Planned 2.0, Availability 98.9%, Breakdowns 1, MTTR 6.0 h, MTBF 712.0 h. The list shows 3 stops of 4, 4 and 3 hours.

### FT-EDT-05 Stops over the period limits
Requirements: R6
- Steps: add 31/10 20:00 to 01/11 04:00 on one request and 30/11 20:00 to 01/12 06:00 on another. Check.
- Expected: Downtime 8.0 h, Breakdowns 1, MTTR 8.0 h, Availability 98.9%, MTBF 712.0 h. Before: 4.0 h, Breakdowns 1, MTTR -.

### FT-EDT-06 Planned work only
Requirements: R6, R7
- Steps: add 12/11 08:00 to 14:00 on a preventive request. Check.
- Expected: Downtime 6.0 h, Availability 99.2%, Breakdowns 0, MTTR -, MTBF -. The bar is blue.

### FT-EDT-07 Wrong times (negative)
Requirements: R3
- Steps: add a stop with **Working Again** before **Stopped**. Then a stop that starts tomorrow. Then a stop without end, save, and add a second stop without end.
- Expected: each is refused: "The machine cannot work again before it stopped.", "A stop cannot be in the future.", "This request already has a stop that is not finished."

### FT-EDT-08 Done request closes the stop
Requirements: R4, R12
- Steps: press **Machine Stopped**. Set the state of the request to **Done** (next to the priority). Then set it back to **In Progress**.
- Expected: the stop has an end time and **Closed Automatically** is ticked. The request has a close date as without the module. Moving back changes no stop.

### FT-EDT-09 Cancelled request
Requirements: R4, Rules
- Steps: add 14/11 08:00 to 12:00. Press **Machine Stopped** on the same request. Press **Cancel**. Check the screen and **Machine Stops**.
- Expected: the open stop is closed and **Closed Automatically** is ticked. On the screen the machine has Downtime 0.0 h. The list **Machine Stops** still shows both stops.

### FT-EDT-10 Changing a time by hand
Requirements: R2, R4
- Steps: continue from FT-EDT-08. Change **Working Again** of the stop to one minute earlier. If this is before **Stopped**, change **Stopped** too.
- Expected: **Closed Automatically** is no longer ticked.

### FT-EDT-11 Recurring request
Requirements: R4, R12
- Setup: a preventive request with **Recurrent** on, every 1 week.
- Steps: press **Machine Stopped**, then set the state of the request to **Done**.
- Expected: exactly one new request. It has no stops. The old stop is closed.

### FT-EDT-12 Stopped now
Requirements: R5
- Steps: press **Machine Stopped** and do not press more. Check with **This Month** and with **Last Month**. Click the line under **Stopped Now**.
- Expected: both show the machine under **Stopped Now** with its start time and hours. The click opens the request.

### FT-EDT-13 Hours Down, 30 Days
Requirements: R9
- Steps: add, on yesterday, 08:00 to 12:00 and on a second request 10:00 to 14:00. Open the equipment. Click the button.
- Expected: **Hours Down, 30 Days** shows 6.00. The click opens both stops.

### FT-EDT-14 Scrapped machine
Requirements: Rules
- Steps: set **Effective Date** to 01/11/2026 and add 05/11 08:00 to 12:00. Then turn on developer mode and set the **Scrap Date** of the machine to 10/11/2026. Check.
- Expected: the time of the machine is 10 days (240 hours). Downtime 4.0 h, Availability 98.3%, Breakdowns 1, MTBF 236.0 h.

### FT-EDT-15 Normal user
Requirements: R10, R11
- Setup: a user without the right **Equipment Manager**. Add them to the **Assignees** of one request.
- Steps: log in as this user. Open the request. Press **Machine Stopped** and **Working Again**. Look at the menu **Reporting**.
- Expected: the buttons work. There is no menu **Equipment Downtime** and no menu **Machine Stops**. The user does not see stops of requests that they cannot see.

### FT-EDT-16 Second company
Requirements: R11
- Steps: record a stop in a second company. Switch on only the test company and open the screen.
- Expected: the machine and the stop of the second company are not shown.

### FT-EDT-17 Phone
Requirements: R5, R6, R7
- Steps: open the screen on a phone, or in a browser window 375 pixels wide.
- Expected: the figures are in two columns and there is no sideways scrolling.

### FT-EDT-18 Period before
Requirements: R6
- Steps: add 01/10 08:00 to 10:00 (Start Marker is on the same day). Choose November, then 10/11/2026 to 16/11/2026.
- Expected: under the table, "Before" is 10/01/2026 - 10/31/2026 for November and 11/03/2026 - 11/09/2026 for the week. For November the downtime before is 2.0 h.

### FT-EDT-19 Typing a date (negative)
Requirements: R6
- Steps: click the year of the first date and type 2026. Then type a day of next year.
- Expected: no error while typing. The day of next year changes nothing.

### FT-EDT-20 Equipment removed (negative)
Requirements: R1
- Steps: open a request with a stop. Remove the equipment and save.
- Expected: Odoo 20 does not save the form without equipment.
