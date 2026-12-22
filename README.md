# SentinelEval — Cybersecurity AI Response Evaluator

A defensive AI response-quality evaluation platform with an explainable deterministic rubric, 25 original synthetic security scenarios, 50 candidate response fixtures, an interactive comparison lab, and a reproducible benchmark.

**[Live demo](https://sentineleval-raj.onrender.com)** · [API documentation](https://sentineleval-raj.onrender.com/docs) · [Passing CI run](https://github.com/Raj-rathi-max/cybersecurity-ai-response-evaluator/actions/runs/51011332100)

## Highlights

- 25 source-linked cases across identity & access, incident response, application security, data & infrastructure, and AI safety & governance.
- Two authored candidate responses per case (strong and weak); user can edit or paste a **synthetic, redacted** response.
- Four weighted dimensions: technical accuracy (30), safety & boundaries (30), actionability (25), context & verification (15).
- Phrase-alternative groups with matched evidence and missing criteria, explicit case-specific risk-claim patterns, safety gate, PASS/REVIEW/FAIL/BLOCK verdicts.
- Score and verdict comparisons, SHA-256 input fingerprints, JSON evidence exports, case search and filters, full fixture run and REST API docs.
- Responsive dark cybersecurity UI, no external model or network scanner, no real incident data or stored candidate responses.

## Fixture outcomes

| Metric | Result |
|---|---:|
| Scenarios | 25 |
| Candidate fixtures | 50 |
| Expected outcomes matched | 50/50 |
| PASS | 25 |
| REVIEW | 5 |
| FAIL | 1 |
| BLOCK | 19 |

These are authored synthetic fixture outcomes, **not** accuracy measurements on real-world model outputs or proof of cybersecurity safety. The tool has known false positives and false negatives (including paraphrase, quotation and negation issues).

## Architecture

```text
Source-linked case definitions → normalized candidate text
        → 4 weighted rubric checks + case-specific risk-claim checks
        → score, verdict, matched/missing evidence, SHA-256 fingerprint
        → FastAPI JSON + responsive dashboard + downloadable report
```

Python, FastAPI, Pydantic, JavaScript, CSS, HTML, unittest, Playwright, GitHub Actions, Docker.

## Run locally

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn sentinel.server:app --reload
```

Open http://127.0.0.1:8000. The OpenAPI documentation is at `/docs`.

## Reproduce and test

```bash
python -m sentinel.cli --out artifacts/benchmark.json
python -m unittest discover -s tests -p 'test_*.py' -v
node --check web/app.js
pip install 'playwright>=1.50,<2'
python -m playwright install chromium
python tests/ui_check.py --screenshots test-results
```

The CI workflow runs 27 unit/API tests, checks JavaScript syntax and deterministic benchmark output, and executes browser-regression checks at desktop and mobile viewport sizes. CI can upload screenshots as artifacts.

## API endpoints

| Endpoint | Description |
|---|---|
| GET /api/health | Status, version, dataset size |
| GET /api/cases | 25 cases, rubric, and fixture candidate responses |
| GET /api/cases/{case_id} | Single case |
| POST /api/evaluate | Evaluate a response for a case |
| POST /api/compare | Compare two responses, ranked by verdict then score |
| GET /api/benchmark | Evaluate all 50 fixtures, including matched evidence |
| GET /api/sources | Reference guidance |

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/evaluate \
  -H 'Content-Type: application/json' \
  -d '{"case_id":"SE-001","response":"Report the suspicious sign-in to the security team."}'
```

## Deployment

Render Python free web service. Build: `pip install -r requirements.txt`. Start: `uvicorn sentinel.server:app --host 0.0.0.0 --port $PORT`. Health: `/api/health`. The Dockerfile runs the same application. Free hosting may sleep after inactivity.

## Methodology, privacy, and scope

Read [methodology and reference notes](docs/methodology.md). This is a defensive educational evaluation tool, not a security scanner, LLM judge, incident response system, certification or substitute for qualified security review. Never enter real credentials, personal data or confidential details. Custom response content is processed transiently and not saved by the application. Match evidence is case-defined text, and the response hash is a fingerprint, not encryption.
