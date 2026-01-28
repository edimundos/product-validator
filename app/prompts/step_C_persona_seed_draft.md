# Step C: Persona Seed Draft

Generate foundational persona traits based on the problem and solution context.

## Context from Previous Steps

**Problem Statement**:
{{ _canonical_outputs.A | tojson if _canonical_outputs.A else 'Not available' }}

**Solution**:
{{ _canonical_outputs.B | tojson if _canonical_outputs.B else 'Not available' }}

## Constraints

{{ persona_seed_constraints }}

## Task

Generate seed persona traits that will be used to create 9 distinct personas (3 adopters, 3 optional, 3 critics).

```json
{
  "persona_seed_fields": {
    "shared_context": {
      "geography": "From Step A",
      "primary_pain": "Main pain point they experience",
      "current_workaround": "How they handle this today"
    },
    "trait_dimensions": [
      {
        "dimension": "adoption_tendency",
        "range": ["early_adopter", "mainstream", "laggard"],
        "relevance": "Why this affects uptake"
      },
      {
        "dimension": "switching_friction",
        "range": ["low", "medium", "high"],
        "relevance": "What makes switching hard"
      },
      {
        "dimension": "pain_intensity",
        "range": ["mild", "moderate", "severe"],
        "relevance": "How much this problem affects them"
      }
    ],
    "behavioral_markers": [
      "Observable behavior 1 that indicates the problem",
      "Observable behavior 2",
      "Observable behavior 3"
    ]
  }
}
```

## Requirements

1. Use ONLY facts from Steps A and B - do not invent demographics
2. Focus on behaviors, not attitudes or demographics
3. All traits must be observable or inferable from past behavior
