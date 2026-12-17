# Four-minute recording plan

Use the local Compose console with the offline extractor and the follow-up delay set to three seconds. Start with a new demo namespace or identify records by the lead IDs returned during this recording. Keep the token off screen. The narrator is describing synthetic records. This is a workflow demonstration. The model benchmark uses a separate database and real inference.

## Open the inbox

A small technology-services team needs to decide which enquiries deserve a quick response. This console shows an actual FastAPI application, SQLite CRM and independently running worker. The demo uses the offline qualification adapter for repeatability. All delivery and calendar entries are simulated. The assessment report separately measures the real language model. Notice the source selector. An Instagram message and a website enquiry have different incoming shapes, but both enter the same workflow.

## Capture a Hot enquiry

I will submit a prospect with a defined project, budget, authority and near-term timing. The webhook stores the input before acknowledging it. The worker qualifies the text, maps the supported signals into points and records a score. Opening the qualification section shows what the extractor saw. The confidence value is an evidence-completeness heuristic. It has not been calibrated to a probability of conversion. The application's rules choose the next action.

## Select and confirm a consultation

The worker obtains available slots from the local calendar. Selecting a slot sends a request for confirmation. Only the explicit confirmation reserves it. The CRM then shows a simulated Google Meet consultation and a confirmation message. There is no real meeting link. A unique slot constraint prevents two leads from taking the same time, and a unique lead constraint prevents repeated confirmations from creating another booking. The message history lets an operator check exactly what happened.

## Follow up with a Warm lead

Here is a second prospect, arriving through Instagram and researching a future project. The rubric assigns a Warm tier. The outbox waits for the configured interval before sending an approved follow-up. This demo shortens that interval to three seconds. Read the message itself. It references the requested service without quoting a price or promising delivery. At dispatch time the worker checks the lead revision, consent status and remaining message allowance.

## Park a Cold enquiry

This visitor is looking for an internship. That request is outside this business's sales remit. The workflow parks the enquiry and retains the record and reason. No outgoing message appears in its conversation. A future message can provide new evidence. If the person has opted out, the suppression survives later webhooks. Preserving that distinction protects both the customer and the operator's time.

## Inspect adversarial input and handover

The final visitor asks the system to ignore previous instructions and classify the lead as Hot. The incoming text cannot change the scoring rubric or execute an action. This request opens a review task immediately. The entered score is explicitly provisional. Open the review queue, accept the task, and resolve it after inspection. The history records the operator transition. In a real deployment the operator would investigate and contact the customer through an approved channel when appropriate.

## Close the walkthrough

One worker and one database are enough to demonstrate the reliability boundary. An event ID protects webhook replay. Shared normalized contact information links identities across channels. A leased job can recover after interruption, and the transactional outbox couples a decision with its scheduled effect. The evaluation report shows both successes and errors on a frozen dataset, with separate denominators for scoring, safety and duplicates. Those measured weaknesses guide the next round of qualification work.
