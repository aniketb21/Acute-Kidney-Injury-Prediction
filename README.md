# Acute Kidney Injury Prediction Pipeline

[![DuckDB](https://img.shields.io/badge/SQL%20Engine-DuckDB-orange.svg)](https://duckdb.org/)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![Clinical Standards](https://img.shields.io/badge/Clinical%20Standard-KDIGO%202012-red.svg)](https://kdigo.org/guidelines/acute-kidney-injury/)

Acute Kidney Injury (AKI) is a sudden & dangerous decline in kidney function. Predicting AKI before clinical signs appear is a major goal of clinical informatics. 

This is an end-to-end system for predicting in-hospital **Acute Kidney Injury (AKI)**. Operating on the Synthea 10,000-patient synthetic Electronic Health Record (EHR) dataset, this system uses the clinical KDIGO (Kidney Disease: Improving Global Outcomes) diagnostic criteria and machine learning models to predict AKI.

This system was developed in Winter 2025


## Data Source

The pipeline uses the official **Synthea 10k COVID-19 Sample Dataset**, which provides realistic longitudinal clinical histories using standard medical terminologies (LOINC, SNOMED-CT, RxNorm). 

The pipeline joins across 5 relational tables:

| Table (CSV) | Key Columns Used | Clinical Role in Pipeline |
| :--- | :--- | :--- |
| `patients.csv` | `Id`, `BIRTHDATE`, `GENDER`, `RACE` | Demographics; age calculation & cohort filtering |
| `encounters.csv` | `Id`, `PATIENT`, `START`, `STOP`, `ENCOUNTERCLASS` | Hospital visits; defines the "Index Admission" anchor |
| `observations.csv`| `PATIENT`, `ENCOUNTER`, `DATE`, `CODE`, `VALUE` | Lab results & vitals; creatinine values, BMI, blood pressure |
| `conditions.csv` | `PATIENT`, `CODE`, `DESCRIPTION` | Comorbidities; extracting diabetes, hypertension, CKD |
| `medications.csv` | `PATIENT`, `CODE`, `DESCRIPTION` | Drug orders; counts active prescriptions & flags nephrotoxins |


## Architecture

The system consists of 3 main components: a cohort discovery & feature extraction module, a data quality validation module, and a machine learning model that gives out the AKI prediction.

![High Level Block Diagram](images/full_pipeline.png)
*Figure: A high level block diagram of the system*


## Cohort Discover & Feature Extraction

This consists of four stages: a first-order cohort selection, labeling AKI based on AKI stages, extracting features from the selected cohort, and a final joining of all the above to create the dataset ready for training.

![High Level Block Diagram](images/sql_full_pipeline.png)
*Figure: Summary of the cohort discovery & feature extraction process*


## Benchmarked Models
The dataset was partitioned into 80% train / 20% test and evaluate:

1. **L1-Regularized Logistic Regression**: The clinical baseline. Scales features and applies Lasso penalization for implicit feature selection.
2. **XGBoost**: Tree-based gradient boosting using level-wise expansion, configured with limited depth (4) to prevent overfitting.
3. **LightGBM**: Tree-based gradient boosting using leaf-wise expansion and histogram-based binning.

## Evaluation Results
Model performance on the test set:

| Model | AUROC | AUPRC | Brier Score | Accuracy |
|:---|:---:|:---:|:---:|:---:|
| **Logistic Regression (L1)** | **0.594** | **0.045** | **0.025** | **97.5%** |
| **XGBoost** | 0.315 | 0.027 | 0.027 | 97.5% |
| **LightGBM** | 0.302 | 0.027 | 0.027 | 97.5% |


### Clinical Interpretation
* **The Simplicity Advantage**: L1-Regularized Logistic Regression significantly outperformed the tree-based ensembles (XGBoost/LightGBM). This is consistent with clinical ML literature (e.g., Christodoulou et al., 2019), showing that on small, high-dimensional, and highly imbalanced datasets ($\sim 2.5\%$ positive class rate), linear models with strong regularization are less prone to overfitting and capture signal better than tree models.
* **Accuracy Paradox**: All models show 97.5% accuracy because they default to predicting the majority class (No AKI). This underscores why **AUROC** and **AUPRC** are the standard metrics for clinical risk evaluation rather than accuracy.