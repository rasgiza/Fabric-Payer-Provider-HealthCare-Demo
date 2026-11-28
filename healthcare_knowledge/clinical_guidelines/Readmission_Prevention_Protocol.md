# Readmission Prevention: Demo Transition-of-Care Review

**Document ID:** DEMO-TRANSITIONS-001
**Version:** 2026.2
**Content reviewed:** 2026-11-28
**Status:** Synthetic demonstration reference; not approved clinical policy
**Maintenance owner:** Repository maintainers
**Clinical approval:** Not obtained; local discharge and care-management review required
**Applicability:** Verified transitions from hospital to community care

## 1. Establish the actual transition

Confirm the recorded encounter, discharge date, destination, current discharge
plan, medicines, pending results, and receiving care team. Historical PDC,
medication classes, and a limited provider list do not establish a discharge,
diagnosis, acute risk, or lack of follow-up.

The demo's risk categories are recorded synthetic analytics outputs, not
validated LACE/HOSPITAL scores or clinical predictions. Do not construct a
patient risk score or infer urgency from this document.

## 2. Review the discharge plan

AHRQ Project RED describes reconciling medicines, planning how to obtain them,
arranging follow-up, communicating the plan, and patient education. A qualified
team determines which elements apply and validates the actual care plan.

Support: [AHRQ RED, Overview](https://www.ahrq.gov/patient-safety/settings/hospital/red/toolkit/redtool1.html).

## 3. Follow-up conversation

For a verified post-discharge case, review the medication list and whether
medicines were obtained, understanding of use, concerns, appointments, and
unresolved discharge-plan questions. Use teach-back and document answers.

AHRQ RED describes a clinical-staff follow-up call 2-3 days after discharge.
That is a transition-program recommendation, not a deadline derived from a
historical medication flag and not a substitute for local policy or separate
CMS billing requirements. Actual symptoms and concerns require the approved
clinical escalation pathway, not an autonomous AI assessment.

Support: [AHRQ RED, Follow-up Phone Call](https://www.ahrq.gov/patient-safety/settings/hospital/red/toolkit/redtool5.html).

## 4. Accountable follow-up and unresolved items

Confirm which role accepts a handoff; record the actual conversation, agreed
action, disposition, and open issues. A generated summary or task is not proof
of contact or completion. Neighborhood SDOH data do not prove individual
transportation, affordability, or home-support problems.

Support: [AHRQ RED, Follow-up Documentation](https://www.ahrq.gov/patient-safety/settings/hospital/red/toolkit/postdischarge-doc.html).
Use `Medication_Adherence_Review_Workflow.md` for the explicitly proposed demo
worklist states; use approved local clinical processes in production.

## 5. Outcomes and program boundaries

Report readmissions only from applicable recorded encounters with a defined
population and observation window. Do not claim this demo prevented a
readmission, saved a fixed amount, achieved a percentage reduction, or caused a
quality-rating change.

Care-transition review is not automatically TCM enrollment, a specialist
referral, home-health eligibility, or a billable service. Check current program
requirements and clinical authorization separately. No universal condition-
based specialty, medication change, or readmission-risk multiplier is supplied
by this reference.
