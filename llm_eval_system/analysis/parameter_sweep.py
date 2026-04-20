"""
Parameter Experimentation Engine
Runs systematic parameter sweeps and stores structured results for comparative analysis.

This module enables data-driven configuration optimization through controlled experimentation
and reproducible result storage.
"""

import csv
import json
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..paths import ARTIFACTS_DIR


@dataclass
class ExperimentConfig:
    """Configuration for a parameter sweep experiment."""
    experiment_id: str
    description: str
    test_cases: List[Dict[str, Any]]
    parameter_sweeps: Dict[str, List[float]]  # {"temperature": [0.0, 0.5, 1.0], ...}
    schema: Dict[str, Any]


@dataclass
class ExperimentRun:
    """A single run within an experiment (one combination of parameters)."""
    experiment_id: str
    run_id: str
    parameters: Dict[str, float]
    test_case_id: str
    timestamp: str
    result: Dict[str, Any]  # Full evaluation result


class ParameterExperimentEngine:
    """
    Orchestrates systematic parameter sweeps and manages experiment results.
    
    Design Philosophy:
    - Generate all parameter combinations (Cartesian product)
    - Store results in structured JSONL format for easy analysis
    - Provide utilities for run comparison and trend analysis
    - Enable reproducibility through configuration versioning
    """
    
    def __init__(self, results_dir: Optional[Path] = None):
        self.results_dir = Path(results_dir) if results_dir else ARTIFACTS_DIR / "experiments"
        self.results_dir.mkdir(parents=True, exist_ok=True)
    
    @staticmethod
    def generate_parameter_combinations(
        parameter_sweeps: Dict[str, List[float]]
    ) -> List[Dict[str, float]]:
        """
        Generates all combinations of parameters (Cartesian product).
        
        Example:
            sweeps = {"temperature": [0.0, 1.0], "top_p": [0.9, 1.0]}
            combinations = [
                {"temperature": 0.0, "top_p": 0.9},
                {"temperature": 0.0, "top_p": 1.0},
                {"temperature": 1.0, "top_p": 0.9},
                {"temperature": 1.0, "top_p": 1.0}
            ]
        """
        param_names = sorted(parameter_sweeps.keys())
        param_values = [parameter_sweeps[name] for name in param_names]
        
        combinations = []
        for values in product(*param_values):
            combo = dict(zip(param_names, values))
            combinations.append(combo)
        
        return combinations
    
    @staticmethod
    def estimate_experiment_size(
        parameter_sweeps: Dict[str, List[float]],
        num_test_cases: int
    ) -> int:
        """Estimates total number of runs needed."""
        num_combos = 1
        for values in parameter_sweeps.values():
            num_combos *= len(values)
        return num_combos * num_test_cases
    
    def save_run_results(
        self,
        experiment_id: str,
        runs: List[Dict[str, Any]]
    ) -> str:
        """
        Saves experiment run results to JSONL format.
        
        Returns path to results file.
        """
        results_file = self.results_dir / f"{experiment_id}_results.jsonl"

        with results_file.open('w', encoding='utf-8') as f:
            for run in runs:
                json_line = json.dumps(run, ensure_ascii=False)
                f.write(json_line + '\n')

        return str(results_file)
    
    def load_run_results(
        self,
        experiment_id: str
    ) -> List[Dict[str, Any]]:
        """Loads experiment results from JSONL file."""
        results_file = self.results_dir / f"{experiment_id}_results.jsonl"

        if not results_file.exists():
            return []
        
        runs = []
        with results_file.open('r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    runs.append(json.loads(line))
        
        return runs
    
    def save_experiment_config(
        self,
        config: ExperimentConfig
    ) -> str:
        """Saves experiment configuration for reproducibility."""
        config_file = self.results_dir / f"{config.experiment_id}_config.json"

        with config_file.open('w', encoding='utf-8') as f:
            json.dump({
                "experiment_id": config.experiment_id,
                "description": config.description,
                "parameter_sweeps": config.parameter_sweeps,
                "num_test_cases": len(config.test_cases),
                "schema": config.schema
            }, f, indent=2)

        return str(config_file)
    
    def export_to_csv(
        self,
        experiment_id: str,
        output_file: Optional[str] = None
    ) -> str:
        """
        Exports experiment results to CSV for analysis in spreadsheet tools.
        
        Returns path to CSV file.
        """
        runs = self.load_run_results(experiment_id)
        
        if not runs:
            raise ValueError(f"No results found for experiment {experiment_id}")
        
        output_path = Path(output_file) if output_file else self.results_dir / f"{experiment_id}_results.csv"
        
        # Flatten nested dictionaries for CSV export
        flattened_runs = []
        for run in runs:
            flat_run = self._flatten_dict(run)
            flattened_runs.append(flat_run)
        
        # Get all unique keys
        all_keys = set()
        for run in flattened_runs:
            all_keys.update(run.keys())
        
        # Sort keys for consistent column order
        fieldnames = sorted(all_keys)
        
        with output_path.open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(flattened_runs)

        return str(output_path)
    
    @staticmethod
    def _flatten_dict(d: Dict[str, Any], parent_key: str = '', sep: str = '_') -> Dict[str, Any]:
        """Flattens nested dictionaries for CSV export."""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(ParameterExperimentEngine._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                items.append((new_key, json.dumps(v)))
            else:
                items.append((new_key, v))
        return dict(items)
    
    def generate_comparison_table(
        self,
        experiment_id: str,
        parameter_name: str,
        metric_name: str,
        group_by_test_case: bool = False
    ) -> Dict[str, Any]:
        """
        Generates a comparison table showing how a metric varies with a parameter.
        
        Example output:
        {
            "parameter": "temperature",
            "metric": "exact_match",
            "table": [
                {"temperature": 0.0, "test_case_01": 0.95, "test_case_02": 0.80},
                {"temperature": 0.5, "test_case_01": 0.92, "test_case_02": 0.75}
            ]
        }
        """
        runs = self.load_run_results(experiment_id)
        
        if not runs:
            raise ValueError(f"No results found for experiment {experiment_id}")
        
        # Extract metric value from nested path
        def get_metric_value(result: Dict[str, Any], metric_path: str) -> Optional[float]:
            parts = metric_path.split(".")
            value = result
            for part in parts:
                if isinstance(value, dict):
                    value = value.get(part)
                else:
                    return None
            return float(value) if value is not None else None
        
        # Group by parameter value
        param_groups: Dict[float, Dict[str, List[float]]] = {}
        
        for run in runs:
            param_value = run.get("parameters", {}).get(parameter_name)
            test_case = run.get("test_case_id")
            metric_value = get_metric_value(run.get("result", {}), metric_name)
            
            if param_value is None or metric_value is None:
                continue
            
            if param_value not in param_groups:
                param_groups[param_value] = {}
            
            if test_case not in param_groups[param_value]:
                param_groups[param_value][test_case] = []
            
            param_groups[param_value][test_case].append(metric_value)
        
        # Convert to table format (average multiple runs per cell)
        table = []
        for param_val in sorted(param_groups.keys()):
            row = {parameter_name: param_val}
            test_cases = param_groups[param_val]
            
            for test_case, values in test_cases.items():
                avg_value = sum(values) / len(values)
                row[test_case] = avg_value
            
            # Add aggregate statistics
            all_values = []
            for values in test_cases.values():
                all_values.extend(values)
            
            if all_values:
                row["mean"] = sum(all_values) / len(all_values)
                row["min"] = min(all_values)
                row["max"] = max(all_values)
            
            table.append(row)
        
        return {
            "parameter": parameter_name,
            "metric": metric_name,
            "experiment_id": experiment_id,
            "table": table
        }
    
    def format_comparison_table_markdown(
        self,
        comparison: Dict[str, Any]
    ) -> str:
        """Formats comparison table as markdown for easy reading."""
        table_data = comparison["table"]
        
        if not table_data:
            return "No data available for comparison."
        
        lines = []
        lines.append(f"## {comparison['parameter']} vs {comparison['metric']}\n")
        
        # Get all columns from first row
        all_columns = sorted(table_data[0].keys())
        
        # Create header
        header = "| " + " | ".join(all_columns) + " |"
        separator = "| " + " | ".join(["---"] * len(all_columns)) + " |"
        
        lines.append(header)
        lines.append(separator)
        
        # Create rows
        for row in table_data:
            row_values = []
            for col in all_columns:
                val = row.get(col)
                if isinstance(val, float):
                    row_values.append(f"{val:.3f}")
                else:
                    row_values.append(str(val))
            
            row_str = "| " + " | ".join(row_values) + " |"
            lines.append(row_str)
        
        return "\n".join(lines)
    
    @staticmethod
    def compute_parameter_impact(
        runs: List[Dict[str, Any]],
        parameter_name: str,
        metric_name: str
    ) -> Dict[str, Any]:
        """
        Computes the impact of varying a parameter on a metric.
        
        Returns statistics showing how sensitive the metric is to the parameter.
        """
        values_by_param: Dict[float, List[float]] = {}
        
        for run in runs:
            param_val = run.get("parameters", {}).get(parameter_name)
            metric_path = metric_name.split(".")
            
            metric_val = run.get("result", {})
            for part in metric_path:
                if isinstance(metric_val, dict):
                    metric_val = metric_val.get(part)
                else:
                    break
            
            if param_val is not None and metric_val is not None:
                if param_val not in values_by_param:
                    values_by_param[param_val] = []
                values_by_param[param_val].append(float(metric_val))
        
        if not values_by_param:
            return {"error": "No data available"}
        
        # Compute statistics for each parameter value
        stats = {}
        for param_val in sorted(values_by_param.keys()):
            values = values_by_param[param_val]
            mean = sum(values) / len(values)
            if len(values) > 1:
                variance = sum((v - mean) ** 2 for v in values) / len(values)
                std_dev = variance ** 0.5
            else:
                std_dev = 0.0
            
            stats[param_val] = {
                "mean": mean,
                "std_dev": std_dev,
                "min": min(values),
                "max": max(values),
                "count": len(values)
            }
        
        # Compute overall sensitivity
        param_vals = sorted(stats.keys())
        metric_means = [stats[p]["mean"] for p in param_vals]
        
        # Simple sensitivity: (max - min) / max
        if max(metric_means) > 0:
            sensitivity = (max(metric_means) - min(metric_means)) / max(metric_means)
        else:
            sensitivity = 0.0
        
        return {
            "parameter": parameter_name,
            "metric": metric_name,
            "sensitivity": sensitivity,  # 0.0 = insensitive, 1.0 = highly sensitive
            "statistics_by_value": stats,
            "recommendation": ParameterExperimentEngine._sensitivity_recommendation(sensitivity)
        }
    
    @staticmethod
    def _sensitivity_recommendation(sensitivity: float) -> str:
        """Generates recommendation based on parameter sensitivity."""
        if sensitivity > 0.5:
            return "HIGH: This parameter significantly affects the metric. Careful tuning recommended."
        elif sensitivity > 0.2:
            return "MEDIUM: This parameter has moderate impact. Worth tuning for optimization."
        else:
            return "LOW: This parameter has minimal impact. Not a priority for tuning."


class ParameterSweepRunner:
    """
    High-level runner for executing parameter sweeps with the LLM evaluation system.
    Orchestrates calling the evaluator across all parameter combinations.
    """
    
    def __init__(self, prompt_builder, llm_client, evaluator_class, guardrails):
        self.prompt_builder = prompt_builder
        self.llm_client = llm_client
        self.evaluator_class = evaluator_class
        self.guardrails = guardrails
        self.engine = ParameterExperimentEngine()
    
    def run_sweep(
        self,
        experiment_id: str,
        test_cases: List[Dict[str, Any]],
        parameter_sweeps: Dict[str, List[float]],
        schema: Dict[str, Any],
        description: str = ""
    ) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Executes a complete parameter sweep experiment.
        
        Returns (results_file_path, results_list)
        """
        config = ExperimentConfig(
            experiment_id=experiment_id,
            description=description,
            test_cases=test_cases,
            parameter_sweeps=parameter_sweeps,
            schema=schema
        )
        
        # Save config for reproducibility
        self.engine.save_experiment_config(config)
        
        # Generate parameter combinations
        param_combinations = self.engine.generate_parameter_combinations(parameter_sweeps)
        
        print(f"Starting experiment '{experiment_id}'")
        print(f"Total combinations: {len(param_combinations)}")
        print(f"Total test cases: {len(test_cases)}")
        print(f"Total runs: {len(param_combinations) * len(test_cases)}")
        print("-" * 60)
        
        results = []
        
        for combo_idx, param_combo in enumerate(param_combinations):
            for test_idx, test_case in enumerate(test_cases):
                from datetime import datetime
                
                run_id = f"{experiment_id}_c{combo_idx}_t{test_idx}"
                
                # Run evaluation with these parameters
                sys_prompt = self.prompt_builder.get_system_prompt()
                user_prompt = self.prompt_builder.build_user_prompt(
                    context=test_case["context"],
                    criteria=test_case["criteria"],
                    schema=test_case["schema"]
                )
                
                # Call LLM with parameter combo
                response = self.llm_client.generate(
                    system_prompt=sys_prompt,
                    user_prompt=user_prompt,
                    temperature=param_combo.get("temperature", 0.0),
                    max_tokens=param_combo.get("max_tokens", 500),
                    top_p=param_combo.get("top_p", 1.0)
                )
                
                # Evaluate
                evaluator = self.evaluator_class(schema=test_case["schema"])
                eval_result = evaluator.evaluate_single(
                    prediction_text=response.content,
                    ground_truth=test_case.get("ground_truth")
                )
                
                # Store result
                run_record = {
                    "run_id": run_id,
                    "experiment_id": experiment_id,
                    "test_case_id": test_case["id"],
                    "parameters": param_combo,
                    "timestamp": datetime.now().isoformat(),
                    "evaluation": eval_result.model_dump(),
                    "latency_ms": response.latency_ms,
                    "context": test_case["context"],
                    "criteria": test_case["criteria"],
                    "ground_truth": test_case.get("ground_truth")
                }
                
                results.append(run_record)
                
                # Progress indicator
                progress = (combo_idx * len(test_cases) + test_idx + 1) / (len(param_combinations) * len(test_cases))
                print(f"Progress: {progress:.1%} | {run_id}", end='\r')
        
        print()  # New line after progress
        
        # Save results
        results_file = self.engine.save_run_results(experiment_id, results)
        print(f"[OK] Results saved to {results_file}")
        
        return results_file, results

