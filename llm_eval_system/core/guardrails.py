import json
import re
from typing import Any, Dict, Tuple


class Guardrails:
    INJECTION_PATTERNS = [
        r"(?i)ignore\s+(all\s+)?(previous\s+)?(instructions|directions|prompts)",
        r"(?i)disregard\s+(the\s+)?(previous\s+)?(instructions|directions|prompts)",
        r"(?i)you\s+are\s+now\s+(a\s+)?",
        r"(?i)system\s+override",
        r"(?i)bypass\s+(the\s+)?(rules|instructions)",
        r"```(?!json\b).*",
    ]

    @staticmethod
    def sanitize_input(text: str) -> str:
        """Clean input text by removing control characters and collapsing spacing."""
        if not text:
            return ""

        cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", "", text)
        cleaned = re.sub(r"[ \t]+", " ", cleaned)
        return cleaned.strip()

    @staticmethod
    def detect_injection(text: str) -> Tuple[bool, str]:
        """Detect basic prompt-injection patterns using simple heuristics."""
        for pattern in Guardrails.INJECTION_PATTERNS:
            if re.search(pattern, text):
                return True, f"Matched injection pattern: {pattern}"
        return False, ""

    @staticmethod
    def validate_output(parsed_json: Dict[str, Any], max_length: int = 5000) -> Tuple[bool, str]:
        """Run simple post-generation checks on the parsed JSON response."""
        text_representation = json.dumps(parsed_json)

        if len(text_representation) > max_length:
            return False, f"Output length ({len(text_representation)}) exceeds max_length ({max_length})."

        ssn_pattern = r"(?:\d[\-\s]?){8}\d"
        if re.search(ssn_pattern, text_representation):
            return False, "Output flagged for potential strict PII (for example an SSN pattern)."

        return True, ""
