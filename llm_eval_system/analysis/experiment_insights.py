"""
Experiment Insights Module
Aggregates experiment results and generates human-readable, actionable insights.

This module transforms raw experiment data into structured analytical findings,
enabling evidence-driven decisions on model configuration and prompt design.
"""

import json
from typing import Dict, List, Any, Tuple, Optional
from collections import defaultdict
from dataclasses import dataclass, asdict


@dataclass
class ParameterTrend:
    """Represents a trend in model performance across a parameter sweep."""
    parameter_name: str
    parameter_values: List[float]
    metric_name: str
    metric_values: List[float]
    correlation: float  # Pearson correlation coefficient
    trend_direction: str  # "increasing", "decreasing", "flat"
    insight_text: str  # Human-readable finding


@dataclass
class ComparisonResult:
    """Result of comparing two experiment runs."""
    run_a_id: str
    run_b_id: str
    metrics: Dict[str, Dict[str, float]]  # {"metric": {"a": value, "b": value}}
    winner: str  # "run_a", "run_b", or "tie"
    summary: str  # Human-readable comparison


class ExperimentInsights:
    """
    Processes experiment results to extract actionable insights.
    
    Design Philosophy:
    - Move beyond raw metrics to interpretable findings
    - Quantify parameter sensitivity
    - Enable structured comparison of configurations
    - Generate reproducible, data-backed narratives
    """
    
    def __init__(self):
        pass
    
    @staticmethod
    def _calculate_correlation(values_x: List[float], values_y: List[float]) -> float:
        """
        Calculate Pearson correlation coefficient between two lists.
        Returns -1.0 to 1.0, or 0.0 if insufficient data.
        """
        if len(values_x) < 2 or len(values_y) < 2:
            return 0.0
        if len(values_x) != len(values_y):
            return 0.0
            
        # Remove NaN/None values
        pairs = [(x, y) for x, y in zip(values_x, values_y) if x is not None and y is not None]
        if len(pairs) < 2:
            return 0.0
            
        x_vals = [x for x, y in pairs]
        y_vals = [y for x, y in pairs]
        
        mean_x = sum(x_vals) / len(x_vals)
        mean_y = sum(y_vals) / len(y_vals)
        
        cov = sum((x - mean_x) * (y - mean_y) for x, y in pairs) / len(pairs)
        std_x = (sum((x - mean_x) ** 2 for x in x_vals) / len(x_vals)) ** 0.5
        std_y = (sum((y - mean_y) ** 2 for y in y_vals) / len(y_vals)) ** 0.5
        
        if std_x == 0 or std_y == 0:
            return 0.0
            
        return cov / (std_x * std_y)
    
    @staticmethod
    def _determine_trend(correlation: float) -> str:
        """Convert correlation to directional trend."""
        if correlation > 0.3:
            return "increasing"
        elif correlation < -0.3:
            return "decreasing"
        else:
            return "flat"
    
    @staticmethod
    def analyze_parameter_sensitivity(
        results: List[Dict[str, Any]],
        parameter_name: str,
        metric_name: str
    ) -> ParameterTrend:
        """
        Analyzes how a metric responds to parameter changes.
        
        Args:
            results: List of experiment runs with parameters and metrics
            parameter_name: Name of parameter to sweep (e.g., "temperature")
            metric_name: Name of metric to track (e.g., "exact_match")
        
        Returns:
            ParameterTrend object with correlation, direction, and insight text
        """
        # Extract parameter and metric values, maintaining order
        param_vals = []
        metric_vals = []
        
        for result in results:
            if parameter_name in result.get("parameters", {}):
                param_vals.append(float(result["parameters"][parameter_name]))
                
                # Navigate nested metric path (e.g., "evaluation.exact_match")
                metric_parts = metric_name.split(".")
                metric_val = result
                for part in metric_parts:
                    if isinstance(metric_val, dict):
                        metric_val = metric_val.get(part)
                    else:
                        metric_val = None
                        break
                
                if metric_val is not None:
                    metric_vals.append(float(metric_val))
                else:
                    metric_vals.append(None)
        
        # Calculate correlation
        correlation = ExperimentInsights._calculate_correlation(param_vals, metric_vals)
        trend = ExperimentInsights._determine_trend(correlation)
        
        # Generate human-readable insight
        insight_text = ExperimentInsights._generate_insight_text(
            parameter_name, metric_name, correlation, trend
        )
        
        return ParameterTrend(
            parameter_name=parameter_name,
            parameter_values=param_vals,
            metric_name=metric_name,
            metric_values=metric_vals,
            correlation=correlation,
            trend_direction=trend,
            insight_text=insight_text
        )
    
    @staticmethod
    def _generate_insight_text(
        param_name: str,
        metric_name: str,
        correlation: float,
        trend: str
    ) -> str:
        """Generate human-readable insight from statistical analysis."""
        metric_label = metric_name.replace(".", " ").replace("_", " ")
        param_label = param_name.replace("_", " ").title()
        
        strength = "strongly" if abs(correlation) > 0.7 else "moderately" if abs(correlation) > 0.4 else "weakly"
        
        if trend == "increasing":
            return f"Higher {param_label} {strength} increases {metric_label} (r={correlation:.2f})"
        elif trend == "decreasing":
            return f"Higher {param_label} {strength} decreases {metric_label} (r={correlation:.2f})"
        else:
            return f"{param_label} shows minimal correlation with {metric_label} (r={correlation:.2f})"
    
    @staticmethod
    def compare_runs(
        run_a: List[Dict[str, Any]],
        run_b: List[Dict[str, Any]],
        run_a_id: str = "A",
        run_b_id: str = "B",
        key_metrics: Optional[List[str]] = None
    ) -> ComparisonResult:
        """
        Compares two experiment runs and identifies which performed better.
        
        Args:
            run_a: Results from first experimental run
            run_b: Results from second experimental run
            run_a_id: Identifier for run A
            run_b_id: Identifier for run B
            key_metrics: List of metrics to compare (default: common metrics)
        
        Returns:
            ComparisonResult with head-to-head comparison
        """
        if key_metrics is None:
            key_metrics = ["exact_match", "schema_valid", "field_accuracy"]
        
        # Calculate averages for each metric
        metrics_comparison: Dict[str, Dict[str, float]] = {}
        
        for metric in key_metrics:
            # Flatten nested metric paths
            metric_path = metric.split(".")
            
            def extract_metric(result, path):
                val = result
                for key in path:
                    if isinstance(val, dict):
                        val = val.get(key)
                    else:
                        return None
                return val
            
            a_vals = [extract_metric(r, metric_path) for r in run_a]
            b_vals = [extract_metric(r, metric_path) for r in run_b]
            
            a_vals = [v for v in a_vals if v is not None and isinstance(v, (int, float))]
            b_vals = [v for v in b_vals if v is not None and isinstance(v, (int, float))]
            
            if a_vals and b_vals:
                a_avg = sum(a_vals) / len(a_vals)
                b_avg = sum(b_vals) / len(b_vals)
                metrics_comparison[metric] = {"a": a_avg, "b": b_avg}
        
        # Determine winner based on average performance across metrics
        a_score = sum(v["a"] for v in metrics_comparison.values()) / max(len(metrics_comparison), 1)
        b_score = sum(v["b"] for v in metrics_comparison.values()) / max(len(metrics_comparison), 1)
        
        if a_score > b_score * 1.05:  # 5% threshold to avoid ties
            winner = "run_a"
        elif b_score > a_score * 1.05:
            winner = "run_b"
        else:
            winner = "tie"
        
        summary = ExperimentInsights._generate_comparison_summary(
            run_a_id, run_b_id, winner, metrics_comparison
        )
        
        return ComparisonResult(
            run_a_id=run_a_id,
            run_b_id=run_b_id,
            metrics=metrics_comparison,
            winner=winner,
            summary=summary
        )
    
    @staticmethod
    def _generate_comparison_summary(
        run_a_id: str,
        run_b_id: str,
        winner: str,
        metrics: Dict[str, Dict[str, float]]
    ) -> str:
        """Generate human-readable comparison summary."""
        if winner == "run_a":
            return f"{run_a_id} outperforms {run_b_id} across metrics (avg score {sum(v['a'] for v in metrics.values())/len(metrics):.2%})"
        elif winner == "run_b":
            return f"{run_b_id} outperforms {run_a_id} across metrics (avg score {sum(v['b'] for v in metrics.values())/len(metrics):.2%})"
        else:
            return f"{run_a_id} and {run_b_id} perform equivalently across metrics"
    
    @staticmethod
    def aggregate_metrics(
        results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Aggregates metrics across all results in an experiment.
        
        Returns summary statistics:
        - Mean and std dev for each metric
        - Success rates (% tests passing criteria)
        - Error distributions
        """
        metrics_collection: Dict[str, List[float]] = defaultdict(list)
        error_counts: Dict[str, int] = defaultdict(int)
        
        for result in results:
            # Collect metrics
            if "evaluation" in result:
                eval_section = result["evaluation"]
                
                # Boolean metrics
                for metric_key in ["json_valid", "schema_valid", "exact_match"]:
                    if metric_key in eval_section:
                        val = 1.0 if eval_section[metric_key] else 0.0
                        metrics_collection[metric_key].append(val)
                
                # Float metrics
                if "field_accuracy" in eval_section:
                    metrics_collection["field_accuracy"].append(
                        float(eval_section["field_accuracy"])
                    )
                
                if "consistency_score" in eval_section:
                    metrics_collection["consistency_score"].append(
                        float(eval_section["consistency_score"])
                    )
                
                # Error tracking
                for error in result.get("errors", []):
                    error_counts[error] += 1
        
        # Compute aggregates
        aggregates: Dict[str, Any] = {
            "total_tests": len(results),
            "metric_statistics": {},
            "error_distribution": dict(error_counts)
        }
        
        for metric_name, values in metrics_collection.items():
            if values:
                mean_val = sum(values) / len(values)
                if len(values) > 1:
                    variance = sum((v - mean_val) ** 2 for v in values) / len(values)
                    std_dev = variance ** 0.5
                else:
                    std_dev = 0.0
                
                aggregates["metric_statistics"][metric_name] = {
                    "mean": mean_val,
                    "std_dev": std_dev,
                    "min": min(values),
                    "max": max(values),
                    "count": len(values)
                }
        
        return aggregates
    
    @staticmethod
    def generate_insights_report(results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generates a comprehensive insights report from experiment results.
        
        Returns:
            Structured report with:
            - Aggregated metrics
            - Parameter sensitivity analyses
            - Key findings and recommendations
        """
        # Aggregate metrics
        aggregates = ExperimentInsights.aggregate_metrics(results)
        
        # Analyze parameter sensitivity if data is available
        sensitivity_analyses = []
        
        # Check for temperature sweep
        if any("parameters" in r and "temperature" in r.get("parameters", {}) for r in results):
            sensitivity = ExperimentInsights.analyze_parameter_sensitivity(
                results, "temperature", "evaluation.exact_match"
            )
            sensitivity_analyses.append(asdict(sensitivity))
        
        # Check for max_tokens sweep
        if any("parameters" in r and "max_tokens" in r.get("parameters", {}) for r in results):
            sensitivity = ExperimentInsights.analyze_parameter_sensitivity(
                results, "max_tokens", "evaluation.field_accuracy"
            )
            sensitivity_analyses.append(asdict(sensitivity))
        
        # Generate key findings
        key_findings = ExperimentInsights._extract_key_findings(aggregates, sensitivity_analyses)
        
        return {
            "summary": {
                "total_tests": aggregates["total_tests"],
                "metrics_tracked": list(aggregates["metric_statistics"].keys())
            },
            "aggregated_metrics": aggregates["metric_statistics"],
            "parameter_sensitivity": sensitivity_analyses,
            "error_distribution": aggregates["error_distribution"],
            "key_findings": key_findings,
            "recommendations": ExperimentInsights._generate_recommendations(key_findings)
        }
    
    @staticmethod
    def _extract_key_findings(aggregates: Dict[str, Any], sensitivities: List[Dict[str, Any]]) -> List[str]:
        """Extract the most important findings from aggregate data."""
        findings = []
        
        metrics = aggregates.get("metric_statistics", {})
        
        # Identify problematic metrics
        for metric, stats in metrics.items():
            if stats["mean"] < 0.7:  # Below 70%
                findings.append(f"⚠️ {metric}: Low average performance ({stats['mean']:.1%})")
            elif stats["mean"] >= 0.95:
                findings.append(f"✓ {metric}: Consistently high performance ({stats['mean']:.1%})")
        
        # Identify strong parameter effects
        for sensitivity in sensitivities:
            if abs(sensitivity.get("correlation", 0)) > 0.6:
                findings.append(f"📊 {sensitivity['insight_text']}")
        
        # Identify error patterns
        errors = aggregates.get("error_distribution", {})
        if errors:
            top_error = max(errors.items(), key=lambda x: x[1])
            findings.append(f"❌ Most common error: {top_error[0]} ({top_error[1]} occurrences)")
        
        return findings if findings else ["No significant findings detected"]
    
    @staticmethod
    def _generate_recommendations(findings: List[str]) -> List[str]:
        """Generate actionable recommendations based on findings."""
        recommendations = []
        
        for finding in findings:
            if "Low average performance" in finding:
                recommendations.append("Consider adjusting model parameters or prompt engineering")
            elif "Consistently high performance" in finding:
                recommendations.append("Current configuration is production-ready for this metric")
            elif "strong correlation" in finding.lower():
                recommendations.append("Focus optimization efforts on this parameter")
            elif "Most common error" in finding:
                recommendations.append("Investigate error root cause and add guardrails")
        
        return recommendations if recommendations else ["Continue monitoring performance trends"]
