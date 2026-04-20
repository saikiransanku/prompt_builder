from typing import List

from fastapi import FastAPI, HTTPException

from .schemas import EvaluationRequest
from ..core.evaluator import Evaluator
from ..core.guardrails import Guardrails
from ..core.llm_client import LLMClient
from ..core.prompt_builder import PromptBuilder

app = FastAPI(
    title="LLM Prompt Evaluation System",
    description="A service to safely prompt LLMs and rigorously evaluate their outputs",
    version="1.0.0",
)

prompt_builder = PromptBuilder()
llm_client = LLMClient()


def _build_generation_batch(
    request: EvaluationRequest,
    sanitized_context: str,
    criteria: str,
    schema: dict,
) -> tuple:
    system_prompt = prompt_builder.get_system_prompt()
    user_prompt = prompt_builder.build_user_prompt(
        context=sanitized_context,
        criteria=criteria,
        schema=schema,
    )

    responses: List[str] = []
    first_response = None
    for _ in range(request.consistency_checks):
        response = llm_client.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=request.temperature,
            expected_schema=schema,
            context=sanitized_context,
            criteria=criteria,
        )
        if first_response is None:
            first_response = response
        responses.append(response.content)

    return first_response, responses


def _coerce_confidence(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/evaluate")
def evaluate_prompt(request: EvaluationRequest):
    """Run the full evaluation pipeline for a single request."""
    schema = request.resolved_schema()
    criteria = request.resolved_criteria()
    sanitized_context = Guardrails.sanitize_input(request.resolved_context())
    is_injection, reason = Guardrails.detect_injection(sanitized_context)
    if is_injection:
        return {
            "status": "rejected",
            "reason": "Prompt injection detected before generation.",
            "details": reason,
        }

    try:
        response, raw_responses = _build_generation_batch(
            request=request,
            sanitized_context=sanitized_context,
            criteria=criteria,
            schema=schema,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to build prompts: {exc}") from exc

    if "error" in response.content.lower() and "failed" in response.content.lower():
        raise HTTPException(status_code=502, detail=f"LLM API Error: {response.content}")

    evaluator = Evaluator(schema=schema)
    eval_result = evaluator.evaluate_single(
        prediction_text=response.content,
        ground_truth=request.ground_truth,
    )
    consistency_score = evaluator.evaluate_consistency(raw_responses)

    output_safe, output_reason = Guardrails.validate_output(eval_result.parsed_output)

    if request.is_quick_mode:
        return {
            "label": eval_result.parsed_output.get("label", "INSUFFICIENT_INFORMATION"),
            "confidence": _coerce_confidence(eval_result.parsed_output.get("confidence")),
            "valid_json": eval_result.is_valid_json and eval_result.schema_valid,
            "consistency": consistency_score >= 0.8,
        }

    return {
        "status": "success",
        "latency_ms": response.latency_ms,
        "token_usage": {
            "prompt": response.usage_prompt_tokens,
            "completion": response.usage_completion_tokens,
        },
        "evaluation": {
            "json_valid": eval_result.is_valid_json,
            "schema_valid": eval_result.schema_valid,
            "exact_match": eval_result.exact_match,
            "field_accuracy": eval_result.field_accuracy,
            "accuracy": eval_result.field_accuracy,
            "consistency_score": consistency_score,
            "hallucination_flag": eval_result.hallucination_flag,
            "errors": eval_result.errors,
        },
        "guardrails": {
            "output_safe": output_safe,
            "reason": output_reason,
        },
        "raw_response": response.content,
        "parsed_response": eval_result.parsed_output,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
