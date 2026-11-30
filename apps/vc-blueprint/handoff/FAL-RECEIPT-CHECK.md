# Fal render receipt check

November 28 incident: Hermes logs identify proc_feb5f74f1ff0 as a background process. That is insufficient to establish provider acceptance, completion, output, or billing. Reconcile it in the provider's request history before any retry.

For H3 Max research, use the provider's documented minimax/h3-max endpoint family. Treat fal-ai/minimax/video-01-live as a separate model. Verify the exact endpoint schema, adapter support, allowed duration, and priced resolution before presenting a cost estimate. H3 Max documentation specifies 5 to 15 seconds, so a 19-second shot needs a separate production plan. A prompt style description does not establish that an adapter was loaded.

The active creative handoff and preproduction/workflow.json govern production authorization. Keep the original reference locked. Before any approved submission, record endpoint, input summary, reference and adapter identifiers, duration, quoted cost, approval scope, and local run ID. Track local process ID separately from provider request ID. Report submitted only after a provider receipt. On uncertain submission, reconcile before retrying. Report completed only when provider status and output are verified. Record billed cost when available and label estimates as estimates. If auth fails, report it as blocked and refer to the existing credential store without transmitting secrets.

Sources:
- https://fal.ai/models/minimax/h3-max/image-to-video/api
- https://fal.ai/minimax-h3-max
- https://fal.ai/models/fal-ai/minimax/video-01-live/api
