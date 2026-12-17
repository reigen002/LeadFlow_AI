# ADR 001 — Use a file-backed SQLite CRM

Accepted for the take-home assessment. The brief prefers Supabase and explicitly permits SQLite. The evaluator needs a reproducible workflow, concurrent replay checks and an auditable CRM without provisioning a cloud project. A shared SQLite file with foreign keys, unique keys and short serialized writes meets those needs. Alembic pins the schema and Compose shares one local volume.

A single writer limits throughput. Hosted PostgreSQL could serve more workers and provide managed backups and row-level access controls. Moving would require a migration of the locking strategy, SQLite-specific SQL and the queue claim query, plus load and crash tests. No PostgreSQL compatibility claim is made.
