"""Agent catalog and request-scoped live status for the QA workflow."""

from threading import Lock


AGENT_CATALOG = [
    {
        "id": "business_analyst", "name": "Ahmed", "role": "Business Analyst", "initials": "BA", "color": "mint", "group": "core",
        "responsibilities": "Business requirements, rules, objectives, assumptions, and missing information.",
        "instructions": "Clarify the user goal and business value. Extract explicit rules and requirements; label assumptions and unknowns. Never invent policy.",
        "inputs": ["title", "user_story"],
        "outputs": ["summary", "business_requirements", "business_rules", "business_objectives", "assumptions", "missing_information"],
    },
    {
        "id": "requirements_analyst", "name": "Nora", "role": "Requirements Analyst", "initials": "RA", "color": "coral", "group": "core",
        "responsibilities": "Requirement validation, acceptance criteria, ambiguity, conflicts, and coverage gaps.",
        "instructions": "Turn supplied business needs into verifiable requirements and acceptance criteria. Preserve references exactly and call out ambiguity or contradiction.",
        "inputs": ["user_story", "business_requirements", "business_rules", "assumptions"],
        "outputs": ["validated_requirements", "acceptance_criteria", "ambiguities", "contradictions", "requirement_gaps"],
    },
    {
        "id": "qa_engineer", "name": "Adam", "role": "QA Engineer", "initials": "QE", "color": "sky", "group": "core",
        "responsibilities": "Traceable test scenarios and detailed functional, negative, boundary, and edge test cases.",
        "instructions": "Generate executable test definitions with concrete data and expected results. Reference supplied requirement keys. Never assign execution outcomes, actual results, approvals, or defects.",
        "inputs": ["user_story", "validated_requirements", "acceptance_criteria", "business_rules"],
        "outputs": ["test_scenarios", "test_cases"],
    },
    {
        "id": "qa_reviewer", "name": "Sara", "role": "QA Reviewer", "initials": "QR", "color": "rose", "group": "core",
        "responsibilities": "Test case quality, acceptance coverage, duplicates, preconditions, test data, and expected results.",
        "instructions": "Review generated cases for traceability and completeness. Report findings and recommendations only. Never change execution status or human approval.",
        "inputs": ["acceptance_criteria", "test_scenarios", "test_cases"],
        "outputs": ["test_case_reviews", "review_findings", "duplicate_test_cases", "uncovered_acceptance_criteria", "recommendations", "review_summary"],
    },
    {
        "id": "test_data_specialist", "name": "Daniel", "role": "Test Data Specialist", "initials": "TD", "color": "amber", "group": "specialist",
        "responsibilities": "Representative, boundary, invalid, privacy-safe test data and data-state setup/cleanup.",
        "instructions": "Design synthetic, privacy-safe test data and state setup/cleanup guidance. Cover boundaries and invalid values when relevant. Never use real personal data or claim a test ran.",
        "inputs": ["story", "business_rules", "acceptance_criteria", "test_cases"],
        "outputs": ["test_data_sets", "data_setup", "data_cleanup", "data_risks"],
    },
    {
        "id": "api_integration_tester", "name": "Omar", "role": "API & Integration Tester", "initials": "AI", "color": "violet", "group": "specialist",
        "responsibilities": "API contracts, service boundaries, integration behavior, errors, retries, and idempotency.",
        "instructions": "Specify contract and integration test ideas only where this story has an API or system boundary. Do not invent endpoints or schemas; flag unknown contract details.",
        "inputs": ["story", "requirements", "acceptance_criteria", "test_scenarios"],
        "outputs": ["api_contract_checks", "integration_scenarios", "error_path_checks", "contract_questions"],
    },
    {
        "id": "ui_functional_tester", "name": "Maya", "role": "UI & Functional Tester", "initials": "UF", "color": "pink", "group": "specialist",
        "responsibilities": "User-visible behavior, form validation, navigation, accessibility, and UI state transitions.",
        "instructions": "Add user-facing functional checks only when the story includes a screen or interaction. Include observable outcomes and accessibility checks where applicable.",
        "inputs": ["story", "acceptance_criteria", "test_cases"],
        "outputs": ["ui_scenarios", "validation_checks", "accessibility_checks"],
    },
    {
        "id": "test_automation_engineer", "name": "Ryan", "role": "Test Automation Engineer", "initials": "TA", "color": "blue", "group": "specialist",
        "responsibilities": "Automation candidates, stable assertions, fixtures, and maintainable test-layer recommendations.",
        "instructions": "Recommend automation candidates and deterministic assertions from supplied cases. Do not produce executable code tied to an unknown stack and never claim tests were run.",
        "inputs": ["requirements", "acceptance_criteria", "test_scenarios", "test_cases"],
        "outputs": ["automation_candidates", "assertions", "fixtures", "automation_risks"],
    },
    {
        "id": "defect_root_cause_analyst", "name": "Ziad", "role": "Defect & Root Cause Analyst", "initials": "DR", "color": "red", "group": "specialist",
        "responsibilities": "Failure modes, defect diagnostic questions, impact, and evidence-based root cause hypotheses.",
        "instructions": "Identify plausible failure modes and diagnostic evidence from the story and test design. Label causes as hypotheses; do not create confirmed defects or claim execution evidence.",
        "inputs": ["story", "business_rules", "requirements", "test_cases", "review_findings"],
        "outputs": ["failure_modes", "diagnostic_checks", "root_cause_hypotheses", "impact_areas"],
    },
    {
        "id": "qa_lead", "name": "Alex", "role": "QA Lead & Coverage Auditor", "initials": "QL", "color": "green", "group": "lead",
        "responsibilities": "Consolidated QA summary, acceptance traceability audit, uncovered risks, and release-readiness recommendations.",
        "instructions": "Audit all supplied artifacts and exact acceptance keys. Identify uncovered criteria and material gaps. Summarize evidence and recommendations; never approve a release or assign execution outcomes.",
        "inputs": ["all_core_outputs", "selected_specialist_outputs", "acceptance_criteria"],
        "outputs": ["qa_lead_summary", "coverage_audit", "final_qa_recommendations"],
    },
]

_status_lock = Lock()
_statuses = {
    agent["id"]: {
        "status": "Idle", "current_task": "Standing by", "request_id": None,
        "generated_outputs": [], "usage": None, "completed_tasks": [],
    }
    for agent in AGENT_CATALOG
}


def begin_run(request_id: str) -> None:
    with _status_lock:
        for agent in AGENT_CATALOG:
            is_first_core = agent["id"] == "business_analyst"
            is_core = agent["group"] == "core"
            _statuses[agent["id"]] = {
                "status": "Working" if is_first_core else "Waiting" if is_core else "Skipped",
                "current_task": "Starting the core workflow" if is_first_core else "Waiting for the prior core agent" if is_core else "Not selected for this story",
                "request_id": request_id, "generated_outputs": [], "usage": None, "completed_tasks": [],
            }


def update_agent(
    agent_id: str,
    status: str,
    current_task: str,
    *,
    request_id: str | None = None,
    generated_outputs: list[str] | None = None,
    usage: dict | None = None,
) -> None:
    with _status_lock:
        current = _statuses.get(agent_id, {})
        if request_id is not None and current.get("request_id") not in (None, request_id):
            return
        completed = list(current.get("completed_tasks", []))
        if status == "Completed" and current_task not in completed:
            completed.append(current_task)
        _statuses[agent_id] = {
            **current,
            "status": status,
            "current_task": current_task,
            "request_id": request_id or current.get("request_id"),
            "generated_outputs": generated_outputs if generated_outputs is not None else current.get("generated_outputs", []),
            "usage": usage if usage is not None else current.get("usage"),
            "completed_tasks": completed,
        }


def get_agents() -> list[dict]:
    with _status_lock:
        return [{**agent, **_statuses[agent["id"]]} for agent in AGENT_CATALOG]
