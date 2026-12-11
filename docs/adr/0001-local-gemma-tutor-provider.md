# ADR-0001 — Local Gemma tutor transport

Status: Proposed. **This branch implements transport-only foundation, not learner-facing tutoring.**

## Context
TutorOS needs local inference behind the already-established Adaptive Learning OS CourseKernel.
Do not bypass phase checks, curriculum grounding, consent, source governance, evidence provenance,
hint budgets, independent assessment, teacher review or safety policies.

## Decision
- Opt-in Ollama model adapter (`gemma4:12b` initially; benchmark AZ/RU/EN against smaller variants).
- App-to-Ollama internal Docker networking only; no public model port.
- The adapter provides bounded request/response transport only; **never update mastery from model output**.
- Do not directly expose `/api/chat` to learners. Build a policy-gated tutor orchestrator later.
- Model weights are pulled manually by operator on a suitably provisioned host.
- No learner PII, private sources, raw ledger or graded item answer key in prompts.
- Record local model tag/digest and obtain security/license approvals before enabling.

## Explicit integration gates for Claude follow-up
1. Authenticate and authorize learner/tenant/course; verified guardian consent for minors.
2. Use server-authoritative phase/state (not client fields) and reject exams/locked phases before inference.
3. Enforce one-question Socratic/hint ladder, grounding, citations, prompt-injection and answer-leak protection.
4. Reuse canonical CourseKernel revision/idempotency and support-provenance transactions.
5. No raw answer key or protected cognition supplied to LLM; AI-assisted output is never independent mastery.
6. Keep child safety and privacy controls, quotas, request timeouts, telemetry redaction.
7. Evaluate AZ/RU/EN quality with teacher-reviewed examples and regression tests before pilot.
8. Never claim grade/placement/psychometric diagnosis based solely on LLM judgment.

## Manual model deployment (not executed by this branch)
```bash
cd deploy
docker compose -f docker-compose.yml -f docker-compose.gemma.yml up -d --build
docker compose -f docker-compose.yml -f docker-compose.gemma.yml exec ollama ollama pull gemma4:12b
docker compose -f docker-compose.yml -f docker-compose.gemma.yml exec ollama ollama list
```

Open decisions: RAM/VRAM, residency, per-learner caps, approved learning sources,
parental consent/retention, latency target, model size and version pin.
