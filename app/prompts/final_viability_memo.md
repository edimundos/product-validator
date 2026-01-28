# Final Viability Memo

Generate the final viability assessment based on all canonical step outputs.

## All Canonical Outputs

{{ canonical_outputs | tojson }}

## Project Name

{{ project_name }}

## Task

Generate the final viability memo:

```json
{
  "decision": "NOT_VIABLE|UNCLEAR|PROCEED_TO_NEXT_TEST",
  "decision_rationale": "Clear explanation of why this decision",
  "executive_summary": "2-3 paragraph summary of findings",
  "evidence_points": [
    {
      "content": "Key finding 1",
      "tag": "USER_INPUT|SYNTHETIC_EVIDENCE|INFERENCE",
      "confidence": "HIGH|MEDIUM|LOW"
    }
  ],
  "risks_unknowns": [
    "Risk 1 that could invalidate the opportunity",
    "Unknown 2 that needs resolution"
  ],
  "next_tests": [
    {
      "test": "Specific test to run",
      "success_criteria": "What would prove/disprove",
      "cost": "Time/money estimate"
    }
  ],
  "synthetic_limitations": "Explicit statement that all persona data is synthetic and cannot validate market demand, size, or willingness-to-pay."
}
```

## Decision Criteria

- **NOT_VIABLE**: Clear evidence the opportunity does not exist
- **UNCLEAR**: Insufficient evidence to decide; more testing needed
- **PROCEED_TO_NEXT_TEST**: Promising signals warrant further investment

**NEVER use "VIABLE" as a decision** - synthetic evidence is insufficient to declare viability.

## Requirements

1. No motivational language
2. Cite specific evidence for all claims
3. Explicitly label synthetic evidence limitations
4. Be decisive but acknowledge uncertainty
5. Focus on falsifiable next steps
