# QUICK REFERENCE GUIDE

## 📦 Complete Delivery

### Core Modules (Production Code)

| File | Lines | Purpose | Key Classes |
|------|-------|---------|-------------|
| `core/experiment_insights.py` | 350 | Statistical analysis & trend detection | `ExperimentInsights`, `ParameterTrend`, `ComparisonResult` |
| `core/failure_analysis.py` | 420 | Failure categorization & diagnosis | `FailureAnalyzer`, `FailureCase`, `FailureAnalysisReport` |
| `core/parameter_sweep.py` | 420 | Systematic experimentation | `ParameterExperimentEngine`, `ParameterSweepRunner`, `ExperimentConfig` |
| `core/metrics_dashboard.py` | 380 | SLA monitoring & alerting | `MetricsDashboard`, `MetricsSummary` |

**Total Production Code:** 1,570 lines

### Documentation (4,200+ lines)

| File | Purpose | Length |
|------|---------|--------|
| `README_PRODUCTION.md` | Architecture, features, design decisions | 400 lines |
| `ANALYSIS_SAMPLE.md` | 10 worked examples of outputs | 500 lines |
| `INTEGRATION_GUIDE.py` | Complete integration patterns | 400 lines |
| `UPGRADE_SUMMARY.md` | This summary & impact analysis | 350 lines |

### Sample Data

| File | Purpose | Content |
|------|---------|---------|
| `experiments/sample_results.jsonl` | Real experiment data | 6 evaluation runs showing temperature sweep |

---

## 🚀 Quick Start (5 minutes)

### 1. Load and Analyze Results

```python
import json
from core.experiment_insights import ExperimentInsights
from core.failure_analysis import FailureAnalyzer
from core.metrics_dashboard import MetricsDashboard

# Load sample results
with open('experiments/sample_results.jsonl') as f:
    results = [json.loads(line) for line in f]

# Get metrics
summary = MetricsDashboard.compute_summary(results)
print(f"Success Rate: {summary.success_rate:.1%}")

# Find failures
from experiments.test_cases import test_cases  # You already have this
failures = FailureAnalyzer().analyze_failures(results, test_cases[0]['schema'])
print(f"Failures: {failures.total_failures}")

# Get insights
insights = ExperimentInsights().generate_insights_report(results)
print(f"Key Findings: {insights['key_findings']}")
```

### 2. Run Your Own Experiment

```python
from core.parameter_sweep import ParameterSweepRunner

runner = ParameterSweepRunner(builder, llm_client, Evaluator, Guardrails)
results_file, results = runner.run_sweep(
    experiment_id="my_experiment",
    test_cases=test_cases,
    parameter_sweeps={"temperature": [0.0, 0.5, 1.0]},
    schema=schema
)

# Automatically generates analysis
insights = ExperimentInsights().generate_insights_report(results)
```

### 3. Check Production Readiness

```python
from core.metrics_dashboard import MetricsDashboard

summary = MetricsDashboard.compute_summary(results)
compliance = MetricsDashboard.compute_sla_compliance(summary)

print(MetricsDashboard.generate_summary_report(summary, compliance))
```

---

## 📊 What Each Module Does

### ExperimentInsights
**Input:** List of experiment results
**Output:** Statistical findings, trends, recommendations
**Use Case:** "What does the data tell us?"

```python
# Detect parameter sensitivity
sensitivity = insights.analyze_parameter_sensitivity(
    results, "temperature", "evaluation.exact_match"
)
# Returns: correlation=-0.71, trend="decreasing", insight_text="..."

# Compare two runs
comparison = insights.compare_runs(run_a, run_b)
# Returns: winner="run_a", summary="Run A is 15% better"

# Full report
report = insights.generate_insights_report(results)
# Returns: key_findings, recommendations, metrics breakdown
```

### FailureAnalyzer
**Input:** List of results + schema
**Output:** Categorized failures + remediation suggestions
**Use Case:** "Why did this fail and what do we do about it?"

```python
# Analyze failures
report = analyzer.analyze_failures(results, schema)
# Returns: failure_breakdown, severity levels, recommended actions

# Get markdown report
markdown = analyzer.generate_failure_report_markdown(report)
```

### ParameterExperimentEngine
**Input:** Parameter sweeps + test cases
**Output:** JSONL results + comparison tables
**Use Case:** "How does parameter X affect metric Y?"

```python
# Generate combinations
combos = engine.generate_parameter_combinations({
    "temperature": [0.0, 0.5, 1.0],
    "max_tokens": [256, 512]
})
# Returns: 6 parameter combinations

# Export and analyze
csv_file = engine.export_to_csv("experiment_id")
comparison = engine.generate_comparison_table(
    "experiment_id", "temperature", "evaluation.exact_match"
)
```

### MetricsDashboard
**Input:** List of results
**Output:** SLA compliance, alerts, trends
**Use Case:** "Is the system production-ready?"

```python
# Summary metrics
summary = dashboard.compute_summary(results)
# Returns: success_rate, accuracy, consistency, hallucination_rate

# SLA check
compliance = dashboard.compute_sla_compliance(summary)
# Returns: compliant status + violation details

# Alerts
alerts = dashboard.generate_alerts(summary, compliance)
# Returns: list of alert messages
```

---

## 🎯 Use Cases & Solutions

### Use Case 1: "Did my prompt change help?"
```python
# Run comparison
comparison = insights.compare_runs(old_results, new_results)
print(comparison.summary)  # "New prompt 15% better"
```

### Use Case 2: "Why are tests failing?"
```python
# Analyze failures
report = analyzer.analyze_failures(results, schema)
for failure in report.failures[:5]:
    print(f"{failure.failure_type}: {failure.diagnosis}")
    print(f"Fix: {failure.suggestions[0]}")
```

### Use Case 3: "What parameter should I tune?"
```python
# Test sensitivity
sensitivity = insights.analyze_parameter_sensitivity(
    results, "temperature", "exact_match"
)
print(f"Temperature sensitivity: {sensitivity.correlation:.2f}")
# -0.71 = HIGH sensitivity, worth tuning
# 0.05 = LOW sensitivity, skip it
```

### Use Case 4: "Are we production-ready?"
```python
# Check SLA
compliance = dashboard.compute_sla_compliance(summary)
if compliance['overall_compliant']:
    print("✅ READY FOR PRODUCTION")
else:
    violations = [k for k,v in compliance['checks'].items() if not v['compliant']]
    print(f"❌ Fix these: {violations}")
```

### Use Case 5: "How are we trending?"
```python
# Compare experiments over time
trends = dashboard.compute_performance_trends({
    "exp_v1": results_v1,
    "exp_v2": results_v2,
    "exp_v3": results_v3
})
# Shows improving/degrading/stable trends
```

---

## 📚 Documentation Map

```
START HERE → README_PRODUCTION.md
  ├─ Executive summary
  ├─ Architecture (diagram + explanation)
  ├─ 6 feature deep-dives with code
  └─ Design decisions (the "why")

FOR EXAMPLES → ANALYSIS_SAMPLE.md
  ├─ 10 complete output examples
  ├─ Failure case studies
  ├─ Parameter sensitivity tables
  └─ Production readiness checklist

FOR CODING → INTEGRATION_GUIDE.py
  ├─ Complete end-to-end workflow
  ├─ FastAPI integration
  ├─ CI/CD setup
  └─ Type hints & best practices

QUICK REF → This file (QUICK_REFERENCE.md)
  ├─ 5-minute quick start
  ├─ Use case solutions
  └─ API reference
```

---

## 🔧 Common Commands

### Load and analyze sample results
```bash
python -c "
import json
from core.metrics_dashboard import MetricsDashboard

with open('experiments/sample_results.jsonl') as f:
    results = [json.loads(line) for line in f]

summary = MetricsDashboard.compute_summary(results)
print(f'Success: {summary.success_rate:.1%}')
print(f'Accuracy: {summary.average_accuracy:.1%}')
"
```

### Generate all analysis reports
```bash
python scripts/INTEGRATION_GUIDE.py
# Creates experiment_results/ directory with JSON reports
```

### Export results to CSV
```bash
python -c "
from core.parameter_sweep import ParameterExperimentEngine
engine = ParameterExperimentEngine()
csv_path = engine.export_to_csv('experiment_id')
print(f'Exported to: {csv_path}')
"
```

### Check API docs
```bash
python -c "
from core.experiment_insights import ExperimentInsights
help(ExperimentInsights.analyze_parameter_sensitivity)
"
```

---

## ⚙️ API Reference

### ExperimentInsights

```python
# Analyze parameter impact
ParameterTrend = ExperimentInsights.analyze_parameter_sensitivity(
    results: List[Dict],
    parameter_name: str,
    metric_name: str
) -> ParameterTrend

# Compare runs
ComparisonResult = ExperimentInsights.compare_runs(
    run_a: List[Dict],
    run_b: List[Dict],
    run_a_id: str = "A",
    run_b_id: str = "B"
) -> ComparisonResult

# Full analysis
Report = ExperimentInsights.generate_insights_report(
    results: List[Dict]
) -> Dict[str, Any]
```

### FailureAnalyzer

```python
# Analyze failures
FailureAnalysisReport = FailureAnalyzer.analyze_failures(
    results: List[Dict],
    schema: Dict
) -> FailureAnalysisReport

# Classify a failure
(failure_type, diagnosis, confidence) = FailureAnalyzer.classify_failure(
    result: Dict,
    schema: Dict
) -> Tuple[str, str, float]

# Generate markdown
markdown = FailureAnalyzer.generate_failure_report_markdown(
    report: FailureAnalysisReport
) -> str
```

### ParameterExperimentEngine

```python
# Generate parameter combinations
combos = ParameterExperimentEngine.generate_parameter_combinations(
    parameter_sweeps: Dict[str, List[float]]
) -> List[Dict[str, float]]

# Export to CSV
path = engine.export_to_csv(
    experiment_id: str,
    output_file: Optional[str] = None
) -> str

# Generate comparison table
table = engine.generate_comparison_table(
    experiment_id: str,
    parameter_name: str,
    metric_name: str
) -> Dict[str, Any]
```

### MetricsDashboard

```python
# Compute summary
summary = MetricsDashboard.compute_summary(
    results: List[Dict]
) -> MetricsSummary

# Check SLA compliance
compliance = MetricsDashboard.compute_sla_compliance(
    summary: MetricsSummary,
    sla_targets: Optional[Dict] = None
) -> Dict[str, Any]

# Generate alerts
alerts = MetricsDashboard.generate_alerts(
    summary: MetricsSummary,
    sla_compliance: Dict
) -> List[str]
```

---

## 🔍 Troubleshooting

### "Module not found" error
```
Solution: Ensure core/ is in Python path or use:
import sys
sys.path.append('.')
```

### "No results" errors
```
Solution: Load results first:
from core.parameter_sweep import ParameterExperimentEngine
engine = ParameterExperimentEngine()
results = engine.load_run_results('experiment_id')
```

### Results not loading
```
Solution: Verify JSONL format:
python -c "
import json
with open('results.jsonl') as f:
    for line in f:
        json.loads(line)
print('Valid JSONL')
"
```

### Type hints missing?
```
Solution: These modules use Python 3.9+ typing:
from typing import Dict, List, Optional, Tuple, Any
```

---

## 📈 Performance Notes

| Operation | Time | Notes |
|-----------|------|-------|
| Summary metrics (1000 results) | <50ms | Very fast |
| Failure analysis (1000 results) | 100-200ms | Includes diagnosis |
| Parameter sensitivity | 10-50ms | Depends on data size |
| Comparison table generation | 50-100ms | Easy to parallelize |
| Full report generation | 200-500ms | End-to-end |

**Scaling:** Works efficiently up to 100,000 results with JSONL streaming

---

## 🎓 Learning Path

1. **Start:** Read README_PRODUCTION.md architecture section
2. **Learn:** Study ANALYSIS_SAMPLE.md example outputs
3. **Code:** Review INTEGRATION_GUIDE.py implementation
4. **Practice:** Load sample_results.jsonl and run analyses
5. **Build:** Integrate into your own workflow
6. **Extend:** Customize for your specific metrics/failures

---

## ✅ Checklist: Integration Steps

- [ ] Copy 4 new module files to your project
- [ ] Import modules in your main script
- [ ] Load some experiment results
- [ ] Run `MetricsDashboard.compute_summary()`
- [ ] Check output format (should be MetricsSummary dataclass)
- [ ] Export to JSON: `MetricsDashboard.export_metrics_json()`
- [ ] Run `FailureAnalyzer.analyze_failures()`
- [ ] Review failure report
- [ ] Generate insights: `ExperimentInsights().generate_insights_report()`
- [ ] Create comparison tables
- [ ] Export to CSV for analysis
- [ ] Set up SLA targets
- [ ] Add to CI/CD pipeline
- [ ] Set up monitoring dashboard

---

**For complete details, see README_PRODUCTION.md**
**For code examples, see INTEGRATION_GUIDE.py**
**For expected outputs, see ANALYSIS_SAMPLE.md**
