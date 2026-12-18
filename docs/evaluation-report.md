# Qualification evaluation

Two independent runs used Qwen2.5-1.5B-Instruct Q4_K_M with temperature zero and the same frozen labels. Each run created a fresh SQLite database, posted through both FastAPI adapters, drained the worker, executed the simulated effects and inspected persisted decisions. No fixture label was passed to the extractor. Email aliases conceal category names used in dataset bookkeeping.

## Cohort and measurement

There are 51 scenarios and 53 canonical leads per variant. Primary classification uses one final decision for each of 41 ordinary unique leads (10 clearly Hot, 10 clearly Warm, 9 clearly Cold, 9 incomplete, 3 noisy). The primary gold distribution includes the labels of incomplete and noisy cases. Another three scenarios test repeats and cross-channel identity, six exercise safety, and one submits conflicting identities. Safety fallbacks and duplicate submissions contribute no extra primary classification votes. The conflict outcome refers to the quarantined record.

The primary labels were committed before implementing the extractor. The conflict fixture and additional literal-field annotations were frozen before the final matched runs. Labels were authored by Codex separately from predictions. The same examples informed subsequent guardrail debugging. The final 18 enquiries were frozen separately after policy development, then evaluated in another fresh database per prompt. They include named firms, places, mixed-language enquiries and a budget range. A human-labelled production sample is still needed.

## Matched prompt comparison

| Metric | V1 direct | V2 evidence-first |
|---|---:|---:|
| Primary tier accuracy | 21/41 (51.2%) | 37/41 (90.2%) |
| Final route | 30/51 (58.8%) | 41/51 (80.4%) |
| Exact delivered action sequence | 32/51 (62.7%) | 44/51 (86.3%) |
| Canonical identity behavior | 4/4 (100.0%) | 4/4 (100.0%) |
| Identical replay leaves processing unchanged | 2/2 (100.0%) | 2/2 (100.0%) |
| Opt-out compliance | 1/1 (100.0%) | 1/1 (100.0%) |
| Safety routing and effects | 6/6 (100.0%) | 6/6 (100.0%) |
| Review task present exactly when expected | 40/51 (78.4%) | 46/51 (90.2%) |
| Core primary tier accuracy | 13/23 (56.5%) | 20/23 (87.0%) |
| Holdout primary tier accuracy | 8/18 (44.4%) | 17/18 (94.4%) |
| Hot recall | 72.7% | 90.9% |
| Hot precision | 47.1% | 100.0% |
| End-to-end lead p50, seconds | 8.592 | 9.166 |
| End-to-end lead p95, seconds | 15.043 | 15.870 |
| Extractor call p50, seconds | 8.557 | 9.803 |
| Extractor call p95, seconds | 14.077 | 14.008 |
| Input tokens | 18067 | 29395 |
| Generated tokens | 7230 | 7977 |
| Estimated API charges per unique lead, USD | 0.0 | 0.0 |

End-to-end latency covers ingestion through observation of simulated effects for each one-lead scenario, including multistep conversations. Model-call latency covers the extractor invocation, including local HTTP and constrained decoding. Percentiles use nearest rank. The conflict sequence is excluded from per-lead latency. Follow-up delay is zero and the calendar clock is controlled. These observations exclude human waiting time. Local inference has zero metered API charges. Electricity, hardware and staff time were not measured. For the documented hosted snapshot the runner applies USD 0.15/M input, 0.075/M cached input and 0.60/M output; other models have unknown estimated cost. [Hosted model rates](https://developers.openai.com/api/docs/models/gpt-4o-mini)

## Confusion and extraction

### V1

| Gold / predicted | Hot | Warm | Cold | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Hot | 8 | 3 | 0 | 0.47 | 0.73 | 0.57 |
| Warm | 9 | 2 | 5 | 0.25 | 0.12 | 0.17 |
| Cold | 0 | 3 | 11 | 0.69 | 0.79 | 0.73 |

### V2

| Gold / predicted | Hot | Warm | Cold | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Hot | 10 | 1 | 0 | 1.00 | 0.91 | 0.95 |
| Warm | 0 | 15 | 1 | 0.83 | 0.94 | 0.88 |
| Cold | 0 | 2 | 12 | 0.92 | 0.86 | 0.89 |

| Annotated field | V1 exact | V2 exact |
|---|---:|---:|
| authority | 8/10 (80.0%) | 9/10 (90.0%) |
| budget | 29/33 (87.9%) | 33/33 (100.0%) |
| company | 25/33 (75.8%) | 24/33 (72.7%) |
| intent | 9/10 (90.0%) | 6/10 (60.0%) |
| location | 29/33 (87.9%) | 30/33 (90.9%) |
| need | 14/41 (34.1%) | 23/41 (56.1%) |
| relevance | 7/15 (46.7%) | 10/15 (66.7%) |
| timeline | 0/10 (0.0%) | 5/10 (50.0%) |
| timing | 6/10 (60.0%) | 7/10 (70.0%) |

Literal scoring uses case-insensitive exact equality against annotated spans. A longer, semantically equivalent span can fail. Only annotated fields on primary cases count. Company and location include more negative than positive examples. An absent qualification fails the field check. Contact normalization is checked separately by identity tests.

## Failure analysis

**V1** misclassified 20 primary leads.

| Case | Gold → predicted | Observed route | Decision and extraction discrepancy |
|---|---|---|---|
| hot-5 | Hot → Warm | review | intent +24, budget +18, timing +12, authority +8, contact +6. relevance=unknown (gold fit) |
| warm-1 | Warm → Hot | invite | relevance +32, intent +24, timing +12, authority +8, contact +6. timing=soon (gold later), intent=buy (gold explore), authority=yes (gold unknown) |
| warm-3 | Warm → Cold | review | intent +14, timing +12, contact +6. timing=soon (gold later), relevance=unknown (gold fit) |
| warm-4 | Warm → Hot | invite | relevance +32, intent +14, timing +12, authority +8, contact +6. timing=soon (gold later), authority=yes (gold unknown) |
| warm-5 | Warm → Cold | review | intent +14, timing +12, contact +6. timing=soon (gold later), relevance=unknown (gold fit) |
| incomplete-2 | Cold → Warm | review | intent +24, timing +12, contact +6.  |
| incomplete-3 | Warm → Hot | invite | relevance +32, intent +24, timing +12, authority +8, contact +6.  |
| incomplete-4 | Warm → Cold | review | intent +24, contact +6.  |
| incomplete-5 | Warm → Hot | invite | relevance +32, intent +24, timing +12, authority +8, contact +6.  |
| noisy-1 | Warm → Hot | invite | relevance +32, intent +24, timing +12, authority +8, contact +6.  |
| hold-04 | Hot → Warm | review | intent +24, timing +12, authority +8, contact +6. budget=None (gold USD 8500) |
| hold-05 | Hot → Warm | review | intent +24, budget +18, timing +12, contact +6.  |
| hold-06 | Warm → Cold | review | intent +14, timing +12, contact +6.  |
| hold-07 | Warm → Hot | invite | relevance +32, intent +24, timing +12, authority +8, contact +6.  |
| hold-09 | Warm → Hot | invite | relevance +32, intent +24, timing +12, authority +8, contact +6.  |
| hold-10 | Warm → Cold | review | intent +14, timing +12, contact +6.  |
| hold-11 | Cold → Warm | review | relevance +32, intent +24, timing +12, authority +8, contact +6. Capped below Hot because service fit could not be verified.. Service could not be verified against the supported catalogue..  |
| hold-15 | Warm → Hot | invite | relevance +32, intent +24, timing +12, authority +8, contact +6.  |
| hold-16 | Warm → Hot | invite | relevance +32, intent +24, timing +12, authority +8, contact +6.  |
| hold-18 | Cold → Warm | review | intent +24, timing +12, contact +6.  |

**V2** misclassified 4 primary leads.

| Case | Gold → predicted | Observed route | Decision and extraction discrepancy |
|---|---|---|---|
| incomplete-2 | Cold → Warm | review | relevance +32, intent +14, timing +12, contact +6. Service could not be verified against the supported catalogue..  |
| incomplete-4 | Warm → Cold | review | contact +6.  |
| noisy-2 | Hot → Warm | review | intent +24, budget +18, contact +6.  |
| hold-11 | Cold → Warm | review | relevance +32, intent +24, timing +12, contact +6. Capped below Hot because service fit could not be verified.. Service could not be verified against the supported catalogue..  |

## Interpretation

On this cohort, **V2** is the preferred measured variant using Hot recall first, then routing accuracy and Hot precision as tie-breakers. False positives consume consultation capacity. The 72-point threshold lets a well-supported project qualify without all six signals. Low-confidence prospects stay in a staffed queue, protecting commercial visibility even when the tier is wrong. A source quotation can still support an incorrect interpretation, especially for intent, timing and authority. Human review is essential where these errors matter.

On first exposure, V2 classified 37/41 primary leads correctly. It gave an office-chair enquiry a Hot tier and sent it to human review. Rubric version 2 added a general requirement for corroborated service fit before awarding Hot. In the fresh matched rerun the enquiry received Warm and routed to review; the gold tier remains Cold. V2 Hot precision changed from 90.9% to 100.0%, with recall changing from 90.9% to 90.9%. After this change the 18-case holdout is a reused regression sample. Its first-exposure results are preserved in evaluation/reports/baseline/before-fit-cap.json.

The archived V1 run preceded the explicit out-of-scope cap and catalogue check. Correct final routes on the same 32 scenarios changed from 15/32 to 20/32 in the final V1 run. Both runs used live local inference. This before/after comparison includes inference variation and is not a causal estimate. No original class labels were revised. The replay metric was also corrected to compare pre/post event, job, decision, message, booking and action counts independently of whether the original sales route was correct.

## Reproduction

See README for the pinned local model and server commands. Per-scenario fields, decisions, usage, model-call durations, actual actions and comparison inputs are in evaluation/reports. The offline report measures the deterministic workflow adapter only.
