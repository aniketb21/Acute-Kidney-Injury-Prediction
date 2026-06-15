"""
Generate all figures for the AKI project report.
  1. Cohort attrition waterfall chart
  2. ROC curves for all 3 models
  3. Class distribution bar chart
  4. Feature correlation heatmap
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import GroupShuffleSplit
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_curve, auc, precision_recall_curve, average_precision_score
import xgboost as xgb
import lightgbm as lgb
import os
import warnings
warnings.filterwarnings('ignore')

os.makedirs("results", exist_ok=True)
plt.rcParams.update({'font.size': 11, 'font.family': 'serif'})

# ------------------------------------------------------------------
# Figure 1: Cohort Attrition Waterfall
# ------------------------------------------------------------------
stages = [
    'Raw Encounters\n(All Types)',
    'Stage 1:\nAdult Inpatient\n(≥12h)',
    'Encounters with\n≥1 Creatinine Lab',
    'Stage 2:\nKDIGO-Labelable\n(≥2 Labs)',
    'Stage 4:\nFinal Analytic\nDataset'
]
counts = [6301, 1579, 406, 23, 23]

fig, ax = plt.subplots(figsize=(10, 5))
colors = ['#4a90d9', '#5ba0e0', '#f0ad4e', '#d9534f', '#5cb85c']
bars = ax.bar(range(len(stages)), counts, color=colors, edgecolor='black', linewidth=0.5, width=0.65)

for bar, count in zip(bars, counts):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 80,
            f'n = {count:,}', ha='center', va='bottom', fontweight='bold', fontsize=11)

# Add drop-off annotations
for i in range(1, len(counts)):
    pct_drop = (1 - counts[i]/counts[i-1]) * 100
    if pct_drop > 0:
        mid_x = i - 0.5
        mid_y = max(counts[i], counts[i-1]) * 0.5
        ax.annotate(f'-{pct_drop:.0f}%',
                    xy=(i, counts[i]),
                    xytext=(mid_x, mid_y + 200),
                    fontsize=9, color='red', fontweight='bold',
                    ha='center',
                    arrowprops=dict(arrowstyle='->', color='red', lw=1.2))

ax.set_xticks(range(len(stages)))
ax.set_xticklabels(stages, fontsize=9)
ax.set_ylabel('Number of Records', fontsize=12)
ax.set_title('Cohort Attrition Through the AKI Pipeline', fontsize=14, fontweight='bold')
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
plt.tight_layout()
plt.savefig('results/cohort_attrition.png', dpi=200, bbox_inches='tight')
plt.close()
print("Saved: results/cohort_attrition.png")


# ------------------------------------------------------------------
# Load data and train models for ROC/PR curves
# ------------------------------------------------------------------
df = pd.read_csv('final_analysis_dataset.csv')
df = pd.get_dummies(df, columns=['sex', 'race'], drop_first=True)

drop_cols = ['encounter_id', 'patient_id', 'aki_outcome']
if 'baseline_scr' in df.columns:
    drop_cols.append('baseline_scr')

features = [c for c in df.columns if c not in drop_cols]
X = df[features]
y = df['aki_outcome']
groups = df['patient_id']

gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
train_idx, test_idx = next(gss.split(X, y, groups))

X_train, X_test = X.iloc[train_idx].copy(), X.iloc[test_idx].copy()
y_train, y_test = y.iloc[train_idx].copy(), y.iloc[test_idx].copy()

train_medians = X_train.median(numeric_only=True)
X_train = X_train.fillna(train_medians).fillna(0)
X_test = X_test.fillna(train_medians).fillna(0)

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

models = {
    'Logistic Regression (L1)': LogisticRegression(penalty='l1', solver='liblinear', C=1.0, random_state=42),
    'XGBoost': xgb.XGBClassifier(n_estimators=100, max_depth=4, learning_rate=0.05, eval_metric='logloss', random_state=42),
    'LightGBM': lgb.LGBMClassifier(n_estimators=100, learning_rate=0.05, verbose=-1, random_state=42)
}

# ------------------------------------------------------------------
# Figure 2: ROC Curves
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7, 6))
colors_roc = ['#2c7fb8', '#d95f02', '#1b9e77']
for (name, model), color in zip(models.items(), colors_roc):
    xt = X_train_scaled if 'Logistic' in name else X_train
    xv = X_test_scaled if 'Logistic' in name else X_test
    model.fit(xt, y_train)
    probs = model.predict_proba(xv)[:, 1]
    fpr, tpr, _ = roc_curve(y_test, probs)
    roc_auc = auc(fpr, tpr)
    ax.plot(fpr, tpr, color=color, lw=2, label=f'{name} (AUROC = {roc_auc:.3f})')

ax.plot([0, 1], [0, 1], 'k--', lw=1, alpha=0.5, label='Random Classifier')
ax.set_xlabel('False Positive Rate', fontsize=12)
ax.set_ylabel('True Positive Rate', fontsize=12)
ax.set_title('ROC Curves: AKI Prediction Models', fontsize=14, fontweight='bold')
ax.legend(loc='lower right', fontsize=10)
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
plt.tight_layout()
plt.savefig('results/roc_curves.png', dpi=200, bbox_inches='tight')
plt.close()
print("Saved: results/roc_curves.png")


# ------------------------------------------------------------------
# Figure 3: Precision-Recall Curves
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7, 6))
for (name, model), color in zip(models.items(), colors_roc):
    xt = X_train_scaled if 'Logistic' in name else X_train
    xv = X_test_scaled if 'Logistic' in name else X_test
    probs = model.predict_proba(xv)[:, 1]
    precision, recall, _ = precision_recall_curve(y_test, probs)
    ap = average_precision_score(y_test, probs)
    ax.plot(recall, precision, color=color, lw=2, label=f'{name} (AUPRC = {ap:.3f})')

prevalence = y_test.mean()
ax.axhline(y=prevalence, color='gray', linestyle='--', lw=1, alpha=0.5, label=f'Prevalence = {prevalence:.2f}')
ax.set_xlabel('Recall', fontsize=12)
ax.set_ylabel('Precision', fontsize=12)
ax.set_title('Precision-Recall Curves: AKI Prediction Models', fontsize=14, fontweight='bold')
ax.legend(loc='upper right', fontsize=10)
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
plt.tight_layout()
plt.savefig('results/pr_curves.png', dpi=200, bbox_inches='tight')
plt.close()
print("Saved: results/pr_curves.png")


# ------------------------------------------------------------------
# Figure 4: Class Distribution
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(5, 4))
class_counts = df['aki_outcome'].value_counts().sort_index()
bars = ax.bar(['No AKI (0)', 'AKI (1)'], class_counts.values, color=['#5cb85c', '#d9534f'],
       edgecolor='black', linewidth=0.5, width=0.5)
for bar, count in zip(bars, class_counts.values):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
            str(count), ha='center', va='bottom', fontweight='bold', fontsize=12)
ax.set_ylabel('Count', fontsize=12)
ax.set_title('AKI Outcome Distribution in Final Cohort', fontsize=13, fontweight='bold')
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
plt.tight_layout()
plt.savefig('results/class_distribution.png', dpi=200, bbox_inches='tight')
plt.close()
print("Saved: results/class_distribution.png")


# ------------------------------------------------------------------
# Figure 5: Feature Correlation Heatmap
# ------------------------------------------------------------------
numeric_cols = ['age_at_admission', 'has_diabetes', 'has_hypertension', 'has_ckd',
                'bmi', 'sbp', 'heart_rate', 'nsaid_exposure', 'aki_outcome']
numeric_cols = [c for c in numeric_cols if c in df.columns]
corr = df[numeric_cols].corr()

fig, ax = plt.subplots(figsize=(8, 6))
mask = np.triu(np.ones_like(corr, dtype=bool))
sns.heatmap(corr, mask=mask, annot=True, fmt='.2f', cmap='RdBu_r', center=0,
            vmin=-1, vmax=1, linewidths=0.5, ax=ax, square=True)
ax.set_title('Feature Correlation Matrix', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig('results/feature_correlation.png', dpi=200, bbox_inches='tight')
plt.close()
print("Saved: results/feature_correlation.png")

print("\nAll report figures generated successfully.")
