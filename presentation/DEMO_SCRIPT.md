# Demo Script (5-10 minutes)

## 1. Build and verify rules
```bash
cd /Users/anasstissir/saas/testos
./scripts/demo_prepare.sh
```

## 2. Start API + frontend
```bash
./scripts/run_app_heuristic.sh
```

Open: `http://127.0.0.1:8080`

Alternative (OpenAI backend):
```bash
export OPENAI_API_KEY='sk-...'
./scripts/run_app_openai.sh
```

## 3. Run sample API queries (optional terminal fallback)

### Case A: Within max concentration
```bash
PYTHONPATH=src python3 -m certo_engine.cli --ingredient Phenoxyethanol --concentration 0.8 --category leave_on --population general
```

### Case B: Above max concentration
```bash
PYTHONPATH=src python3 -m certo_engine.cli --ingredient Phenoxyethanol --concentration 1.2 --category leave_on --population general
```

### Case C: Category restriction respected
```bash
PYTHONPATH=src python3 -m certo_engine.cli --ingredient Methylisothiazolinone --concentration 0.001 --category rinse_off --population general
```

### Case D: Category restriction violated
```bash
PYTHONPATH=src python3 -m certo_engine.cli --ingredient Methylisothiazolinone --concentration 0.001 --category leave_on --population general
```

### Case E: Banned ingredient
```bash
PYTHONPATH=src python3 -m certo_engine.cli --ingredient Chloroform --concentration 0.0001 --category rinse_off --population general
```

## 4. Key talking points
- Decisions are deterministic and reproducible.
- Every output includes reason traces and citations.
- AI is used for extraction drafts; deterministic engine makes final decision.
- The extraction-to-rule pipeline is explicit and extensible.
