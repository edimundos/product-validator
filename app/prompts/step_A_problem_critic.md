# Step A: Problem Statement Critic

Review the following problem statement for rigor and consistency.

## Problem Statement to Review

{{ problem_statement | tojson }}

## Critic Checklist

Evaluate against these criteria:

1. **Specificity**: Is the target user defined by observable characteristics, not demographics alone?
2. **Observable Pain**: Is the pain described in terms of behaviors or measurable outcomes?
3. **Quantification**: Are frequency and cost expressed with specific numbers?
4. **Geographic Scope**: Is the geography explicitly stated and appropriate?
5. **Falsifiability**: Can each claim be tested and potentially disproven?

## Response Format

Generate a JSON array of issues found:

```json
{
  "issues": [
    {
      "severity": "HIGH|MEDIUM|LOW",
      "category": "SUBJECTIVE_LANGUAGE|MISSING_QUANTIFICATION|UNFALSIFIABLE_CLAIM|AMBIGUOUS_USER|MISSING_GEOGRAPHY",
      "field_path": "problem_statement.pain",
      "message": "Specific description of the issue",
      "suggestion": "How to fix it"
    }
  ],
  "overall_quality": "ACCEPTABLE|NEEDS_REVISION|MAJOR_ISSUES",
  "summary": "Brief overall assessment"
}
```

Be thorough but fair. Flag real issues, not stylistic preferences.
