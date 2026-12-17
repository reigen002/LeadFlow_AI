# Qualification prompt pack

The canonical output schema is in `prompts/qualification-1.schema.json`, generated from Pydantic. Each free-text fact is a verbatim excerpt or null. Semantic enums represent uncertainty explicitly. Known claims require an evidence excerpt found in the source. Questions are bounded to two. Only approved templates can reach a prospect.

V1 asks for direct extraction. V2 asks the model to inspect safety, locate evidence, handle uncertainty and abstain. V2 includes an out-of-dataset development example. Both run with the same semantic fields, guardrails and rubric. An invalid result triggers one repair request. A second invalid result produces an error and a provisional decision. A deterministic high-risk match bypasses extraction entirely.

The local wire grammar in `app/local_schema.py` binds each semantic label to a source sentence. It restricts budget and contact values to recognized surface forms. Short conversations use observed spans for the remaining literal fields. Longer conversations use substring validation after decoding. Unknown-category excerpts are discarded. The adapter maps wire output back to the same canonical Pydantic schema. The native hosted adapter requests that schema directly. Numeric ranges, relative dates and code switching remain potential error sources.

The prompt is system text and conversation observations occupy the user role. Context never supplies tools, credentials or state transitions. Input metadata and content can contain deceptive claims. Exact substring checks reject invented quotations, but a model can still misinterpret a genuine sentence. Stable templates and a separate deterministic policy limit what that error can authorize.
