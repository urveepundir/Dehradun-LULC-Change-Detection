# Phase 3: Spectral Indices Calculation

[Study guide](../README.md) · [Python scripts](code/) · [Saved outputs](outputs/) · [Previous](../Phase_02_Preprocessing/) · [Next](../Phase_04_Training_Dataset/)

![Phase 3 results](outputs/overview.png)

Run commands from the prepared `.work` folder. Paths in scripts refer to that working copy.

[Project tracker](../README.md) · [Original methodology](../Project_Documentation/Methodology.md)

**Complete and verified · 13 December 2026** · Phase weight 8% · Cumulative progress 28%

![Spectral indices for three study years](../Phase_03_Spectral_Indices/outputs/overview.png)

## Phase 3 results

Calculated all nine layers from the [verified Phase 2 composites](../Phase_02_Preprocessing/README.md) on the revised SOI district grid. GeoTIFFs use 30 m cells in UTM 44N (EPSG:32644), Float32 values and −9999 for missing data.

| Year | Vegetation | Built-up signal | Water signal | Combined GeoTIFF | Valid pixels |
| --- | --- | --- | --- | --- | ---: |
| 2015 | [NDVI](../Phase_03_Spectral_Indices/outputs/ndvi_2015.tif) | [NDBI](../Phase_03_Spectral_Indices/outputs/ndbi_2015.tif) | [NDWI](../Phase_03_Spectral_Indices/outputs/ndwi_2015.tif) | [All three](../Phase_03_Spectral_Indices/outputs/2015.tif) | 3,448,427 |
| 2020 | [NDVI](../Phase_03_Spectral_Indices/outputs/ndvi_2020.tif) | [NDBI](../Phase_03_Spectral_Indices/outputs/ndbi_2020.tif) | [NDWI](../Phase_03_Spectral_Indices/outputs/ndwi_2020.tif) | [All three](../Phase_03_Spectral_Indices/outputs/2020.tif) | 3,448,440 |
| 2025 | [NDVI](../Phase_03_Spectral_Indices/outputs/ndvi_2025.tif) | [NDBI](../Phase_03_Spectral_Indices/outputs/ndbi_2025.tif) | [NDWI](../Phase_03_Spectral_Indices/outputs/ndwi_2025.tif) | [All three](../Phase_03_Spectral_Indices/outputs/2025.tif) | 3,447,947 |

## Comparing the years

Medians use the same 3,447,903 [common pixels](../Phase_02_Preprocessing/outputs/common_valid.tif) for every year. Previews average 4 × 4 blocks for display only. Statistics use the full resolution.

| Map | 2015 | 2020 | 2025 | Composite band numbers |
| --- | ---: | ---: | ---: | --- |
| [NDVI](../Phase_03_Spectral_Indices/outputs/ndvi.png) | 0.702 | 0.733 | 0.698 | Near infrared (4) and red (3) |
| [NDBI](../Phase_03_Spectral_Indices/outputs/ndbi.png) | −0.236 | −0.264 | −0.234 | SWIR1 (5) and near infrared (4) |
| [NDWI](../Phase_03_Spectral_Indices/outputs/ndwi.png) | −0.653 | −0.677 | −0.650 | Green (2) and near infrared (4) |

Median NDVI was highest in 2020. Both 2020 scenes were taken in October and both 2025 scenes in November. Crop timing and terrain shadows may contribute to differences. Bare ground can raise NDBI, and shadows can affect NDWI. These medians alone cannot establish urban expansion, vegetation loss or water area.

## Phase 4 handoff

Pair each year's six reflectance bands with the combined file for that year in NDVI, NDBI, NDWI order. Use the annual valid mask for sampling and the shared mask for comparisons. Earlier training pixel coordinates belong to a different grid. Locate samples again from geographic coordinates.

## Reproduce offline

[Calculation](../Phase_03_Spectral_Indices/code/03_indices.py) · [Verification](../Phase_03_Spectral_Indices/code/verify_phase3.py) · [Visual review](../Phase_03_Spectral_Indices/code/review_phase3.py)

~~~powershell
python run.py soi 3
python verify_phase3.py
python review_phase3.py
~~~

Skip the first command to verify existing results. The [audit](../Phase_03_Spectral_Indices/outputs/verified.json) checked source hashes, dates, grid alignment, band order, masks, ranges and every output value. Recalculation in double precision differed by at most 1.27 × 10⁻⁷, within the 2 × 10⁻⁷ tolerance. Each individual file matched its combined band exactly. All valid values fell within [−1, 1]. Negative inputs and denominators at or below 0.000001 are masked. No additional pixels were lost. See [full statistics](../Phase_03_Spectral_Indices/outputs/statistics.csv).

## Completion checklist

- [x] Check the input band names and mask invalid values and zero denominators.
- [x] Calculate NDVI for each year.
- [x] Calculate NDBI for each year.
- [x] Calculate NDWI for each year.
- [x] Inspect value ranges and alignment, then export the maps.

## Work log

| Date | Work completed | File or result | Checks and issues |
| --- | --- | --- | --- |
| 2026-12-13 | Verified all nine maps on the revised SOI grid | [Results](../Phase_03_Spectral_Indices/outputs/) | Passed |

## Original phase description

Three major spectral indices will be calculated to identify different land surface characteristics.

| Index | Formula | Purpose |
| --- | --- | --- |
| NDVI | (NIR − Red) / (NIR + Red) | Identifies vegetation |
| NDBI | (SWIR − NIR) / (SWIR + NIR) | Helps identify built-up areas |
| NDWI | (Green − NIR) / (Green + NIR) | Helps identify water bodies |

These indices, along with the original satellite bands, will be used as input features for LULC classification.

**Expected output:** NDVI, NDBI, and NDWI maps for each study year.

## Viva practice

**How is NDVI calculated?**

NDVI = (NIR − red) / (NIR + red). Healthy vegetation usually reflects more near-infrared than red light.

**Can NDBI identify buildings alone?**

Bare surfaces can also have high NDBI, so models use all nine predictors.
