# AeroAtlas GIS
**Airport Infrastructure Mapping & Geospatial Data Engineering**

Independent portfolio prototype using a completely fictional airport and simulated GNSS measurements. No real airport infrastructure, airport security data or operational records are used.

[Open the interactive demo](demo/index.html) · [Workflow notes](docs/WORKFLOWS.md) · [QA report](outputs/survey_qa.csv)

> The demo is a self-contained HTML file. GitHub's file viewer shows its source; for an interactive hosted demo, enable GitHub Pages for the repository's default branch and root directory, then open `/demo/`. Alternatively open `demo/index.html` locally.

## Results from the reproducible sample

| Metric | Count |
|---|---:|
| CAD features converted | 70 |
| Infrastructure point assets | 60 |
| Verified survey observations | 56 |
| Observations requiring review | 4 |
| Rejected observation rows | 3 |
| Automated tests passing locally | 12 |

## Architecture

```mermaid
flowchart LR
    A[DXF drawing] --> C[Python CAD extraction]
    B[Asset register CSV] --> C
    C --> D[Spatial geometry and schema validation]
    E[Simulated GNSS CSV] --> F[CRS conversion and positional QA]
    D --> F
    F --> G[GeoPackage and QA table]
    F --> H[WGS84 GeoJSON and CSV]
    F --> I[Interactive SVG web map and inspection form]
```

## Run locally

Python 3.11+ recommended. Use an isolated environment.

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python pipeline.py
python -m pytest -q
```

Open `demo/index.html` in a browser. No API keys, internet connection, commercial GIS licence, or server is required. The map supports layer toggles, status filtering, zoom, feature selection, and inspection forms with JSON export. Form records are browser-local; they do not modify the GIS database.

## Data products

- `data/fictional_as_built.dxf`: synthetic vector engineering drawing, metre units.
- `data/asset_register.csv`: feature identifiers, CAD entity handles, types and revision.
- `data/gnss_observations.csv`: simulated WGS84 survey positions, including bad records.
- `outputs/airport.gpkg`: four projected spatial layers and a non-spatial QA table.
- `outputs/airport.geojson`: exchange dataset in WGS84 longitude/latitude.
- `outputs/survey_qa.csv`: Excel-ready QA evidence, including row-level rejection reasons.
- `demo/index.html`: self-contained map and field inspection form.

## Technology and scope

Python, ezdxf, GeoPandas, Shapely, pyproj, SQLite/OGC GeoPackage, JavaScript, HTML/SVG, pytest and GitHub Actions. The FME and ArcGIS Pro workflows are documented handoff exercises, not executed commercial-tool integrations. No physical GNSS collection or paper scanning was performed. CAD input is already vectorized, not an automatically traced raster drawing. The map is a schematic local-coordinate browser visualization rather than a tiled basemap service. Thresholds are educational assumptions, not engineering or airport standards.

## License

MIT for source and fictional demonstration data. See LICENSE.
