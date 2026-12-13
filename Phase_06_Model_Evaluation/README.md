# Phase 6: Model Evaluation and Performance Comparison

[Study guide](../README.md) · [Python scripts](code/) · [Saved outputs](outputs/) · [Previous](../Phase_05_ML_Classification/)

![Phase 6 results](outputs/overview.png)

Run commands from the prepared `.work` folder. Paths in scripts refer to that working copy.

[Project tracker](../README.md) · [Original methodology](../Project_Documentation/Methodology.md)

**Status** — Complete with spatially held-out map labels · **Weight** — 8% · **Cumulative target** — 60%

[Visual comparison](../Phase_06_Model_Evaluation/outputs/overview.png) · [All 15 results](../Phase_06_Model_Evaluation/outputs/comparison.csv) · [Verification](../Phase_06_Model_Evaluation/outputs/verified.json) · [All files](../Phase_06_Model_Evaluation/outputs/)

## What has been done

We scored the five saved classifiers for each year on 2,881 spatially held-out samples. The three selected maps were fixed by the highest unrounded [Phase 5 validation macro F1](../Phase_05_ML_Classification/outputs/validation.csv) before reading test labels. The [selection record](../Phase_06_Model_Evaluation/outputs/selection.json) includes the tie order and input audit hashes. No test points were used for fitting or selection.

### Selected maps and test results

Click a year for its chart or a model for its 30 m GeoTIFF. Precision, recall and F1 are unweighted averages of the five class scores. Accuracy is the proportion of test points matching the reference. Cohen’s kappa accounts for agreement expected from the class frequencies.

| Year | Selected map | Matches | Accuracy | Precision | Recall | F1 | Kappa |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [2015](../Phase_06_Model_Evaluation/outputs/2015.png) | [Random Forest](../Phase_06_Model_Evaluation/outputs/2015.tif) | 597/881 | 67.76% | 0.677 | 0.668 | 0.671 | 0.589 |
| [2020](../Phase_06_Model_Evaluation/outputs/2020.png) | [Linear SVM](../Phase_06_Model_Evaluation/outputs/2020.tif) | 587/1,000 | 58.70% | 0.589 | 0.587 | 0.582 | 0.484 |
| [2025](../Phase_06_Model_Evaluation/outputs/2025.png) | [Random Forest](../Phase_06_Model_Evaluation/outputs/2025.tif) | 596/1,000 | 59.60% | 0.605 | 0.596 | 0.598 | 0.495 |

### Compare the five classifiers

Each score below links to its test confusion matrix. Rows are reference classes and columns are predictions. The year links open the detailed comparison tables.

| Model | [2015 F1](../Phase_06_Model_Evaluation/outputs/2015_comparison.csv) | [2020 F1](../Phase_06_Model_Evaluation/outputs/2020_comparison.csv) | [2025 F1](../Phase_06_Model_Evaluation/outputs/2025_comparison.csv) |
| --- | ---: | ---: | ---: |
| Random Forest | [0.671](../Phase_06_Model_Evaluation/outputs/2015_RF_matrix.csv) | [0.608](../Phase_06_Model_Evaluation/outputs/2020_RF_matrix.csv) | [0.598](../Phase_06_Model_Evaluation/outputs/2025_RF_matrix.csv) |
| Linear SVM | [0.624](../Phase_06_Model_Evaluation/outputs/2015_SVM_matrix.csv) | [0.582](../Phase_06_Model_Evaluation/outputs/2020_SVM_matrix.csv) | [0.551](../Phase_06_Model_Evaluation/outputs/2025_SVM_matrix.csv) |
| XGBoost | [0.668](../Phase_06_Model_Evaluation/outputs/2015_XGBoost_matrix.csv) | [0.601](../Phase_06_Model_Evaluation/outputs/2020_XGBoost_matrix.csv) | [0.588](../Phase_06_Model_Evaluation/outputs/2025_XGBoost_matrix.csv) |
| Decision Tree | [0.595](../Phase_06_Model_Evaluation/outputs/2015_Tree_matrix.csv) | [0.547](../Phase_06_Model_Evaluation/outputs/2020_Tree_matrix.csv) | [0.541](../Phase_06_Model_Evaluation/outputs/2025_Tree_matrix.csv) |
| KNN | [0.649](../Phase_06_Model_Evaluation/outputs/2015_KNN_matrix.csv) | [0.580](../Phase_06_Model_Evaluation/outputs/2020_KNN_matrix.csv) | [0.564](../Phase_06_Model_Evaluation/outputs/2025_KNN_matrix.csv) |

Random Forest had the highest observed test macro F1 each year. The 2020 SVM had the highest validation score and remains the selected map. Changing the choice after inspecting test results would bias the assessment. In 2015, XGBoost matched one additional point overall, while Random Forest scored higher when each class received equal weight.

### Error patterns and uncertainty

- **2015** — [Random Forest](../Phase_06_Model_Evaluation/outputs/2015_RF_classes.csv) identified 184 of 200 water points and 102 of 200 built-up points. It labelled 64 built-up points as agriculture. Only 81 open-land points were tested, including just three strictly bare points.
- **2020** — [Linear SVM](../Phase_06_Model_Evaluation/outputs/2020_SVM_classes.csv) identified 72 of 200 built-up points and labelled 70 as agriculture. Vegetation recall was 80%, compared with 36% for built-up land.
- **2025** — [Random Forest](../Phase_06_Model_Evaluation/outputs/2025_RF_classes.csv) labelled 52 built-up points as agriculture and 54 agricultural points as built-up. Water and open land were confused in both directions, with 32 errors each way.

The [95% bootstrap intervals](../Phase_06_Model_Evaluation/outputs/intervals.csv) use 2,000 draws with replacement from the 143 populated test blocks in each year. Each draw retains all points in each sampled block. The selected models’ macro F1 ranges were 0.619–0.704, 0.546–0.616 and 0.565–0.629 respectively. These ranges describe sensitivity to the sampled blocks. They exclude reference-map bias and model-training uncertainty.

[Phase 4](../Phase_04_Training_Dataset/README.md) sampled by class, so these scores describe agreement on the sample. They cannot establish district-wide field accuracy. The 2015 source uses Landsat and groups sparse cover with open land. Later labels come from a different product. Independent field validation is unavailable.

## Checks completed

- [x] Freeze choices before test evaluation and verify no shared blocks between training, validation and testing across years.
- [x] Match 14,405 saved-model predictions to the classified raster pixels. Save point records for [2015](../Phase_06_Model_Evaluation/outputs/2015_predictions.csv), [2020](../Phase_06_Model_Evaluation/outputs/2020_predictions.csv) and [2025](../Phase_06_Model_Evaluation/outputs/2025_predictions.csv).
- [x] Reconstruct all 15 matrices and class reports from the raster values. Recalculate every reported test score independently from counts.
- [x] Save three yearly tables and charts and verify each selected map against its Phase 5 checksum.

## Run this phase

From the project folder after Phase 5 verification, run the following commands. Repeating the evaluation checks the frozen selection. Preserve this experiment if revising any inputs. Future tuning needs a fresh holdout for an unbiased assessment.

~~~powershell
python run.py soi 6
python verify_phase6.py
python review_phase6.py
~~~

[Evaluation](../Phase_06_Model_Evaluation/code/evaluate_soi.py) · [Audit and intervals](../Phase_06_Model_Evaluation/code/verify_phase6.py) · [Charts](../Phase_06_Model_Evaluation/code/review_phase6.py)

## Phase 7 handoff

Use the three annual GeoTIFFs in [outputs/soi/06](../Phase_06_Model_Evaluation/outputs/) and exclude code 255. Interpret transitions as changes in mapped classes. The classifier switches in 2020, and built-up versus agriculture confusion is substantial. Compare against a consistent-classifier series as a sensitivity check before attributing differences to urban growth.

## Work log

| Date | Work completed | File or result | Checks and issues |
| --- | --- | --- | --- |
| 2026-12-13 | Verified all 15 annual evaluations and three selected maps. | [Report](../Phase_06_Model_Evaluation/outputs/overview.png) | Spatially held-out map labels |

## Original phase description

The performance of the classification models will be evaluated using independent reference samples and standard evaluation metrics.

The following metrics will be calculated:

- Overall Accuracy
- Precision
- Recall
- F1-Score
- Confusion Matrix
- Kappa Coefficient

The results of all five algorithms will be compared to identify the most suitable model for LULC classification.

**Expected output:** Comparative performance table and identification of the best-performing classification model.

## Viva practice

**Why freeze model selection?**

Choosing after seeing test scores would bias the reported performance.

**What does macro F1 measure?**

It averages the five class F1 values equally, giving rare classes equal influence.
