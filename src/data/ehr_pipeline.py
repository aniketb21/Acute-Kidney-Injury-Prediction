import duckdb
import pandas as pd
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AKIPipeline:
    def __init__(self, db_path='aki_research.db'):
        self.con = duckdb.connect(db_path)
        
    def run_sql_stage(self, sql_file, output_csv):
        logger.info(f"Running {sql_file}...")
        with open(sql_file, 'r') as f:
            query = f.read()
        
        # Execute and save intermediate results
        res = self.con.execute(query).df()
        res.to_csv(output_csv, index=False)
        logger.info(f"Saved {len(res)} rows to {output_csv}")
        # Debug print
        print(f"DEBUG: {sql_file} produced {len(res)} rows.")
        return res

    def execute_all(self):
        # Stage 1: Cohort
        self.run_sql_stage('sql/01_cohort_selection.sql', 'processed_cohort.csv')
        
        # Stage 2: Labels
        self.run_sql_stage('sql/02_aki_labeling.sql', 'processed_labels.csv')
        
        # Stage 3: Features
        self.run_sql_stage('sql/03_feature_extraction.sql', 'processed_features.csv')
        
        # Stage 4: Final Join
        final_df = self.run_sql_stage('sql/04_final_dataset.sql', 'final_analysis_dataset.csv')
        return final_df

if __name__ == "__main__":
    pipeline = AKIPipeline()
    df = pipeline.execute_all()
    print("\nSample Analysis Dataset:")
    print(df.head())
    print(f"\nAKI Incidence Rate: {df['aki_outcome'].mean():.1%}")
