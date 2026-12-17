# Architecture and failure boundaries

One deployable Python codebase exposes HTTP ingress and operator reads. A second process runs its worker loop. A submitted lead has a business lifecycle. A job has an independent technical lifecycle. This separation lets the operator inspect a prior decision while a later provider call is retrying.

## Transaction boundaries

1. A source adapter normalizes validated fields. Under BEGIN IMMEDIATE, ingress checks the event digest, resolves identity, increments a lead revision and appends the event, inbound message and job. Explicit safety requests update suppression or create review within that same transaction. A successful 202 follows commit.
2. Workers claim due work under a short write transaction. Each claim increments attempts, issues a random lease and expires after 180 seconds. The snapshot includes durable conversation context. No database transaction stays open during model inference.
3. A second transaction checks the lease and current lead revision, records validated qualification and the score, and transitions through QUALIFYING and SCORED. A unique lead/revision/action key protects the outbox. Phase transitions are recorded at commit. QUALIFYING in history describes the processed step. A running job indicates live model work.
4. The dispatcher checks version, consent, handover, closed state and lifetime message count inside a serialized transaction. It creates a unique simulated delivery receipt, appends the outbound message and marks the action sent. Clarification delivery starts the expiry timer. A Warm lead reaches FOLLOW_UP_SENT after successful delivery.
5. Booking selection validates an offered slot. Confirmation rechecks availability and writes a unique simulated booking. Only one lead can hold a slot. A later repeated confirmation preserves the booking. A missing or taken slot yields fresh availability or a review task.

## Recovery

The worker schedules transient failures with bounded exponential backoff and jitter. Claims are limited to three processing attempts. One schema repair is allowed for each extraction attempt. Refusals, permanent HTTP client errors and persistent schema failures go to the error queue and human review. SQLite busy writes retry three times. A failed ingestion never receives success. Database unavailability can prevent recording an error until storage recovers.

A crash after claim leaves a recoverable lease. A crash during a simulated receipt transaction rolls back the receipt, message and sent flag together. Remote delivery has a different boundary. A provider can accept a message while the local caller times out. A stable provider idempotency key, receipt reconciliation or a human decision is required before retrying ambiguous remote delivery.

Operators can accept and resolve a handover. Replay verifies the failed item's current revision and active failure handover. It resets attempts and records operator transitions. New evidence or an opt-out invalidates stale work. Job and outbox lists retain superseded and suppressed items for inspection.

## Components and trade-offs

SQLAlchemy manages connections and transactions. Small parameterized SQLite queries expose the locking, constraints and queue predicates directly. Alembic owns schema creation. The scoring and routing functions accept validated values and contain no database or HTTP calls. A single extraction agent returns observations. Additional agents would add calls and coordination without independent permissions or distinct business responsibilities. The local worker's polling interval trades light database traffic for a bounded idle delay.

The model sees text, has no tools and cannot reserve slots, change states, send messages or mutate identity. The real local adapter uses a constrained source-span grammar. Literal support does not guarantee that a quote entails the model's interpretation. The evaluation measures this distinction.
