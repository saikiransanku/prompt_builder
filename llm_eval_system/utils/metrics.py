import hashlib
import json
from collections import Counter
from typing import List


class Metrics:
    @staticmethod
    def hash_response(response: dict) -> str:
        """Create a deterministic hash of a JSON dictionary."""
        dict_str = json.dumps(response, sort_keys=True)
        return hashlib.md5(dict_str.encode("utf-8")).hexdigest()

    @staticmethod
    def calculate_consistency(responses: List[dict]) -> float:
        """Calculate consistency across multiple generated responses."""
        if not responses:
            return 0.0

        hashes = [Metrics.hash_response(response) for response in responses]
        most_common_count = Counter(hashes).most_common(1)[0][1]
        return most_common_count / len(responses)

    @staticmethod
    def exact_match(prediction: str, ground_truth: str) -> bool:
        """Check whether prediction and ground truth match after normalization."""
        if not prediction or not ground_truth:
            return False
        return prediction.strip().lower() == ground_truth.strip().lower()

    @staticmethod
    def field_accuracy(prediction: dict, ground_truth: dict) -> float:
        """Calculate the ratio of fields that match exactly."""
        if not ground_truth:
            return 0.0

        matches = 0
        total_keys = len(ground_truth)
        for key, expected_value in ground_truth.items():
            if key in prediction:
                predicted_value = prediction[key]
                if str(predicted_value).strip().lower() == str(expected_value).strip().lower():
                    matches += 1

        return matches / total_keys if total_keys > 0 else 0.0
