# Phase 1 | Dehradun district and Landsat collection

[Study guide](../README.md) · [Python scripts](code/) · [Saved outputs](outputs/) · [Next](../Phase_02_Preprocessing/)

![Phase 1 results](outputs/support/overview.png)

Run commands from the prepared `.work` folder. Paths in scripts refer to that working copy.

[Tracker](../README.md) · [Original study plan](../Project_Documentation/Methodology.md) · [Selected scene records](../Phase_01_Data_Collection/outputs/selected_scenes.csv)

**Complete for project data collection, 13 December 2026.** The offline audit passed for six Landsat scenes and fourteen supporting layers. [Phase 2](../Phase_02_Preprocessing/README.md) now uses this revised study area.

[Map overview](../Phase_01_Data_Collection/outputs/support/overview.png) · [Supporting layer inventory](../Phase_01_Data_Collection/outputs/support/inventory.csv) · [Annual results](../Phase_01_Data_Collection/outputs/support/summary.csv)

## 1. Choose a consistent study area

Use [SOI.geojson](../Phase_01_Data_Collection/outputs/SOI.geojson) as a fixed analytical boundary across 2015, 2020 and 2025. This avoids counting changes in administrative boundaries as changes in land cover. Both the Survey of India (SOI) and [Local Government Directory](../Phase_01_Data_Collection/outputs/LGD.geojson) files identify Uttarakhand state 5, Dehradun district 49. They came from the [India Geodata mirror](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts). The extraction script checks both release files against stored SHA-256 digests.

| Source | Area in km² |
| --- | ---: |
| Earlier analysis polygon | 3,066.99 |
| Survey of India mirror | 3,099.59 |
| Local Government Directory mirror | 3,099.59 |
| [District administration](https://dehradun.nic.in/area-geo-forest/) | 3,088.00 |

**Boundary decision, 13 December 2026.** Use the SOI polygon in the [mirror release published 8 March 2026](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts) for all three years. The two mirrored geometries overlap by 99.9959% of their union and may share source data. The release does not identify the original SOI survey date. No claim is made that historical administrative limits were identical.

The district administration reports 3,088 km². Our polygon measures 3,099.59 km² in EPSG:6933, a difference of 11.59 km² (+0.38%). We retained the published geometry without reshaping it to match the tabulated area. The available metadata does not establish the cause. Report polygon areas separately from raster estimates, which also depend on projection and which edge cells are counted.

![Boundary differences](../Phase_01_Data_Collection/outputs/comparison.png)

The original polygon missed 200.63 km² of the revised extent and included 168.03 km² outside it. [Detailed comparison](../Phase_01_Data_Collection/outputs/comparison.json) · [QGIS difference layer](../Phase_01_Data_Collection/outputs/boundary_changes.geojson). Areas use EPSG:6933. The projected pixel grid has a slightly different area.

## 2. Select imagery

The [catalog](../Phase_01_Data_Collection/outputs/soi_inventory.csv) includes 43 intersecting October–November Landsat 8 Collection 2 Level-2 Tier 1 scenes. We kept the original two dates per year for comparability. Path 146, row 039 covers the entire revised polygon. The selection is fixed in [scene_plan.py](../Phase_01_Data_Collection/code/scene_plan.py). Overall scene cloud percentages can differ from clear coverage inside the district.

| Year | Candidates | Selected dates | No usable observation | One usable observation | Two usable observations |
| --- | ---: | --- | ---: | ---: | ---: |
| 2015 | 15 | Oct 10, Nov 11 | 1 | 4,001 | 3,444,457 |
| 2020 | 12 | Oct 7, Oct 23 | 5 | 47 | 3,448,407 |
| 2025 | 16 | Nov 6, Nov 22 | 10 | 62,078 | 3,386,371 |

Each year covers 3,448,459 district pixels on the same 30 m UTM 44N grid. The QA check excludes fill, dilated clouds, cirrus, clouds, shadows, snow, nonzero QA_RADSAT and any zero reflectance digital number. It found 28 additional unusable observations across the six dates. The table measures usable input coverage, not classification accuracy. Seasonal differences and terrain shadows still warrant review.

## 3. Hand off to Phase 2

Open [the six raw GeoTIFFs](../Phase_01_Data_Collection/outputs/soi_scenes/). Bands 1–6 contain unscaled B2–B7 digital numbers. Bands 7 and 8 contain QA_PIXEL and QA_RADSAT. Use the embedded district mask and the exclusions above. Apply reflectance scaling once to the first six bands only, then composite each year. [USGS Landsat band documentation](https://developers.google.com/earth-engine/datasets/catalog/LANDSAT_LC08_C02_T1_L2)

The files combine the original unmasked scene windows with newly downloaded strips beyond their bounds. The cache is optional. Without it, collection downloads the full required window. The original year CSVs, candidate.geojson and data/raw folder belong to the older run.

## 4. Reproduce and verify

Run these commands from the project root after installing [dependencies](../requirements.txt). The boundary tables, STAC search and missing scene downloads require internet. Existing scene files are reused.

~~~powershell
python district_sources.py
python check_boundary.py
python run.py real 1
python collect_district.py
python verify_phase1.py
python phase1_assets.py
python phase1_osm.py
python verify_support.py
python review_support.py
~~~

For a complete offline check, run `python audit_phase1.py`. It checks the recorded hashes before recalculating the boundary comparison, testing the scene and supporting files, and refreshing the overview. To regenerate a single OpenStreetMap year, run a command such as `python phase1_osm.py 2020`. The country and regional downloads total about 1.18 GB and are cached under `.cache/phase1`.

## 5. Supporting data inventory

| Year | Road features | Mapped places | Population grid sum | Built surface (km²) |
| --- | ---: | ---: | ---: | ---: |
| 2015 | 3,001 | 210 | 1,868,884 | 65.724 |
| 2020 | 10,844 | 223 | 1,969,211 | 71.269 |
| 2025 | 33,329 | 966 | 2,041,595 projected | 74.461 projected |

The surface elevation ranges from 290.5 to 3,138.0 m. Calculated slopes range from 0° to 72.5°. [Source file hashes](../Phase_01_Data_Collection/outputs/support/raster_sources.json) accompany the raster data. The OSM extract records include source URLs and hashes. One malformed road geometry was skipped in the 2015 national archive. Its district location could not be established.

The [support folder](../Phase_01_Data_Collection/outputs/support/) is separate from the earlier model outputs. These layers are inputs for future analysis. The existing models have not been retrained with them.

| Layer | Source | Interpretation |
| --- | --- | --- |
| Elevation and slope | [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/) | The surface model includes buildings and vegetation. Six tiles were resampled bilinearly to the 30 m Landsat grid. Slope in degrees uses central differences with an exterior pixel for edge cells. |
| Road lines | [Geofabrik India](https://download.geofabrik.de/asia/india.html) and [Central Zone](https://download.geofabrik.de/asia/india/central-zone.html) | January 1 snapshots from 2015, 2020 and 2025. Selected highway classes include service and residential roads. Paths, proposed roads and highway areas are excluded. Counts are mapped ways, not road lengths. |
| Settlement points | [OpenStreetMap](https://www.openstreetmap.org/copyright) | Same January snapshots. Points tagged city, town, village or hamlet within the study area. Missing or newly mapped places do not establish settlement growth. |
| Built-up surface | [European Commission JRC GHS-BUILT-S R2023A](https://human-settlement.emergency.copernicus.eu/ghs_buS2023.php) | Square metres of built surface per 100 m cell. Treat 2025 as a projection. These values are different from Landsat land cover areas. |
| Population | [European Commission JRC GHS-POP R2023A](https://human-settlement.emergency.copernicus.eu/ghs_pop2023.php) | Estimated residents per 100 m cell for 2015 and 2020, projected residents for 2025. Grid sums are approximate and do not replace census totals. |

**Use in later phases.** Keep vector layers in WGS84 for storage and project to EPSG:32644 for distances. Changing OpenStreetMap completeness can mimic road growth. District clipping omits nearby roads and settlements beyond the boundary. GHSL rasters retain their native World Mollweide grid (ESRI:54009) with cell-centre inclusion. Use area-weighted allocation to preserve counts if regridding. Do not use a future epoch to predict an earlier year. GHSL R2023A includes retrospective modelling, so its earlier epochs also need a leakage review before historical validation.

**Attribution.** Road and place records © OpenStreetMap contributors, distributed under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/) via Geofabrik. Population and built-up data are from the European Commission, Joint Research Centre, GHSL R2023A. Elevation and slope use modified Copernicus DEM data.

## Work log

- [x] Compared district geometry and recorded unresolved differences.
- [x] Checked 43 intersecting scene records and collected six full-district windows.
- [x] Verified the revised files and measured usable coverage by date and year.
- [x] Recorded the boundary release date, unknown survey vintage and difference from the official area.
- [x] Collected and verified annual road, settlement, population and built-surface data plus elevation and slope.
- [x] Verified the files with [the offline audit](../Phase_01_Data_Collection/code/audit_phase1.py). Retain the source limitations above in any publication.

## Viva practice

**Why use a fixed district boundary?**

Changing the outline can create apparent changes in area even where land cover stayed the same.

**Why check the pixel data?**

Scene cloud percentages describe the entire satellite scene. Local conditions inside the district can differ.
