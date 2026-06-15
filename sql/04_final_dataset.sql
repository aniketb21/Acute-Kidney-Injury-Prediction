-- -- ============================================================================
-- -- 04_final_dataset.sql
-- -- Joins everything into a single analytics-ready table.
-- -- ============================================================================

-- WITH medications_pre AS (
--     SELECT 
--         PATIENT as patient_id,
--         COUNT(CODE) as num_active_meds,
--         MAX(CASE WHEN DESCRIPTION LIKE '%NSAID%' OR DESCRIPTION LIKE '%Ibuprofen%' THEN 1 ELSE 0 END) as on_nsaids
--     FROM read_csv_auto('csv/medications.csv')
--     GROUP BY PATIENT
-- )

-- SELECT 
--     c.encounter_id,
--     c.patient_id,
--     c.age_at_admission,
--     c.GENDER as sex,
--     c.RACE as race,
--     f.has_diabetes,
--     f.has_hypertension,
--     f.has_ckd,
--     f.bmi,
--     f.sbp,
--     f.heart_rate,
--     COALESCE(m.num_active_meds, 0) as num_active_meds,
--     COALESCE(m.on_nsaids, 0) as on_nsaids,
--     l.baseline_value as admission_scr,
--     l.aki_outcome -- The Target
-- FROM read_csv_auto('processed_cohort.csv') c
-- JOIN read_csv_auto('processed_features.csv') f ON c.patient_id = f.patient_id
-- JOIN read_csv_auto('processed_labels.csv') l ON c.encounter_id = l.encounter_id
-- LEFT JOIN medications_pre m ON c.patient_id = m.patient_id
-- WHERE l.baseline_value IS NOT NULL;

-- ============================================================================
-- 04_final_dataset.sql
-- Joins everything into a single analytics-ready table.
-- ============================================================================

SELECT 
    c.encounter_id,
    c.patient_id,

    c.age_at_admission,

    c.GENDER AS sex,
    -- c.RACE AS race,

    f.has_diabetes,
    f.has_hypertension,
    f.has_ckd,

    f.bmi,
    f.sbp,
    f.heart_rate,

    f.nsaid_exposure,

    l.lowest_scr_observed AS baseline_scr,

    l.aki_outcome

FROM read_csv_auto('processed_cohort.csv') c

JOIN read_csv_auto('processed_features.csv') f
    ON c.encounter_id = f.encounter_id

JOIN read_csv_auto('processed_labels.csv') l
    ON c.encounter_id = l.encounter_id

WHERE l.lowest_scr_observed IS NOT NULL
;