# Step B: Solution + Features Draft

Analyze the solution and features to create a Feature-Mechanism table.

## Inputs

- **Solution Description**: {{ solution_short }}
- **Features**: {{ features | tojson }}
- **Mission**: {{ mission }}
- **Vision**: {{ vision }}
- **Priority**: {{ must_have }}

## Previous Step Context

{{ _canonical_outputs.A | tojson if _canonical_outputs.A else 'No problem statement available' }}

## Task

Generate a JSON response with the following structure:

```json
{
  "feature_mechanism_table": [
    {
      "feature": "Feature name",
      "mechanism": "How it works technically",
      "pain_addressed": "Which specific pain point from Step A",
      "testable_outcome": "Observable metric to measure success"
    }
  ],
  "failure_modes": [
    {
      "feature": "Feature name",
      "failure_mode": "How this could fail or not solve the pain",
      "mitigation": "What would reduce this risk"
    }
  ],
  "coherence_check": {
    "mission_alignment": "How solution aligns with stated mission",
    "vision_feasibility": "Whether vision is achievable given constraints",
    "gaps": ["Any pain points from Step A not addressed by features"]
  }
}
```

## Requirements

1. Each feature must map to a specific pain from the problem statement
2. Mechanisms must be concrete, not abstract promises
3. Failure modes should be realistic, not trivial
4. Testable outcomes must be measurable
