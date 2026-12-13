# Phase 4: LULC Classification and Training Dataset Preparation

[Study guide](../README.md) · [Python scripts](code/) · [Saved outputs](outputs/) · [Previous](../Phase_03_Spectral_Indices/) · [Next](../Phase_05_ML_Classification/)

![Phase 4 results](outputs/splits.png)

Run commands from the prepared `.work` folder. Paths in scripts refer to that working copy.

[Project tracker](../README.md) · [Original methodology](../Project_Documentation/Methodology.md)

**Status** — Complete with map-derived labels · **Weight** — 12% · **Cumulative target** — 40%

## What has been done

[Sample map](../Phase_04_Training_Dataset/outputs/splits.png) · [Reference maps](../Phase_04_Training_Dataset/outputs/reference.png) · [All files](../Phase_04_Training_Dataset/outputs/) · [Verification](../Phase_04_Training_Dataset/outputs/verified.json)

Each year has five classes in all three splits on the revised 30 m SOI district grid. Each row contains the six Landsat reflectance bands and three [Phase 3 indices](../Phase_03_Spectral_Indices/README.md), a dated reference label and its source code.

| Annual CSV | Training | Validation | Test | Total |
| --- | ---: | ---: | ---: | ---: |
| [2015](../Phase_04_Training_Dataset/outputs/2015.csv) | [2,279](../Phase_04_Training_Dataset/outputs/2015_train.csv) | [781](../Phase_04_Training_Dataset/outputs/2015_validation.csv) | [881](../Phase_04_Training_Dataset/outputs/2015_test.csv) | 3,941 |
| [2020](../Phase_04_Training_Dataset/outputs/2020.csv) | [3,000](../Phase_04_Training_Dataset/outputs/2020_train.csv) | [1,000](../Phase_04_Training_Dataset/outputs/2020_validation.csv) | [1,000](../Phase_04_Training_Dataset/outputs/2020_test.csv) | 5,000 |
| [2025](../Phase_04_Training_Dataset/outputs/2025.csv) | [3,000](../Phase_04_Training_Dataset/outputs/2025_train.csv) | [1,000](../Phase_04_Training_Dataset/outputs/2025_validation.csv) | [1,000](../Phase_04_Training_Dataset/outputs/2025_test.csv) | 5,000 |
| **Total** | **8,279** | **2,781** | **2,881** | **13,941** |

## Reference labels

For 2015 we used [GLC_FCS30D v2](https://doi.org/10.5281/zenodo.15063683) by Liangyun Liu, Xiao Zhang and Zhehua Li, Aerospace Information Research Institute, Chinese Academy of Sciences, under CC BY 4.0 via [Portolan Mirrors](https://source.coop/portolan-mirrors/glc-fcs30d). For 2020 and 2025 we used the [Esri Sentinel-2 annual maps](https://livingatlas.arcgis.com/landcover/) by Esri, Impact Observatory and Microsoft. We aligned the maps by nearest neighbour, clipped them and grouped their codes as follows. The [2015](../Phase_04_Training_Dataset/data/2015.json), [2020](../Phase_04_Training_Dataset/data/2020.json) and [2025](../Phase_04_Training_Dataset/data/2025.json) records preserve source URLs and checksums.

| ID | Project class | GLC codes | Esri codes |
| --- | --- | --- | --- |
| 0 | Built-up | 190 | 7 |
| 1 | Vegetation/Forest | 51, 52, 61, 62, 71, 72, 81, 82, 91, 92, 120, 121, 122, 130 | 2, 11 |
| 2 | Agriculture | 10, 11, 12, 20 | 5 |
| 3 | Water | 210 | 1 |
| 4 | Barren/Open | 150, 152, 153, 200, 201, 202 | 8 |

Unmapped classes including ambiguous wetlands and flooded vegetation are excluded. The label rasters use 255 for excluded pixels.

**Important limitation.** In 2015, 364 of 370 Barren/Open samples are sparse vegetation with under 15% cover under the [GLC legend](https://zenodo.org/records/15063683/files/GLC_FCS30D%20UserGuides.pdf). Only six are strictly bare, three in training and three in testing. The validation set has none. Treat this as a broad open-land class. Changes in class definitions between products can look like landscape change. See [source counts](../Phase_04_Training_Dataset/outputs/source_counts.csv).

The test locations are spatially held out. Scores will measure agreement with reference maps. Independent field accuracy remains unknown, especially because [GLC_FCS30D also uses Landsat](https://doi.org/10.5194/essd-16-1353-2024).

## Sampling and checks

- [x] Use the 3,447,903 valid pixels common to all years. Assign each 2.4 km block once across all years with seed 4804 and 60/20/20% probabilities. Leave a 120 m margin inside each edge. The [split raster](../Phase_04_Training_Dataset/outputs/spatial_split.tif) uses 0 for training, 1 for validation, 2 for testing, 3 for margins and 255 outside the mask.
- [x] Spread samples across blocks and exclude immediately adjacent pixels within each year. Prefer homogeneous 3 × 3 neighbourhoods for training only. The agreement count includes the centre and measures local consistency.
- [x] Target 600/200/200 per class without duplication. In 2015 water yielded 264/107/200 and open land yielded 215/74/81. All other groups met their targets. [Sampling counts](../Phase_04_Training_Dataset/outputs/sampling.csv) reflect the sampling design and cannot estimate district area shares.
- [x] Check all nine feature values, source codes, labels, locations and splits against the rasters. The [audit](../Phase_04_Training_Dataset/outputs/quality.csv) found no missing fields, duplicate pixels within a year or shared blocks between splits. Each pair of splits had a minimum separation of 270 m across years.
- [x] Export three annual tables, nine separate split tables, class counts and maps.

## Run this phase

After Phases 2 and 3, run these commands from the project folder. Skip the first command when the aligned reference maps and metadata are already available. The final two commands check and illustrate existing datasets offline.

~~~powershell
python fetch_phase4.py
python run.py soi 4
python verify_phase4.py
python review_phase4.py
~~~

[Download](../Phase_04_Training_Dataset/code/fetch_phase4.py) · [Sampling](../Phase_04_Training_Dataset/code/samples_soi.py) · [Audit](../Phase_04_Training_Dataset/code/verify_phase4.py) · [Maps](../Phase_04_Training_Dataset/code/review_phase4.py)

## Phase 5 handoff

Train separately by year with only the nine predictors in [features.json](../Phase_04_Training_Dataset/outputs/features.json) and target `class_id`. Exclude coordinates, identifiers, source codes, neighbourhood agreement and split information. Fit preprocessing and any class weights on training rows only. Use validation for selection and reserve test rows for Phase 6.

## Work log

| Date | Work completed | File or result | Checks and issues |
| --- | --- | --- | --- |
| 2026-12-13 | Prepared and checked all three years on the SOI grid. | [Audit](../Phase_04_Training_Dataset/outputs/verified.json) | 13,941 map-labelled points, limited 2015 bare land |

## Original phase description

The study area will be categorized into five major land use and land cover classes:

| Class | Description |
| --- | --- |
| Built-up Area | Buildings, roads, and urban settlements |
| Vegetation/Forest | Forests, trees, and other vegetation |
| Agriculture | Croplands and agricultural fields |
| Water Bodies | Rivers, lakes, and other water surfaces |
| Barren/Open Land | Exposed soil, rocky areas, and unused land |

Representative training samples will be prepared using satellite imagery and suitable reference datasets.

The samples will be divided into training and independent testing datasets. Spatially separated sampling will be preferred to reduce spatial data leakage.

**Expected output:** Labeled training and testing datasets for five LULC classes.

## Viva practice

**Why use geographic blocks?**

Nearby pixels can look nearly identical. Holding out entire blocks reduces leakage.

**Are the labels field observations?**

No. They come from dated reference maps and inherit their errors.
