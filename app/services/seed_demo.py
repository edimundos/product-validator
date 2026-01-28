"""Demo data seeder for testing."""

import asyncio
import json
from datetime import datetime

from app.db import get_db_context
from app import crud
from app.config import StepStatus


async def seed_demo_project() -> str:
    """
    Seed a demo project with pre-filled Step A and B inputs.

    Returns:
        The created project ID
    """
    async with get_db_context() as db:
        # Create project
        project = await crud.create_project(
            db,
            name="Demo: Habit-based Finance Monitoring Without Balance Shock"
        )

        # Step A inputs
        step_a_inputs = {
            "target_user_label": "EU-based consumer managing personal finances",
            "pain_observable": "Delays checking account/budget status and avoids opening finance apps after spending events, leading to missed awareness of cash position.",
            "frequency_per_week": 4,
            "cost_type": "time",
            "cost_amount": 2,
            "cost_unit": "hours/week lost to reactive catch-up and manual reconciliation",
            "geography": "EU",
        }

        await crud.update_step_inputs(db, project.id, "A", step_a_inputs)

        # Step B inputs
        step_b_inputs = {
            "solution_short": "A finance interface that reduces avoidance by changing how sensitive numbers are presented and by supporting quick check-ins.",
            "features": [
                "Abstracted financial indicators instead of raw balances",
                "Fast 'check-in' mode requiring minimal attention",
                "Privacy-forward display options for public spaces",
            ],
            "mission": "Reduce avoidance-driven blind spots in personal finance monitoring.",
            "vision": "Make consistent financial check-ins routine without triggering avoidance.",
            "must_have": "must_have",
        }

        # Don't update Step B yet - it will be unlocked after Step A is approved
        # But we can pre-fill it
        step_b = await crud.get_step(db, project.id, "B")
        if step_b:
            step_b.required_inputs_json = step_b_inputs
            await db.commit()

        print(f"✅ Demo project created: {project.name}")
        print(f"   Project ID: {project.id}")
        print(f"   Step A pre-filled with demo inputs")
        print(f"   Step B pre-filled (will unlock after A is approved)")

        return project.id


async def main():
    """Run the seeder."""
    project_id = await seed_demo_project()
    print(f"\n🚀 To start the app, run: uvicorn app.main:app --reload")
    print(f"   Then open: http://localhost:8000/projects/{project_id}")


if __name__ == "__main__":
    asyncio.run(main())
