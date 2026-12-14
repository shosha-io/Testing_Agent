"""Structured core and conditional specialist QA workflow."""

import re
from typing import Any

from app.agents import AGENT_CATALOG, begin_run, update_agent
from app.services.gemini_service import generate_agent_output, is_gemini_configured
from app.services.workflow import WorkflowExecutionError, _aggregate_gemini_usage


AGENTS = tuple(
    (agent["id"], agent["name"], agent["role"])
    for agent in AGENT_CATALOG if agent["group"] == "core"
)
AGENT_BY_ID = {agent["id"]: agent for agent in AGENT_CATALOG}

SPECIALIST_TASKS = {
    "test_data_specialist": "Return JSON keys test_data_sets (array of objects with name, values, purpose, related_acceptance_keys), data_setup (array of strings), data_cleanup (array of strings), data_risks (array of strings). Use synthetic privacy-safe values.",
    "api_integration_tester": "Return JSON keys api_contract_checks (array of objects with title, description, related_acceptance_keys), integration_scenarios (array of objects with title, description, related_acceptance_keys), error_path_checks (array of strings), contract_questions (array of strings). Do not invent endpoints.",
    "ui_functional_tester": "Return JSON keys ui_scenarios (array of objects with title, description, related_acceptance_keys), validation_checks (array of strings), accessibility_checks (array of strings). Only describe observable behavior.",
    "test_automation_engineer": "Return JSON keys automation_candidates (array of objects with title, test_layer, rationale, related_acceptance_keys), assertions (array of strings), fixtures (array of strings), automation_risks (array of strings). Do not assume a programming stack.",
    "defect_root_cause_analyst": "Return JSON keys failure_modes (array of objects with title, description, related_acceptance_keys), diagnostic_checks (array of strings), root_cause_hypotheses (array of strings), impact_areas (array of strings). Clearly label hypotheses; these are not confirmed defects.",
}

SPECIALIST_TRIGGERS = {
    "test_data_specialist": r"\b(data|dataset|record|import|export|upload|download|search|filter|date|time|currency|amount|quantity|personal information|privacy|validation|inventory|batch)\b",
    "api_integration_tester": r"\b(api|endpoint|integration|service|webhook|third.party|payment gateway|database|synchroni[sz]|oauth|rest|graphql|request|response|retry|idempotenc)\b",
    "ui_functional_tester": r"\b(ui|user interface|screen|form|button|page|dashboard|mobile|accessibility|navigate|click|display|browser|visual)\b",
    "test_automation_engineer": r"\b(automati[sz]|regression suite|ci/cd|pipeline|continuous integration|automated test)\b",
    "defect_root_cause_analyst": r"\b(defect|failure|error handling|incident|recovery|resilien|data loss|race condition|concurren|root cause)\b",
}


def _select_specialists(story_context: str) -> list[str]:
    """Use already available story/core text; deliberately makes no model call."""
    selected = []
    for agent_id, trigger in SPECIALIST_TRIGGERS.items():
        if re.search(trigger, story_context, flags=re.IGNORECASE):
            selected.append(agent_id)
    return selected


def _content_text(value: Any) -> str:
    """Flatten generated values only; dictionary field names are not evidence."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return " ".join(_content_text(item) for item in value.values())
    if isinstance(value, list):
        return " ".join(_content_text(item) for item in value)
    return ""


def _sanitize_artifact_links(value: Any, valid_requirements: set[str], valid_acceptance: set[str]) -> Any:
    """Keep specialist trace links inside this story's generated key space."""
    if isinstance(value, list):
        return [_sanitize_artifact_links(item, valid_requirements, valid_acceptance) for item in value]
    if not isinstance(value, dict):
        return value
    clean = {}
    for key, item in value.items():
        if key == "related_acceptance_keys" and isinstance(item, list):
            clean[key] = [str(ref) for ref in item if str(ref) in valid_acceptance]
        elif key == "related_requirement_keys" and isinstance(item, list):
            clean[key] = [str(ref) for ref in item if str(ref) in valid_requirements]
        else:
            clean[key] = _sanitize_artifact_links(item, valid_requirements, valid_acceptance)
    return clean


def _text(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        for key in ("description", "text", "value", "title", "criterion"):
            if isinstance(value.get(key), str) and value[key].strip():
                return value[key].strip()
    return ""


def _artifact_items(values: Any, prefix: str) -> list[dict]:
    if not isinstance(values, list):
        return []
    items = []
    for index, value in enumerate(values, start=1):
        source = value if isinstance(value, dict) else {"description": value}
        title = str(source.get("title") or source.get("name") or f"{prefix} {index}").strip()
        description = str(source.get("description") or source.get("text") or source.get("value") or "").strip()
        payload = {
            key: item
            for key, item in source.items()
            if key not in ("artifact_key", "title", "name", "description", "text", "value")
        }
        items.append(
            {
                "artifact_key": f"{prefix}-{index:03d}",
                "title": title,
                "description": description,
                "payload": payload,
            }
        )
    return items


def _normalized_steps(value: Any) -> list[dict]:
    if not isinstance(value, list):
        return []
    steps = []
    for index, item in enumerate(value, start=1):
        if isinstance(item, dict):
            action = str(item.get("action") or item.get("step") or "").strip()
            expected = str(item.get("expected_result") or item.get("expected") or "").strip()
        else:
            action = str(item).strip()
            expected = ""
        if action:
            steps.append({"step_number": index, "action": action, "expected_result": expected})
    return steps


def _test_cases(values: Any, valid_requirements: set[str], valid_acceptance: set[str], valid_scenarios: set[str]) -> list[dict]:
    if not isinstance(values, list):
        return []
    cases = []
    for index, value in enumerate(values, start=1):
        if not isinstance(value, dict):
            continue
        key = f"TC-{index:04d}"
        title = str(value.get("title") or f"Test Case {index}").strip()
        steps = _normalized_steps(value.get("steps") or value.get("execution_steps"))
        related_requirements = [
            str(item) for item in value.get("related_requirement_keys", value.get("related_requirements", []))
            if str(item) in valid_requirements
        ] if isinstance(value.get("related_requirement_keys", value.get("related_requirements", [])), list) else []
        related_acceptance = [
            str(item) for item in value.get("related_acceptance_keys", value.get("related_acceptance_criteria", []))
            if str(item) in valid_acceptance
        ] if isinstance(value.get("related_acceptance_keys", value.get("related_acceptance_criteria", [])), list) else []
        related_scenarios = [
            str(item) for item in value.get("related_scenario_keys", value.get("related_scenarios", []))
            if str(item) in valid_scenarios
        ] if isinstance(value.get("related_scenario_keys", value.get("related_scenarios", [])), list) else []
        cases.append(
            {
                "test_case_key": key,
                "title": title,
                "description": str(value.get("description", "")).strip(),
                "test_type": str(value.get("test_type") or "Functional").strip(),
                "priority": str(value.get("priority") or "Medium").strip(),
                "preconditions": [str(item) for item in value.get("preconditions", [])] if isinstance(value.get("preconditions", []), list) else [],
                "test_data": value.get("test_data", []) if isinstance(value.get("test_data", []), list) else [],
                "steps": steps,
                "expected_result": str(value.get("expected_result", "")).strip(),
                "related_requirement_keys": related_requirements,
                "related_acceptance_keys": related_acceptance,
                "related_scenario_keys": related_scenarios,
                # Execution and approval are always human-controlled initial state.
                "execution_status": "Not Run",
                "actual_result": "",
                "tester": "",
                "evidence": [],
                "linked_defects": [],
                "ai_review_status": "Pending",
                "approval_status": "Pending",
            }
        )
    return cases


def _as_legacy_text(items: list[dict]) -> list[str]:
    return [item["description"] or item["title"] for item in items]


def _coverage(acceptance: list[dict], cases: list[dict]) -> dict:
    covered = {key for case in cases for key in case["related_acceptance_keys"]}
    all_keys = {item["artifact_key"] for item in acceptance}
    uncovered = sorted(all_keys - covered)
    complete_count = sum(
        bool(case["description"])
        and bool(case["preconditions"])
        and bool(case["test_data"])
        and bool(case["steps"])
        and bool(case["expected_result"])
        and bool(case["related_acceptance_keys"])
        for case in cases
    )
    return {
        "acceptance_criteria_total": len(all_keys),
        "acceptance_criteria_covered": len(covered & all_keys),
        "uncovered_acceptance_criteria": uncovered,
        "acceptance_criteria_coverage_percent": round(len(covered & all_keys) * 100 / len(all_keys), 1) if all_keys else None,
        "test_case_total": len(cases),
        "test_case_complete_count": complete_count,
        "test_case_completeness_percent": round(complete_count * 100 / len(cases), 1) if cases else None,
    }


def _flatten_artifacts(outputs: dict[str, list[dict]]) -> list[dict]:
    return [item for items in outputs.values() for item in items]


def _result_document(
    story: dict,
    outputs: dict[str, list[dict]],
    test_cases: list[dict],
    review: dict,
    usage_records: list[dict],
    completed_agents: list[str],
    workflow_status: str,
    failed_agent: str | None = None,
) -> dict:
    acceptance = outputs["acceptance_criterion"]
    requirements = outputs["validated_requirement"]
    rules = outputs["business_rule"]
    missing = outputs["missing_information"] + outputs["requirement_gap"]
    scenarios = outputs["test_scenario"]
    positive = [item["description"] for item in scenarios if item["payload"].get("scenario_type", "Positive") == "Positive"]
    negative = [item["description"] for item in scenarios if item["payload"].get("scenario_type") == "Negative"]
    edge = [item["description"] for item in scenarios if item["payload"].get("scenario_type") in ("Boundary", "Edge")]
    business_requirements = outputs["business_requirement"]
    story_summary = str(story.get("summary") or story.get("story_summary") or "").strip()
    if not story_summary:
        story_summary = business_requirements[0]["description"] if business_requirements else ""
    coverage = _coverage(acceptance, test_cases)
    artifact_groups = {
        "business_requirement": outputs["business_requirement"],
        "business_rule": outputs["business_rule"],
        "business_objective": outputs["business_objective"],
        "assumption": outputs["assumption"],
        "missing_information": outputs["missing_information"],
        "validated_requirement": outputs["validated_requirement"],
        "acceptance_criterion": outputs["acceptance_criterion"],
        "ambiguity": outputs["ambiguity"],
        "contradiction": outputs["contradiction"],
        "requirement_gap": outputs["requirement_gap"],
        "test_scenario": outputs["test_scenario"],
        "review_finding": outputs["review_finding"],
        "recommendation": outputs["recommendation"],
    }
    result = {
        "summary": story_summary,
        "business_requirements": business_requirements,
        "business_rules": _as_legacy_text(rules),
        "business_objectives": outputs["business_objective"],
        "assumptions": outputs["assumption"],
        "functional_requirements": _as_legacy_text(requirements),
        "validated_requirements": requirements,
        "acceptance_criteria": _as_legacy_text(acceptance),
        "acceptance_criteria_artifacts": acceptance,
        "story_questions": _as_legacy_text(outputs["ambiguity"] + outputs["missing_information"]),
        "ambiguities": outputs["ambiguity"],
        "contradictions": outputs["contradiction"],
        "conflicts": _as_legacy_text(outputs["contradiction"]),
        "missing_requirements": _as_legacy_text(missing),
        "requirement_gaps": outputs["requirement_gap"],
        "test_scenarios": scenarios,
        "positive_scenarios": positive,
        "negative_scenarios": negative,
        "edge_cases": edge,
        "test_cases": test_cases,
        "review_findings": _as_legacy_text(outputs["review_finding"]),
        "review_finding_artifacts": outputs["review_finding"],
        "recommendations": outputs["recommendation"],
        "duplicate_test_cases": review.get("duplicate_test_cases", []),
        "uncovered_acceptance_criteria": review.get("uncovered_acceptance_criteria", coverage["uncovered_acceptance_criteria"]),
        "review_summary": str(review.get("review_summary", "")),
        "coverage": coverage,
        "artifacts": artifact_groups,
        "usage": _aggregate_gemini_usage(usage_records) if usage_records else {
            "provider": "demo", "model": None, "request_count": 0,
            "prompt_tokens": None, "output_tokens": None, "thought_tokens": None,
            "total_tokens": None, "per_agent": [],
        },
        "workflow_status": workflow_status,
        "completed_agents": completed_agents,
    }
    if failed_agent:
        result["failed_agent"] = failed_agent
    return result


def _normalise_review(raw: dict, cases: list[dict]) -> dict:
    case_keys = {case["test_case_key"] for case in cases}
    review_items = _artifact_items(raw.get("review_findings"), "RV")
    for item in review_items:
        related = item["payload"].get("related_test_case_keys", [])
        item["payload"]["related_test_case_keys"] = [key for key in related if key in case_keys] if isinstance(related, list) else []
    case_reviews = raw.get("test_case_reviews", [])
    if isinstance(case_reviews, list):
        review_by_key = {
            str(item.get("test_case_key")): item
            for item in case_reviews if isinstance(item, dict) and str(item.get("test_case_key")) in case_keys
        }
        for case in cases:
            review_item = review_by_key.get(case["test_case_key"])
            if review_item:
                case["ai_review_status"] = str(review_item.get("quality_status") or "Reviewed")
                case["ai_review_findings"] = [str(value) for value in review_item.get("findings", [])] if isinstance(review_item.get("findings", []), list) else []
    duplicates = raw.get("duplicate_test_cases", [])
    uncovered = raw.get("uncovered_acceptance_criteria", [])
    return {
        "review_findings": review_items,
        "recommendation": _artifact_items(raw.get("recommendations"), "REC"),
        "duplicate_test_cases": duplicates if isinstance(duplicates, list) else [],
        "uncovered_acceptance_criteria": [str(value) for value in uncovered] if isinstance(uncovered, list) else [],
        "review_summary": str(raw.get("review_summary", "")),
    }


def run_structured_gemini_workflow(title: str, story: str, language: str, request_id: str | None) -> dict:
    output_language = "Arabic" if language == "ar" else "English"
    if request_id:
        begin_run(request_id)
    outputs: dict[str, list[dict]] = {
        "business_requirement": [], "business_rule": [], "business_objective": [], "assumption": [],
        "missing_information": [], "validated_requirement": [], "acceptance_criterion": [],
        "ambiguity": [], "contradiction": [], "requirement_gap": [], "test_scenario": [],
        "review_finding": [], "recommendation": [],
    }
    cases: list[dict] = []
    usage_records: list[dict] = []
    completed: list[str] = []
    review: dict = {}
    business_summary: dict = {}
    specialist_outputs: dict[str, dict] = {}
    qa_lead_output: dict = {}
    stage_agents = {"business": AGENTS[0], "requirements": AGENTS[1], "qa": AGENTS[2], "review": AGENTS[3]}

    def invoke(stage: str, agent_id: str, display_name: str, role: str, task: str, context: dict) -> dict:
        update_agent(agent_id, "Working", f"{role}: {stage}", request_id=request_id)
        try:
            instructions = AGENT_BY_ID[agent_id]["instructions"]
            response = generate_agent_output(role, f"System instructions: {instructions}\n\n{task}", context)
        except Exception as error:
            update_agent(agent_id, "Failed", f"{role}: request failed", request_id=request_id)
            partial = _result_document(business_summary, outputs, cases, review, usage_records, completed, "partial", f"{display_name} ({role})")
            partial["specialist_outputs"] = specialist_outputs
            partial["qa_lead"] = qa_lead_output or None
            raise WorkflowExecutionError(
                category=getattr(error, "category", "workflow_error"),
                safe_message=getattr(error, "safe_message", "The analysis stopped before all agents completed."),
                partial_results=partial,
                failed_agent=f"{display_name} ({role})",
                completed_agents=completed.copy(),
                provider_code=getattr(error, "provider_code", None),
                provider_status=getattr(error, "provider_status", None),
                root_error=error,
            ) from None
        usage_records.append(response.usage)
        completed.append(f"{display_name} ({role})")
        update_agent(
            agent_id,
            "Completed",
            f"{role}: complete",
            request_id=request_id,
            generated_outputs=[key for key, value in response.content.items() if value],
            usage=response.usage,
        )
        return response.content

    business = invoke(
        "business",
        *stage_agents["business"],
        f"Analyze the manually submitted User Story in {output_language}. Return JSON keys: summary (string), business_requirements (array of objects with title and description), business_rules (array of objects with title and description), business_objectives (array of objects with title and description), assumptions (array of objects with title and description), missing_information (array of objects with title and description). Do not invent policy; put unknowns in missing_information.",
        {"title": title, "story": story},
    )
    business_summary = business
    outputs["business_requirement"] = _artifact_items(business.get("business_requirements"), "BR")
    outputs["business_rule"] = _artifact_items(business.get("business_rules"), "BRL")
    outputs["business_objective"] = _artifact_items(business.get("business_objectives"), "BO")
    outputs["assumption"] = _artifact_items(business.get("assumptions"), "ASM")
    outputs["missing_information"] = _artifact_items(business.get("missing_information"), "MI")
    business_context = {key: outputs[key] for key in ("business_requirement", "business_rule", "business_objective", "assumption", "missing_information")}

    requirements = invoke(
        "requirements",
        *stage_agents["requirements"],
        f"Validate the business analysis in {output_language}. Return JSON keys: validated_requirements (array of objects with title, description, related_business_requirement_keys), acceptance_criteria (array of objects with title, description, related_requirement_keys), ambiguities (array of objects with title and description), contradictions (array of objects with title and description), requirement_gaps (array of objects with title and description). Keep referenced keys exactly as supplied; identify conflicts rather than resolving them silently.",
        {"title": title, "story": story, **business_context},
    )
    outputs["validated_requirement"] = _artifact_items(requirements.get("validated_requirements"), "REQ")
    outputs["acceptance_criterion"] = _artifact_items(requirements.get("acceptance_criteria"), "AC")
    outputs["ambiguity"] = _artifact_items(requirements.get("ambiguities"), "AMB")
    outputs["contradiction"] = _artifact_items(requirements.get("contradictions"), "CON")
    outputs["requirement_gap"] = _artifact_items(requirements.get("requirement_gaps"), "GAP")
    requirement_context = {key: outputs[key] for key in ("validated_requirement", "acceptance_criterion", "ambiguity", "contradiction", "requirement_gap")}
    valid_req = {item["artifact_key"] for item in outputs["validated_requirement"]}
    valid_ac = {item["artifact_key"] for item in outputs["acceptance_criterion"]}

    qa = invoke(
        "qa",
        *stage_agents["qa"],
        f"Generate comprehensive Test Scenarios and detailed Test Cases in {output_language}. Return JSON keys: test_scenarios (array of objects with title, description, scenario_type, related_requirement_keys, related_acceptance_keys), test_cases (array of objects with title, description, test_type, priority, preconditions array, test_data array, steps array of objects with action and expected_result, expected_result, related_requirement_keys, related_acceptance_keys, related_scenario_keys). Use only supplied requirement/acceptance keys. Include positive, negative, boundary, edge, validation, and applicable integration coverage. Do not assign execution status, actual result, tester, approval, or defect IDs.",
        {"title": title, "story": story, **business_context, **requirement_context},
    )
    scenario_values = qa.get("test_scenarios", [])
    outputs["test_scenario"] = _artifact_items(scenario_values, "TS")
    for item, source_item in zip(outputs["test_scenario"], scenario_values if isinstance(scenario_values, list) else []):
        item["payload"]["scenario_type"] = str(source_item.get("scenario_type", "Positive")) if isinstance(source_item, dict) else "Positive"
        item["payload"]["related_requirement_keys"] = [key for key in source_item.get("related_requirement_keys", []) if key in valid_req] if isinstance(source_item, dict) and isinstance(source_item.get("related_requirement_keys", []), list) else []
        item["payload"]["related_acceptance_keys"] = [key for key in source_item.get("related_acceptance_keys", []) if key in valid_ac] if isinstance(source_item, dict) and isinstance(source_item.get("related_acceptance_keys", []), list) else []
    valid_scenarios = {item["artifact_key"] for item in outputs["test_scenario"]}
    cases = _test_cases(qa.get("test_cases"), valid_req, valid_ac, valid_scenarios)

    reviewer = invoke(
        "review",
        *stage_agents["review"],
        f"Review the generated cases in {output_language} for completeness, requirements and acceptance coverage, duplicates, unclear expected results, missing preconditions, missing test data, and recommendations. Return JSON keys: test_case_reviews (array with test_case_key, quality_status, findings array), review_findings (array of objects with title, description, severity, related_test_case_keys), duplicate_test_cases (array of objects identifying duplicate test_case_keys and rationale), uncovered_acceptance_criteria (array of exact acceptance criterion keys), recommendations (array of objects with title and description), review_summary (string). Never set execution status or human approval.",
        {"business_analysis": business_context, "validated_requirements": requirement_context, "test_scenarios": outputs["test_scenario"], "test_cases": cases},
    )
    review = _normalise_review(reviewer, cases)
    actual_coverage = _coverage(outputs["acceptance_criterion"], cases)
    review["ai_reported_uncovered_acceptance_criteria"] = review["uncovered_acceptance_criteria"]
    review["uncovered_acceptance_criteria"] = actual_coverage["uncovered_acceptance_criteria"]
    outputs["review_finding"] = review["review_findings"]
    outputs["recommendation"] = review["recommendation"]

    specialist_inputs = {
        "story": {"title": title, "description": story},
        "business_rules": outputs["business_rule"],
        "requirements": outputs["validated_requirement"],
        "acceptance_criteria": outputs["acceptance_criterion"],
        "test_scenarios": outputs["test_scenario"],
        "test_cases": cases,
        "review_findings": review["review_findings"],
    }
    selection_text = _content_text([
        title, story, business_context, requirement_context,
        outputs["test_scenario"], cases, review["review_findings"],
    ])
    selected_specialists = _select_specialists(selection_text)
    specialist_agents = [agent for agent in AGENT_CATALOG if agent["group"] == "specialist"]
    for agent in specialist_agents:
        if agent["id"] not in selected_specialists:
            update_agent(agent["id"], "Skipped", "Not selected: no matching story or core-output expertise needed", request_id=request_id)
    for agent_id in selected_specialists:
        agent = AGENT_BY_ID[agent_id]
        agent_context = {
            input_name: specialist_inputs[input_name]
            for input_name in agent["inputs"]
            if input_name in specialist_inputs
        }
        specialist_output = invoke(
            "specialist analysis", agent_id, agent["name"], agent["role"],
            SPECIALIST_TASKS[agent_id], agent_context,
        )
        specialist_outputs[agent_id] = _sanitize_artifact_links(specialist_output, valid_req, valid_ac)

    # Alex always audits the completed core workflow and any selected specialists.
    qa_lead_output = invoke(
        "final coverage audit", "qa_lead", "Alex", "QA Lead & Coverage Auditor",
        "Return JSON keys qa_lead_summary (string), coverage_audit (object with covered_acceptance_criteria array of exact keys, uncovered_acceptance_criteria array of exact keys, traceability_gaps array of objects with title and description, risk_level string), final_qa_recommendations (array of objects with title and description). Do not approve a release or assign execution results.",
        {
            "story": {"title": title, "description": story},
            "core_outputs": {"business_analysis": business_context, "requirements": requirement_context, "test_scenarios": outputs["test_scenario"], "test_cases": cases, "review": review},
            "selected_specialist_outputs": specialist_outputs,
            "actual_coverage_calculation": _coverage(outputs["acceptance_criterion"], cases),
        },
    )

    complete = _result_document({}, outputs, cases, review, usage_records, completed, "complete")
    audit = qa_lead_output.get("coverage_audit", {})
    if not isinstance(audit, dict):
        audit = {}
    actual_coverage = _coverage(outputs["acceptance_criterion"], cases)
    valid_ac_keys = {item["artifact_key"] for item in outputs["acceptance_criterion"]}
    reported_uncovered = audit.get("uncovered_acceptance_criteria", [])
    reported_uncovered = [key for key in reported_uncovered if key in valid_ac_keys] if isinstance(reported_uncovered, list) else []
    audit["uncovered_acceptance_criteria"] = sorted(set(reported_uncovered) | set(actual_coverage["uncovered_acceptance_criteria"]))
    reported_covered = audit.get("covered_acceptance_criteria", [])
    audit["covered_acceptance_criteria"] = sorted(set(
        key for key in reported_covered if key in valid_ac_keys
    ) & (valid_ac_keys - set(actual_coverage["uncovered_acceptance_criteria"])) if isinstance(reported_covered, list) else [])
    complete["specialist_selection"] = selected_specialists
    complete["specialist_outputs"] = specialist_outputs
    complete["qa_lead"] = {**qa_lead_output, "coverage_audit": audit}
    complete["qa_lead_summary"] = str(qa_lead_output.get("qa_lead_summary", ""))
    complete["coverage_audit"] = audit
    complete["final_qa_recommendations"] = qa_lead_output.get("final_qa_recommendations", []) if isinstance(qa_lead_output.get("final_qa_recommendations", []), list) else []
    # Summaries are required in case the analyst omitted the optional summary field.
    complete["summary"] = str(business.get("summary") or story[:320])
    return complete


def _demo_workflow(title: str, story: str, language: str, request_id: str | None) -> dict:
    output_language = "Arabic" if language == "ar" else "English"
    for agent in AGENT_CATALOG:
        update_agent(agent["id"], "Skipped", "Gemini is not configured; no AI agent was run", request_id=request_id)
    description = "Demo example derived from the submitted story; validate details with the product owner." if output_language == "English" else "مثال تجريبي مشتق من القصة؛ تحقق من التفاصيل مع مالك المنتج."
    bundle = {
        "business_requirement": [{"artifact_key": "BR-001", "title": "Support the user goal", "description": description, "payload": {}}],
        "business_rule": [{"artifact_key": "BRL-001", "title": "Validate before completion", "description": description, "payload": {}}],
        "business_objective": [], "assumption": [], "missing_information": [],
        "validated_requirement": [{"artifact_key": "REQ-001", "title": "Complete the primary flow", "description": description, "payload": {}}],
        "acceptance_criterion": [{"artifact_key": "AC-001", "title": "Primary flow has a clear outcome", "description": description, "payload": {}}],
        "ambiguity": [], "contradiction": [], "requirement_gap": [],
        "test_scenario": [{"artifact_key": "TS-001", "title": "Primary flow", "description": description, "payload": {"scenario_type": "Positive", "related_requirement_keys": ["REQ-001"], "related_acceptance_keys": ["AC-001"]}}],
        "review_finding": [], "recommendation": [],
    }
    demo_case = {
        "test_case_key": "TC-0001", "title": "Complete the primary flow", "description": description,
        "test_type": "Functional", "priority": "Medium", "preconditions": ["Demo-only; confirm preconditions."],
        "test_data": ["Use representative valid data."], "steps": [{"step_number": 1, "action": "Complete the described flow", "expected_result": "The stated user goal is achieved."}],
        "expected_result": "The stated user goal is achieved.", "related_requirement_keys": ["REQ-001"],
        "related_acceptance_keys": ["AC-001"], "related_scenario_keys": ["TS-001"],
        "execution_status": "Not Run", "actual_result": "", "tester": "", "evidence": [],
        "linked_defects": [], "ai_review_status": "Demo", "approval_status": "Pending",
    }
    result = {
        "summary": " ".join(story.split())[:320],
        "business_requirements": bundle["business_requirement"],
        "business_rules": _as_legacy_text(bundle["business_rule"]),
        "business_objectives": [], "assumptions": [],
        "functional_requirements": _as_legacy_text(bundle["validated_requirement"]),
        "validated_requirements": bundle["validated_requirement"],
        "acceptance_criteria": _as_legacy_text(bundle["acceptance_criterion"]),
        "acceptance_criteria_artifacts": bundle["acceptance_criterion"],
        "story_questions": [], "ambiguities": [], "contradictions": [], "conflicts": [],
        "missing_requirements": [], "requirement_gaps": [], "test_scenarios": bundle["test_scenario"],
        "positive_scenarios": [description], "negative_scenarios": [], "edge_cases": [],
        "test_cases": [demo_case], "review_findings": [], "review_finding_artifacts": [],
        "recommendations": [], "duplicate_test_cases": [], "uncovered_acceptance_criteria": [],
        "review_summary": "Demo reviewer placeholder; this is not Gemini output.",
        "coverage": _coverage(bundle["acceptance_criterion"], [demo_case]),
        "artifacts": bundle,
        "usage": {"provider": "demo", "model": None, "request_count": 0, "prompt_tokens": None, "output_tokens": None, "thought_tokens": None, "total_tokens": None, "per_agent": []},
        "workflow_status": "demo", "completed_agents": [], "specialist_selection": [], "specialist_outputs": {},
        "qa_lead": None, "qa_lead_summary": "", "coverage_audit": {}, "final_qa_recommendations": [],
    }
    return result


def run_structured_workflow(title: str, story: str, language: str, request_id: str | None = None) -> tuple[str, dict]:
    if not is_gemini_configured():
        if request_id:
            begin_run(request_id)
        return "demo", _demo_workflow(title, story, language, request_id)
    return "gemini", run_structured_gemini_workflow(title, story, language, request_id)
