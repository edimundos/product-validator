# Step C: Generate 9 Persona Variants

Create 9 distinct personas based on the seed traits.

## Seed Traits

{{ _canonical_outputs.C.persona_seed_fields | tojson if _canonical_outputs.C else persona_seed_fields | tojson }}

## Problem Context

{{ _canonical_outputs.A | tojson if _canonical_outputs.A else 'Not available' }}

## Task

Generate 9 personas in three groups:

1. **Adopters (3)**: High pain intensity + low switching friction + early adoption tendency
2. **Optional (3)**: Mixed traits, could go either way
3. **Critics (3)**: Low pain intensity OR high switching friction OR skeptical

Each persona must have:

```json
{
  "personas_9": [
    {
      "id": 1,
      "group": "adopter|optional|critic",
      "name": "Descriptive label (not a real name)",
      "behaviors": [
        "Observable behavior 1",
        "Observable behavior 2"
      ],
      "triggers": [
        "What would cause them to seek a solution"
      ],
      "avoidance_patterns": [
        "What they currently avoid or procrastinate"
      ],
      "current_workaround": "How they handle the problem today",
      "switching_friction": "What makes changing hard for them",
      "objections": [
        "Why they might not adopt the solution"
      ]
    }
  ]
}
```

## Requirements

1. No demographic details unless directly implied by the problem
2. Focus entirely on behaviors, not attitudes or feelings
3. Each persona must be distinct - no near-duplicates
4. Critics must have legitimate objections, not strawman arguments
