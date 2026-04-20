"""
Metrics Dashboard Logic
Aggregates metrics and generates summary reports for monitoring system performance.

This module provides production-grade analytics without UI, enabling programmatic
access to dashboards and automated reporting.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from collections import defaultdict


@dataclass
class MetricsSummary:
    """Aggregated metrics summary for a set of runs."""
    total_runs: int
    success_rate: float
    json_validity_rate: float
    schema_validity_rate: float
    average_accuracy: float
    consistency_score: float
    hallucination_rate: float
    average_latency_ms: float
    error_rate: float
    metric_breakdown: Dict[str, Dict[str, float]]


class MetricsDashboard:
    """
    Provides aggregated metrics and performance summaries.
    
    Design Philosophy:
    - Compute statistically sound aggregations
    - Support both overall and per-category analysis
    - Enable SLA monitoring
    - Generate alerts for performance degradation
    """
    
    @staticmethod
    def compute_summary(
        results: List[Dict[str, Any]]
    ) -> MetricsSummary:
        """
        Computes comprehensive summary metrics from experiment results.
        
        Returns aggregated statistics suitable for dashboards and monitoring.
        """
        if not results:
            return MetricsSummary(
                total_runs=0,
                success_rate=0.0,
                json_validity_rate=0.0,
                schema_validity_rate=0.0,
                average_accuracy=0.0,
                consistency_score=0.0,
                hallucination_rate=0.0,
                average_latency_ms=0.0,
                error_rate=0.0,
                metric_breakdown={}
            )
        
        total_runs = len(results)
        
        # Initialize collectors
        successful_runs = 0
        json_valid_count = 0
        schema_valid_count = 0
        accuracy_scores = []
        consistency_scores = []
        hallucination_flags = 0
        latency_values = []
        errors_count = 0
        
        # Collect metrics
        for result in results:
            evaluation = result.get("evaluation", {})
            
            # Success: valid JSON and no errors
            if evaluation.get("json_valid", False) and not evaluation.get("errors"):
                successful_runs += 1
            
            # JSON validity
            if evaluation.get("json_valid", False):
                json_valid_count += 1
            
            # Schema validity
            if evaluation.get("schema_valid", False):
                schema_valid_count += 1
            
            # Accuracy
            accuracy = evaluation.get("field_accuracy", 0.0)
            if isinstance(accuracy, (int, float)):
                accuracy_scores.append(float(accuracy))
            
            # Consistency
            consistency = evaluation.get("consistency_score")
            if consistency is not None:
                consistency_scores.append(float(consistency))
            
            # Hallucination
            if evaluation.get("hallucination_flag", False):
                hallucination_flags += 1
            
            # Latency
            if "latency_ms" in result:
                latency_values.append(float(result["latency_ms"]))
            
            # Errors
            if evaluation.get("errors"):
                errors_count += 1
        
        # Compute rates and averages
        success_rate = successful_runs / total_runs if total_runs > 0 else 0.0
        json_validity_rate = json_valid_count / total_runs if total_runs > 0 else 0.0
        schema_validity_rate = schema_valid_count / total_runs if total_runs > 0 else 0.0
        average_accuracy = sum(accuracy_scores) / len(accuracy_scores) if accuracy_scores else 0.0
        consistency_score = sum(consistency_scores) / len(consistency_scores) if consistency_scores else 0.0
        hallucination_rate = hallucination_flags / total_runs if total_runs > 0 else 0.0
        average_latency_ms = sum(latency_values) / len(latency_values) if latency_values else 0.0
        error_rate = errors_count / total_runs if total_runs > 0 else 0.0
        
        # Per-metric breakdown
        metric_breakdown = MetricsDashboard._compute_metric_breakdown(results)
        
        return MetricsSummary(
            total_runs=total_runs,
            success_rate=success_rate,
            json_validity_rate=json_validity_rate,
            schema_validity_rate=schema_validity_rate,
            average_accuracy=average_accuracy,
            consistency_score=consistency_score,
            hallucination_rate=hallucination_rate,
            average_latency_ms=average_latency_ms,
            error_rate=error_rate,
            metric_breakdown=metric_breakdown
        )
    
    @staticmethod
    def _compute_metric_breakdown(results: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
        """Compute detailed breakdown of metrics."""
        breakdown = defaultdict(lambda: {
            "total": 0,
            "pass": 0,
            "fail": 0,
            "pass_rate": 0.0
        })
        
        for result in results:
            evaluation = result.get("evaluation", {})
            
            # Track each key metric
            metrics_to_track = [
                ("json_valid", "JSON Validity"),
                ("schema_valid", "Schema Validity"),
                ("exact_match", "Exact Match"),
                ("hallucination_flag", "Hallucination Detection")
            ]
            
            for metric_key, metric_label in metrics_to_track:
                if metric_key in evaluation:
                    breakdown[metric_label]["total"] += 1
                    
                    # For boolean metrics
                    if metric_key == "hallucination_flag":
                        # This is special: we want hallucination=False to be a pass
                        if not evaluation[metric_key]:
                            breakdown[metric_label]["pass"] += 1
                        else:
                            breakdown[metric_label]["fail"] += 1
                    else:
                        if evaluation[metric_key]:
                            breakdown[metric_label]["pass"] += 1
                        else:
                            breakdown[metric_label]["fail"] += 1
        
        # Compute pass rates
        for metric_label in breakdown:
            total = breakdown[metric_label]["total"]
            if total > 0:
                breakdown[metric_label]["pass_rate"] = breakdown[metric_label]["pass"] / total
        
        return dict(breakdown)
    
    @staticmethod
    def compute_sla_compliance(
        summary: MetricsSummary,
        sla_targets: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Checks if system meets SLA (Service Level Agreement) targets.
        
        Default SLA targets:
        - Success rate: >= 95%
        - JSON validity: >= 99%
        - Average accuracy: >= 80%
        - Latency: <= 2000ms
        """
        if sla_targets is None:
            sla_targets = {
                "success_rate": 0.95,
                "json_validity_rate": 0.99,
                "average_accuracy": 0.80,
                "average_latency_ms": 2000.0,
                "hallucination_rate": 0.05  # Max 5% hallucination
            }
        
        compliance = {
            "overall_compliant": True,
            "checks": {}
        }
        
        # Success rate
        success_check = summary.success_rate >= sla_targets.get("success_rate", 0.95)
        compliance["checks"]["success_rate"] = {
            "target": sla_targets.get("success_rate"),
            "actual": summary.success_rate,
            "compliant": success_check
        }
        if not success_check:
            compliance["overall_compliant"] = False
        
        # JSON validity
        json_check = summary.json_validity_rate >= sla_targets.get("json_validity_rate", 0.99)
        compliance["checks"]["json_validity"] = {
            "target": sla_targets.get("json_validity_rate"),
            "actual": summary.json_validity_rate,
            "compliant": json_check
        }
        if not json_check:
            compliance["overall_compliant"] = False
        
        # Accuracy
        accuracy_check = summary.average_accuracy >= sla_targets.get("average_accuracy", 0.80)
        compliance["checks"]["accuracy"] = {
            "target": sla_targets.get("average_accuracy"),
            "actual": summary.average_accuracy,
            "compliant": accuracy_check
        }
        if not accuracy_check:
            compliance["overall_compliant"] = False
        
        # Latency
        latency_check = summary.average_latency_ms <= sla_targets.get("average_latency_ms", 2000.0)
        compliance["checks"]["latency"] = {
            "target": sla_targets.get("average_latency_ms"),
            "actual": summary.average_latency_ms,
            "compliant": latency_check
        }
        if not latency_check:
            compliance["overall_compliant"] = False
        
        # Hallucination rate
        hallucination_check = summary.hallucination_rate <= sla_targets.get("hallucination_rate", 0.05)
        compliance["checks"]["hallucination"] = {
            "target": sla_targets.get("hallucination_rate"),
            "actual": summary.hallucination_rate,
            "compliant": hallucination_check
        }
        if not hallucination_check:
            compliance["overall_compliant"] = False
        
        return compliance
    
    @staticmethod
    def generate_summary_report(
        summary: MetricsSummary,
        sla_compliance: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generates human-readable summary report."""
        lines = []
        lines.append("=" * 70)
        lines.append("METRICS SUMMARY REPORT")
        lines.append("=" * 70)
        
        lines.append(f"\nOverall Performance")
        lines.append("-" * 70)
        lines.append(f"Total Runs:           {summary.total_runs}")
        lines.append(f"Success Rate:         {summary.success_rate:.1%}")
        lines.append(f"JSON Validity Rate:   {summary.json_validity_rate:.1%}")
        lines.append(f"Schema Validity Rate: {summary.schema_validity_rate:.1%}")
        lines.append(f"Average Accuracy:     {summary.average_accuracy:.1%}")
        lines.append(f"Consistency Score:    {summary.consistency_score:.1%}")
        lines.append(f"Hallucination Rate:   {summary.hallucination_rate:.1%}")
        lines.append(f"Average Latency:      {summary.average_latency_ms:.1f}ms")
        lines.append(f"Error Rate:           {summary.error_rate:.1%}")
        
        # Per-metric breakdown
        if summary.metric_breakdown:
            lines.append(f"\nPer-Metric Analysis")
            lines.append("-" * 70)
            for metric, stats in summary.metric_breakdown.items():
                lines.append(f"{metric:30s} Pass Rate: {stats.get('pass_rate', 0):.1%} ({stats.get('pass', 0)}/{stats.get('total', 0)})")
        
        # SLA Compliance
        if sla_compliance:
            lines.append(f"\nSLA Compliance")
            lines.append("-" * 70)
            
            if sla_compliance.get("overall_compliant"):
                lines.append("[OK] COMPLIANT")
            else:
                lines.append("[FAIL] NON-COMPLIANT")
            
            for check_name, check_result in sla_compliance.get("checks", {}).items():
                status = "[OK]" if check_result.get("compliant") else "[FAIL]"
                actual = check_result.get("actual", 0)
                target = check_result.get("target", 0)
                
                if isinstance(actual, float) and isinstance(target, float):
                    lines.append(f"{status} {check_name:30s} {actual:.3f} / {target:.3f}")
                else:
                    lines.append(f"{status} {check_name:30s} {actual} / {target}")
        
        lines.append("\n" + "=" * 70)
        return "\n".join(lines)
    
    @staticmethod
    def compute_performance_trends(
        results_by_experiment: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """
        Compares performance across multiple experiments to detect trends.
        
        Returns trend analysis showing improvement/degradation over time.
        """
        summaries = {
            exp_id: MetricsDashboard.compute_summary(results)
            for exp_id, results in results_by_experiment.items()
        }
        
        # Extract trends
        trends = {
            "success_rate_trend": [],
            "accuracy_trend": [],
            "hallucination_trend": []
        }
        
        for exp_id in sorted(results_by_experiment.keys()):
            summary = summaries[exp_id]
            trends["success_rate_trend"].append({
                "experiment": exp_id,
                "value": summary.success_rate
            })
            trends["accuracy_trend"].append({
                "experiment": exp_id,
                "value": summary.average_accuracy
            })
            trends["hallucination_trend"].append({
                "experiment": exp_id,
                "value": summary.hallucination_rate
            })
        
        # Compute trend direction
        def compute_direction(values_list: List[Dict[str, Any]]) -> str:
            if len(values_list) < 2:
                return "insufficient_data"
            
            recent_value = values_list[-1]["value"]
            previous_value = values_list[-2]["value"]
            
            diff = recent_value - previous_value
            if diff > 0.05:
                return "improving"
            elif diff < -0.05:
                return "degrading"
            else:
                return "stable"
        
        return {
            "success_rate": {
                "trend": trends["success_rate_trend"],
                "direction": compute_direction(trends["success_rate_trend"])
            },
            "accuracy": {
                "trend": trends["accuracy_trend"],
                "direction": compute_direction(trends["accuracy_trend"])
            },
            "hallucination": {
                "trend": trends["hallucination_trend"],
                "direction": compute_direction(trends["hallucination_trend"])
            }
        }
    
    @staticmethod
    def generate_alerts(
        summary: MetricsSummary,
        sla_compliance: Dict[str, Any]
    ) -> List[str]:
        """
        Generates alert messages for critical performance issues.
        """
        alerts = []
        
        # Critical alerts (SLA violations)
        for check_name, check_result in sla_compliance.get("checks", {}).items():
            if not check_result.get("compliant"):
                actual = check_result.get("actual", 0)
                target = check_result.get("target", 0)
                alerts.append(
                    f"[CRITICAL] {check_name} below SLA (actual: {actual:.2%}, target: {target:.2%})"
                )
        
        # Warning alerts (approaching SLA)
        if summary.success_rate < 0.97:  # Approaching 95% target
            alerts.append(f"[WARNING] Success rate declining ({summary.success_rate:.1%})")
        
        if summary.hallucination_rate > 0.03:  # Approaching 5% target
            alerts.append(f"[WARNING] Hallucination rate elevated ({summary.hallucination_rate:.1%})")
        
        if summary.average_latency_ms > 1500:  # Approaching 2000ms target
            alerts.append(f"[WARNING] Latency approaching SLA limit ({summary.average_latency_ms:.1f}ms)")
        
        # Info alerts (positive)
        if summary.success_rate > 0.98:
            alerts.append(f"[OK] INFO: Strong success rate ({summary.success_rate:.1%})")
        
        if summary.hallucination_rate < 0.01:
            alerts.append(f"[OK] INFO: Low hallucination rate ({summary.hallucination_rate:.1%})")
        
        return alerts if alerts else ["[OK] No alerts - system operating normally"]
    
    @staticmethod
    def export_metrics_json(
        summary: MetricsSummary,
        sla_compliance: Dict[str, Any],
        experiment_id: str
    ) -> Dict[str, Any]:
        """Exports metrics in JSON format for integration with monitoring systems."""
        return {
            "experiment_id": experiment_id,
            "summary": {
                "total_runs": summary.total_runs,
                "success_rate": summary.success_rate,
                "json_validity_rate": summary.json_validity_rate,
                "schema_validity_rate": summary.schema_validity_rate,
                "average_accuracy": summary.average_accuracy,
                "consistency_score": summary.consistency_score,
                "hallucination_rate": summary.hallucination_rate,
                "average_latency_ms": summary.average_latency_ms,
                "error_rate": summary.error_rate
            },
            "sla_compliance": sla_compliance,
            "metric_breakdown": summary.metric_breakdown
        }


