import pandas as pd
import logging

logger = logging.getLogger(__name__)

class DataQualitySuite:
    """
    A professional-grade Data Quality (DQ) module for clinical research datasets.
    Based on the framework by Kahn et al. (2016): Completeness, Plausibility, and Conformance.
    """
    
    @staticmethod
    def check_completeness(df):
        """Checks for missing values in critical clinical fields."""
        missing = df.isnull().mean() * 100
        logger.info("--- DQ: Completeness Audit ---")
        for col, m_pct in missing.items():
            if m_pct > 20:
                logger.warning(f"CRITICAL: Feature '{col}' has {m_pct:.1f}% missingness.")
            elif m_pct > 0:
                logger.info(f"Feature '{col}' has {m_pct:.1f}% missingness.")
        return missing

    @staticmethod
    def check_plausibility(df):
        """Checks for values that fall outside clinical reality."""
        logger.info("--- DQ: Plausibility Audit ---")
        
        # Age check
        if 'age_at_admission' in df:
            oob_age = (df['age_at_admission'] < 0) | (df['age_at_admission'] > 120)
            if oob_age.any():
                logger.error(f"FAIL: Found {oob_age.sum()} records with unrealistic ages.")
        
        # BMI check
        if 'bmi' in df:
            oob_bmi = (df['bmi'] < 10) | (df['bmi'] > 100)
            if oob_bmi.any():
                logger.warning(f"WARN: Found {oob_bmi.sum()} records with outlier BMI values.")
                
        # Renal Baseline Check
        if 'admission_scr' in df:
            oob_scr = (df['admission_scr'] < 0.1) | (df['admission_scr'] > 20.0)
            if oob_scr.any():
                logger.error(f"FAIL: Found {oob_scr.sum()} creatinine values out of clinical range (0.1-20.0).")

    @staticmethod
    def run_all(df):
        DataQualitySuite.check_completeness(df)
        DataQualitySuite.check_plausibility(df)
