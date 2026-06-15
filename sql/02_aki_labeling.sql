-- ============================================================================
-- 02_aki_labeling.sql
-- Implements KDIGO criteria: 1.5x rise in Serum Creatinine from baseline.
-- ============================================================================

-- -- Step 1: Extract all Creatinine measurements (LOINC 2160-0)
-- WITH all_creatinine AS (
--     SELECT 
--         PATIENT as patient_id,
--         CAST(DATE AS TIMESTAMP) as result_date,
--         TRY_CAST(VALUE AS DOUBLE) as scr_value,
--         ENCOUNTER as encounter_id
--     FROM read_csv_auto('csv/observations.csv')
--     WHERE CODE IN ('2160-0', '38483-4', '14959-1') -- 14959-1 should not be included here since it is ratio of Albumin and Creatinine and is not part of KDIGO criteria 
--       AND TRY_CAST(VALUE AS DOUBLE) IS NOT NULL
-- ),

-- -- Step 2: For each encounter, find the BASELINE (lowest value in 48h prior or at admission)
-- baseline_scr AS (
--     SELECT 
--         e.Id as encounter_id,
--         MIN(obs.scr_value) as baseline_value
--     FROM read_csv_auto('csv/encounters.csv') e
--     JOIN all_creatinine obs ON e.PATIENT = obs.patient_id
--     WHERE obs.result_date <= CAST(e.START AS TIMESTAMP) + INTERVAL 24 HOUR
--       AND obs.result_date >= CAST(e.START AS TIMESTAMP) - INTERVAL 7 DAY
--     GROUP BY e.Id
-- ),



-- -- Step 3: Find the PEAK value during the encounter
-- peak_scr AS (
--     SELECT 
--         e.Id as encounter_id,
--         MAX(obs.scr_value) as peak_value,
--         COUNT(obs.scr_value) as num_measurements
--     FROM read_csv_auto('csv/encounters.csv') e
--     JOIN all_creatinine obs ON e.Id = obs.encounter_id
--     GROUP BY e.Id
-- )

-- -- Step 4: Final Labeling
-- SELECT 
--     b.encounter_id,
--     b.baseline_value,
--     p.peak_value,
--     p.num_measurements,
--     CASE 
--         WHEN p.peak_value >= (b.baseline_value * 1.5) THEN 1
--         WHEN p.peak_value >= (b.baseline_value + 0.3) THEN 1
--         ELSE 0
--     END as aki_outcome
-- FROM baseline_scr b
-- JOIN peak_scr p ON b.encounter_id = p.encounter_id;


-- Step 1: Extract all Creatinine measurements (LOINC 2160-0, 38483-4)
WITH creatinine AS (
    SELECT 
        PATIENT AS patient_id,
        ENCOUNTER AS encounter_id,
        CAST(DATE AS TIMESTAMP) AS obs_time,
        TRY_CAST(VALUE AS DOUBLE) AS scr_value
    FROM read_csv_auto('csv/observations.csv')
    WHERE CODE IN ('2160-0', '38483-4')
      AND TRY_CAST(VALUE AS DOUBLE) IS NOT NULL
),

-- Step 2: Join with cohort to define encounter time window

cohort AS (
    SELECT 
        encounter_id,
        patient_id,
        admission_date,
        discharge_date
    FROM read_csv_auto('processed_cohort.csv')
),


-- Step 3: Keep only relevant creatinine values (pre + intra admission)
encounter_scr AS (
    SELECT
        c.encounter_id,
        c.patient_id,
        c.admission_date,
        c.discharge_date,
        cr.obs_time,
        cr.scr_value
    FROM cohort c
    JOIN creatinine cr
        ON c.patient_id = cr.patient_id
    WHERE cr.obs_time BETWEEN c.admission_date - INTERVAL 7 DAY
                         AND c.discharge_date
),

-- Step4: Compare each pair of creatinine measurements within the same encounter
creatinine_pairs AS (
    SELECT
        curr.encounter_id,
        curr.patient_id,

        prev.obs_time AS baseline_time,
        prev.scr_value AS baseline_value,

        curr.obs_time AS current_time,
        curr.scr_value AS current_value,

        DATE_DIFF('hour', prev.obs_time, curr.obs_time) AS hours_between

    FROM encounter_scr prev
    JOIN encounter_scr curr
        ON prev.encounter_id = curr.encounter_id
       AND curr.obs_time > prev.obs_time

    JOIN cohort c
        ON curr.encounter_id = c.encounter_id

    WHERE curr.obs_time >= c.admission_date
      AND curr.obs_time <= c.discharge_date
      AND prev.obs_time >= c.admission_date - INTERVAL 7 DAY
),

-- Step5: Apply KDIGO criteria to baseline-current pairs
aki_flags AS (
    SELECT
        encounter_id,
        patient_id,
        current_value,
        baseline_value,

        CASE
            -- Absolute AKI rule (≥0.3 mg/dL in 48h)
            WHEN hours_between <= 48
             AND current_value >= baseline_value + 0.3
            THEN 1

            -- Relative AKI rule (≥1.5x in 7 days)
            WHEN hours_between <= 168
             AND current_value >= baseline_value * 1.5
            THEN 1

            ELSE 0
        END AS aki_flag

    FROM creatinine_pairs
)

-- Step 6: Final encounter-level label

SELECT
    encounter_id,
    patient_id,

    MAX(aki_flag) AS aki_outcome,

    -- Optional interpretability outputs
    MAX(current_value) AS peak_scr,
    MIN(baseline_value) AS lowest_scr_observed,
    COUNT(*) AS num_pairs_checked

FROM aki_flags
GROUP BY encounter_id, patient_id;