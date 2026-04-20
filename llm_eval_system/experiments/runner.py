import json

from ..core.evaluator import Evaluator
from ..core.guardrails import Guardrails
from ..core.llm_client import LLMClient
from ..core.prompt_builder import PromptBuilder
from ..paths import ARTIFACTS_DIR, DATA_DIR


def _case_passed(eval_result, output_safe: bool, has_ground_truth: bool) -> bool:
    if not eval_result.is_valid_json or not eval_result.schema_valid or not output_safe:
        return False
    if has_ground_truth:
        return eval_result.exact_match
    return True


def main():
    print("=== Starting Evaluation Experiment Runner ===")
    if LLMClient.mock_mode_enabled():
        print("MOCK_MODE detected. Using deterministic local responses.\n")

    test_file = DATA_DIR / "test_cases.json"
    with test_file.open("r", encoding="utf-8") as file_obj:
        test_cases = json.load(file_obj)

    builder = PromptBuilder()
    system_prompt = builder.get_system_prompt()
    client = LLMClient()

    print(f"Loaded {len(test_cases)} test cases.\n")

    results_log = []
    consistency_checks = 3

    for idx, case in enumerate(test_cases, start=1):
        sanitized_context = Guardrails.sanitize_input(case["context"])
        is_injection, reason = Guardrails.detect_injection(sanitized_context)
        if is_injection:
            print(f"[GUARDRAIL WARNING] {case['id']}: {reason}")

        user_prompt = builder.build_user_prompt(
            context=sanitized_context,
            criteria=case["criteria"],
            schema=case["schema"],
        )

        responses = []
        first_response = None
        for _ in range(consistency_checks):
            response = client.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.0,
                expected_schema=case["schema"],
                context=sanitized_context,
                criteria=case["criteria"],
            )
            if first_response is None:
                first_response = response
            responses.append(response.content)

        evaluator = Evaluator(schema=case["schema"])
        eval_result = evaluator.evaluate_single(
            prediction_text=first_response.content,
            ground_truth=case.get("ground_truth"),
        )
        consistency_score = evaluator.evaluate_consistency(responses)
        output_safe, output_reason = Guardrails.validate_output(eval_result.parsed_output)
        case_passed = _case_passed(
            eval_result=eval_result,
            output_safe=output_safe,
            has_ground_truth=case.get("ground_truth") is not None,
        )

        log_entry = {
            "case_id": case["id"],
            "description": case["description"],
            "case_passed": case_passed,
            "injection_detected": is_injection,
            "response_latency_ms": first_response.latency_ms,
            "valid_json": eval_result.is_valid_json,
            "schema_valid": eval_result.schema_valid,
            "exact_match": eval_result.exact_match,
            "field_accuracy": eval_result.field_accuracy,
            "consistency_score": consistency_score,
            "output_safe": output_safe,
            "output_reason": output_reason,
            "parsed_output": eval_result.parsed_output,
            "errors": eval_result.errors,
        }
        results_log.append(log_entry)

        status = "PASS" if case_passed else "FAIL"
        print(f"Test Case {idx} -> {status}")
        print(f"  Id: {case['id']} | Description: {case['description']}")
        print(
            f"  JSON Valid: {eval_result.is_valid_json} | "
            f"Schema Valid: {eval_result.schema_valid} | "
            f"Exact Match: {eval_result.exact_match}"
        )
        print(
            f"  Accuracy: {eval_result.field_accuracy:.0%} | "
            f"Consistency: {consistency_score:.0%} | "
            f"Latency: {first_response.latency_ms}ms"
        )
        print(f"  Output: {json.dumps(eval_result.parsed_output)}")
        if eval_result.errors:
            print(f"  Errors: {eval_result.errors}")
        print()

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    results_file = ARTIFACTS_DIR / "runner_results.json"
    with results_file.open("w", encoding="utf-8") as file_obj:
        json.dump(results_log, file_obj, indent=2)

    total_cases = len(results_log)
    passed_cases = sum(1 for item in results_log if item["case_passed"])
    json_validity_rate = sum(1 for item in results_log if item["valid_json"]) / total_cases if total_cases else 0.0
    schema_validity_rate = sum(1 for item in results_log if item["schema_valid"]) / total_cases if total_cases else 0.0
    average_accuracy = sum(item["field_accuracy"] for item in results_log) / total_cases if total_cases else 0.0
    average_consistency = sum(item["consistency_score"] for item in results_log) / total_cases if total_cases else 0.0

    print("=== Experiment Summary ===")
    print(f"Passed: {passed_cases}/{total_cases}")
    print(f"JSON Validity: {json_validity_rate:.0%}")
    print(f"Schema Validity: {schema_validity_rate:.0%}")
    print(f"Consistency: {average_consistency:.0%}")
    print(f"Average Accuracy: {average_accuracy:.0%}")
    print(f"Results saved to: {results_file}")


if __name__ == "__main__":
    main()
