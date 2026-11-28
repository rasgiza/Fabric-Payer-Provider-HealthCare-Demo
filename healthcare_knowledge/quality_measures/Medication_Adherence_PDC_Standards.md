# Medication Coverage and PDC: Demo Interpretation Standard

**Document ID:** DEMO-PDC-001
**Version:** 2026.2
**Content reviewed:** 2026-11-28
**Status:** Synthetic demonstration reference; not approved clinical policy
**Maintenance owner:** Repository maintainers
**Clinical approval:** Not obtained; local pharmacy and measure-owner review required
**Applicability:** Interpretation of `agg_medication_adherence`, not certified quality reporting

## 1. What the recorded values mean

PDC estimates medication availability from dispensing/supply data. It does not
confirm ingestion, prescribing intent, current therapy, symptoms, diagnosis, or
the reason for a coverage concern.

Report the returned `pdc_score`, `adherence_category`, `covered_days`,
`days_in_period`, and `gap_days` as recorded. A historical result is not evidence
of a current lapse. Confirm source freshness and current medication status.

## 2. Actual demonstration calculation

The Gold transformation in `06b_Gold_Transform_Load_v2` groups prescriptions by
patient and medication. Its denominator is the first-to-last fill-date span plus
average days supplied per fill, with a 30-day fallback when the average is null.
Coverage uses total days supplied capped at that denominator; gap days are the
denominator minus coverage. PDC is capped at 1.

`measurement_period_start/end` are first/last fill date keys, not the complete
supply-extended observation boundaries. Explain this distinction when dates are
requested; do not invent a calendar-year measurement period.

This simplified aggregate does not establish distinct-day coverage after
overlapping fills, class-level switching, inpatient supply adjustments, measure
exclusions, or enrollment rules. Do not call it HEDIS-compliant, CMS-certified,
or equivalent to a production PQA measure implementation.

The demo labels are descriptive analytics buckets:
- Adherent: PDC at least 0.80.
- Partially Adherent: PDC at least 0.50 and below 0.80.
- Non-Adherent: PDC below 0.50.

These labels do not establish clinical severity, urgency, mandatory intervention,
specialty ownership, program eligibility, or financial consequences.

## 3. Medication-level, not patient-calendar, reporting

Show coverage and gaps per medication. If eight records each have 120 gap days,
that is not 960 days without medication for one patient. Aggregate medication-day
totals must not be presented as elapsed patient time or proof of simultaneous or
consecutive gaps.

State whether a result covers flagged records or all available records. An
average across flagged rows is not the patient's overall adherence score.
Describe an adherent exception separately; it does not prove which intervention
worked or offset a concern in another record.

## 4. Formal measure applicability

PQA develops adherence measures for specified therapeutic classes and
populations. Its overview describes an 80% threshold for many measures and a 90%
threshold for antiretroviral medication coverage. This is not a universal
clinical threshold for every medicine.

Before using a formal measure, confirm its current specification, drug set,
population, measurement year, enrollment, exclusions, overlap rules, and source
completeness. Do not equate one patient's PDC with a plan's Star Rating, claim all
chronic medicines belong to a CMS adherence measure, or promise bonus payments.

Support: [PQA Measures Overview](https://pqa.memberclicks.net/assets/Measures/PQA_Measures_Overview.pdf).
Consult the applicable current licensed specifications for implementation.

## 5. Follow-up supported by general review guidance

Consider reconciling the current medication list and refill history, asking
about barriers and documenting answers, and coordinating pharmacist/prescriber
review after verifying ownership. Do not infer cost, transportation, side
effects, or treatment complexity from a score.

Support: [AHRQ MATCH, Medication Reconciliation Appendix](https://www.ahrq.gov/patient-safety/settings/hospital/match/appendix/app-7.html),
history collection, discrepancy resolution, and communication.
For verified post-discharge cases only:
[AHRQ RED, Follow-up Phone Call](https://www.ahrq.gov/patient-safety/settings/hospital/red/toolkit/redtool5.html),
medicine review and patient understanding.

Use `Medication_Adherence_Review_Workflow.md` for proposed review, accepted
ownership, outreach documentation, agreed follow-up, and evidence-based closure.
No generic PDC result mandates a deadline, referral, enrollment, or treatment.
