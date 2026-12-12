# Engineering and GIS workflow notes

## Data lineage and schema

Source revision R1; CAD units metres. crs.json maps the fictional local origin to an arbitrary EPSG:32612 origin, far from YEG. WGS84 survey coordinates are transformed into projected metres before distance checks. GeoJSON uses EPSG:4326, longitude first.

| Layer | Geometry | Features |
|---|---|---:|
| pavement | Polygon | 3 |
| building | Polygon | 4 |
| path | LineString | 3 |
| asset | Point | 60 |

All features carry handle, asset_id, category and source_revision. Points additionally carry status and offset_m. The QA table has source_row (primary key), asset_id, status, offset_m and reason, indexed on asset_id. Unknown IDs remain in the QA log. Asset IDs are unique across layers as enforced by the pipeline.

## FME Form translation plan (not executed)

1. Read DXF and CSV asset register; confirm drawing units and join CAD entity identifiers to the register using FeatureMerger.
2. Route unmerged features to a rejection report. Use AttributeManager to standardize schema. Apply the fictional local-to-projected translation before assigning EPSG:32612.
3. Check geometry type and validity using GeometryValidator; review failures rather than silently repairing engineering geometry.
4. Read simulated GNSS CSV, validate values, create points and use Reprojector to transform EPSG:4326 to EPSG:32612.
5. Join by asset_id, calculate projected distance, and route invalid, review and verified rows. Preserve duplicates and unknown observations in the exception log.
6. Export GeoPackage, WGS84 GeoJSON and QA CSV; compare results with the Python reference implementation. No proprietary workspace file is included.

## ArcGIS Pro handoff (not executed)

Add four feature layers from outputs/airport.gpkg to a map, check CRS and counts, symbolize point assets by status and label by asset_id. Create a layout with legend, north arrow, scale and fictional-data disclaimer. Export and compare with the QA report. Optionally copy to a file geodatabase and configure domains.

## Paper digitization (design only)

Scan approved drawings, record revision and resolution, georeference using authorized control points, digitize geometry, check topology and identifiers, and compare against the original. This demo begins with vector DXF rather than scanned raster drawings.

## QA and operational runbook

Reject malformed coordinates, invalid accuracy, unknown IDs and repeated valid observations. Review positions exceeding 2 metres from CAD or reported accuracy exceeding 1 metre. These are illustrative thresholds. Retain source and prior outputs externally, investigate failures, correct approved source records and rerun. The demo replaces the prior GeoPackage; it is not a transactional production release. Browser form data is local and requires reviewed export before any ingestion. Production would require authentication, access controls, audit trails and authorized field procedures.
