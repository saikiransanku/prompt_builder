from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, model_validator


DEFAULT_QUICK_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "label": {"type": "string"},
        "confidence": {"type": "number"},
    },
    "required": ["label", "confidence"],
}


class EvaluationRequest(BaseModel):
    task: Optional[str] = None
    input: Optional[str] = None
    context: Optional[str] = None
    criteria: Optional[str] = None
    schema_def: Optional[Dict[str, Any]] = None
    ground_truth: Optional[Dict[str, Any]] = None
    temperature: float = 0.0
    consistency_checks: int = Field(default=2, ge=1, le=5)

    @model_validator(mode="after")
    def validate_request_mode(self) -> "EvaluationRequest":
        quick_mode = self.task is not None or self.input is not None
        advanced_mode = any(field is not None for field in (self.context, self.criteria, self.schema_def))

        if quick_mode:
            if not self.task or not self.input:
                raise ValueError("Quick evaluation requires both 'task' and 'input'.")
            return self

        if not advanced_mode:
            raise ValueError(
                "Provide either quick-eval fields ('task' and 'input') or advanced fields "
                "('context', 'criteria', and 'schema_def')."
            )

        missing_fields = [
            field_name
            for field_name in ("context", "criteria", "schema_def")
            if getattr(self, field_name) is None
        ]
        if missing_fields:
            joined_fields = ", ".join(missing_fields)
            raise ValueError(f"Advanced evaluation is missing required fields: {joined_fields}.")

        return self

    @property
    def is_quick_mode(self) -> bool:
        return bool(self.task and self.input)

    def resolved_context(self) -> str:
        return self.input if self.is_quick_mode else self.context or ""

    def resolved_criteria(self) -> str:
        if self.is_quick_mode:
            return (
                f"Task: {self.task}. Return a label and confidence score between 0 and 1 "
                "for the provided input."
            )
        return self.criteria or ""

    def resolved_schema(self) -> Dict[str, Any]:
        if self.is_quick_mode and self.schema_def is None:
            return DEFAULT_QUICK_SCHEMA
        return self.schema_def or DEFAULT_QUICK_SCHEMA
