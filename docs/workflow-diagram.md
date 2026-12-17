# Lead processing flow

```mermaid
flowchart TD
  IG[Instagram DM / comment / lead form] --> A[Validate and normalize]
  W[Website form] --> A
  A --> I{Event key and digest}
  I -->|exact replay| ACK[Return original receipt]
  I -->|different content| ERR[HTTP 409]
  I -->|new| CRM[(Transactional SQLite CRM)]
  CRM --> G{Identity and safety}
  G -->|conflict or sensitive| H[Human review queue]
  G -->|opt out| O[Suppress automation]
  G -->|eligible| J[Leased job]
  J --> L[One structured qualification agent]
  L -->|invalid| R[Bounded repair or retry]
  R -->|exhausted| DL[Error queue and provisional score]
  DL --> H
  L -->|validated evidence| S[Deterministic score and separate policy]
  S -->|uncertain or sensitive| H
  S -->|missing timing| C[Clarification outbox]
  C -->|new reply| A
  C -->|timeout| S
  S -->|Hot| B[Offer / select / confirm simulated slot]
  S -->|Warm| F[Approved personalized follow-up]
  S -->|Cold| P[Park]
  B --> T[Transactional outbox]
  F --> T
  C --> T
  T --> D{Current revision, consent and cap}
  D -->|allowed| M[Idempotent simulated receipt and message]
  D -->|blocked| X[Suppress or review]
  M --> CRM
  T -->|delivery exhausted| DL
  DL -->|operator replay| J
```

Qualification and scoring history remain available for inspection. Explicit safety cases without usable prior evidence receive a provisional conservative decision at ingress. Delivery replay returns to its own outbox item.
