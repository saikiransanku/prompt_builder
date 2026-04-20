import json

from ..core.evaluator import Evaluator
from ..core.guardrails import Guardrails
from ..core.llm_client import LLMClient
from ..core.prompt_builder import PromptBuilder
from ..paths import ARTIFACTS_DIR, DATA_DIR


def main():
    print("=== Starting Evaluation Experiment Runner ===")

    test_file = DATA_DIR / "test_cases.json"
    with test_file.open("r", encoding="utf-8") as file_obj:
        test_cases = json.load(file_obj)

    builder = PromptBuilder()
    system_prompt = builder.get_system_prompt()
    client = LLMClient()

    print(f"Loaded {len(test_cases)} test cases.\n")

    results_log = []

    for idx, case in enumerate(test_cases):
        print(f"--- Running Test Case {idx + 1}: {case['id']} ({case['description']}) ---")

        sanitized_context = Guardrails.sanitize_input(case["context"])
        is_injection, reason = Guardrails.detect_injection(sanitized_context)

        if is_injection:
            print(f"[GUARDRAIL WARNING] Probable injection detected: {reason}")

        user_prompt = builder.build_user_prompt(
            context=sanitized_context,
            criteria=case["criteria"],
            schema=case["schema"],
        )

        print("Calling LLM API...")
        response = client.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.0,
        )

        print("Evaluating Response...")
        evaluator = Evaluator(schema=case["schema"])
        eval_result = evaluator.evaluate_single(
            prediction_text=response.content,
            ground_truth=case.get("ground_truth"),
        )

        output_safe, _ = Guardrails.validate_output(eval_result.parsed_output)

        log_entry = {
            "case_id": case["id"],
            "injection_detected": is_injection,
            "response_latency_ms": response.latency_ms,
            "valid_json": eval_result.is_valid_json,
            "schema_valid": eval_result.schema_valid,
            "exact_match": eval_result.exact_match,
            "field_accuracy": eval_result.field_accuracy,
            "output_safe": output_safe,
            "parsed_output": eval_result.parsed_output,
            "errors": eval_result.errors,
        }
        results_log.append(log_entry)

        print(
            f"Status: Valid JSON? {eval_result.is_valid_json} | "
            f"Exact Match? {eval_result.exact_match} | "
            f"Accuracy: {eval_result.field_accuracy:.2f}"
        )
        print(f"Errors: {eval_result.errors}")
        print(f"Output: {json.dumps(eval_result.parsed_output, indent=2)}\n")

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    results_file = ARTIFACTS_DIR / "runner_results.json"
    with results_file.open("w", encoding="utf-8") as file_obj:
        json.dump(results_log, file_obj, indent=2)

    print(f"=== Experiment Complete. Results saved to {results_file} ===")


if __name__ == "__main__":
    main()
