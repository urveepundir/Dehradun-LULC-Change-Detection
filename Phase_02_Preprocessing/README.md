# Phase 2: Satellite Image Preprocessing

[Study guide](../README.md) · [Python scripts](code/) · [Saved outputs](outputs/) · [Previous](../Phase_01_Data_Collection/) · [Next](../Phase_03_Spectral_Indices/)

![Phase 2 results](outputs/review.png)

Run commands from the prepared `.work` folder. Paths in scripts refer to that working copy.

[Project tracker](../README.md) · [Original methodology](../Project_Documentation/Methodology.md)

**Complete and verified · 13 December 2026** · Phase weight 10% · Cumulative progress 20%

![Natural colour and usable observations](../Phase_02_Preprocessing/outputs/review.png)

## Results

All three six-band surface reflectance composites share the [revised study boundary](../Phase_01_Data_Collection/outputs/SOI.geojson). The [common mask](../Phase_02_Preprocessing/outputs/common_valid.tif) retains 3,447,903 of 3,448,459 district pixels. It excludes 556 distinct locations where at least one year lacks data.

| Composite | Dates | Both dates | One date | Missing | Usable | Quality map |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| [2015](../Phase_02_Preprocessing/outputs/2015.tif) | 10 Oct and 11 Nov | 3,442,012 | 6,415 | 32 | 99.9991% | [2015 QA](../Phase_02_Preprocessing/outputs/2015_quality.tif) |
| [2020](../Phase_02_Preprocessing/outputs/2020.tif) | 7 and 23 Oct | 3,447,579 | 861 | 19 | 99.9994% | [2020 QA](../Phase_02_Preprocessing/outputs/2020_quality.tif) |
| [2025](../Phase_02_Preprocessing/outputs/2025.tif) | 6 and 22 Nov | 3,378,471 | 69,476 | 512 | 99.9852% | [2025 QA](../Phase_02_Preprocessing/outputs/2025_quality.tif) |

These percentages measure spatial coverage. The natural-colour overview shows no large cloud banks. Some mountain slopes remain dark, and 2025 has more gaps in the north. Terrain shadows and different crop stages between October and November could affect later comparisons. Missing locations are enlarged in the preview.

## How the images were prepared

1. Matched the six raw GeoTIFFs to the [Phase 1 inventory](../Phase_01_Data_Collection/outputs/selected_scenes.csv) by SHA-256. Checked dates, band order, projection, alignment and district clipping.
2. Excluded fill, dilated cloud, cirrus, cloud, shadow and snow using QA_PIXEL bits 0–5. Rejected nonzero QA_RADSAT. The water flag alone does not remove a pixel.
3. Required all six bands from a date to fall in the [USGS valid range](https://www.usgs.gov/faqs/how-do-i-use-a-scale-factor-landsat-level-2-science-products) of 7,273–43,636. This additional check explains the larger missing counts than in Phase 1. Dark water and shadowed terrain can be affected.
4. Used the median of available observations per band. For two dates this equals their mean. For one date its value is retained. The [Level-2 source](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-reflectance) already includes atmospheric correction. Applied `DN × 0.0000275 − 0.2` once. Gaps remain unfilled.
5. Preserved the 30 m UTM 44N grid (EPSG:32644), 2,339 columns by 3,991 rows. No further resampling was needed.

## How to use the files

- **Composite** — Float32 with NoData −9999. Bands 1–6 are blue, green, red, near infrared, SWIR1 and SWIR2. Select 3, 2, 1 in QGIS for natural colour. Values are already scaled.
- **Quality** — Band 1 counts usable dates. Band 2 identifies the source (0 missing, 1 earlier, 2 later, 3 both). Both bands use 255 outside the district.
- **Shared mask** — Use pixels with value 1 for comparisons across years. Value 0 indicates a missing year and 255 indicates outside the district.
- **Evidence** — [Coverage](../Phase_02_Preprocessing/outputs/coverage.csv), [rejection counts](../Phase_02_Preprocessing/outputs/scene_qa.csv), [band statistics](../Phase_02_Preprocessing/outputs/band_stats.csv) and [audit and file hashes](../Phase_02_Preprocessing/outputs/verified.json). QA flags may overlap. Range exclusions count only observations that passed QA.

## Reproduce offline

[Preprocessing](../Phase_02_Preprocessing/code/preprocess_soi.py) · [Verifier](../Phase_02_Preprocessing/code/verify_phase2.py) · [Visual review](../Phase_02_Preprocessing/code/review_phase2.py)

~~~powershell
python run.py soi 2
python verify_phase2.py
python review_phase2.py
~~~

Skip the first line to check existing results. The verifier scales each observation separately before averaging and compares every output value within an absolute tolerance of 0.00000005. It tests flag handling, valid range endpoints, single-date fallback, missing values, date provenance and the shared mask.

For Phase 3 use `python run.py soi 3` with the revised grid. The previous real and demo workflows have separate outputs.

## Completion checklist

- [x] Mask clouds, cloud shadows and invalid pixels.
- [x] Apply reflectance scaling once and record the parameters.
- [x] Create one seasonal composite per year and clip it to the boundary.
- [x] Align all three rasters to the same 30 m grid and projection.
- [x] Export GeoTIFFs and inspect cloud remnants, missing pixels and alignment.

## Evidence needed to mark this phase complete

Three aligned GeoTIFFs with a coverage check for each year.

## Work log

| Date | Work completed | File or result | Checks and issues |
| --- | --- | --- | --- |
| 2026-12-13 | Rebuilt composites on the SOI grid | [Results](../Phase_02_Preprocessing/outputs/) | All checks passed |

## Original phase description

The collected satellite images will undergo preprocessing to improve their quality and ensure consistency across different years.

The following operations will be performed:

1. Cloud and cloud-shadow removal using quality assessment bands.
2. Radiometric scaling and surface reflectance correction.
3. Image compositing to generate representative images for each study year.
4. Clipping satellite images according to the Dehradun district boundary.
5. Ensuring consistent spatial resolution, projection, and seasonal coverage.

**Expected output:** Clean and comparable satellite image composites for 2015, 2020, and 2025.

## Viva practice

**Why mask clouds and shadows?**

They alter reflectance and can be mistaken for surface features.

**Why keep a common mask?**

All years must measure the same footprint for pixel-level comparisons.
