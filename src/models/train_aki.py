import pandas as pd
import numpy as np
import xgboost as xgb
import lightgbm as lgb
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, accuracy_score
from sklearn.preprocessing import StandardScaler
import shap
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import os

def train_aki_models(csv_path='final_analysis_dataset.csv'):
    os.makedirs("results", exist_ok=True)

    df = pd.read_csv(csv_path)

    print(df['aki_outcome'].value_counts())
    
    # Preprocessing (One-hot encoding)
    # df = pd.get_dummies(df, columns=['sex', 'race'], drop_first=True)
    df = pd.get_dummies(df, columns=['sex'], drop_first=True)
    
    drop_cols = ['encounter_id', 'patient_id', 'aki_outcome']
     # FIX: handle possible naming inconsistency safely
    if 'admission_scr' in df.columns:
        drop_cols.append('admission_scr')
    if 'baseline_scr' in df.columns:
        drop_cols.append('baseline_scr')

    # Target and Features
    features = [c for c in df.columns if c not in drop_cols]
    X = df[features]
    y = df['aki_outcome']

    # GROUPED SPLIT (NO PATIENT LEAKAGE)

    groups = df['patient_id']

    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=88)
    train_idx, test_idx = next(gss.split(X, y, groups))

    X_train = X.iloc[train_idx].copy()
    X_test = X.iloc[test_idx].copy()
    y_train = y.iloc[train_idx].copy()
    y_test = y.iloc[test_idx].copy()

    # Impute missing values with median (IMPUTATION WITHOUT LEAKAGE)
    # if X.isnull().any().any():
    #     X = X.fillna(X.median())
    # X = X.fillna(0) # Backup for all-null columns

    train_medians = X_train.median(numeric_only=True)

    X_train = X_train.fillna(train_medians)
    X_test = X_test.fillna(train_medians)

    # final safety fill
    X_train = X_train.fillna(0)
    X_test = X_test.fillna(0)

    
    # X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    
    # Scaler for Logistic Regression
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    models = {
        'Logistic_Regression_L1': LogisticRegression(penalty='l1', solver='liblinear', C=1.0, random_state=42),
        'XGBoost': xgb.XGBClassifier(n_estimators=1000, max_depth=6, learning_rate=0.05, eval_metric='logloss', random_state=444),
        'LightGBM': lgb.LGBMClassifier(n_estimators=1000, learning_rate=0.05, verbose=-1, random_state=444)
    }
    
    results = []
    
    # training loop

    for name, model in models.items():
        print(f"Training {name}...")

        xt = X_train_scaled if 'Logistic' in name else X_train
        xv = X_test_scaled if 'Logistic' in name else X_test
        
        model.fit(xt, y_train)
        probs = model.predict_proba(xv)[:, 1]
        
        metrics = {
            'Model': name,
            'AUROC': roc_auc_score(y_test, probs),
            'AUPRC': average_precision_score(y_test, probs),
            'Brier': brier_score_loss(y_test, probs),
            'Accuracy': accuracy_score(y_test, model.predict(xv))
        }
        results.append(metrics)
        
        # Save XGBoost SHAP as it's our primary "Modern" model
        if name == 'XGBoost':
            explainer = shap.TreeExplainer(model)
            shap_values = explainer.shap_values(xv)
            # shap_values = explainer.shap_values(X_test)

            plt.figure(figsize=(10, 6))
            shap.summary_plot(shap_values, xv, show=False)
            plt.title("XGBoost Clinical Feature Importance (SHAP)")
            plt.tight_layout()
            plt.savefig('results/aki_shap_summary.png')
            plt.close()

    results_df = pd.DataFrame(results)
    results_df.to_csv('results/model_benchmarks.csv', index=False)
    print("\nModel Benchmarks:")
    print(results_df)
    
    return results_df

if __name__ == "__main__":
    train_aki_models()
