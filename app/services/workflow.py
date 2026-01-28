"""Workflow engine for orchestrating step execution."""

import json
import logging
import time
import uuid
from typing import Any, AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.config import STEP_DEFINITIONS, StepStatus
from app.services.ai_clients import get_openai_client, get_grok_client
from app.services.ai_router import get_client_by_provider
from app.services.prompt_renderer import render_prompt
from app.services.critic import run_all_critics, check_cross_step_contradictions, CriticResult
from app.services.sanitizer import sanitize_inputs

logger = logging.getLogger(__name__)


def _parse_json_response(response: str) -> Any | None:
    """Parse a JSON object or array from an AI response string."""
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        for opener, closer in (("{", "}"), ("[", "]")):
            start = response.find(opener)
            end = response.rfind(closer)
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(response[start:end + 1])
                except json.JSONDecodeError:
                    continue
    return None


def _normalize_personas(personas_value: Any) -> list[Any]:
    """Normalize personas payload into a list."""
    if isinstance(personas_value, list):
        return personas_value
    if isinstance(personas_value, dict):
        inner = personas_value.get("personas_9")
        if isinstance(inner, list):
            return inner
    if isinstance(personas_value, str):
        parsed = _parse_json_response(personas_value)
        if isinstance(parsed, dict):
            inner = parsed.get("personas_9")
            if isinstance(inner, list):
                return inner
        if isinstance(parsed, list):
            return parsed
    return []


class WorkflowProgress:
    """Progress update for SSE streaming."""

    def __init__(
        self,
        event: str,
        step_code: str,
        subcall_code: str | None = None,
        message: str = "",
        progress_percent: int = 0,
    ):
        self.event = event
        self.step_code = step_code
        self.subcall_code = subcall_code
        self.message = message
        self.progress_percent = progress_percent

    def to_sse(self) -> str:
        """Format as SSE event."""
        data = json.dumps({
            "event": self.event,
            "step_code": self.step_code,
            "subcall_code": self.subcall_code,
            "message": self.message,
            "progress_percent": self.progress_percent,
        })
        return f"data: {data}\n\n"


# Step subcall definitions
STEP_SUBCALLS: dict[str, list[dict[str, Any]]] = {
    "A": [
        {
            "subcall_code": "A1_problem_rewrite",
            "provider": "openai",
            "prompt_template": "step_A_problem_draft.md",
            "output_key": "problem_statement",
        }
    ],
    "B": [
        {
            "subcall_code": "B1_feature_mechanism_map",
            "provider": "openai",
            "prompt_template": "step_B_solution_draft.md",
            "output_key": "feature_mechanism_table",
        }
    ],
    "C": [
        {
            "subcall_code": "C1_seed_primary_group",
            "provider": "openai",
            "prompt_template": "step_C_persona_seed_draft.md",
            "output_key": "persona_seed_fields",
        },
        {
            "subcall_code": "C2_generate_9_personas",
            "provider": "openai",
            "prompt_template": "step_C_persona_variants_generate.md",
            "output_key": "personas_9",
        },
    ],
    "D": [
        {
            "subcall_code": "D1_generate_questions",
            "provider": "openai",
            "prompt_template": "step_D_mom_test_questions.md",
            "output_key": "mom_test_questions",
        }
    ],
    "E": [
        {
            "subcall_code": "E1_grok_interviews",
            "provider": "grok",
            "prompt_template": "step_E_grok_interview_system.md",
            "output_key": "interview_transcripts",
            "fanout": "personas",
        },
        {
            "subcall_code": "E2_extract_evidence",
            "provider": "openai",
            "prompt_template": "step_E_transcript_extract.md",
            "output_key": "transcript_extractions",
        },
        {
            "subcall_code": "E3_cross_synthesis",
            "provider": "openai",
            "prompt_template": "step_E_cross_synthesis.md",
            "output_key": "cross_synthesis",
        },
        {
            "subcall_code": "E4_pain_scoring",
            "provider": "openai",
            "prompt_template": "step_E_pain_scoring.md",
            "output_key": "pain_scores",
        },
    ],
    "F": [
        {
            "subcall_code": "F1_extract_assumptions",
            "provider": "openai",
            "prompt_template": "step_F_assumptions_extract.md",
            "output_key": "assumptions_table",
        }
    ],
    "G": [
        {
            "subcall_code": "G1_wtp_bounds",
            "provider": "openai",
            "prompt_template": "step_G_wtp_bounds.md",
            "output_key": "wtp_bounds",
        }
    ],
    "H": [
        {
            "subcall_code": "H1_market_sizing",
            "provider": "openai",
            "prompt_template": "step_H_market_sizing.md",
            "output_key": "market_sizing",
        }
    ],
    "I": [
        {
            "subcall_code": "I1_competitor_normalize",
            "provider": "openai",
            "prompt_template": "step_I_competitors_template.md",
            "output_key": "competitor_analysis",
        }
    ],
    "J": [
        {
            "subcall_code": "J1_opportunity_map",
            "provider": "openai",
            "prompt_template": "step_J_opportunity_map.md",
            "output_key": "opportunities",
        }
    ],
    "K": [
        {
            "subcall_code": "K1_mvp_scope",
            "provider": "openai",
            "prompt_template": "step_K_mvp_scope.md",
            "output_key": "mvp_scope",
        }
    ],
    "L": [
        {
            "subcall_code": "L1_experiment_plan",
            "provider": "openai",
            "prompt_template": "step_L_landing_ads_experiment.md",
            "output_key": "experiment_plan",
        }
    ],
}


class WorkflowEngine:
    """Orchestrates step execution with AI calls."""

    def __init__(self, db: AsyncSession, project_id: str):
        self.db = db
        self.project_id = project_id

    async def get_step_inputs(self, step_code: str) -> dict[str, Any]:
        """Get inputs for a step, including canonical outputs from previous steps."""
        step = await crud.get_step(self.db, self.project_id, step_code)
        inputs = step.required_inputs_json or {} if step else {}

        # Add canonical outputs from previous steps
        canonical = await crud.get_all_canonical_outputs(self.db, self.project_id)
        inputs["_canonical_outputs"] = canonical

        return inputs

    async def run_draft_generation(
        self,
        step_code: str,
        regenerate_only: list[str] | None = None,
    ) -> AsyncGenerator[WorkflowProgress, None]:
        """
        Run draft generation for a step.

        Yields:
            Progress updates for SSE streaming
        """
        yield WorkflowProgress("started", step_code, message="Starting draft generation")

        subcalls = STEP_SUBCALLS.get(step_code, [])
        if not subcalls:
            yield WorkflowProgress("error", step_code, message="No subcalls defined for step")
            return

        inputs = await self.get_step_inputs(step_code)
        outputs: dict[str, Any] = {}

        total_subcalls = len(subcalls)
        completed = 0

        for subcall in subcalls:
            subcall_code = subcall["subcall_code"]

            # Skip if not in regenerate list
            if regenerate_only and subcall_code not in regenerate_only:
                completed += 1
                continue

            yield WorkflowProgress(
                "subcall_started",
                step_code,
                subcall_code,
                f"Running {subcall_code}",
                int((completed / total_subcalls) * 100),
            )

            try:
                # Handle fanout for persona interviews
                if subcall.get("fanout") == "personas":
                    result = await self._run_fanout_subcall(step_code, subcall, inputs)
                else:
                    result = await self._run_single_subcall(step_code, subcall, inputs)

                outputs[subcall["output_key"]] = result

                yield WorkflowProgress(
                    "subcall_finished",
                    step_code,
                    subcall_code,
                    f"Completed {subcall_code}",
                    int(((completed + 1) / total_subcalls) * 100),
                )

            except Exception as e:
                logger.error(f"Subcall {subcall_code} failed: {e}")
                yield WorkflowProgress(
                    "error",
                    step_code,
                    subcall_code,
                    f"Error in {subcall_code}: {str(e)}",
                )
                # Store the error in AI runs
                await crud.create_ai_run(
                    self.db,
                    self.project_id,
                    step_code,
                    subcall_code,
                    subcall["provider"],
                    "",
                    inputs,
                    "",
                    "",
                    error_message=str(e),
                )

            completed += 1

        # Create draft revision with outputs
        await crud.create_draft_revision(
            self.db,
            self.project_id,
            step_code,
            outputs,
            created_by="ai",
        )

        # Update step status
        await crud.update_step_status(
            self.db, self.project_id, step_code, StepStatus.DRAFTED_NEEDS_CRITIQUE
        )

        yield WorkflowProgress("finished", step_code, message="Draft generation complete", progress_percent=100)

    async def _run_single_subcall(
        self,
        step_code: str,
        subcall: dict[str, Any],
        inputs: dict[str, Any],
    ) -> Any:
        """Run a single AI subcall."""
        provider = subcall["provider"]
        template = subcall["prompt_template"]
        subcall_code = subcall["subcall_code"]
        start_time = time.perf_counter()
        if step_code == "E":
            logger.info("Step E subcall %s start (provider=%s)", subcall_code, provider)

        # Render prompt
        prompt, sanitized_inputs = render_prompt(template, inputs)

        # Get client
        client = get_client_by_provider(provider)

        # Call AI
        response, conv_id = await client.complete(prompt)
        if step_code == "E":
            elapsed = time.perf_counter() - start_time
            logger.info("Step E subcall %s done in %.2fs", subcall_code, elapsed)

        # Store run
        await crud.create_ai_run(
            self.db,
            self.project_id,
            step_code,
            subcall_code,
            provider,
            client.model if hasattr(client, 'model') else provider,
            sanitized_inputs,
            prompt,
            response,
            conversation_id=conv_id,
        )

        # Try to parse as JSON, otherwise return as string
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            parsed = _parse_json_response(response)
            return parsed if parsed is not None else response

    async def _run_fanout_subcall(
        self,
        step_code: str,
        subcall: dict[str, Any],
        inputs: dict[str, Any],
    ) -> list[Any]:
        """Run a subcall for each persona (fanout)."""
        results = []
        subcall_code = subcall["subcall_code"]
        fanout_start = time.perf_counter()
        if step_code == "E":
            logger.info("Step E subcall %s fanout start", subcall_code)

        def _persona_label(persona_value: Any, index: int) -> str:
            if isinstance(persona_value, dict):
                name = persona_value.get("name")
                if name:
                    return str(name)
                persona_id = persona_value.get("id")
                if persona_id is not None:
                    return str(persona_id)
                return f"Persona {index}"
            if persona_value is None:
                return f"Persona {index}"
            return str(persona_value)

        # Get personas from canonical step C
        canonical = inputs.get("_canonical_outputs", {})
        step_c_output = canonical.get("C", {})
        if isinstance(step_c_output, dict):
            personas_value = step_c_output.get("personas_9", [])
        else:
            personas_value = step_c_output
        personas = _normalize_personas(personas_value)

        if not personas:
            # Use demo personas if not available
            personas = [{"id": i, "name": f"Persona {i}"} for i in range(1, 10)]
        elif len(personas) > 9:
            logger.info("Step E personas_9 length %s > 9; truncating", len(personas))
            personas = personas[:9]

        grok_client = get_grok_client()

        for i, persona in enumerate(personas):
            # Create new conversation for each persona
            conv_id = grok_client.new_conversation()

            persona_inputs = {**inputs, "_current_persona": persona, "_persona_index": i}
            prompt, sanitized_inputs = render_prompt(subcall["prompt_template"], persona_inputs)
            persona_start = time.perf_counter()
            if step_code == "E":
                persona_label = _persona_label(persona, i)
                logger.info("Step E subcall %s persona %s start", subcall_code, persona_label)

            try:
                response, _ = await grok_client.complete(prompt, conversation_id=conv_id)
                if step_code == "E":
                    elapsed = time.perf_counter() - persona_start
                    persona_label = _persona_label(persona, i)
                    logger.info(
                        "Step E subcall %s persona %s done in %.2fs",
                        subcall_code,
                        persona_label,
                        elapsed,
                    )

                # Store run
                await crud.create_ai_run(
                    self.db,
                    self.project_id,
                    step_code,
                    f"{subcall['subcall_code']}_persona_{i}",
                    "grok",
                    grok_client.model,
                    sanitized_inputs,
                    prompt,
                    response,
                    conversation_id=conv_id,
                )

                results.append({
                    "persona_index": i,
                    "persona": persona,
                    "transcript": response,
                })

            except Exception as e:
                logger.error(f"Persona {i} interview failed: {e}")
                results.append({
                    "persona_index": i,
                    "persona": persona,
                    "error": str(e),
                })

            # Clear conversation after interview
            grok_client.clear_conversation(conv_id)

        if step_code == "E":
            elapsed = time.perf_counter() - fanout_start
            logger.info("Step E subcall %s fanout done in %.2fs", subcall_code, elapsed)

        return results

    async def _apply_ai_fixes(
        self,
        step_code: str,
        content: dict[str, Any],
        feedback: list[CriticResult],
        canonical_outputs: dict[str, dict[str, Any]],
    ) -> dict[str, Any] | None:
        """Apply AI fixes to a draft using feedback issues."""
        client = get_openai_client()
        feedback_payload = [item.to_dict() for item in feedback]
        inputs = {
            "step_code": step_code,
            "draft_json": content,
            "feedback": feedback_payload,
            "canonical_outputs": canonical_outputs,
        }
        prompt, sanitized_inputs = render_prompt(
            "step_auto_fix.md",
            inputs,
            include_global_guard=False,
            sanitize=False,
        )

        response, conv_id = await client.complete(prompt)
        await crud.create_ai_run(
            self.db,
            self.project_id,
            step_code,
            f"{step_code}_critique_auto_fix",
            "openai",
            client.model,
            sanitized_inputs,
            prompt,
            response,
            conversation_id=conv_id,
        )

        fixed = _parse_json_response(response)
        if not isinstance(fixed, dict):
            logger.warning("AI auto-fix did not return valid JSON for step %s", step_code)
            return None
        return fixed

    async def run_critique(self, step_code: str) -> AsyncGenerator[WorkflowProgress, None]:
        """
        Run critique checks on a step's draft.

        Yields:
            Progress updates for SSE streaming
        """
        yield WorkflowProgress("started", step_code, message="Starting critique")

        # Clear existing flags
        await crud.clear_step_flags(self.db, self.project_id, step_code)

        # Get latest draft
        draft = await crud.get_latest_revision(self.db, self.project_id, step_code)
        if not draft:
            yield WorkflowProgress("error", step_code, message="No draft found to critique")
            return

        content = draft.content_json

        # Run rule-based critics
        yield WorkflowProgress("subcall_started", step_code, "rule_critics", "Running rule-based checks")
        canonical = await crud.get_all_canonical_outputs(self.db, self.project_id)
        rule_results = run_all_critics(content, step_code)
        rule_results.extend(check_cross_step_contradictions(content, canonical))

        # Apply AI fixes whenever feedback exists
        if rule_results:
            yield WorkflowProgress("subcall_started", step_code, "ai_auto_fix", "Applying AI fixes")
            try:
                fixed = await self._apply_ai_fixes(step_code, content, rule_results, canonical)
            except Exception as e:
                logger.error("AI auto-fix failed for step %s: %s", step_code, e)
                fixed = None
            if fixed is not None:
                content = fixed
                await crud.create_draft_revision(
                    self.db,
                    self.project_id,
                    step_code,
                    content,
                    created_by="ai",
                )
                rule_results = run_all_critics(content, step_code)
                rule_results.extend(check_cross_step_contradictions(content, canonical))
                yield WorkflowProgress("subcall_finished", step_code, "ai_auto_fix", "AI fixes applied")
            else:
                yield WorkflowProgress("subcall_finished", step_code, "ai_auto_fix", "AI fixes skipped")

        # Store flags
        for result in rule_results:
            await crud.create_qa_flag(
                self.db,
                self.project_id,
                step_code,
                result.severity,
                result.category,
                result.message,
                result.field_path,
            )

        yield WorkflowProgress("subcall_finished", step_code, "rule_critics", f"Found {len(rule_results)} issues")

        # Run AI critic (optional enhancement)
        # This could call the AI to do more sophisticated critique

        # Update step status
        has_high = await crud.has_unresolved_high_flags(self.db, self.project_id, step_code)
        new_status = StepStatus.CRITIQUED_NEEDS_FIXES if has_high else StepStatus.READY_TO_DRAFT
        await crud.update_step_status(self.db, self.project_id, step_code, new_status)

        yield WorkflowProgress("finished", step_code, message="Critique complete", progress_percent=100)
