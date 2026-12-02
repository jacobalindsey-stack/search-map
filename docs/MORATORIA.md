# Residential moratoria: research method

Moratoria are a hard, fast-changing constraint, and no public dataset tracks them. This file says how the list in `data/manual/jurisdictions.csv` is built and kept current.

## What counts
A temporary local action that stops or pauses residential approvals: rezonings, subdivision plats, site plans, permits, annexations, or sewer and water connections that new homes need. Each record captures:
- the scope (all residential, subdivisions over a size, cluster or conservation subdivisions, multifamily only, part of a jurisdiction);
- the dates (adopted, ends, extensions);
- the status;
- the source and an "as of" date.

Multifamily-only and data-center moratoria are recorded when found, but they don't block single-family.

## How it was found (Dec 2, 2026)
1. **Discovery.** Web searches by state and by metro (SC first), using terms such as "moratorium", "development pause", "rezoning moratorium" and "sewer capacity", limited to 2025–2026. Sources were local news, council meeting summaries, real-estate trade blogs and county and city document centers.
2. **Verification.** Each hit was traced to the jurisdiction's own ordinance, resolution, agenda or news release where one surfaced. Where only news or a secondary summary was found, the `verification` column says so.
3. **Status.** Status is set from the stated term and the latest action found: active, likely active, probably expired, expired, pending, unclear or status unknown. Dates past their stated end with no extension found are marked "probably expired; confirm", not dropped.

## How the map uses it
- **County or whole-city moratoria** are drawn as outlines: solid when active or unconfirmed, faded when probably expired.
- **Flags:** tracts inside an active or unconfirmed moratorium carry a flag, and any search zone that touches one is marked "Moratorium in area".
- **Area-specific moratoria** (Charleston County and Mount Pleasant historic communities) are listed but not drawn. They need their own boundaries.
- **Not scored.** Moratoria don't change any score or gate. Making an active moratorium fail the buildable gate is a scoring change and needs approval.

## Keeping it current
- Recheck every record marked "confirm" against the jurisdiction's latest agenda or minutes.
- Repeat the discovery searches quarterly, and before any zone brief goes to civil engineers.
- Watch for expirations in the next 90 days: Clayton County, GA (Dec 31, 2026), Oconee County, SC (about Jan 2027), Meriwether County, GA (Feb 21, 2027), Forsyth County, GA (Apr 13, 2027).
- Sources worth checking regularly: county council and planning commission agendas; local business journals; state municipal and county associations; and builder and REALTOR association policy updates (these track moratoria closely).
