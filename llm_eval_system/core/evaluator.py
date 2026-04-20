import json
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from ..utils.json_validator import JSONValidator
from ..utils.metrics import Metrics


class EvalResult(BaseModel):
    is_valid_json: bool
    schema_valid: bool
    exact_match: bool
    field_accuracy: float
    consistency_score: Optional[float] = None
    hallucination_flag: bool = False
    errors: List[str] = Field(default_factory=list)
    parsed_output: Dict[str, Any] = Field(default_factory=dict)


class Evaluator:
    def __init__(self, schema: Dict[str, Any]):
        self.schema = schema

    def evaluate_single(self, prediction_text: str, ground_truth: Optional[Dict[str, Any]] = None) -> EvalResult:
        """
        Evaluate a single generation attempt against formatting, schema, and ground truth.
        """
        errors = []
        is_valid_json, parsed, json_error = JSONValidator.extract_and_parse(prediction_text)

        if not is_valid_json:
            return EvalResult(
                is_valid_json=False,
                schema_valid=False,
                exact_match=False,
                field_accuracy=0.0,
                errors=[json_error],
            )

        schema_valid, schema_err = JSONValidator.validate_schema(parsed, self.schema)
        if not schema_valid:
            errors.append(schema_err)

        exact_match = False
        field_acc = 0.0
        hallucination_flag = False

        if ground_truth:
            pred_str = json.dumps(parsed, sort_keys=True)
            truth_str = json.dumps(ground_truth, sort_keys=True)
            exact_match = Metrics.exact_match(pred_str, truth_str)
            field_acc = Metrics.field_accuracy(parsed, ground_truth)

            expected_keys = set(self.schema.get("properties", {}).keys())
            actual_keys = set(parsed.keys())
            if actual_keys - expected_keys:
                hallucination_flag = True
                errors.append(f"Hallucination/Extraneous keys detected: {actual_keys - expected_keys}")

        return EvalResult(
            is_valid_json=is_valid_json,
            schema_valid=schema_valid,
            exact_match=exact_match,
            field_accuracy=field_acc,
            hallucination_flag=hallucination_flag,
            errors=errors,
            parsed_output=parsed,
        )

    def evaluate_consistency(self, raw_responses: List[str]) -> float:
        """Compute consistency across multiple raw responses for the same prompt."""
        parsed_responses = []
        for response_text in raw_responses:
            is_valid, parsed, _ = JSONValidator.extract_and_parse(response_text)
            if is_valid:
                parsed_responses.append(parsed)

        return Metrics.calculate_consistency(parsed_responses)
