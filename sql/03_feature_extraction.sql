-- -- ============================================================================
-- -- 03_feature_extraction.sql
-- -- Pulls pre-admission features: Comorbidities and Baseline Vitals.
-- -- ============================================================================

-- WITH prior_comorbidities AS (
--     SELECT 
--         PATIENT as patient_id,
--         ENCOUNTER as encounter_id
--         MAX(CASE WHEN CODE = '44054006' THEN 1 ELSE 0 END) as has_diabetes,
--         MAX(CASE WHEN CODE IN ('38341003','1201005') THEN 1 ELSE 0 END) as has_hypertension,
--         MAX(CASE WHEN CODE IN ('431855005','431856006','433144002','431857002','433146000','46177005','709044004') THEN 1 ELSE 0 END) as has_ckd
--     FROM read_csv_auto('csv/conditions.csv')
-- ),

-- baseline_vitals AS (
--     SELECT 
--         PATIENT as patient_id,
--         AVG(CASE WHEN CODE IN ('39156-5', '59576-9') THEN TRY_CAST(VALUE AS DOUBLE) END) as bmi,
--         AVG(CASE WHEN CODE = '8480-6' THEN TRY_CAST(VALUE AS DOUBLE) END) as sbp,
--         AVG(CASE WHEN CODE = '8867-4' THEN TRY_CAST(VALUE AS DOUBLE) END) as heart_rate
--     FROM read_csv_auto('csv/observations.csv')
--     WHERE CODE IN ('39156-5', '59576-9', '8480-6', '8867-4')
--     GROUP BY PATIENT
-- )

-- SELECT 
--     p.Id as patient_id,
--     COALESCE(c.has_diabetes, 0) as has_diabetes,
--     COALESCE(c.has_hypertension, 0) as has_hypertension,
--     COALESCE(c.has_ckd, 0) as has_ckd,
--     v.bmi,
--     v.sbp,
--     v.heart_rate
-- FROM read_csv_auto('csv/patients.csv') p
-- LEFT JOIN prior_comorbidities c ON p.Id = c.patient_id
-- LEFT JOIN baseline_vitals v ON p.Id = v.patient_id;


-- ============================================================================
-- 03_feature_extraction.sql
-- Extracts PRE-ADMISSION encounter-level features:
--   - Comorbidities
--   - Baseline vitals
--   - NSAID exposure
-- ============================================================================

WITH cohort AS (

    -- Your previously filtered cohort
    SELECT
        encounter_id,
        patient_id,
        admission_date
    FROM read_csv_auto('processed_cohort.csv')

),

-- ============================================================================
-- PRIOR COMORBIDITIES
-- Only conditions documented BEFORE admission
-- ============================================================================

prior_comorbidities AS (

    SELECT
        c.encounter_id,

        MAX(
            CASE
                WHEN cond.CODE = '44054006'
                THEN 1
                ELSE 0
            END
        ) AS has_diabetes,

        MAX(
            CASE
                WHEN cond.CODE IN ('38341003', '1201005')
                THEN 1
                ELSE 0
            END
        ) AS has_hypertension,

        MAX(
            CASE
                WHEN cond.CODE IN (
                    '431855005',
                    '431856006',
                    '433144002',
                    '431857002',
                    '433146000',
                    '46177005',
                    '709044004'
                )
                THEN 1
                ELSE 0
            END
        ) AS has_ckd

    FROM cohort c

    LEFT JOIN read_csv_auto('csv/conditions.csv') cond
        ON c.patient_id = cond.PATIENT
        AND CAST(cond.START AS TIMESTAMP) < c.admission_date

    GROUP BY c.encounter_id
),

-- ============================================================================
-- PRE-ADMISSION VITALS
-- Pull latest value BEFORE admission
-- ============================================================================

vitals_ranked AS (

    SELECT
        c.encounter_id,
        obs.CODE,
        TRY_CAST(obs.VALUE AS DOUBLE) AS value_numeric,
        CAST(obs.DATE AS TIMESTAMP) AS obs_time,

        ROW_NUMBER() OVER (
            PARTITION BY c.encounter_id, obs.CODE
            ORDER BY CAST(obs.DATE AS TIMESTAMP) DESC
        ) AS rn

    FROM cohort c

    JOIN read_csv_auto('csv/observations.csv') obs
        ON c.patient_id = obs.PATIENT

    WHERE obs.CODE IN (
        '39156-5',   -- BMI
        '59576-9',   -- BMI alternative
        '8480-6',    -- Systolic BP
        '8867-4'     -- Heart rate
    )

    AND CAST(obs.DATE AS TIMESTAMP) < c.admission_date
),

baseline_vitals AS (

    SELECT
        encounter_id,

        MAX(
            CASE
                WHEN CODE IN ('39156-5', '59576-9')
                     AND rn = 1
                THEN value_numeric
            END
        ) AS bmi,

        MAX(
            CASE
                WHEN CODE = '8480-6'
                     AND rn = 1
                THEN value_numeric
            END
        ) AS sbp,

        MAX(
            CASE
                WHEN CODE = '8867-4'
                     AND rn = 1
                THEN value_numeric
            END
        ) AS heart_rate

    FROM vitals_ranked

    GROUP BY encounter_id
),

-- ============================================================================
-- NSAID EXPOSURE
-- Medication exposure BEFORE admission
-- ============================================================================

prior_nsaid_exposure AS (

    SELECT
        c.encounter_id,

        MAX(
            CASE
                WHEN LOWER(med.DESCRIPTION) LIKE '%ibuprofen%'
                  OR LOWER(med.DESCRIPTION) LIKE '%naproxen%'
                  OR LOWER(med.DESCRIPTION) LIKE '%diclofenac%'
                  OR LOWER(med.DESCRIPTION) LIKE '%ketorolac%'
                  OR LOWER(med.DESCRIPTION) LIKE '%indomethacin%'
                THEN 1
                ELSE 0
            END
        ) AS nsaid_exposure

    FROM cohort c

    LEFT JOIN read_csv_auto('csv/medications.csv') med
        ON c.patient_id = med.PATIENT
        AND CAST(med.START AS TIMESTAMP) < c.admission_date

    GROUP BY c.encounter_id
)

-- ============================================================================
-- FINAL ENCOUNTER-LEVEL FEATURE TABLE
-- ============================================================================

SELECT
    c.encounter_id,
    c.patient_id,
    c.admission_date,

    COALESCE(pc.has_diabetes, 0) AS has_diabetes,
    COALESCE(pc.has_hypertension, 0) AS has_hypertension,
    COALESCE(pc.has_ckd, 0) AS has_ckd,

    bv.bmi,
    bv.sbp,
    bv.heart_rate,

    COALESCE(ne.nsaid_exposure, 0) AS nsaid_exposure

FROM cohort c

LEFT JOIN prior_comorbidities pc
    ON c.encounter_id = pc.encounter_id

LEFT JOIN baseline_vitals bv
    ON c.encounter_id = bv.encounter_id

LEFT JOIN prior_nsaid_exposure ne
    ON c.encounter_id = ne.encounter_id
;