from typing import Any, Dict, Optional

from pydantic import BaseModel


class EvaluationRequest(BaseModel):
    context: str
    criteria: str
    schema_def: Dict[str, Any]
    ground_truth: Optional[Dict[str, Any]] = None
    temperature: float = 0.0
