# LLM Prompt Evaluation & Guardrails System

A production-grade Python system designed to rigorously evaluate LLM outputs against strict schemas, using measurable metrics (exact matching, field accuracy, consistency) rather than gut-feeling, along with built-in input and output guardrails.

## Features

- **Prompt Builder Layer:** Hardcoded `system_prompt` enforces strict JSON schemas, no hallucinations, and deterministic properties.
- **LLM Inference:** Abstraction layer via `openai` package. Set `temperature=0.0` and `seed` variables for rigorous test repeatability.
- **Guardrails:** Evaluates prompts for injection attacks *before* generation, and verifies LLM output limits *after* generation.
- **Evaluation Engine:** Verifies JSON validation, schema rules, and calculates precise exact-match metrics against Ground Truth data.
- **Testing Runner:** Batch run datasets via `experiments/run_tests.py` to compare how prompts or models behave.
- **FastAPI Endpoint:** Exposes a simple `POST /evaluate` endpoint for integrating into CI/CD pipelines or active frontend applications.

## Folder Structure

```
llm-eval-system/
│
├── prompts/
│   ├── base_prompt.txt
│   ├── system_prompt.txt
│
├── core/
│   ├── llm_client.py        # Abstract base + OpenAI completion logic
│   ├── prompt_builder.py    # Merging templates with data
│   ├── evaluator.py         # Consistency, constraints, and accuracy scoring
│   ├── guardrails.py        # Input sanitization, injection checks, output validation
│
├── experiments/
│   ├── run_tests.py         # Iterates parameters, runs eval, creates reports
│   ├── test_cases.json      # Sample evaluation datasets
│
├── utils/
│   ├── metrics.py           # Evaluation helper logic
│   ├── json_validator.py    # Strict JSON formatting & schema checks
│
├── app.py                   # FastAPI application
└── requirements.txt
```

## Setup

1. Install Dependencies
```bash
pip install -r requirements.txt
```

2. Environment Variables
Create a `.env` file or export the variables directly:
```bash
export OPENAI_API_KEY="sk-..."
```
*(By default, the client uses OpenAI. If using a local LLM, set `LLM_BASE_URL` realistically in `llm_client.py` and supply a dummy `OPENAI_API_KEY`.)*

## Usage

### 1. Run the test suite:
To see how the engine handles accurate data versus prompt injection:
```bash
python experiments/run_tests.py
```

### 2. Run the API:
Launch the API backend for external service evaluations:
```bash
uvicorn app:app --reload --port 8000
```

### API Endpoint example
```bash
curl -X POST http://localhost:8000/evaluate \
-H "Content-Type: application/json" \
-d '{
  "context": "Apple made $119B in 2024.",
  "criteria": "Extract company and revenue.",
  "schema_def": {
    "type": "object", 
    "properties": {
      "company": {"type": "string"}, 
      "revenue": {"type": "string"}
    }
  },
  "ground_truth": {
    "company": "Apple",
    "revenue": "$119B"
  },
  "temperature": 0.0
}'
```

*(Note: The system aggressively sanitizes, validates, and evaluates this output natively).*
