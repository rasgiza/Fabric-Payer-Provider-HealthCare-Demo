# Medication Adherence Review: Human-Reviewed Demo Workflow

**Document ID:** DEMO-ADHERENCE-WORKFLOW-001
**Version:** 2026.1
**Content reviewed:** 2026-11-28
**Status:** Synthetic demonstration reference; not approved clinical policy
**Maintenance owner:** Repository maintainers
**Clinical approval:** Not obtained; hospital pharmacy and care-management approval required
**Applicability:** Care-team review of recorded coverage concerns

## 1. Entry and applicability

Begin with identity-verified patient evidence, its source and freshness, relevant
medication-level coverage values, and the retrieved guidance passage. A flag
proposes a review; it does not diagnose non-ingestion, establish urgency, or
authorize action. Verify active therapy, fill/supply details, observation
boundaries, and whether the returned rows are flagged-only or complete.

Source: [AHRQ MATCH, Medication Reconciliation Appendix](https://www.ahrq.gov/patient-safety/settings/hospital/match/appendix/app-7.html),
accurate medication history and discrepancy resolution.

## 2. Review worklist and accountable handoff

This is a proposed demo workflow, not an AHRQ-mandated state machine:

| State | Evidence needed | Human control |
|-------|-----------------|---------------|
| proposed | Recorded concern and applicability questions | No assigned owner or completed action implied |
| review_accepted | Identified role accepts review, with timestamp | Verify assignment in the care-management system |
| outreach_recorded | Documented patient/caregiver contact and timestamp | Record answers, including unknowns or declined discussion |
| follow_up | Agreed action recorded by the accepting team | Check preferences, clinical authorization, and local resources |
| closed | Reviewer documents disposition and supporting evidence | Unresolved items remain visible; closure is not an improved PDC |

An unsuccessful call is an attempt, not completed outreach. Missing workflow
records mean "not available from connected sources," not "no care occurred."
Use local escalation and contact procedures for documented symptoms or concerns;
this demo defines no autonomous urgency rule or universal follow-up deadline.

## 3. Medication review, barriers, and understanding

The reviewer compares current lists and refill history, records discrepancies,
and asks what the patient actually takes and whether medicines were obtained.
Ask about access, concerns, and understanding without assigning a presumed cause.
Use accessible language, a qualified interpreter when appropriate, and caregiver
involvement consistent with authorization.

For a verified post-discharge case, AHRQ RED describes checking the discharge
medication list, reviewing medicine use, and using teach-back. Its
transition-specific timing does not apply automatically to a historical PDC flag.

Sources: [AHRQ MATCH](https://www.ahrq.gov/patient-safety/settings/hospital/match/appendix/app-7.html);
[AHRQ RED, Follow-up Phone Call](https://www.ahrq.gov/patient-safety/settings/hospital/red/toolkit/redtool5.html).

## 4. Agreed action and closure evidence

The accepting reviewer records the pharmacist/prescriber coordination or support
actually agreed upon, authorization where needed, and the patient discussion.
Do not convert a suggestion into a referral, changed medicine, named-provider
assignment, or program enrollment.

Record a disposition such as discrepancy resolved, further clinical review
needed, patient declined, or contact unsuccessful with a next step. Closure
requires reviewer evidence; an AI summary, sent message, or generated task alone
is not proof of completion.

Source: [AHRQ RED, Follow-up Documentation](https://www.ahrq.gov/patient-safety/settings/hospital/red/toolkit/postdischarge-doc.html),
documented problems, actions, and responsibility. The general handoff design is
also consistent with [CMS MTM](https://www.cms.gov/medicare/coverage/prescription-drug-coverage-contracting/medication-therapy-management),
coordination with pharmacists, physicians, and care management.

## 5. Foundry response contract

Return recorded findings, guidance-supported review options, and information to
confirm. Each option needs a retrieved passage and actual document link.
When structured workflow records are connected, report origin, state, accepted
role, documented action, and open items. Distinguish proposed from completed.

Synthetic extension rows are demonstration facts only. Do not use a document or
unlinked hypothetical case as evidence about Nancy White. Her sample worklist
entry proposes a review; it supplies no verified owner, barriers, outreach,
discharge, intervention, or clinical outcome.

## 6. Evaluation and production boundary

Measure review time, reconciliation completeness, accepted ownership, documented
outreach, follow-up closure, and unresolved cases with defined denominators and
timestamps. Audit evidence/citation correctness and unsupported claims.

Evaluate clinical outcomes separately in an appropriate population against a
baseline; workflow completion does not prove reduced readmissions or harm.
MARQUIS2 supports structured medication-reconciliation quality improvement, not
AI-only outcome attribution: [MARQUIS2](https://qualitysafety.bmj.com/content/31/4/278).

Production requires clinically approved and versioned local policies,
permission-trimmed data and retrieval, validated calculations, patient identity
checks, approved EHR/care-management integration, audit trails, and human approval.
This repository supplies no autonomous task-writing or patient-contact service.
