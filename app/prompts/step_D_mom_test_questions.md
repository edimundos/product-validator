# Step D: Mom Test Questions

Generate interview questions following Mom Test principles.

## Context

**Problem Statement**:
{{ _canonical_outputs.A | tojson if _canonical_outputs.A else 'Not available' }}

**Personas**:
{{ _canonical_outputs.C | tojson if _canonical_outputs.C else 'Not available' }}

## Interview Settings

- Context: {{ interview_context }}
- Duration: {{ interview_length_min }} minutes

## Mom Test Principles

1. Ask about past behavior, not future intentions
2. Never mention your idea until the end (if at all)
3. Ask about specific instances, not generalizations
4. Follow the pain, not the solution
5. Get commitments (time, reputation, money) not compliments

## Task

Generate interview questions:

```json
{
  "mom_test_questions": {
    "opening": [
      "Question to understand their general context/workflow"
    ],
    "pain_exploration": [
      "Questions about when the problem occurs",
      "Questions about the cost/impact",
      "Questions about current workarounds"
    ],
    "behavioral_evidence": [
      "Questions about specific past instances",
      "Questions about frequency and patterns"
    ],
    "switching_signals": [
      "Questions about previous attempts to solve",
      "Questions about what stopped them"
    ],
    "commitment_tests": [
      "Questions that gently test willingness to act"
    ],
    "closing": [
      "Questions to surface anything missed"
    ]
  },
  "anti_patterns_avoided": [
    "No questions about future intentions (would you...)",
    "No questions that pitch the solution",
    "No leading questions",
    "No questions seeking validation"
  ]
}
```

## Requirements

1. All questions must be about PAST behavior or CURRENT state
2. No hypotheticals (would you, could you, might you)
3. Questions should work for all 9 persona types
4. Include follow-up probes for each main question
