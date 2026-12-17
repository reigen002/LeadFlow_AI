# Technical walkthrough notes

## First vertical slice — HTTP to CRM

Files: app/ingestion.py, app/crm.py, app/db.py, migrations/001.sql, app/api.py. Both typed payloads normalize into an event. A short write lock protects event lookup, identity resolution, message append and job creation. The API returns 202 after commit. The event digest covers normalized content. Contact details supplied by an unverified public form would need a stronger trust model in production.

Questions to rehearse:

1. Why does a retry use the source event key while a cross-channel match uses an identity key?
2. Which writes must commit together before the API acknowledges the webhook?
3. What happens if two concurrent requests carry the same email and different names?

## Business actions — qualification through booking

Files: app/qualification.py, app/local_schema.py, app/domain.py, app/calendar.py, app/workflow.py, prompts/. The model receives bounded source text and returns observations, then the deterministic rubric returns points and confidence. The policy may escalate a commercially promising lead. A booking uses an offered slot, explicit selection, confirmation and a uniqueness check. The development fixture and real model share scoring and persistence.

Questions to rehearse:

1. How could a verbatim evidence quote support the wrong conclusion, and where would that appear in the report?
2. How do you distinguish classification confidence from the probability of a sale?
3. What happens when another lead takes a slot between selection and confirmation?

## Reliability — recovery and authorization

Files: app/workflow.py, app/crm.py, app/api.py, tests/test_workflow.py. The initial suite passed 29 offline tests. A slow model call holds no write lock. A newer lead revision makes its result stale. Leases recover abandoned jobs. The outbox transaction rechecks consent and the cap. Crash injection after inserting a receipt verifies atomic rollback. A failed delivery can enter a queue and be replayed by an operator.

Questions to rehearse:

1. Why would a transactional outbox alone be insufficient for delivery to a real email provider?
2. If a prospect opts out during an LLM request, which two gates prevent later contact?
3. Why does a temporary provider timeout change a job instead of immediately closing the lead?

## Evaluation — interpreting the experiment

Files: evaluation/datasets/, evaluation/runner.py, evaluation/metrics.py, evaluation/compare.py and docs/evaluation-report.md. Freeze labels before comparing prompts. Isolate database state, keep model, schema and temperature fixed, process actual webhooks and inspect the effects. A repeated event adds no new vote. Compare the 41 ordinary leads across two cohorts separately from safety and identity scenarios.

Questions to rehearse:

1. How would including duplicates or six deterministic safety fallbacks distort accuracy?
2. If Hot recall increases and Hot precision drops, what additional operational metric would guide the threshold?
3. Which annotation, sample-size and local-model limitations prevent generalizing to real customers?

## Presentation — inspecting the console

Files: frontend/src/, Dockerfile, docker-compose.yml, docs/demo-script.md. Compose runs a single image with separate migrations, API and worker commands. The dashboard polls persisted backend records. The demo shows an invitation, a selected and booked slot, an approved follow-up, a parked lead and an accepted/resolved handover. The local recording uses synthesized narration. The candidate should rehearse the decisions in their own words.

Questions to rehearse:

1. What would need to change before exposing the simulated webhooks to the public internet?
2. How would you migrate the database-backed queue to PostgreSQL without changing the business rules?
3. Which pieces of evidence show that a customer was actually contacted rather than merely scheduled for contact?
