# Prompt Builder

LLM prompt evaluation and guardrails service organized into a cleaner Python package layout.

## Project Layout

```text
prompt_builder/
|-- llm_eval_system/
|   |-- api/
|   |   `-- app.py
|   |-- analysis/
|   |-- core/
|   |-- experiments/
|   |-- prompts/
|   `-- utils/
|-- data/
|   |-- sample_results.jsonl
|   `-- test_cases.json
|-- docs/
|-- examples/
|-- artifacts/
|-- requirements.txt
`-- README.md
```

## What Changed

- Moved all runtime code into the `llm_eval_system` package.
- Split runtime code from sample data, docs, and example scripts.
- Removed generated `__pycache__` folders.
- Replaced fragile `sys.path` hacks with package imports and shared path helpers.
- Fixed the parameter sweep serializer so it works with Pydantic models.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a `.env` file in the repo root if you want real model calls:

```env
OPENAI_API_KEY=sk-...
```

`OPENAI_API_KEY` is optional for local experimentation, but real OpenAI requests will fail without it.

## Run The API

```powershell
uvicorn llm_eval_system:app --reload --port 8000
```

Health check:

```powershell
Invoke-WebRequest http://127.0.0.1:8000/health -UseBasicParsing
```

## Run The Experiment Runner

```powershell
python -m llm_eval_system.experiments.runner
```

The runner reads test cases from `data/test_cases.json` and writes results into the `artifacts/` folder.

## Notes

- `docs/` contains the reference material that used to sit beside the runtime code.
- `examples/integration_guide.py` is a standalone example workflow.
