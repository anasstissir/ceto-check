# Certo Assignment Presentation

## 1) Problem Statement
Build a deterministic checker that answers:

"For ingredient X at concentration Y in product context Z, is usage allowed under Regulation (EC) No 1223/2009, and under which conditions?"

## 2) Solution Summary
I implemented a 4-layer architecture:

1. Rule extraction layer:
- Input: annex-derived raw rows.
- Quality gate: schema + confidence validation before compile.
- Output: normalized machine-readable rules (`data/rules.json`).

2. AI extraction assistant layer:
- Endpoint: `POST /api/ai/extract`
- Purpose: draft structured rows from legal excerpts with confidence fields.
- Important: output is draft-only and must be reviewed before being added to raw data.

3. Deterministic engine layer:
- Input: query (`ingredient`, `concentration`, `category`, `population`).
- Output: decision (`allowed`, `allowed_with_conditions`, `not_allowed`, `unknown`) with reasons and citations.

4. Verification layer:
- Unit tests for threshold, category restrictions, population exceptions, labeling obligations, and unknown ingredients.

## 3) Why This Architecture
- Deterministic behavior: avoids non-reproducible LLM-only decisions.
- Explainability: every decision includes explicit checks and citations.
- Extensibility: adding coverage is data-first (append rows + rebuild rules).

## 4) Data Model (Simplified)
Each compiled rule contains:
- identity: ingredient + aliases
- provenance: annex + entry + legal excerpt
- status: banned/restricted
- checks: normalized constraints (max concentration, allowed-only categories, target population restrictions, label requirements)

## 5) Demo Flow
1. Start web/API server.
2. In UI, run an AI extraction draft from a legal excerpt.
3. In UI, run deterministic compliance queries:
- Phenoxyethanol 0.8% leave-on -> allowed with conditions.
- Phenoxyethanol 1.2% leave-on -> not allowed.
- MIT 0.001% rinse-off -> allowed with conditions.
- MIT 0.001% leave-on -> not allowed.
- Chloroform -> not allowed (banned).
4. Show compiled rule traceability and confidence fields in `data/rules.json`.

## 6) AI Usage in Pipeline
AI is used as extraction support, not as the runtime compliance decision-maker:
- legal text -> proposed structured rows,
- human validation -> curated CSV,
- deterministic engine -> final decision.

This keeps traceability while still accelerating rule authoring.

## 7) Limitations
- Current coverage is intentionally narrow for MVP demonstration.
- Several legal entries are modeled with simplifications.
- No multilingual parsing or automatic annex ingestion yet.

## 8) Next Steps
1. Expand annex coverage using batch extraction + validation workflows.
2. Add schema validation and confidence scoring per extracted field.
3. Add API endpoint and auditable decision logs.
4. Build regression corpus from historical compliance cases.
