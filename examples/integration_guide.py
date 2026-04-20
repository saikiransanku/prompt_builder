"""
INTEGRATION GUIDE: Connecting New Modules to Your LLM Evaluation System

This document shows how to integrate the four new production-grade modules
into your existing workflow.
"""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# ============================================================================
# 1. COMPLETE WORKFLOW EXAMPLE: Full Pipeline with All New Modules
# ============================================================================

from llm_eval_system.core.prompt_builder import PromptBuilder
from llm_eval_system.core.llm_client import LLMClient
from llm_eval_system.core.guardrails import Guardrails
from llm_eval_system.core.evaluator import Evaluator

# NEW IMPORTS
from llm_eval_system.analysis.parameter_sweep import ParameterSweepRunner
from llm_eval_system.analysis.experiment_insights import ExperimentInsights
from llm_eval_system.analysis.failure_analysis import FailureAnalyzer
from llm_eval_system.analysis.metrics_dashboard import MetricsDashboard
import json
from datetime import datetime


def main_integrated_workflow():
    """
    Complete workflow showing all new modules working together.
    This is production-grade, not just a demo.
    """
    
    print("=" * 80)
    print("INTEGRATED LLM EVALUATION PIPELINE - Production Workflow")
    print("=" * 80)
    
    # ========================================================================
    # STEP 1: Load Data & Initialize Components
    # ========================================================================
    
    print("\n[STEP 1] Initializing system components...")
    
    # Load test cases
    with open(ROOT / 'data' / 'test_cases.json', 'r', encoding='utf-8') as f:
        test_cases = json.load(f)
    
    # Initialize builders and clients
    builder = PromptBuilder()
    llm_client = LLMClient()
    schema = test_cases[0]['schema']
    
    print(f"âœ“ Loaded {len(test_cases)} test cases")
    print(f"âœ“ Schema: {list(schema.get('properties', {}).keys())}")
    
    # ========================================================================
    # STEP 2: Run Parameter Sweep Experiment (NEW: parameter_sweep.py)
    # ========================================================================
    
    print("\n[STEP 2] Running parameter sweep experiment...")
    
    sweep_runner = ParameterSweepRunner(builder, llm_client, Evaluator, Guardrails)
    
    results_file, results = sweep_runner.run_sweep(
        experiment_id="production_sweep_v1",
        test_cases=test_cases,
        parameter_sweeps={
            "temperature": [0.0, 0.5, 1.0],
            # "top_p": [0.9, 1.0],  # Can add more parameters
            # "max_tokens": [256, 512]
        },
        schema=schema,
        description="Production temperature sensitivity analysis"
    )
    
    print(f"âœ“ Completed {len(results)} evaluation runs")
    print(f"âœ“ Results stored in: {results_file}")
    
    # ========================================================================
    # STEP 3: Analyze Failures (NEW: failure_analysis.py)
    # ========================================================================
    
    print("\n[STEP 3] Analyzing failures and categorizing root causes...")
    
    analyzer = FailureAnalyzer()
    failure_report = analyzer.analyze_failures(results, schema)
    
    print(f"âœ“ Detected {failure_report.total_failures} failures")
    print(f"  Breakdown:")
    for ftype, count in failure_report.failure_breakdown.items():
        print(f"    - {ftype}: {count}")
    
    print(f"\n  Common patterns detected:")
    for pattern in failure_report.common_patterns[:3]:
        print(f"    â€¢ {pattern}")
    
    print(f"\n  Recommended actions:")
    for idx, action in enumerate(failure_report.prioritized_actions[:3], 1):
        print(f"    {idx}. {action}")
    
    # Generate markdown report
    failure_markdown = analyzer.generate_failure_report_markdown(failure_report)
    with open('artifacts/experiments/failure_report.md', 'w') as f:
        f.write(failure_markdown)
    
    # ========================================================================
    # STEP 4: Extract Experiment Insights (NEW: experiment_insights.py)
    # ========================================================================
    
    print("\n[STEP 4] Computing experiment insights and trends...")
    
    insights = ExperimentInsights()
    insights_report = insights.generate_insights_report(results)
    
    print(f"âœ“ Analyzed {insights_report['summary']['total_tests']} test cases")
    print(f"âœ“ Metrics tracked: {', '.join(insights_report['summary']['metrics_tracked'])}")
    
    print(f"\n  Key findings:")
    for finding in insights_report['key_findings'][:5]:
        print(f"    {finding}")
    
    # Detailed parameter sensitivity analysis
    print(f"\n  Parameter sensitivity analysis:")
    for param_analysis in insights_report['parameter_sensitivity']:
        print(f"    â€¢ {param_analysis['insight_text']}")
        print(f"      Correlation: {param_analysis['correlation']:.2f}")
    
    # Save insights
    with open('artifacts/experiments/insights_report.json', 'w') as f:
        json.dump(insights_report, f, indent=2)
    
    # ========================================================================
    # STEP 5: Generate Metrics Dashboard (NEW: metrics_dashboard.py)
    # ========================================================================
    
    print("\n[STEP 5] Computing aggregated metrics and SLA compliance...")
    
    dashboard = MetricsDashboard()
    summary = dashboard.compute_summary(results)
    
    print(f"âœ“ Summary Metrics:")
    print(f"  â€¢ Success Rate: {summary.success_rate:.1%}")
    print(f"  â€¢ JSON Validity: {summary.json_validity_rate:.1%}")
    print(f"  â€¢ Average Accuracy: {summary.average_accuracy:.1%}")
    print(f"  â€¢ Hallucination Rate: {summary.hallucination_rate:.1%}")
    print(f"  â€¢ Average Latency: {summary.average_latency_ms:.1f}ms")
    
    # Check SLA compliance
    sla_targets = {
        "success_rate": 0.95,
        "json_validity_rate": 0.99,
        "average_accuracy": 0.85,
        "average_latency_ms": 2000.0,
        "hallucination_rate": 0.05
    }
    
    compliance = dashboard.compute_sla_compliance(summary, sla_targets)
    
    print(f"\nâœ“ SLA Compliance Status: {'âœ… COMPLIANT' if compliance['overall_compliant'] else 'âŒ NON-COMPLIANT'}")
    
    non_compliant = [name for name, check in compliance['checks'].items() if not check['compliant']]
    if non_compliant:
        print(f"  Violations: {', '.join(non_compliant)}")
    
    # Generate alerts
    alerts = dashboard.generate_alerts(summary, compliance)
    print(f"\nâœ“ Alerts and Notifications:")
    for alert in alerts[:5]:
        print(f"  {alert}")
    
    # Generate full report
    full_report = dashboard.generate_summary_report(summary, compliance)
    print(f"\n{full_report}")
    
    # Export for monitoring systems
    metrics_export = dashboard.export_metrics_json(summary, compliance, "production_sweep_v1")
    with open('artifacts/experiments/metrics_export.json', 'w') as f:
        json.dump(metrics_export, f, indent=2)
    
    # ========================================================================
    # STEP 6: Generate Comparison Tables & Export Data
    # ========================================================================
    
    print("\n[STEP 6] Generating comparison tables and exporting results...")
    
    # Create comparison table
    engine = sweep_runner.engine
    comparison = engine.generate_comparison_table(
        experiment_id="production_sweep_v1",
        parameter_name="temperature",
        metric_name="evaluation.exact_match"
    )
    
    table_md = engine.format_comparison_table_markdown(comparison)
    print("\n" + table_md)
    
    # Export to CSV for spreadsheet analysis
    csv_file = engine.export_to_csv("production_sweep_v1")
    print(f"\nâœ“ Exported results to CSV: {csv_file}")
    
    # ========================================================================
    # STEP 7: Decision Support - What to Do Next?
    # ========================================================================
    
    print("\n[STEP 7] Recommendations for production deployment...")
    print("=" * 80)
    
    # Analyze readiness
    readiness_score = 0.0
    total_checks = 5
    
    checks = {
        "JSON Validity": summary.json_validity_rate > 0.99,
        "Schema Compliance": summary.schema_validity_rate > 0.95,
        "Accuracy Target": summary.average_accuracy > 0.85,
        "Hallucination Control": summary.hallucination_rate < 0.05,
        "SLA Compliance": compliance['overall_compliant']
    }
    
    for check_name, passed in checks.items():
        status = "âœ…" if passed else "âš ï¸"
        print(f"{status} {check_name}: {'PASS' if passed else 'FAIL'}")
        readiness_score += passed
    
    readiness_pct = (readiness_score / total_checks) * 100
    print(f"\nProduction Readiness: {readiness_pct:.0f}%")
    
    if readiness_pct >= 80:
        print("Status: ðŸŸ¢ APPROVED FOR PRODUCTION")
    elif readiness_pct >= 60:
        print("Status: ðŸŸ¡ CONDITIONAL - Fix identified issues before deploy")
    else:
        print("Status: ðŸ”´ NOT READY - Major improvements needed")
    
    # ========================================================================
    # STEP 8: Save Complete Analysis Package
    # ========================================================================
    
    print("\n[STEP 8] Saving complete analysis package...")
    
    package = {
        "experiment_id": "production_sweep_v1",
        "timestamp": datetime.now().isoformat(),
        "summary_metrics": {
            "success_rate": summary.success_rate,
            "accuracy": summary.average_accuracy,
            "json_validity": summary.json_validity_rate,
            "hallucination_rate": summary.hallucination_rate,
            "latency_ms": summary.average_latency_ms
        },
        "sla_compliance": compliance,
        "key_findings": insights_report['key_findings'],
        "failure_breakdown": failure_report.failure_breakdown,
        "readiness_score": readiness_pct,
        "recommendations": failure_report.prioritized_actions[:3]
    }
    
    with open('artifacts/experiments/analysis_package.json', 'w') as f:
        json.dump(package, f, indent=2)
    
    print("âœ“ Analysis package saved to: artifacts/experiments/analysis_package.json")
    print("\nGenerated Files:")
    print("  â€¢ artifacts/experiments/failure_report.md")
    print("  â€¢ artifacts/experiments/insights_report.json")
    print("  â€¢ artifacts/experiments/metrics_export.json")
    print("  â€¢ artifacts/experiments/analysis_package.json")
    print("  â€¢ artifacts/experiments/<exp_id>_results.csv")
    
    print("\n" + "=" * 80)
    print("INTEGRATED WORKFLOW COMPLETE")
    print("=" * 80)
    
    return {
        "results": results,
        "failure_report": failure_report,
        "insights": insights_report,
        "metrics_summary": summary,
        "sla_compliance": compliance
    }


# ============================================================================
# 2. MINIMAL EXAMPLE: Quick Integration (Just the essentials)
# ============================================================================

def quick_analysis_example(results):
    """
    Minimal example showing how to add analysis to existing code.
    Just add these 4 lines to get immediate insights!
    """
    
    from llm_eval_system.analysis.experiment_insights import ExperimentInsights
    from llm_eval_system.analysis.failure_analysis import FailureAnalyzer
    from llm_eval_system.analysis.metrics_dashboard import MetricsDashboard
    
    # One-liner for each analysis type:
    insights = ExperimentInsights().generate_insights_report(results)
    failures = FailureAnalyzer().analyze_failures(results, schema={})
    summary = MetricsDashboard().compute_summary(results)
    
    print(f"Success Rate: {summary.success_rate:.1%}")
    print(f"Top Finding: {insights['key_findings'][0]}")
    print(f"Failures: {failures.total_failures}")


# ============================================================================
# 3. FASTAPI INTEGRATION: Adding analysis to REST API
# ============================================================================

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

class EvaluationRequest(BaseModel):
    context: str
    criteria: str
    schema_def: dict


# Store results for batch analysis
evaluation_results = []


@app.post("/evaluate")
def evaluate(request: EvaluationRequest):
    """Enhanced evaluation endpoint with insights."""
    
    # ... existing evaluation code ...
    eval_result = evaluator.evaluate_single(prediction_text=response.content)
    
    # Store for later analysis
    run_record = {
        "timestamp": datetime.now().isoformat(),
        "context": request.context,
        "evaluation": eval_result.model_dump(),
        "latency_ms": response.latency_ms
    }
    evaluation_results.append(run_record)
    
    return {
        "success": True,
        "evaluation": eval_result.model_dump()
    }


@app.get("/analytics/summary")
def get_summary():
    """NEW: Get aggregated analytics across all evaluations."""
    
    if not evaluation_results:
        return {"error": "No evaluation data yet"}
    
    summary = MetricsDashboard.compute_summary(evaluation_results)
    return {
        "total_evaluations": summary.total_runs,
        "success_rate": summary.success_rate,
        "accuracy": summary.average_accuracy,
        "hallucination_rate": summary.hallucination_rate
    }


@app.get("/analytics/failures")
def get_failure_analysis():
    """NEW: Get failure analysis."""
    
    if not evaluation_results:
        return {"error": "No evaluation data yet"}
    
    report = FailureAnalyzer().analyze_failures(evaluation_results, schema={})
    return {
        "total_failures": report.total_failures,
        "breakdown": report.failure_breakdown,
        "top_patterns": report.common_patterns[:3]
    }


@app.get("/analytics/sla-status")
def check_sla():
    """NEW: Check SLA compliance."""
    
    if not evaluation_results:
        return {"error": "No evaluation data yet"}
    
    summary = MetricsDashboard.compute_summary(evaluation_results)
    compliance = MetricsDashboard.compute_sla_compliance(summary)
    
    return {
        "compliant": compliance["overall_compliant"],
        "violations": [k for k, v in compliance["checks"].items() if not v["compliant"]],
        "details": compliance["checks"]
    }


# ============================================================================
# 4. CI/CD INTEGRATION: Automated Evaluation Pipeline
# ============================================================================

"""
# .github/workflows/llm-evaluation.yml

name: LLM Evaluation Pipeline
on: [push, pull_request]

jobs:
  evaluate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.10'
      
      - name: Install dependencies
        run: pip install -r requirements.txt
      
      - name: Run parameter sweep
        run: |
          python -c "from main import main_integrated_workflow; main_integrated_workflow()"
      
      - name: Check SLA compliance
        run: |
          python -c "
          import json
          with open('artifacts/experiments/analysis_package.json') as f:
              pkg = json.load(f)
          if not pkg.get('sla_compliance', {}).get('overall_compliant'):
              print('âŒ SLA violation detected')
              exit(1)
          "
      
      - name: Upload results
        if: always()
        uses: actions/upload-artifact@v2
        with:
          name: evaluation-results
          path: artifacts/experiments/
      
      - name: Comment on PR
        if: github.event_name == 'pull_request'
        uses: actions/github-script@v6
        with:
          script: |
            const fs = require('fs');
            const data = JSON.parse(fs.readFileSync('artifacts/experiments/analysis_package.json', 'utf8'));
            github.rest.issues.createComment({
              issue_number: context.issue.number,
              owner: context.repo.owner,
              repo: context.repo.repo,
              body: `
                ## ðŸ“Š LLM Evaluation Results
                - **Success Rate:** ${(data.summary_metrics.success_rate * 100).toFixed(1)}%
                - **Accuracy:** ${(data.summary_metrics.accuracy * 100).toFixed(1)}%
                - **SLA Compliant:** ${data.sla_compliance.overall_compliant ? 'âœ…' : 'âŒ'}
              `
            });
"""


# ============================================================================
# 5. CODE QUALITY: Type hints and documentation patterns
# ============================================================================

"""
TYPING CONVENTIONS USED IN NEW MODULES:

1. From typing import: Dict, List, Any, Optional, Tuple
2. All function signatures include return types
3. Dataclass for structured outputs (not plain dicts)

Example:
    def analyze_parameter_sensitivity(
        results: List[Dict[str, Any]],
        parameter_name: str,
        metric_name: str
    ) -> ParameterTrend:  # Typed return

4. Docstrings follow numpy style:
    
    Args:
        param_name: Description
        
    Returns:
        Description of return type
        
    Raises:
        ValueError: When...

5. Constants and defaults are defined at module level
6. Internal helper methods prefixed with underscore
"""


# ============================================================================
# 6. DEBUGGING & TROUBLESHOOTING
# ============================================================================

def debug_results(results, verbose=True):
    """
    Debug helper to understand what's happening in results.
    """
    print(f"Total results: {len(results)}")
    
    if not results:
        print("ERROR: No results to analyze")
        return
    
    # Sample structure
    first_result = results[0]
    print("\nResult structure:")
    for key in first_result.keys():
        print(f"  â€¢ {key}: {type(first_result[key]).__name__}")
    
    # Check for common issues
    issues = []
    
    invalid_json_count = sum(1 for r in results if not r.get('evaluation', {}).get('is_valid_json', True))
    if invalid_json_count > 0:
        issues.append(f"âŒ {invalid_json_count} results with invalid JSON")
    
    missing_metrics = sum(1 for r in results if 'evaluation' not in r)
    if missing_metrics > 0:
        issues.append(f"âš ï¸ {missing_metrics} results missing evaluation data")
    
    if issues:
        print("\nIssues detected:")
        for issue in issues:
            print(f"  {issue}")
    else:
        print("\nâœ… Data structure looks clean")


# ============================================================================
# MAIN: Run the complete workflow
# ============================================================================

if __name__ == "__main__":
    """
    Execute complete integrated workflow.
    
    To run:
        python scripts/integrated_workflow.py
    """
    
    try:
        analysis_results = main_integrated_workflow()
        print("\nâœ… SUCCESS: All analyses completed successfully")
        
    except Exception as e:
        print(f"\nâŒ ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)


