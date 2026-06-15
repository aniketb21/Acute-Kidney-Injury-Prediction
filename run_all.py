import logging
from src.data.ehr_pipeline import AKIPipeline
from src.models.train_aki import train_aki_models
from src.data.data_quality import DataQualitySuite

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    # 1. Run SQL Pipeline
    pipeline = AKIPipeline()
    df = pipeline.execute_all()
    
    # 2. Run Data Quality
    if df.empty:
        logger.error("Final dataset is empty. Check SQL stages.")
        return
        
    logger.info(f"Total Cohort: {len(df)}")
    logger.info("--- Data Quality Audit ---")
    DataQualitySuite.run_all(df)
    
    # 3. Train Models
    if not df.empty:
        logger.info("Training Predictive Models...")
        train_aki_models('final_analysis_dataset.csv')
        logger.info("Success! Results saved to results/")
    else:
        logger.error("Skipping model training due to empty dataset.")

if __name__ == "__main__":
    main()

