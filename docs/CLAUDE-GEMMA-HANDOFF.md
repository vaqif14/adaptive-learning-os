# Claude implementation handoff — Gemma tutor integration

You are the principal engineer implementing an **optional, local Gemma-powered learning assistant** in this existing repository. Read the uploaded TutorOS enterprise requirements (`enterprise-prompt-en.md`, supplied separately by the owner), plus `DESIGN-BRIEF.md`, `skills/adaptive-learn/SKILL.md`, `CODEX-HANDOFF.md`, `skills/adaptive-learn/runtime/course.py`, `server.py`, `course_state.py`, `policy.py`, `safety.py`, `studio_agents.py`, course UI and tests. Do not confuse the existing *Claude course-content runner* with learner-visible tutor inference.

## Existing foundation to build on
- `skills/adaptive-learn/runtime/gemma_provider.py`: fail-closed local Ollama transport (no learner-facing API).
- `tests/test_gemma_provider.py`: transport tests.
- `deploy/docker-compose.gemma.yml`: optional private Ollama service.
- `docs/adr/0001-local-gemma-tutor-provider.md`: rationale and blocking controls.
- Model candidate: `gemma4:12b`, compare against `gemma4:e4b`, `gemma4:26b` with explicit RAM/VRAM, speed, AZ quality and privacy benchmarks; do not assert suitability before evaluation.

## Requested coding task: next incremental PR (no big rewrite)
1. Trace the **actual** CourseKernel phase guards, `help` support accounting, `turn()` authoritative state, lessons/refs, revision and idempotency. Produce a compact integration map citing file/line.
2. Design and implement `TutorOrchestrator` behind existing interfaces. Server-authoritative course phase and learner/session identity, no free-form prompt/system fields from client. **Fail before the model call** on exam, teaching lock, unapproved roadmap, missing consent, unauthorized context and missing grounding. Do not expose private exam item keys or solution rubrics.
3. Add explicit policy primitives, not merely a system prompt: Socratic one-question-at-a-time, attempt-first, bounded hint ladder, source citation validity, answer-leak checks, safe refusal, teacher escalation, per-mode rules. Use canonical CourseKernel mutation for support provenance; prevent concurrent/retried responses from double-counting help.
4. Expose minimal, authenticated same-origin learner endpoint and UI only once all guards and regression tests are present, feature flag OFF by default. Avoid duplication of request validation. Keep UI independent of vendor.
5. Ship mock-model contract tests for AZ/RU/EN, malicious retrieved source injection, graded solutions, ungrounded prompts, child privacy, model timeout/fallback, prompt length, exam lock, race/replay, source citation, support provenance, assisted vs unassisted evidence. Include evaluator harness and human review fixture; do not present model-as-judge scores as verified learning gains.
6. Provide runbooks, pinned dependency/image/model manifest, privacy controls and operator setup commands. Do not pull GBs of weights into repo, CI, or this branch.

## Core invariants
Ledger is source of truth; projection rebuildable. Self-report or AI output is never mastery. Protected cognition cannot be delegated in learning mode. Independent checkpoints are truly unassisted. Source provenance, copyright and minors' data controls take priority over output helpfulness. Simulations don't prove real-world transfer. No high-stakes decisions by AI. No blanket 'enterprise ready' claim.

## Workflow
- First inspect code and baseline tests; mark execution evidence separately from assumptions.
- Write concise ADR follow-up and integration design, then implement the smallest coherent vertical slice.
- Run actual applicable tests and report exact commands/results; if unavailable say 'not run'.
- Submit a draft PR; do NOT push to main or enable learner-facing AI until review.
- Ask only truly blocking questions: production host compute, child consent policy, source rights, retention and residency. If missing, leave default OFF and tests should prove it is disabled.

## Acceptance
A real unaided exam returns no model calls and no hints; requests with no authorized grounding fail closed; hints are accounted exactly once; generated text is validated before rendering; unassisted mastery is not increased from a model reply.