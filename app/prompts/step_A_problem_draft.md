# Step A: Problem Statement Draft

Analyze the following problem inputs and generate a structured problem statement.

## Inputs

- **Target User Label**: {{ target_user_label }}
- **Pain (Observable Behavior)**: {{ pain_observable }}
- **Frequency per Week**: {{ frequency_per_week }}
- **Cost Type**: {{ cost_type }}
- **Cost Amount**: {{ cost_amount }} {{ cost_unit }}
- **Geography**: {{ geography }}

## Task

Generate a JSON response with the following structure:

```json
{
  "problem_statement": {
    "who": "Specific user segment with observable characteristics",
    "pain": "Observable behavior or measurable outcome (not feelings)",
    "frequency": "How often this occurs (number per time period)",
    "cost": "Quantified cost per occurrence and total cost",
    "geography": "Where this problem exists"
  },
  "ambiguity_list": [
    "List any vague terms that need clarification",
    "List any assumptions made"
  ],
  "evidence_needed_checklist": [
    "What evidence would confirm this problem exists?",
    "What would falsify this problem hypothesis?"
  ]
}
```

## Requirements

1. Do NOT use subjective adjectives (huge, significant, massive) without numbers
2. Focus on observable behaviors, not feelings or intentions
3. Quantify everything possible
4. Flag any claims that cannot be verified
