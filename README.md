# Dehradun land cover change

Landsat 8 · 2015, 2020 and 2025 · 30 m · **60% milestone** under the proposed study weights

Start with the [methodology](Project_Documentation/Methodology.md) and [team study plan](Project_Documentation/Team.md). Each phase includes the implementation, illustrated results, verification steps and two viva questions.

| Phase | What to study | Main output |
| --- | --- | --- |
| [01 · Data collection](Phase_01_Data_Collection/) | District boundary, six scenes and fourteen supporting layers | [Layer overview](Phase_01_Data_Collection/outputs/support/overview.png) |
| [02 · Preprocessing](Phase_02_Preprocessing/) | Quality masks and annual composites | [Satellite imagery](Phase_02_Preprocessing/outputs/review.png) |
| [03 · Spectral indices](Phase_03_Spectral_Indices/) | NDVI, NDBI and NDWI | [Nine index maps](Phase_03_Spectral_Indices/outputs/overview.png) |
| [04 · Training dataset](Phase_04_Training_Dataset/) | Reference labels and spatial separation | [13,941 samples](Phase_04_Training_Dataset/outputs/splits.png) |
| [05 · ML classification](Phase_05_ML_Classification/) | Five models for each year | [15 classifications](Phase_05_ML_Classification/outputs/overview.png) |
| [06 · Evaluation](Phase_06_Model_Evaluation/) | Held-out scores and error patterns | [Comparison table](Phase_06_Model_Evaluation/outputs/comparison.csv) |

![Selected models and test results](Phase_06_Model_Evaluation/outputs/overview.png)

Test results measure agreement with map labels. Field accuracy remains unknown. In 2020 the selected classifier detected only 72 of 200 built-up reference points. Interpret urban change cautiously.

## Run on your computer

To study the project online, open any phase above. For local work use Python 3.12 and Git LFS. Clone with Git and run these commands from the repository root in PowerShell.

~~~powershell
git lfs pull
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python prepare.py
cd .work
python verify_phase6.py
~~~

[prepare.py](prepare.py) copies the phase scripts, shared helpers and artifacts into an ignored workspace with the original relative paths and verifies the recorded output hashes. Keep the phase folders as the study snapshot. Archive any previous .work folder before preparing another copy.

For the full workflow, follow the numbered guides in order inside .work. Phase 1 collection and the Phase 4 reference download need internet only when replacing the included data. Use the saved outputs first. Regenerating inputs can change checksums. Preserve the original Phase 6 experiment separately before starting a new evaluation.

The saved models were created using scikit-learn 1.10.0, XGBoost 3.4.1, NumPy 2.3.3 and joblib 1.6.0. Use matching versions for loading. Load only trusted model files. The phase guides document data sources, attribution and limitations.
