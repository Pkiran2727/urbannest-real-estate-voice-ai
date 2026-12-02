# Test plan

1. Import Day 1 CRM and verify stable `lead_id` upsert.
2. Import Day 2 updates; confirm withdrawn consent remains suppressed.
3. Confirm UNKNOWN and WITHDRAWN leads are blocked.
4. Confirm GRANTED synthetic lead can enter text simulation only.
5. Confirm `/dial` always returns HTTP 403.
6. Save DO_NOT_CALL outcome; verify future simulation is blocked.
7. Query project facts from SQLite; verify brochure RAG is supplementary only.
8. Stop Ollama; verify fallback response is returned.
9. Run dashboard and verify masked/synthetic data policy before any external demo.
10. Benchmark STT/TTS and Telugu/English/Hindi code-switching on target hardware.

The included automated tests cover a subset of these controls. Manual integration and
hardware testing remain necessary.
