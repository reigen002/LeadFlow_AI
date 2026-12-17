# Inbound qualification for a small technology-services desk

## Users and business outcome

A sales coordinator covers Instagram and the website during business hours. An account owner has limited consultation capacity. A prospect should receive a relevant response promptly while staff retain control of complaints, uncertain matches and sensitive conversations. Slow manual copying can let promising enquiries go unanswered. The intended outcome is faster, more consistent handling. Actual sales or conversion lift has not been measured.

## Experience and boundaries

Capture each enquiry once. Show the coordinator the lead, source, conversation, verified evidence, score and reason in one inbox. Where a common contact key links submissions, preserve both channels. Ask at most two clarifying questions in one round. Offer a real selection from the simulated slot inventory to a qualified Hot lead. Send one approved Warm follow-up, or park an outside request. Make it easy to stop messages and to inspect failed work.

Low confidence deserves a staff decision because a terse message can still represent a valuable project. Legal complaints, abuse, disputed identity and requests for a human enter an assigned review queue. The operator accepts a task, inspects its context and records resolution. The model cannot authorize pricing, promises, identity merges, consent changes or calendar writes. Repeated automation can erode trust, so the dispatcher enforces a lifetime cap and rechecks consent on every delivery.

## Product metrics to instrument

| Metric | Numerator and denominator |
|---|---|
| Speed to lead | Distribution of first response time minus first accepted event time among contact-eligible leads receiving a response. Report unanswered eligible leads separately. |
| Hot capture rate | Human-labelled Hot unique leads classified Hot / all human-labelled Hot unique leads. |
| False-negative Hot rate | Human-labelled Hot unique leads classified Warm or Cold / all human-labelled Hot leads. |
| Consultation conversion | Distinct invited leads with confirmed bookings / distinct invited leads within the observation window. |
| Handover acceptance | Tasks accepted or resolved / tasks created in a defined cohort. |
| Duplicate-lead rate | Audited duplicate canonical records / audited lead records. Replayed webhooks are a different denominator. |
| Automated message failure | Terminally failed outbound actions / attempted distinct outbound actions. Track policy suppression separately. |
| Opt-out compliance | Opted-out leads with zero subsequent automated deliveries / all opted-out leads observed. |

Start with synthetic tests and support review of every route. A production pilot needs consent and verified identities, a retention policy, role-based access, real provider reconciliation and a larger multilingual sample. Measure false positives as well as recall before changing thresholds. Keep calibration data separate from the final evaluation cohort.
