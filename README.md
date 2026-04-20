# Prompt Builder

Structured prompt evaluation system with a FastAPI service, repeatable experiment runner, and a deterministic mock mode for reviewer-friendly verification.

## Architecture

```text
prompt_builder/
|-- llm_eval_system/
|   |-- api/            # FastAPI app and request models
|   |-- analysis/       # Failure analysis, dashboards, experiment insights
|   |-- core/           # Prompt building, guardrails, LLM client, evaluation
|   |-- experiments/    # CLI runner for batch checks
|   |-- prompts/        # System and user prompt templates
|   `-- utils/          # JSON validation and metrics helpers
|-- data/               # Sample test cases
|-- examples/           # Runnable demo scripts
|-- artifacts/          # Generated runner outputs
|-- requirements.txt
`-- README.md
```

## Quick Start

```bash
git clone <repo>
cd prompt_builder
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run Without External LLMs

If you do not have an OpenAI API key or Ollama running, enable mock mode.

```powershell
$env:MOCK_MODE="true"
```

```bash
export MOCK_MODE=true
```

Mock mode returns deterministic JSON so the API, demo, and experiment runner still work end to end.

## Quick API Test

Start the API:

```bash
uvicorn llm_eval_system:app --reload
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{"status":"ok"}
```

Quick evaluation test:

```bash
curl -X POST http://127.0.0.1:8000/evaluate \
  -H "Content-Type: application/json" \
  -d "{\"task\":\"classify spam\",\"input\":\"Win a free iPhone now!\"}"
```

Expected response in mock mode:

```json
{
  "label": "spam",
  "confidence": 0.95,
  "valid_json": true,
  "consistency": true
}
```

This proves the service is running, generation is wired up, JSON evaluation works, and repeatability checks are enabled.

## Experiment Runner

Run the batch experiment runner:

```bash
python -m llm_eval_system.experiments.runner
```

Example output:

```text
Test Case 1 -> PASS
Test Case 2 -> PASS
=== Experiment Summary ===
Passed: 2/2
JSON Validity: 100%
Schema Validity: 100%
Consistency: 100%
Average Accuracy: 100%
```

The runner reads `data/test_cases.json` and writes structured results to `artifacts/runner_results.json`.

## Example Script

Run the demo script:

```bash
python examples/demo.py
```

It exercises `/health` and `/evaluate` through FastAPI's test client and defaults to `MOCK_MODE=true` when that variable is not already set.

## Advanced Evaluation Mode

The API also supports the full schema-driven request format used by the internal pipeline:

```json
{
  "context": "Apple Inc. reported a revenue of $119.58 billion in Q1 2024, driven by strong iPhone 15 sales.",
  "criteria": "Extract the company name, the revenue figure as a string, and the driving factor.",
  "schema_def": {
    "type": "object",
    "properties": {
      "company": {"type": "string"},
      "revenue": {"type": "string"},
      "driving_factor": {"type": "string"}
    },
    "required": ["company", "revenue", "driving_factor"]
  }
}
```

## What Reviewers Can Verify Quickly

- API works with `uvicorn llm_eval_system:app --reload`
- Health endpoint responds with `{"status":"ok"}`
- `/evaluate` returns structured output for a simple task
- Experiment runner executes multiple tests and prints PASS/FAIL results
- Mock mode removes the need for external model credentials

## Interview Answer

If asked how to test the system:

> I provided API endpoints, an experiment runner, and a mock mode so the system can be verified even without external dependencies.

## Notes

- `httpx` is pinned in `requirements.txt` for compatibility with `openai==1.12.0`.
- Real model calls can use `OPENAI_API_KEY` or an OpenAI-compatible endpoint via `LLM_BASE_URL`.
