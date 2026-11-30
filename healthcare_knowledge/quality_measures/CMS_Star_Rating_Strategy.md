# CMS Star Ratings: Demo Measurement Boundaries

**Document ID:** DEMO-STARS-001
**Version:** 2026.2
**Content reviewed:** 2026-11-28
**Status:** Synthetic demonstration reference; not approved quality-reporting policy
**Maintenance owner:** Repository maintainers
**Clinical approval:** Not obtained; measure-owner and payer-contract review required

## 1. Individual coverage is not a plan rating

A patient's recorded PDC is not a CMS Star Rating. Plan-level measure
performance, annual methodology, eligible populations, exclusions, weights,
cut points, and other applicable adjustments require the current official
specifications. Do not convert a PDC category or selected-row average into stars,
financial penalties, or bonus payments.

Source: [CMS Part C and D Performance Data](https://www.cms.gov/medicare/health-drug-plans/part-c-d-performance-data).

## 2. Demo calculation limits

`agg_medication_adherence` is a simplified patient/medication coverage
aggregation, not a certified measure implementation. Its labels are demo
analytics buckets, not a universal intervention rule. See
`Medication_Adherence_PDC_Standards.md` for fill-date boundaries, coverage,
flagged-row scope, and formal measure applicability.

No fixed adherence-domain weight, universal Star cut point, automatic
medication-class inclusion, or estimated monetary improvement is supplied by
this reference. Do not mix HEDIS measures, PQA specifications, and CMS program
requirements without checking the exact measure and year.

## 3. Operational evaluation before outcome claims

Track reviewer acceptance, medication reconciliation, documented outreach,
agreed follow-up, and closure evidence using actual structured records.
Investigate gaps without assuming their cause or prescribing an intervention
from a rating target. Measure population outcomes separately against a baseline.

Support for general medication review:
[AHRQ MATCH](https://www.ahrq.gov/patient-safety/settings/hospital/match/appendix/app-7.html).
The proposed demo worklist is in `Medication_Adherence_Review_Workflow.md`.

This demo establishes no achieved Star Rating, quality bonus, reimbursement,
clinical improvement, or prevented readmission.
