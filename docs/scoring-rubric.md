# Services scoring rubric, version 2

A services desk needs to distinguish an actual buying project from a casual enquiry. Evidence of fit and intent therefore supplies 56 of 100 available points. The extractor supplies claims. The score function computes the contributions.

A Hot decision also requires a fit label and a supported service in the message, extracted need or relevance evidence. Without that corroboration, version 2 caps the total at one point below Hot. This protects limited consultation capacity when unrelated buying signals look strong. The cap keeps unfamiliar services visible for review.

An inbound message establishes engagement. Contactability points require a usable return channel, and repeated enquiries add no engagement points.

| Dimension | Points | Evidence and treatment |
|---|---:|---|
| Service relevance | 32 | Known fit with an excerpt earns 32. Outside or unknown earns 0. Explicitly outside caps the total below Warm. |
| Purchase intent | 24 | Buying 24, exploring 14, unknown 0. Require a message excerpt. |
| Budget | 18 | Stated USD 5,000+ or INR 400,000+ earns 18. A different explicit budget earns 9. Missing earns 0. For stated ranges use the first amount as the working lower bound. |
| Timing | 12 | Soon or urgent earns 12, later earns 5, unknown earns 0. Require an excerpt. |
| Authority | 8 | Explicit decision authority earns 8. Known lack of authority and unknown both earn 0, but remain distinct in the record. |
| Contactability | 6 | Accepted email, international phone or Instagram sender identity earns 6. An anonymous website visit earns 0. |

**Hot ≥72, Warm ≥38, Cold <38.** Thresholds are configurable. Missing information supplies no positive evidence. It incurs no separate penalty. Explicit disinterest or an outside request caps the score. Mixed outside and service signals require review. A transient or unusable qualification can produce a provisional score of zero and a human-review task. Scores expose the component sum and any cap or override.

Confidence starts at 0.22 and adds 0.085 for each known dimension. Supported fit adds 0.19 and definite outside scope adds 0.46. A repaired answer subtracts 0.06. Cap confidence at 0.97. Provisional decisions use 0.15. Completeness and an evidence check are only heuristics. Neither measures the probability of a sale or verifies semantic entailment.

Opt-out and sensitive content take precedence over the tier. Confidence below 0.53, unavailable contact paths, conflicting identity and uncertain relevance go to review. An otherwise supported enquiry with unknown timing and no clear buying intent gets one clarification round. An unanswered question ends in conservative review. A service outside the supported outreach catalogue requires staff approval before a sales message. The budget floors and time weights are assumptions for a project-services desk, not market prices. A structured range/currency parser and outcome calibration are future work.
