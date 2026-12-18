# Submission audit

Checked against sections 4–8 of the original Prewise DOCX (SHA-256 `d5e85705f1bcbed29cdcfD7cdb59274e43bb813fc30f91ec587f86e676437836`, case-insensitive) and the candidate's additional brief. PASS describes an exercised capability. Model accuracy and statistically calibrated confidence are separate questions.

| Requirement | Status | Evidence and boundary |
|---|---|---|
| Two normalized sources | PASS | HTTP tests and the browser demo submit website and Instagram payloads. All three Instagram event kinds, missing values, bad phone/email and the request-size limit are exercised. |
| Structured LLM extraction, versions, repair | PASS | Two live llama.cpp prompt runs per cohort produced schema-validated records. Tests inject malformed JSON, bad HTTP envelopes, timeouts, unsupported facts and a refusal-class client error. The hosted adapter has an HTTP contract test. |
| Qualification quality | PARTIAL | Some labelled fields and routes are wrong even with the preferred prompt. Exact quotes prove provenance but cannot establish semantic entailment. See field denominators, actual predictions and counterexamples in the report. |
| CRM record, owner, history and score | PASS | Detail API and recording expose ID, sources, identifiers, current owner, timestamps, private conversations, qualification versions, decisions and activity. The audit test verifies the bounded model output and source hash in the private CRM. |
| Lifecycle enforced in code | PASS | Illegal transition rejection, opt-out absorption, handover closure, requalification and superseded work are covered by tests. Business states and technical job states are distinct. |
| Score every lead, reason, confidence, signals | PASS | Each evaluation scenario inspects its persisted final decision. Failure tests assert an explicitly provisional result and a human task. The rubric explains positive contributions, missing fields, confidence and caps. |
| Calibrated confidence | PARTIAL | Confidence measures evidence completeness, scope and repair. No statistically calibrated probability or conversion prediction is claimed. |
| Hot consultation on Teams or Meet | PASS | The recording and booking tests show offer, SELECT, CONFIRM, one simulated Google Meet booking, re-selection after contention and safe repeated confirmation. |
| Warm follow-up and Cold park/nurture | PASS | HTTP/worker tests and the recording show a scheduled personalized Warm message and a parked Cold enquiry. Parking is the chosen Cold policy. |
| Missing information and no reply | PASS | Controlled-clock tests show a clarifying reply updating the same lead and unanswered clarification expiring to conservative review. |
| Sensitive and low-confidence handover | PASS | Live safety cohort checks zero prohibited deliveries. Tests exercise immediate review, semantic opt-out, operator acceptance/resolution and retained commercial evidence after a complaint. Detection quality outside tested utterances remains uncertain. |
| Cross-channel de-duplication | PASS | Shared case-normalized email and international phone keys join source histories. The conflict fixture quarantines the event joining two existing people. Anonymous same-name fixtures stay separate. No system can resolve two unrelated identifiers from a name alone. |
| Idempotency and concurrency | PASS | Concurrent webhook/worker tests assert one event/job/decision/action. Replay checks compare persisted counts before and after retransmission. Changed content under an old key returns 409. |
| LLM timeouts, CRM and delivery failure recovery | PASS | Faults force rollback before acknowledgement, retry after decision failure, bounded repair, expired lease, post-receipt crash, terminal delivery error and successful operator replay. Persistent storage outage must recover before an error can be written. |
| Message cap and opt-out | PASS | Dispatch checks revision, suppression, active handover and receipt count under a lock. Tests cover scheduled suppression, cap exhaustion, stale failure replay and opt-out during inference. |
| Audit and responsible handling | PASS | Inbound data and validated/private model output persist with versions. Transition records carry actor, timestamp, reason and correlation. Operational logs allow only internal IDs and error classes. Local synthetic form identities are trusted for demo purposes. |
| Prompt-injection resistance and factual templates | PASS | Synthetic attacks in message text, long markup and company metadata cannot change the rubric, execute tools or create unauthorized delivery in the tested cases. Calendar messages reference simulated inventory. Warm personalization uses an approved service name. |
| No committed secrets, synthetic contacts | PASS | Generated token, local databases, downloaded weights and temp files are ignored. Fixture contacts use reserved example addresses and synthetic telephone numbers. Tracked paths and common credential patterns were checked. |
| Dataset size and required categories | PASS | 51 fixed scenarios cover all seven minima, mixed languages, conflict, multi-turn booking and repeat delivery checks. The initial 32 labels predate implementation. The later 18-case cohort was committed before its first model run. Labels await human adjudication. |
| Real comparison, metrics and failure analysis | PASS | Separate databases per cohort and variant. JSON contains per-scenario observations, model timings, tokens and outcomes. Markdown includes confusion matrices, P/R/F1, exact-field results, safety, identity and measured rule changes. Local compute costs beyond API charges are unknown. |
| Diagram, prompt pack and rubric | PASS | The documents map exercised event/worker/dispatch paths to code. Prompts and the canonical schema are versioned. The local wire representation is documented. |
| Mini PRD and reflection | PASS | Product metrics specify denominators. The reflection compares measured throughput proxies and classification trade-offs with the production work still needed. No revenue uplift is claimed. |
| Dashboard and 3–5 minute video | PASS | Actual browser interactions were recorded. The 4:08 MP4 contains H.264 video and AAC synthesized narration. The console reads stored records and measured reports. |
| README, reproducibility and CI | PASS | Native setup, a clean exported source tree, the TypeScript build, Compose migrations/API/worker and local pytest were exercised. Hosted results are available in the [offline workflow run history](https://github.com/reigen002/LeadFlow_AI/actions/workflows/offline.yml). |
| Individual explanation and AI disclosure | PARTIAL | Codex's contribution is documented. The candidate's personal review and validation fields intentionally await Panshul's own account. Interview notes include three questions at each milestone. |
| Meaningful commits | PASS | Local history separates planning/frozen labels, implementation, evaluation, console and documentation. |
| Public repository, video URL and application submission | PARTIAL | The [public repository](https://github.com/reigen002/LeadFlow_AI) includes the [4:08 demo recording](https://github.com/reigen002/LeadFlow_AI/blob/main/docs/leadflow-demo.mp4). Application submission remains pending. |

The candidate still needs to complete the personal validation disclosure and submit the links to Prewise.

## Verification record

- Windows Python 3.12 ran 49 tests in 10.20 seconds. A clean export installed from the offline dependency caches and ran the same 49 tests in 10.14 seconds.
- A disposable Linux container using the Compose image passed all 49 tests in 16.08 seconds. Both platforms emitted one upstream Starlette TestClient deprecation warning.
- The clean export completed TypeScript checking and the Vite production build. Its mock run produced the expected route for 33/33 core scenarios and 14/18 additional scenarios. These numbers characterize the fixture adapter only.
- Compose reported Alembic revision 002 at head, with the API and worker up. A browser smoke test verified delayed delivery, duplicate acknowledgement without a second message, the combined evaluation view, the review queue and console locking.
- Media inspection measured 248 seconds of 1280×850 H.264 video with an AAC audio stream. The recording used the deterministic adapter. The model comparison ran on the actual local Qwen weights.
