"""
Failure Analysis Module
Automatically detects, categorizes, and provides structured analysis of evaluation failures.

This module transforms failure data into actionable diagnostics, enabling systematic
improvement of prompt design and model behavior.
"""

import json
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict


@dataclass
class FailureCase:
    """Represents a single failure case with categorization and diagnosis."""
    case_id: str
    failure_type: str  # "hallucination", "format_error", "inconsistency", "semantic_error"
    severity: str  # "critical", "high", "medium", "low"
    description: str
    input_context: str
    expected_output: Dict[str, Any]
    actual_output: Dict[str, Any]
    diagnosis: str  # Root cause analysis
    suggestions: List[str]  # How to fix


@dataclass
class FailureAnalysisReport:
    """Summary report of all failures detected in an experiment."""
    total_failures: int
    failure_breakdown: Dict[str, int]  # Count by failure type
    severity_breakdown: Dict[str, int]  # Count by severity
    failures: List[FailureCase]
    common_patterns: List[str]  # Recurring failure patterns
    prioritized_actions: List[str]  # Ranked action items


class FailureAnalyzer:
    """
    Detects and analyzes failures in LLM outputs.
    
    Design Philosophy:
    - Classify failures by root cause, not just detection method
    - Provide diagnosis and remediation suggestions
    - Identify systemic patterns across failures
    - Enable data-driven prompt and model improvements
    """
    
    HALLUCINATION_KEYWORDS = {
        "i don't have", "i don't know", "not available", "not found",
        "cannot", "not specified", "unclear", "insufficient",
        "not mentioned", "not stated"
    }
    
    def __init__(self):
        pass
    
    @staticmethod
    def detect_hallucination(
        actual_output: Dict[str, Any],
        expected_output: Dict[str, Any],
        schema: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """
        Detects hallucinations: model inventing data not in input or schema.
        
        Returns (is_hallucination, diagnosis)
        """
        # Check 1: Keys not in schema
        schema_properties = set(schema.get("properties", {}).keys())
        actual_keys = set(actual_output.keys())
        
        spurious_keys = actual_keys - schema_properties
        if spurious_keys:
            return True, f"Model generated keys not in schema: {spurious_keys}"
        
        # Check 2: Values that deviate significantly from ground truth
        if expected_output:
            for key, expected_val in expected_output.items():
                if key in actual_output:
                    actual_val = actual_output[key]
                    
                    # String-based hallucination detection
                    if isinstance(expected_val, str) and isinstance(actual_val, str):
                        if not FailureAnalyzer._strings_semantically_similar(expected_val, actual_val):
                            # Check if it looks like a hallucination
                            if FailureAnalyzer._is_hallucination_response(actual_val):
                                return True, f"Field '{key}' contains hallucinated/placeholder response"
        
        return False, ""
    
    @staticmethod
    def _strings_semantically_similar(str1: str, str2: str, threshold: float = 0.6) -> bool:
        """
        Checks if two strings are semantically similar using basic token overlap.
        Returns True if overlap > threshold (allows minor variations).
        """
        # Simple token-based similarity
        tokens1 = set(str1.lower().split())
        tokens2 = set(str2.lower().split())
        
        if not tokens1 or not tokens2:
            return str1.lower() == str2.lower()
        
        overlap = len(tokens1 & tokens2)
        union_len = len(tokens1 | tokens2)
        
        return overlap / union_len >= threshold
    
    @staticmethod
    def _is_hallucination_response(response: str) -> bool:
        """Detects common hallucination patterns in responses."""
        lower_response = response.lower().strip()
        
        # Check for uncertainty keywords
        for keyword in FailureAnalyzer.HALLUCINATION_KEYWORDS:
            if keyword in lower_response:
                return True
        
        # Check for placeholder responses
        if lower_response in ["n/a", "n.a.", "none", "unknown", "[unknown]", "[not specified]"]:
            return True
        
        return False
    
    @staticmethod
    def detect_format_error(
        actual_output: Optional[Dict[str, Any]],
        is_valid_json: bool,
        schema_valid: bool
    ) -> Tuple[bool, str]:
        """
        Detects format errors: JSON parse failures or schema violations.
        
        Returns (is_format_error, diagnosis)
        """
        if not is_valid_json:
            return True, "Output is not valid JSON"
        
        if not schema_valid:
            return True, "Output does not conform to required schema"
        
        if actual_output is None:
            return True, "Output parsed to None"
        
        return False, ""
    
    @staticmethod
    def detect_inconsistency(
        actual_output: Dict[str, Any],
        expected_output: Optional[Dict[str, Any]],
        consistency_score: Optional[float] = None
    ) -> Tuple[bool, str]:
        """
        Detects inconsistencies: field values that contradict each other or expected data.
        
        Returns (is_inconsistency, diagnosis)
        """
        if consistency_score is not None and consistency_score < 0.5:
            return True, f"Low consistency score across runs: {consistency_score:.2f}"
        
        if expected_output:
            mismatches = []
            for key, expected_val in expected_output.items():
                if key in actual_output:
                    actual_val = actual_output[key]
                    if str(actual_val).lower() != str(expected_val).lower():
                        mismatches.append(f"{key}: expected '{expected_val}', got '{actual_val}'")
            
            if mismatches:
                return True, f"Field values inconsistent with expected output: {'; '.join(mismatches[:2])}"
        
        return False, ""
    
    @staticmethod
    def detect_semantic_error(
        actual_output: Dict[str, Any],
        context: str,
        criteria: str
    ) -> Tuple[bool, str]:
        """
        Detects semantic errors: output doesn't answer the question or fulfill criteria.
        
        Returns (is_semantic_error, diagnosis)
        """
        # Check if output fields are empty or too generic
        empty_fields = []
        for key, val in actual_output.items():
            if isinstance(val, str):
                if not val or len(val.strip()) < 3:
                    empty_fields.append(key)
                elif val.lower() in ["yes", "no", "maybe", "unknown", "n/a"]:
                    # Suspiciously generic
                    empty_fields.append(key)
        
        if len(empty_fields) > len(actual_output) * 0.5:  # > 50% empty/generic
            return True, f"More than half of output fields are empty or generic: {empty_fields}"
        
        # Check criteria relevance
        if criteria:
            criteria_lower = criteria.lower()
            output_str = json.dumps(actual_output).lower()
            
            # Very basic relevance check: do outputs contain keywords from criteria?
            criteria_keywords = [w for w in criteria_lower.split() if len(w) > 5]
            if criteria_keywords:
                matches = sum(1 for kw in criteria_keywords if kw in output_str)
                if matches == 0:
                    return True, "Output appears unrelated to extraction criteria"
        
        return False, ""
    
    @staticmethod
    def classify_failure(
        result: Dict[str, Any],
        schema: Dict[str, Any]
    ) -> Tuple[str, str, float]:  # (failure_type, diagnosis, confidence)
        """
        Classifies a failure into one of the defined categories.
        
        Returns:
            - failure_type: One of {hallucination, format_error, inconsistency, semantic_error, unknown}
            - diagnosis: Explanation of the failure
            - confidence: 0.0-1.0 confidence in classification
        """
        evaluation = result.get("evaluation", {})
        
        # Format errors take priority
        is_format_err, format_diag = FailureAnalyzer.detect_format_error(
            evaluation.get("parsed_output"),
            evaluation.get("json_valid", False),
            evaluation.get("schema_valid", False)
        )
        if is_format_err:
            return "format_error", format_diag, 0.95
        
        actual_output = evaluation.get("parsed_output", {})
        expected_output = result.get("ground_truth")
        
        # Check for hallucinations
        is_hallucination, halluc_diag = FailureAnalyzer.detect_hallucination(
            actual_output, expected_output, schema
        )
        if is_hallucination:
            return "hallucination", halluc_diag, 0.85
        
        # Check for inconsistencies
        is_inconsistent, incon_diag = FailureAnalyzer.detect_inconsistency(
            actual_output, expected_output, 
            evaluation.get("consistency_score")
        )
        if is_inconsistent:
            return "inconsistency", incon_diag, 0.80
        
        # Check for semantic errors
        is_semantic, semantic_diag = FailureAnalyzer.detect_semantic_error(
            actual_output,
            result.get("context", ""),
            result.get("criteria", "")
        )
        if is_semantic:
            return "semantic_error", semantic_diag, 0.75
        
        # If we can't classify, it's unknown
        return "unknown", "Failure detected but root cause unclear", 0.5
    
    @staticmethod
    def _determine_severity(
        failure_type: str,
        confidence: float,
        field_accuracy: float
    ) -> str:
        """Determine severity level based on failure characteristics."""
        if failure_type == "format_error":
            return "critical"  # Can't proceed without valid format
        elif failure_type == "hallucination":
            return "high"  # Generates false information
        elif failure_type == "semantic_error":
            return "high"
        elif failure_type == "inconsistency":
            if field_accuracy < 0.3:
                return "high"
            else:
                return "medium"
        else:
            return "low"
    
    @staticmethod
    def _generate_suggestions(failure_type: str, diagnosis: str) -> List[str]:
        """Generate remediation suggestions based on failure type."""
        suggestions = []
        
        if failure_type == "format_error":
            suggestions = [
                "Refine system prompt to enforce JSON format",
                "Add format validation guardrails",
                "Consider using structured output formats (if model supports)"
            ]
        elif failure_type == "hallucination":
            suggestions = [
                "Add explicit constraints in prompt (e.g., 'Only extract information from the provided context')",
                "Increase model temperature for more conservative responses",
                "Implement semantic validation to flag unexpected fields"
            ]
        elif failure_type == "inconsistency":
            suggestions = [
                "Increase temperature for determinism in similar prompts",
                "Clarify criteria in prompt to reduce ambiguity",
                "Run multiple generations and implement consensus logic"
            ]
        elif failure_type == "semantic_error":
            suggestions = [
                "Rewrite prompt criteria to be more specific",
                "Provide examples of desired output in prompt",
                "Break down complex extraction into multiple steps"
            ]
        else:
            suggestions = [
                "Review both input and output for edge cases",
                "Check if prompt is clear and unambiguous",
                "Consider domain-specific adaptations"
            ]
        
        return suggestions
    
    @staticmethod
    def analyze_failures(
        results: List[Dict[str, Any]],
        schema: Dict[str, Any]
    ) -> FailureAnalysisReport:
        """
        Analyzes all failures in a set of experiment results.
        
        Returns comprehensive failure analysis report with categorization and diagnostics.
        """
        failures = []
        failure_counts: Dict[str, int] = defaultdict(int)
        severity_counts: Dict[str, int] = defaultdict(int)
        
        for result in results:
            # Determine if this is a failure
            evaluation = result.get("evaluation", {})
            
            # A result is a failure if JSON is invalid OR ground truth doesn't match
            is_failure = (
                not evaluation.get("json_valid", True) or
                (result.get("ground_truth") and not evaluation.get("exact_match", False))
            )
            
            if not is_failure:
                continue
            
            # Classify the failure
            failure_type, diagnosis, confidence = FailureAnalyzer.classify_failure(result, schema)
            
            # Determine severity
            field_accuracy = evaluation.get("field_accuracy", 0.0)
            severity = FailureAnalyzer._determine_severity(failure_type, confidence, field_accuracy)
            
            # Generate suggestions
            suggestions = FailureAnalyzer._generate_suggestions(failure_type, diagnosis)
            
            # Create failure case record
            failure_case = FailureCase(
                case_id=result.get("case_id", f"unknown_{len(failures)}"),
                failure_type=failure_type,
                severity=severity,
                description=f"{failure_type.replace('_', ' ').title()}: {diagnosis}",
                input_context=result.get("context", ""),
                expected_output=result.get("ground_truth", {}),
                actual_output=evaluation.get("parsed_output", {}),
                diagnosis=diagnosis,
                suggestions=suggestions
            )
            
            failures.append(failure_case)
            failure_counts[failure_type] += 1
            severity_counts[severity] += 1
        
        # Extract common patterns
        common_patterns = FailureAnalyzer._extract_patterns(failures)
        
        # Generate prioritized actions
        prioritized_actions = FailureAnalyzer._generate_action_plan(
            common_patterns, severity_counts
        )
        
        return FailureAnalysisReport(
            total_failures=len(failures),
            failure_breakdown=dict(failure_counts),
            severity_breakdown=dict(severity_counts),
            failures=failures,
            common_patterns=common_patterns,
            prioritized_actions=prioritized_actions
        )
    
    @staticmethod
    def _extract_patterns(failures: List[FailureCase]) -> List[str]:
        """Extract common patterns from failure set."""
        patterns = []
        
        # Count failure types
        type_counts: Dict[str, int] = defaultdict(int)
        for failure in failures:
            type_counts[failure.failure_type] += 1
        
        # Identify dominant failure types
        if type_counts:
            sorted_types = sorted(type_counts.items(), key=lambda x: x[1], reverse=True)
            total = sum(v for _, v in sorted_types)
            
            for failure_type, count in sorted_types[:3]:
                percentage = count / total * 100
                patterns.append(f"{failure_type}: {percentage:.1f}% of failures ({count}/{total})")
        
        # Look for input-specific patterns
        context_errors: Dict[str, int] = defaultdict(int)
        for failure in failures:
            if "revenue" in failure.input_context.lower():
                context_errors["Financial data extraction"] += 1
            if "number" in failure.input_context.lower():
                context_errors["Numeric extraction"] += 1
        
        for pattern, count in context_errors.items():
            if count > 1:
                patterns.append(f"Recurring issue in {pattern} ({count} cases)")
        
        return patterns if patterns else ["No clear patterns detected"]
    
    @staticmethod
    def _generate_action_plan(
        patterns: List[str],
        severity_breakdown: Dict[str, int]
    ) -> List[str]:
        """Generate prioritized action items based on failure analysis."""
        actions = []
        
        # Priority 1: Critical failures
        if severity_breakdown.get("critical", 0) > 0:
            actions.append(
                f"🔴 CRITICAL: {severity_breakdown['critical']} format errors detected. "
                "Implement strict output validation immediately."
            )
        
        # Priority 2: High severity
        if severity_breakdown.get("high", 0) > 0:
            actions.append(
                f"🟠 HIGH: {severity_breakdown['high']} high-severity failures. "
                "Refine system prompt and add guardrails."
            )
        
        # Priority 3: Pattern-specific actions
        if "Hallucination" in str(patterns):
            actions.append(
                "Add explicit \"only extract from provided context\" instructions to prompts"
            )
        
        if "Format" in str(patterns):
            actions.append(
                "Enhance JSON schema validation and error recovery"
            )
        
        if "Inconsistency" in str(patterns):
            actions.append(
                "Implement consensus-based output for high-variance prompts"
            )
        
        return actions if actions else ["Continue monitoring failure trends"]
    
    @staticmethod
    def generate_failure_report_markdown(report: FailureAnalysisReport) -> str:
        """Generate a markdown report of failures for easy consumption."""
        lines = []
        lines.append("# Failure Analysis Report\n")
        lines.append(f"**Total Failures Detected:** {report.total_failures}\n")
        
        # Breakdown by type
        lines.append("## Failure Breakdown by Type\n")
        for ftype, count in report.failure_breakdown.items():
            lines.append(f"- {ftype.replace('_', ' ').title()}: {count}")
        lines.append("")
        
        # Breakdown by severity
        lines.append("## Breakdown by Severity\n")
        for severity, count in report.severity_breakdown.items():
            lines.append(f"- {severity.upper()}: {count}")
        lines.append("")
        
        # Common patterns
        if report.common_patterns:
            lines.append("## Common Patterns\n")
            for pattern in report.common_patterns:
                lines.append(f"- {pattern}")
            lines.append("")
        
        # Prioritized actions
        if report.prioritized_actions:
            lines.append("## Recommended Actions\n")
            for idx, action in enumerate(report.prioritized_actions, 1):
                lines.append(f"{idx}. {action}")
            lines.append("")
        
        # Detailed failures (limit to top 5)
        if report.failures:
            lines.append("## Sample Failure Cases (Top 5)\n")
            for failure in report.failures[:5]:
                lines.append(f"\n### {failure.case_id}")
                lines.append(f"- **Type:** {failure.failure_type}")
                lines.append(f"- **Severity:** {failure.severity.upper()}")
                lines.append(f"- **Diagnosis:** {failure.diagnosis}")
                lines.append(f"- **Expected:** {json.dumps(failure.expected_output)}")
                lines.append(f"- **Actual:** {json.dumps(failure.actual_output)}")
                lines.append("- **Suggestions:**")
                for suggestion in failure.suggestions:
                    lines.append(f"  - {suggestion}")
        
        return "\n".join(lines)
