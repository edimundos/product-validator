.PHONY: install dev migrate seed test lint format typecheck clean

install:
	pip install -e ".[dev]"

dev:
	uvicorn app.main:app --reload

migrate:
	alembic upgrade head

migrate-new:
	alembic revision --autogenerate -m "$(msg)"

seed:
	python -m app.services.seed_demo

test:
	pytest app/tests/ -v

test-cov:
	pytest app/tests/ --cov=app --cov-report=html

lint:
	ruff check .

format:
	black .
	ruff check --fix .

typecheck:
	mypy app

clean:
	rm -rf __pycache__ .pytest_cache .mypy_cache htmlcov .coverage
	find . -type d -name "__pycache__" -exec rm -rf {} +

precommit:
	pre-commit install

all-checks: format lint typecheck test
