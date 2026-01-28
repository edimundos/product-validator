# Step Auto-Fix

You are given a step draft and feedback issues. Apply the fixes directly to the fields.

## Inputs

- **Step Code**: {{ step_code }}
- **Draft JSON**: {{ draft_json | tojson }}
- **Feedback Issues**: {{ feedback | tojson }}
- **Canonical Outputs**: {{ canonical_outputs | tojson }}

## Task

Return a corrected JSON object using the same schema as the Draft JSON.

Rules:
1. Only edit fields referenced by `feedback.field_path`. If `field_path` is null, do not change the draft for that issue.
2. Preserve all keys, list lengths, and ordering. Do not add or remove keys.
3. Make minimal edits; keep content unchanged unless needed to fix the issue.
4. Do not invent facts. If a fix requires missing data, remove the claim and add a short "requires user input: <missing data>" note in the same field value.
5. Avoid subjective adjectives, unfalsifiable claims, and vague quantifiers.

Output only valid JSON. No markdown or explanations.
