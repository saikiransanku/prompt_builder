from fastapi import FastAPI, HTTPException

from .schemas import EvaluationRequest
from ..core.evaluator import Evaluator
from ..core.guardrails import Guardrails
from ..core.llm_client import LLMClient
from ..core.prompt_builder import PromptBuilder

app = FastAPI(
    title="LLM Prompt Evaluation System",
    description="A service to safely prompt LLMs and rigorously evaluate their outputs",
    version="1.0.0"
)

prompt_builder = PromptBuilder()
llm_client = LLMClient()


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/evaluate")
def evaluate_prompt(request: EvaluationRequest):
    """Run the full evaluation pipeline for a single request."""
    sanitized_context = Guardrails.sanitize_input(request.context)
    is_injection, reason = Guardrails.detect_injection(sanitized_context)
    if is_injection:
        return {
            "status": "rejected",
            "reason": "Prompt injection detected before generation.",
            "details": reason,
        }

    try:
        system_prompt = prompt_builder.get_system_prompt()
        user_prompt = prompt_builder.build_user_prompt(
            context=sanitized_context,
            criteria=request.criteria,
            schema=request.schema_def,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to build prompts: {exc}") from exc

    response = llm_client.generate(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=request.temperature,
    )

    if "error" in response.content.lower() and "failed" in response.content.lower():
        raise HTTPException(status_code=502, detail=f"LLM API Error: {response.content}")

    evaluator = Evaluator(schema=request.schema_def)
    eval_result = evaluator.evaluate_single(
        prediction_text=response.content,
        ground_truth=request.ground_truth,
    )

    output_safe, output_reason = Guardrails.validate_output(eval_result.parsed_output)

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
