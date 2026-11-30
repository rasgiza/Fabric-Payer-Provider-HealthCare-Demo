# Medication Therapy Management: Demo Review Guidance

**Document ID:** DEMO-MTM-001
**Version:** 2026.2
**Content reviewed:** 2026-11-28
**Status:** Synthetic demonstration reference; not approved clinical policy
**Maintenance owner:** Repository maintainers
**Clinical approval:** Not obtained; local pharmacy and clinical review required
**Applicability:** Qualified care teams reviewing recorded medication concerns

## 1. Purpose and limits

This reference supports a human-reviewed medication investigation. It does not
authorize treatment, assign a provider, establish urgency, enroll a patient in a
program, or determine reimbursement. Lakeside is a fictional demonstration
organization, not an approving hospital.

A recorded coverage flag is a reason to investigate, not proof that a patient
missed doses or that a particular intervention is indicated. Verify identity,
data freshness, active medication status, fill history, and the calculation's
observation period before determining applicability.

## 2. Medication reconciliation and review

AHRQ MATCH describes obtaining a medication history from the patient and, as
needed, caregivers, pharmacies, prior records, and clinicians; comparing lists;
resolving unintended discrepancies with the responsible clinician; and
communicating the reconciled list.

For care-team review:
- Compare available prescription, OTC, supplement, and patient-reported lists.
- Confirm what is current, discontinued, changed, or supplied elsewhere.
- Review refill/supply information rather than treating coverage as ingestion.
- Record discrepancies, their resolution, and unresolved questions.

Support: [AHRQ MATCH, Medication Reconciliation Appendix](https://www.ahrq.gov/patient-safety/settings/hospital/match/appendix/app-7.html).
The MARQUIS2 implementation study supports structured medication-reconciliation
quality improvement; it is not evidence that this AI demo prevented harm:
[MARQUIS2 study](https://qualitysafety.bmj.com/content/31/4/278).

## 3. Patient conversation and understanding

Ask, do not infer, whether the patient obtained the medicines, understands their
use, has concerns or possible side effects, or needs assistance with access.
Record the patient's answers and relevant caregiver involvement. Potential cost,
transportation, complexity, or understanding problems remain unconfirmed until
documented; neighborhood SDOH data do not establish an individual barrier.

AHRQ Project RED describes medicine review and teach-back during post-discharge
follow-up. Apply that transition-specific guidance only when a qualifying
discharge and the patient's actual care plan are available.

Support: [AHRQ RED, Follow-up Phone Call](https://www.ahrq.gov/patient-safety/settings/hospital/red/toolkit/redtool5.html),
medicine check and teach-back.

## 4. Pharmacist and prescriber coordination

After confirming the responsible team, consider pharmacist review and
communication with the verified prescriber or treating clinician. Discuss
support options against the patient's documented needs, preferences, and local
resources. Medication changes require qualified clinical assessment and
authorization; the agent must not recommend automatic substitutions, dose
changes, deprescribing, or drug-class-based specialty assignments.

Document the agreed action, accepting role, completion evidence, and unresolved
items. A proposed handoff is not an accepted assignment or completed service.

Support: [AHRQ MATCH, Medication Reconciliation Appendix](https://www.ahrq.gov/patient-safety/settings/hospital/match/appendix/app-7.html),
discrepancy resolution and communication;
[CMS Medication Therapy Management](https://www.cms.gov/medicare/coverage/prescription-drug-coverage-contracting/medication-therapy-management),
pharmacist/physician cooperation and care-management coordination.

## 5. Program applicability and human approval

General medication review is not synonymous with Medicare Part D MTM enrollment.
CMS Part D MTM programs have defined requirements and sponsor-approved designs.
Check the applicable program year, eligibility, benefits, consent, service
requirements, and local approval separately. Low PDC, a medication count, or a
medication class alone does not establish MTM, CCM, PCM, or TCM eligibility.

This reference supplies no automatic deadline, enrollment trigger, billing code,
specialty referral, or claim of improved Star Ratings or avoided readmissions.
Use the current official specifications and qualified local reviewers for those
decisions.

## 6. Closed-loop documentation

Follow `Medication_Adherence_Review_Workflow.md` for the demo worklist contract:
proposed review, accepted ownership, documented outreach, agreed follow-up, and
review closure with evidence. Closure means the review was documented, not that
adherence improved or an adverse outcome was prevented.
