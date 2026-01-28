"""Application configuration using Pydantic settings."""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # API Keys
    openai_api_key: str
    grok_api_key: str

    # Database
    database_url: str

    # Security
    secret_key: str

    # Debug
    debug: bool

    # AI Model Settings
    openai_model: str
    openai_timeout_sec: int
    openai_retries: int

    grok_model: str
    grok_timeout_sec: int
    grok_retries: int

    def validate_required_keys(self) -> list[str]:
        """Check for missing required API keys and return list of missing ones."""
        missing = []
        if not self.openai_api_key:
            missing.append("OPENAI_API_KEY")
        if not self.grok_api_key:
            missing.append("GROK_API_KEY")
        return missing


@lru_cache
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()


# Step definitions with metadata
STEP_DEFINITIONS: dict[str, dict] = {
    "A": {
        "code": "A",
        "title": "Problem Definition",
        "description": "Define the problem your product solves with measurable, observable behaviors.",
        "instructions": "Fill in ALL fields with specific, measurable details. Avoid vague terms like 'frustrated' or 'annoyed'. Focus on observable behaviors and quantifiable costs.",
        "input_type": "manual",  # manual, minimal, config_only, none
        "required_inputs": [
            {"key": "target_user_label", "type": "string", "ui": "text", "label": "Target User Label", "validation": "len<=80", "required": True},
            {"key": "pain_observable", "type": "string", "ui": "textarea", "label": "Pain (Observable Behavior)", "validation": "must_not_contain_subjective_adjectives", "required": True},
            {"key": "frequency_per_week", "type": "number", "ui": "number", "label": "Frequency per Week", "validation": ">=1", "required": True},
            {"key": "cost_type", "type": "enum", "ui": "select", "label": "Cost Type", "options": ["time", "money", "risk", "compliance", "reputation"], "required": True},
            {"key": "cost_amount", "type": "number", "ui": "number", "label": "Cost Amount", "validation": ">=0", "required": True},
            {"key": "cost_unit", "type": "string", "ui": "text", "label": "Cost Unit", "required": True},
            {"key": "geography", "type": "string", "ui": "text", "label": "Geography", "required": True},
        ],
        "outputs": ["problem_statement", "evidence_needed_checklist"],
    },
    "B": {
        "code": "B",
        "title": "Solution + Features + Mission/Vision",
        "description": "Define your solution, core features, and company mission/vision.",
        "instructions": "Describe how your solution addresses the problem from Step A. List exactly 3 core features. Write concise mission and vision statements.",
        "input_type": "manual",
        "required_inputs": [
            {"key": "solution_short", "type": "string", "ui": "textarea", "label": "Solution Description", "required": True},
            {"key": "features", "type": "array[string]", "ui": "list_text", "label": "Features (exactly 3)", "validation": "len==3", "required": True},
            {"key": "mission", "type": "string", "ui": "text", "label": "Mission (max 140 chars)", "validation": "len<=140", "required": True},
            {"key": "vision", "type": "string", "ui": "text", "label": "Vision (max 140 chars)", "validation": "len<=140", "required": True},
            {"key": "must_have", "type": "enum", "ui": "radio", "label": "Priority", "options": ["must_have", "nice_to_have"], "required": True},
        ],
        "outputs": ["feature_mechanism_table", "failure_modes"],
    },
    "C": {
        "code": "C",
        "title": "Personas (9 total: 3 adopters, 3 optional, 3 critics)",
        "description": "AI generates 9 synthetic personas based on your problem and solution.",
        "instructions": "Review the default constraints or customize them. The AI will generate 3 likely adopters, 3 fence-sitters, and 3 critics.",
        "input_type": "minimal",
        "required_inputs": [
            {"key": "persona_seed_constraints", "type": "string", "ui": "textarea", "label": "Persona Constraints", "default": "Use only Step A and Step B facts. No new demographics unless implied by user text.", "required": False},
        ],
        "outputs": ["persona_seed_fields", "personas_9_refined"],
    },
    "D": {
        "code": "D",
        "title": "Mom Test Questions",
        "description": "AI generates interview questions following the Mom Test methodology.",
        "instructions": "Configure the interview context and length. AI will generate questions that avoid leading the interviewee.",
        "input_type": "config_only",
        "required_inputs": [
            {"key": "interview_context", "type": "enum", "ui": "select", "label": "Interview Context", "options": ["phone", "in_person", "online"], "default": "online", "required": False},
            {"key": "interview_length_min", "type": "number", "ui": "number", "label": "Interview Length (minutes)", "default": 25, "required": False},
        ],
        "outputs": ["mom_test_questions"],
    },
    "E": {
        "code": "E",
        "title": "Synthetic Interviews + Extraction + Pain Scoring",
        "description": "AI conducts synthetic interviews with all 9 personas and extracts insights.",
        "instructions": "Configure interview depth. This step runs multiple AI calls to simulate realistic interviews.",
        "input_type": "config_only",
        "required_inputs": [
            {"key": "interview_turns", "type": "number", "ui": "number", "label": "Interview Turns", "default": 12, "required": False},
            {"key": "run_all_9", "type": "bool", "ui": "checkbox", "label": "Run All 9 Interviews", "default": True, "required": False},
        ],
        "outputs": ["interview_transcripts", "transcript_extractions", "cross_synthesis", "pain_scores"],
    },
    "F": {
        "code": "F",
        "title": "Assumptions / Hypotheses + Tests",
        "description": "AI extracts key assumptions from interview data and suggests tests.",
        "instructions": "Specify how many assumptions to extract. AI will identify testable hypotheses.",
        "input_type": "config_only",
        "required_inputs": [
            {"key": "assumption_count", "type": "number", "ui": "number", "label": "Number of Assumptions", "default": 10, "required": False},
        ],
        "outputs": ["assumptions_table"],
    },
    "G": {
        "code": "G",
        "title": "Purchasing Power + WTP",
        "description": "AI estimates willingness-to-pay based on buyer type and synthetic evidence.",
        "instructions": "Select the buyer type and provide any budget proxy information you have.",
        "input_type": "minimal",
        "required_inputs": [
            {"key": "buyer_type", "type": "enum", "ui": "select", "label": "Buyer Type", "options": ["consumer", "SMB", "mid_market", "enterprise"], "default": "consumer", "required": True},
            {"key": "budget_proxy", "type": "string", "ui": "text", "label": "Budget Proxy", "default": "unknown", "required": False},
        ],
        "outputs": ["wtp_bounds"],
    },
    "H": {
        "code": "H",
        "title": "Market Sizing",
        "description": "Estimate market size using audience data and search volume.",
        "instructions": "Enter Meta audience size, Google search volume, and relevant keywords. AI will calculate TAM/SAM/SOM.",
        "input_type": "manual",
        "required_inputs": [
            {"key": "meta_audience_size", "type": "number", "ui": "number", "label": "Meta Audience Size", "default": 250000, "required": True},
            {"key": "meta_targeting_desc", "type": "string", "ui": "textarea", "label": "Meta Targeting Description", "default": "Demo: EU, interests related to budgeting, personal finance, fintech apps.", "required": True},
            {"key": "google_search_volume_monthly", "type": "number", "ui": "number", "label": "Google Monthly Search Volume", "default": 50000, "required": True},
            {"key": "keywords", "type": "array[string]", "ui": "list_text", "label": "Keywords", "default": ["budget app", "expense tracking", "personal finance"], "required": True},
        ],
        "outputs": ["market_sizing"],
    },
    "I": {
        "code": "I",
        "title": "Competitors",
        "description": "Document and analyze your competitive landscape.",
        "instructions": "Enter at least 4 competitors with as much detail as you have. AI will normalize and analyze gaps.",
        "input_type": "manual",
        "required_inputs": [
            {"key": "competitors", "type": "array[object]", "ui": "table", "label": "Competitors", "default": [
                {"name": "DemoCompetitor1", "founded": "unknown", "features": "unknown", "pricing": "unknown", "sources": []},
                {"name": "DemoCompetitor2", "founded": "unknown", "features": "unknown", "pricing": "unknown", "sources": []},
                {"name": "DemoCompetitor3", "founded": "unknown", "features": "unknown", "pricing": "unknown", "sources": []},
                {"name": "DemoCompetitor4", "founded": "unknown", "features": "unknown", "pricing": "unknown", "sources": []},
            ], "required": True},
        ],
        "outputs": ["competitor_analysis"],
    },
    "J": {
        "code": "J",
        "title": "Differentiation + Opportunity Map",
        "description": "AI identifies differentiation opportunities based on competitor gaps.",
        "instructions": "Describe any constraints on your wedge strategy (geography, values, etc.).",
        "input_type": "minimal",
        "required_inputs": [
            {"key": "wedge_constraints", "type": "string", "ui": "textarea", "label": "Wedge Constraints", "default": "Demo: Prefer EU-first, privacy-forward, minimal onboarding friction.", "required": False},
        ],
        "outputs": ["opportunities"],
    },
    "K": {
        "code": "K",
        "title": "MVP Scope",
        "description": "Define MVP constraints and let AI recommend scope.",
        "instructions": "Enter your time, team, and budget constraints. AI will recommend what to build first.",
        "input_type": "manual",
        "required_inputs": [
            {"key": "time_weeks", "type": "number", "ui": "number", "label": "Time (weeks)", "default": 6, "required": True},
            {"key": "team_size", "type": "number", "ui": "number", "label": "Team Size", "default": 2, "required": True},
            {"key": "budget_eur", "type": "number", "ui": "number", "label": "Budget (EUR)", "default": 8000, "required": True},
            {"key": "platform", "type": "enum", "ui": "select", "label": "Platform", "options": ["web", "mobile", "both"], "default": "web", "required": True},
        ],
        "outputs": ["mvp_scope"],
    },
    "L": {
        "code": "L",
        "title": "Landing Page + Ads Experiment Plan",
        "description": "AI creates an experiment plan to validate demand.",
        "instructions": "Set your ad budget and success thresholds. AI will design a landing page test plan.",
        "input_type": "manual",
        "required_inputs": [
            {"key": "channel", "type": "enum", "ui": "select", "label": "Channel", "options": ["meta", "google", "linkedin"], "default": "meta", "required": True},
            {"key": "budget_eur", "type": "number", "ui": "number", "label": "Budget (EUR)", "default": 300, "required": True},
            {"key": "ctr_threshold", "type": "number", "ui": "number", "label": "CTR Threshold (%)", "default": 1.0, "required": True},
            {"key": "cpc_threshold", "type": "number", "ui": "number", "label": "CPC Threshold (EUR)", "default": 1.5, "required": True},
            {"key": "cpl_threshold", "type": "number", "ui": "number", "label": "CPL Threshold (EUR)", "default": 8.0, "required": True},
        ],
        "outputs": ["experiment_plan"],
    },
}

# Step order
STEP_ORDER = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L"]

# Stepper states
class StepStatus:
    NOT_STARTED = "NOT_STARTED"
    NEEDS_INPUT = "NEEDS_INPUT"
    READY_TO_DRAFT = "READY_TO_DRAFT"
    DRAFTED_NEEDS_CRITIQUE = "DRAFTED_NEEDS_CRITIQUE"
    CRITIQUED_NEEDS_FIXES = "CRITIQUED_NEEDS_FIXES"
    APPROVED = "APPROVED"
    BLOCKED = "BLOCKED"


# QA Flag severities
class FlagSeverity:
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


# Evidence tags
class EvidenceTag:
    USER_INPUT = "USER_INPUT"
    SYNTHETIC_EVIDENCE = "SYNTHETIC_EVIDENCE"
    INFERENCE = "INFERENCE"
    UNKNOWN = "UNKNOWN"


# Forbidden terms for out-of-context enforcement
FORBIDDEN_TERMS = [
    "startup",
    "MVP",
    "validation",
    "product-market fit",
    "landing page experiment",
    "competitor analysis",
    "go-to-market",
    "pricing strategy",
]
