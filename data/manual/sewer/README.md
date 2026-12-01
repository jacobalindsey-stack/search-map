# Sewer service areas (hand-maintained)

Put GeoJSON files here (EPSG:4326). Each polygon overrides the wastewater-plant proximity proxy where present.

Required properties on every feature:

| Field | Meaning |
|---|---|
| `utility` | Utility or planning agency that defines the area |
| `service_type` | `existing`, `planned` or `208 management area` |
| `source` | Where the boundary came from (GIS service, plan document, civil engineers) |
| `as_of` | Date of the source, YYYY-MM-DD |

South Carolina wastewater planning is split under the Section 208 program: the state environmental agency plans for 22 counties, and six councils of governments plan for the other 24. Many boundaries exist only as PDF maps. Don't digitize PDFs automatically; the gaps are listed county by county in the Phase 3 report.
