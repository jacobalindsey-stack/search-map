# Manual inputs

Hand-maintained files, kept in git. Every row needs a `source_url`. A row stays `unverified` until its location and facts are confirmed against that source; the pipeline skips unverified rows and lists them in its reports.

- `precedents.csv`: communities used for the back-test.
- `luxury_communities.csv`: club, resort, island and lake communities for the luxury lens.
- `jurisdictions.csv`: moratoria, impact fees, concurrency and annexation posture (shown on the map, not scored).
- `metro_cores.csv`: optional override of the job centers used for the growth front.
- `sewer/`: service-area GeoJSON (see its README).

No personal or company names: describe firms by role.
