# Data, licences and attribution

The code is Apache 2.0. The tables in `data/` are derived from the open data below and are published under the same terms as their
sources, which allow commercial use with attribution. None needs an account or a key. All were downloaded on 23 December 2026.

| Data | Publisher | Licence | Used for |
|---|---|---|---|
| [Event Duration Monitoring, detailed start and stop times](https://www.data.gov.uk/dataset/39ba1e24-69ca-4031-badf-e02649b74a7b/event-duration-monitoring-storm-overflow-start-stop-detailed-data), 2024, 2025 and 2026 to October | Environment Agency, from the water companies | Open Government Licence v3.0 | days with a spill, and how long each spill lasted |
| [Event Duration Monitoring, annual returns](https://environment.data.gov.uk/dataset/21e15f12-0df8-4bfc-b763-45226c16a8ac), 2024 and 2025 | Environment Agency, from the water companies | Open Government Licence v3.0 | place, name and river of each overflow, how much of the year its monitor worked, and the reason the company gives |
| [Hydrology service](https://environment.data.gov.uk/hydrology/), groundwater levels at 9 am, October 2023 to October 2026 | Environment Agency | [Open Government Licence v3.0](https://environment.data.gov.uk/hydrology/doc/reference): "All content is available under the Open Government Licence v3.0, except where otherwise stated" | borehole levels, and the latest level when you ask |
| Hydrology service, daily rainfall, July 2023 to October 2026 | Environment Agency | Open Government Licence v3.0 | rain, and which days were dry |
| [Counties and Unitary Authorities, December 2024](https://geoportal.statistics.gov.uk/datasets/1727a405c51046deaadc23ecf94c3b98) | Office for National Statistics | [Open Government Licence v3.0](https://www.ons.gov.uk/methodology/geography/licences) | the lead local flood authority of each overflow, and keeping answers to England |
| [OS Open Names](https://www.ordnancesurvey.co.uk/products/os-open-names), October 2026 | Ordnance Survey | Open Government Licence v3.0, as all OS OpenData | finding a village or a town |
| [Code-Point Open](https://www.ordnancesurvey.co.uk/products/code-point-open), November 2026 | Ordnance Survey, Royal Mail, Office for National Statistics | Open Government Licence v3.0, as all OS OpenData | finding a postcode, to the nearest 50 metres |

**Lists of groundwater plans.** `data/company_plans.csv` names the sewer systems for which
[Thames Water](https://www.thameswater.co.uk/about-us/regulation/drainage-plans) and
[Southern Water](https://www.southernwater.co.uk/about-us/our-plans/infiltration-reduction-plans) publish a groundwater
plan, matched by us to an overflow by name. These are facts read from public pages, used for one check. No text or map from the plans is copied.

**Left out on purpose.** The British Geological Survey's borehole and groundwater flooding data is not used, because we did not find an open licence
that covers commercial use for all of it.

Attribution to keep if you reuse the tables:

> Contains Environment Agency information © Environment Agency and/or database right 2026. All rights reserved. Contains OS data ©
> Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026. Source: Office for
> National Statistics licensed under the Open Government Licence v3.0.

The demo page draws its background from OpenStreetMap tiles, © OpenStreetMap contributors. No OpenStreetMap data is in the tables or the
results.

## Where the build scripts keep the downloads

```
spills/                      everything fetched by scripts/fetch_spills.py and scripts/fetch_levels.py, about 0.5 GB
os/codepo/                   Code-Point Open, CSV version, unzipped. Download it from the page above
```
