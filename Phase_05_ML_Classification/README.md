# Phase 5: Machine Learning-Based LULC Classification

[Study guide](../README.md) · [Python scripts](code/) · [Saved outputs](outputs/) · [Previous](../Phase_04_Training_Dataset/) · [Next](../Phase_06_Model_Evaluation/)

![Phase 5 results](outputs/overview.png)

Run commands from the prepared `.work` folder. Paths in scripts refer to that working copy.

[Project tracker](../README.md) · [Original methodology](../Project_Documentation/Methodology.md)

**Status** — Complete · **Weight** — 12% · **Cumulative target** — 52%

[Compare all 15 maps](../Phase_05_ML_Classification/outputs/overview.png) · [Models and GeoTIFFs](../Phase_05_ML_Classification/outputs/) · [Verification report](../Phase_05_ML_Classification/outputs/verified.json)

## What has been done

We fitted each algorithm separately for 2015, 2020 and 2025. The [Phase 4 datasets](../Phase_04_Training_Dataset/README.md) provided 2,279 training and 781 validation points for 2015, then 3,000 training and 1,000 validation points for each later year. Phase 5 uses only the training and validation CSVs. All 2,881 test labels remain reserved for Phase 6.

Every model uses blue, green, red, NIR, SWIR1, SWIR2, NDVI, NDBI and NDWI in that order. The target is `class_id`. Location, source and label metadata are excluded from the predictors.

## Validation results and maps

Each score links to a classified GeoTIFF. Macro F1 averages the five class F1 scores equally. Higher values indicate closer agreement with the spatially separated validation labels.

| Algorithm | 2015 | 2020 | 2025 |
| --- | ---: | ---: | ---: |
| Random Forest | [0.6166](../Phase_05_ML_Classification/outputs/2015_RF.tif) | [0.6257](../Phase_05_ML_Classification/outputs/2020_RF.tif) | [0.6269](../Phase_05_ML_Classification/outputs/2025_RF.tif) |
| Linear SVM | [0.6034](../Phase_05_ML_Classification/outputs/2015_SVM.tif) | [0.6467](../Phase_05_ML_Classification/outputs/2020_SVM.tif) | [0.6107](../Phase_05_ML_Classification/outputs/2025_SVM.tif) |
| XGBoost | [0.6090](../Phase_05_ML_Classification/outputs/2015_XGBoost.tif) | [0.6450](../Phase_05_ML_Classification/outputs/2020_XGBoost.tif) | [0.6160](../Phase_05_ML_Classification/outputs/2025_XGBoost.tif) |
| Decision Tree | [0.5699](../Phase_05_ML_Classification/outputs/2015_Tree.tif) | [0.5615](../Phase_05_ML_Classification/outputs/2020_Tree.tif) | [0.5531](../Phase_05_ML_Classification/outputs/2025_Tree.tif) |
| KNN | [0.5781](../Phase_05_ML_Classification/outputs/2015_KNN.tif) | [0.6303](../Phase_05_ML_Classification/outputs/2020_KNN.tif) | [0.6001](../Phase_05_ML_Classification/outputs/2025_KNN.tif) |

[Full precision scores](../Phase_05_ML_Classification/outputs/validation.csv) · [Pixel counts and mapped areas](../Phase_05_ML_Classification/outputs/class_counts.csv) · [Model settings and input hashes](../Phase_05_ML_Classification/outputs/settings.json)

### Training choices

- Random Forest uses 100 trees and a minimum of two samples per leaf.
- Linear SVM uses a training-only standard scaler and a one-versus-rest decision rule.
- XGBoost uses 80 boosting rounds with a maximum tree depth of four.
- Decision Tree uses CART with a minimum of five samples per leaf.
- KNN uses five neighbours, Euclidean distance and uniform voting after training-only standardization.

The four algorithms that accept sample weights use inverse class frequencies calculated from each year's training rows. This compensates for lower water and open-land counts in 2015. KNN uses the original samples without duplication. Hyperparameters were fixed before validation.

## How to read the outputs

Open the GeoTIFFs in QGIS. Each map uses the common 30 m grid in EPSG 32644. Codes 0 through 4 represent built-up, vegetation/forest, agriculture, water and barren/open land respectively. Code 255 marks excluded pixels. The corresponding fitted model has the same filename stem and a `.joblib` extension.

**Interpretation limits.** The reference products differ across years. The 2015 reference shares Landsat imagery as a source, and 364 of its 370 sampled open-land points represent sparse vegetation. Mapped areas are model estimates. Validation scores measure agreement with reference maps. Field accuracy and historical change remain unverified.

## Checks completed

- [x] Fit all five classifiers on identical annual training splits with the same nine predictors.
- [x] Save and reload all 15 models and reproduce their validation macro F1 scores.
- [x] Confirm each map covers the same 3,447,903 valid pixels, includes all five classes and matches the common grid and mask.
- [x] Compare each map with model predictions at all training and validation points plus 4,096 randomly drawn valid locations.
- [x] Record software versions, settings, input hashes and output checksums.

## Run this phase

From the project folder after verifying Phases 2–4, run the following commands. The last two commands check and visualize existing results without retraining.

~~~powershell
python run.py soi 5
python verify_phase5.py
python review_phase5.py
~~~

[Training code](../Phase_05_ML_Classification/code/models_soi.py) · [Audit](../Phase_05_ML_Classification/code/verify_phase5.py) · [Map comparison](../Phase_05_ML_Classification/code/review_phase5.py)

## Phase 6 handoff

Freeze the highest validation macro F1 model for each year using unrounded scores before evaluating any test labels. Use the saved pipelines with the same feature order. Report all 15 test comparisons separately from validation. The older `real` workflow used a 2020 transfer model on a different boundary.

## Work log

| Date | Work completed | File or result | Checks and issues |
| --- | --- | --- | --- |
| 2026-12-13 | Fitted and checked 15 annual models and maps on the revised grid. | [Results](../Phase_05_ML_Classification/outputs/validation.csv) | Validation labels only for scoring |

## Original phase description

Five machine learning algorithms will be implemented and compared:

1. Random Forest (RF)
2. Support Vector Machine (SVM)
3. Extreme Gradient Boosting (XGBoost)
4. Decision Tree (CART)
5. K-Nearest Neighbors (KNN)

Each model will be trained using the prepared satellite features and labeled samples.

The trained models will classify the satellite imagery into the five predefined LULC classes for 2015, 2020, and 2025.

**Expected output:** Classified LULC maps for all three study years using five machine learning algorithms.

## Viva practice

**Why train 15 models?**

Five algorithms are fitted independently in each of three years.

**Why standardize KNN?**

Its distance measure is sensitive to feature scale. Training data alone determine the scaling.
