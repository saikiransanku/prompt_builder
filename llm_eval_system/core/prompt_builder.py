import json
from pathlib import Path
from typing import Any, Dict, Union

from ..paths import PROMPTS_DIR


class PromptBuilder:
    def __init__(self, prompts_dir: Union[str, Path, None] = None):
        self.prompts_dir = Path(prompts_dir) if prompts_dir else PROMPTS_DIR

    def _read_file(self, filename: str) -> str:
        filepath = self.prompts_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"Could not find prompt file: {filepath}")

        return filepath.read_text(encoding="utf-8")

    def get_system_prompt(self) -> str:
        """Return the strict system prompt for the evaluation system."""
        return self._read_file("system_prompt.txt")

    def build_user_prompt(self, context: str, criteria: str, schema: Dict[str, Any]) -> str:
        """Build the user prompt by injecting runtime values into the base template."""
        template = self._read_file("base_prompt.txt")
        schema_str = json.dumps(schema, indent=2)

        prompt = template.replace("{context}", context)
        prompt = prompt.replace("{criteria}", criteria)
        prompt = prompt.replace("{schema}", schema_str)
        return prompt
