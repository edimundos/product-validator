# Step E: Cross-Persona Synthesis

Synthesize findings across all 9 persona interviews.

## Interview Transcripts

{{ interview_transcripts | tojson }}

## Task

Analyze all transcripts and generate a synthesis:

```json
{
  "cross_synthesis": {
    "pain_patterns": [
      {
        "pattern": "Recurring pain point observed",
        "personas_showing": ["persona_1", "persona_3"],
        "frequency": "How often mentioned",
        "intensity_range": "mild to severe"
      }
    ],
    "behavioral_clusters": [
      {
        "cluster": "Group of related behaviors",
        "personas": ["who shows this"],
        "implications": "What this suggests"
      }
    ],
    "objection_themes": [
      {
        "objection": "Common pushback",
        "personas": ["who raised it"],
        "severity": "blocking|concerning|minor"
      }
    ],
    "surprising_findings": [
      "Things that contradicted expectations"
    ],
    "adopter_vs_critic_delta": {
      "key_differences": ["What separates adopters from critics"],
      "actionable_signals": ["How to identify each in the wild"]
    }
  }
}
```

## CRITICAL WARNING

**SYNTHETIC EVIDENCE LIMITATIONS:**
- All interviews were with AI-generated personas
- Cannot validate real demand or willingness-to-pay
- Cannot determine actual market size
- Patterns observed may not reflect real user behavior

Tag all conclusions as: SYNTHETIC_EVIDENCE (LOW CONFIDENCE)
