# Validator AI

A step-based web application that turns minimal user inputs into a rigorous product-viability PDF using AI-generated, AI-critiqued artifacts and 9 synthetic persona interviews.

## Features

- **12-Step Workflow (A-L)**: Problem definition → Solution → Personas → Interviews → Analysis → MVP scope
- **AI Draft + Critique**: Every artifact is AI-generated then AI-critiqued for rigor
- **9 Synthetic Personas**: 3 adopters, 3 optional, 3 critics interviewed via Grok
- **Two-Layer Editing**: Raw AI outputs are immutable; user edits only the draft layer
- **Evidence Tagging**: All conclusions tagged with source (USER_INPUT, SYNTHETIC_EVIDENCE, INFERENCE, UNKNOWN)
- **Executive-Ready PDF**: Polished output with synthetic-only confidence labels

## Quick Start

```bash
# 1. Create virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate

# 2. Install dependencies
pip install -e ".[dev]"

# 3. Configure environment
copy .env.example .env   # Windows
cp .env.example .env     # Linux/Mac
# Edit .env with your API keys

# 4. Run database migrations
alembic upgrade head

# 5. Seed demo data (optional)
python -m app.services.seed_demo

# 6. Start development server
uvicorn app.main:app --reload
```

Open http://localhost:8000 in your browser.

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | Yes | OpenAI API key for GPT-5 calls |
| `GROK_API_KEY` | Yes | Grok API key for synthetic interviews |
| `DATABASE_URL` | No | Defaults to `sqlite+aiosqlite:///./validator_ai.db` |
| `SECRET_KEY` | No | Session secret; auto-generated if not set |

## Workflow Steps

| Step | Title | Key Outputs |
|------|-------|-------------|
| A | Problem Definition | Problem statement, evidence checklist |
| B | Solution + Features | Feature-mechanism table, failure modes |
| C | Personas | 9 refined personas (3+3+3 grouping) |
| D | Mom Test Questions | Interview question set |
| E | Synthetic Interviews | 9 transcripts, cross-synthesis, pain scores |
| F | Assumptions | Assumptions table with tests |
| G | WTP Bounds | Purchasing power analysis (low-confidence) |
| H | Market Sizing | TAM/SAM/SOM estimates |
| I | Competitors | Competitive analysis |
| J | Opportunity Map | Differentiation strategy |
| K | MVP Scope | Scoped backlog with constraints |
| L | Experiment Plan | Landing page + ads experiment design |

## Important Limitations

> **Synthetic Interview Warning**: All persona interviews are AI-generated. They can explore emotional responses, language/framing, and hidden assumptions, but they **cannot validate demand, market sizing, or willingness-to-pay**. All conclusions from synthetic interviews are labeled as low-confidence.

## Development

```bash
# Format code
black .

# Lint
ruff check .

# Type check
mypy app

# Run tests
pytest

# Run tests with coverage
pytest --cov=app --cov-report=html
```

## License

MIT
