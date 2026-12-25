# Equipment Downtime for Odoo 20

See which machine stood still, how long and how often. Press **Machine Stopped** and **Working Again** on a maintenance request, and read the hours on one screen. Free and open source.

**Example** from the demo company, 1 to 25 December:

| Machine | Hours down | Breakdown | Planned | Availability | Breakdowns | MTTR | MTBF |
|---|---|---|---|---|---|---|---|
| Hydraulic Press | 25.0 | 25.0 | 0.0 | 95.7% | 3 | 9.8 h | 186.6 h |
| Conveyor Line | 13.5 | 13.5 | 0.0 | 97.7% | 2 | 6.8 h | 285.7 h |
| CNC Mill 1 | 6.0 | 6.0 | 0.0 | 99.0% | 2 | 3.0 h | 289.4 h |
| CNC Mill 2 | 6.0 | 0.0 | 6.0 | 99.0% | 0 | - | - |

## Module

| Module | What it does |
|---|---|
| [Equipment Downtime](dnw_maintenance_downtime) | Stop times on maintenance requests, and the screen **Equipment Downtime** under Maintenance > Reporting |

## Install

1. Download this repository, branch `20.0`, and add its folder to `addons_path`.
2. Restart Odoo. Turn on developer mode and choose **Apps > Update Apps List**.
3. Remove the **Apps** filter, search for **Equipment Downtime** and press **Activate**.

It also installs Maintenance. Try new modules on a copy of your database first.

## Good to know

- This branch is for Odoo 20. Branches `19.0`, `18.0` and `17.0` are for Odoo 19, 18 and 17.
- Hours count 24 hours a day. Working schedules and shifts are not used.
- There is no history from before installation. All limits are in the [module README](dnw_maintenance_downtime/README.md).

## Documents

- [Requirements](docs/requirements.md)
- [User guide](docs/user-guide.md)
- [Functional tests](docs/functional-tests.md)
- [Test report](docs/test-report.md)
- [How we work](docs/TEAM.md)

## Help and contact

Found a problem or missing something? Write to [hello@danielwidjojo.dev](mailto:hello@danielwidjojo.dev). Please add your Odoo version, the edition and the steps.

Need an Odoo implementation, a custom module or training? See [danielwidjojo.dev](https://danielwidjojo.dev).

## Licence

[LGPL-3](LICENSE). Odoo is a trademark of Odoo S.A. This module is not made or endorsed by Odoo S.A.
