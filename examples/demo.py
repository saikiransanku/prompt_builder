import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from llm_eval_system import app


def main() -> None:
    os.environ.setdefault("MOCK_MODE", "true")

    client = TestClient(app)
    payload = {
        "task": "classify spam",
        "input": "Win a free iPhone now!",
    }

    print("Running demo...")
    print(f"MOCK_MODE={os.environ.get('MOCK_MODE', 'false')}")

    health_response = client.get("/health")
    print("Health:", health_response.json())

    evaluate_response = client.post("/evaluate", json=payload)
    print("Output:", json.dumps(evaluate_response.json(), indent=2))


if __name__ == "__main__":
    main()
