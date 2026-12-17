# Implementation plan

Prewise · AI Engineer (AI Workflows) · Panshul Pratik Sarma

Read the supplied DOCX in full on December 17. Its timeline is 48 hours from receipt. Use the candidate's December 18 EOD target. Submission requires a public repo and a recorded 3–5 minute video. Publication and upload require candidate approval. SQLite, webhook simulation, simulated delivery and stack choice are explicitly accepted.

| Assignment and points | Boundary | Acceptance evidence |
|---|---|---|
| Workflow design (15) | Typed source adapters → durable event → single qualification worker → versioned decision → outbox | Run both webhooks through the normal HTTP entry point |
| Qualification and scoring (20) | Schema, grounded semantic extraction, missing info, bounded clarification, pure weighted scoring | Evidence checks, timeout, conservative provisional decisions, score breakdown |
| Evaluation (20) | Freeze independently specified outcomes before coding extractor, isolate each variant | 30+ synthetic scenarios, unique-lead confusion matrix, extraction, routing, side effects, actual tokens and latency |
| CRM and reliability (15) | SQLite, migrations, identifiers, revisions, leases, transactional outbox | Concurrent replay, recovery, booking and delivery idempotency |
| Guardrails (10) | Semantic and deterministic suppression, template allowlist, operator auth | Adversarial, opt-out, sensitive input, stale jobs and message caps |
| Product (10) | Operator inbox, review ownership, PRD | Measurable denominators, clear human responsibility |
| Code, docs, demo (10) | Compose, CI, prompts, rubric, walkthrough | Local demo, four routes, verified commands, final audit |

## Design and milestones

1. Establish SQLite schema, adapters, single extraction interface, score, route and simulated receipt. Commit the golden labels before running experiments.
2. Add clarification replies and expiry, slot selection and confirmation, review acceptance/resolution and activity history.
3. Serialize short SQLite write transactions. Record inbound event and job together. Release connection for LLM. Gate commit on lease and lead revision, then gate delivery on revision, suppression and cap. Inject failures at commit and delivery.
4. Run offline end-to-end benchmark. Run matched live prompts only with configured model, key and spend approval.
5. Build the operations console, documentation, Compose and CI, then audit against sections 4–6 of the assignment.

## Invariants

One row per (source,event ID). Different payload under the same key is a conflict. One owner per normalized identity. Preserve each inbound source. Keep ambiguous contacts separate for review. A name cannot bind identities. A lead without a shared identifier can fragment. Use an immutable decision per processing step and a unique action key. Bookings enforce uniqueness per slot and per lead. Jobs own failures separately from lifecycle. NEW enters QUALIFYING and SCORED before routing. New information may requalify, opt-out is absorbing, and handover requires operator resolution. See the implemented state table and tests for the exact graph.

SQLite's single writer simplifies races at assessment scale. The simulated provider can commit a receipt in the same database. Remote providers need idempotency or reconciliation. Key risks are uncalibrated confidence, ambiguous identity, paid-model access, and short evaluation samples. See docs/audit.md for verified scope.
