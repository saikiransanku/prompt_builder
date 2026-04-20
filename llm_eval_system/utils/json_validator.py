import json
from typing import Any, Dict, Tuple

import jsonschema


class JSONValidator:
    @staticmethod
    def extract_and_parse(text: str) -> Tuple[bool, Dict[str, Any], str]:
        """Extract JSON from text, handling fenced markdown blocks when present."""
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

        try:
            parsed = json.loads(text)
            if not isinstance(parsed, dict):
                return False, {}, "Parsed JSON is not an object/dictionary."
            return True, parsed, ""
        except json.JSONDecodeError as exc:
            return False, {}, f"JSON Decode Error: {exc}"

    @staticmethod
    def validate_schema(data: Dict[str, Any], schema: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate a parsed JSON dictionary against a JSON schema."""
        try:
            jsonschema.validate(instance=data, schema=schema)
            return True, ""
        except jsonschema.exceptions.ValidationError as exc:
            return False, f"Schema validation error: {exc.message}"
