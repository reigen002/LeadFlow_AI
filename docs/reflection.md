# Reflection

The local model sometimes attached a plausible evidence quote to the wrong interpretation. The worker checked consent, service fit and available calendar slots before acting on that interpretation. The office-chair enquiry exposed a more subtle failure. It originally appeared Hot even though the catalogue check prevented an invitation. Requiring corroborated service fit before awarding Hot changed its final tier to Warm, with review as its route. The business label is Cold, so the remaining error stays visible in the report.

V2 correctly classified 37 of 41 ordinary leads and chose the labelled route in 41 of 51 scenarios. The noisy mobile-app buyer received Warm and went to review. Short enquiries and partial evidence make blanket automation a poor substitute for a staffed queue. The labels are synthetic and await independent human review. A single opt-out scenario in the benchmark needs support from the separate concurrency and stale-action tests.

On this CPU, V2 end-to-end latency was 9.2 seconds at p50 and 15.9 seconds at p95. The run used 29,395 input tokens and 7,977 generated tokens with zero metered API fees. Hardware and electricity were not priced. Timing includes local machine contention. Durable asynchronous ingestion keeps this inference delay out of the acknowledgement path.

The next experiment should independently label a larger multilingual cohort, calibrate confidence against operator outcomes and measure whether the review queue can absorb false positives. A real pilot also needs verified channel identities, a consent retention policy and provider-side reconciliation before delivery.
