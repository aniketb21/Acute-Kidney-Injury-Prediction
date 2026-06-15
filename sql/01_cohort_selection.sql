-- ============================================================================
-- 01_cohort_selection.sql
-- Extracts inpatient encounters for adult patients.
-- ============================================================================

WITH patients_clean AS (
    SELECT 
        Id as patient_id,
        BIRTHDATE,
        GENDER,
        RACE,
        ETHNICITY
    FROM read_csv_auto('csv/patients.csv')
    -- WHERE DATEDIFF('year', CAST(BIRTHDATE AS DATE), CURRENT_DATE) >= 18
),

inpatient_encounters AS (
    SELECT 
        Id as encounter_id,
        PATIENT as patient_id,
        CAST(START AS TIMESTAMP) as admission_date,
        CAST(STOP AS TIMESTAMP) as discharge_date,
        ENCOUNTERCLASS as encounter_class,
        DATEDIFF('hour', CAST(START AS TIMESTAMP), CAST(STOP AS TIMESTAMP)) as duration_hours
    FROM read_csv_auto('csv/encounters.csv')
    WHERE ENCOUNTERCLASS IN ('inpatient', 'emergency', 'urgentcare')
    AND STOP IS NOT NULL
    AND START IS NOT NULL
    AND DATEDIFF('hour', CAST(START AS TIMESTAMP), CAST(STOP AS TIMESTAMP)) >=12
)

SELECT 
    e.*,
    p.GENDER,
    p.RACE,
    p.BIRTHDATE,
    DATEDIFF('year', CAST(p.BIRTHDATE AS DATE), CAST(e.admission_date AS DATE)) as age_at_admission
FROM inpatient_encounters e
JOIN patients_clean p ON e.patient_id = p.patient_id
WHERE DATEDIFF('year', CAST(p.BIRTHDATE AS DATE),
               CAST(e.admission_date AS DATE)) >= 18
ORDER BY admission_date;
