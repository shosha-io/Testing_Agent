from app.agents import update_agent
from app.services.gemini_service import generate_agent_output, is_gemini_configured


AGENT_STEPS = [
    ("story", "Noah", "Story Analyst", "Clarifying the story and acceptance criteria"),
    ("requirements", "Layla", "Requirement Analyst", "Mapping rules, requirements, and gaps"),
    ("qa", "Theo", "QA Engineer", "Building positive, negative, and edge scenarios"),
    ("reviewer", "Amira", "QA Reviewer", "Reviewing coverage and consistency"),
]


class WorkflowExecutionError(RuntimeError):
    def __init__(
        self,
        category: str,
        safe_message: str,
        partial_results: dict,
        failed_agent: str,
        completed_agents: list[str],
        provider_code: int | None = None,
        provider_status: str | None = None,
        root_error: BaseException | None = None,
    ) -> None:
        super().__init__(safe_message)
        self.category = category
        self.safe_message = safe_message
        self.partial_results = partial_results
        self.failed_agent = failed_agent
        self.completed_agents = completed_agents
        self.provider_code = provider_code
        self.provider_status = provider_status
        self.root_error = root_error


def _as_list(value: object, fallback: list[str]) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    return fallback


def run_demo_workflow(title: str, story: str, language: str = "en") -> dict:
    """Generate transparent, rule-based demo output; this is not an AI analysis."""
    cleaned_story = " ".join(story.split())
    summary = cleaned_story[:320]
    if len(cleaned_story) > 320:
        summary = summary.rsplit(" ", 1)[0] + "..."

    if language == "ar":
        acceptance_criteria = [
            "يجب توضيح النتيجة المتوقعة قبل التنفيذ.",
            "يمكن إكمال مسار المستخدم الأساسي باستخدام القصة المقدمة.",
            "يعرض النظام نتيجة واضحة عند نجاح العملية أو فشلها.",
        ]
        story_questions = [
            "ما الأدوار أو الصلاحيات المسموح لها بإكمال هذا المسار؟",
            "ما سلوك التحقق ورسائل الخطأ المتوقعة للمستخدم؟",
        ]
        functional_requirements = [
            f"يدعم النظام هدف المستخدم الموضح في: {title}.",
            "يتحقق النظام من المدخلات المطلوبة قبل إكمال المسار الأساسي.",
            "يوضح النظام للمستخدم نجاح العملية أو تعذرها.",
        ]
        business_rules = ["لا تنتقل العملية إلا عند صحة المدخلات.", "تحافظ النتيجة على هدف المستخدم المذكور في القصة."]
        missing_requirements = ["حدد التحقق من الحقول والحدود القصوى والدنيا.", "وضح الصلاحيات والحفظ وسلوك استعادة العملية."]
        positive_scenarios = ["أكمل المسار الأساسي بمدخلات صحيحة وممثلة.", "تحقق من ظهور نتيجة النجاح ورسالة التأكيد."]
        negative_scenarios = ["أرسل مدخلات مطلوبة ناقصة أو غير صحيحة وتحقق من رسالة واضحة.", "حاول إكمال العملية دون الصلاحية المطلوبة وتحقق من رفض الوصول."]
        edge_cases = ["أرسل قيماً عند الحدود الدنيا والعليا المسموح بها.", "أعد المحاولة بعد انقطاع الطلب وتحقق من عدم تكرار النتيجة."]
        review_findings = ["تغطي السيناريوهات المسار الأساسي وحالات الإدخال غير الصالحة.", "أكد توقعات الحدود والصلاحيات والحفظ مع مالك المنتج."]
        review_summary = "اكتملت المراجعة التجريبية. تحقق من الأسئلة المفتوحة قبل اعتماد السيناريوهات للإصدار."
    else:
        acceptance_criteria = [
            "The expected outcome is made explicit before implementation.",
            "The primary user flow can be completed using the supplied story.",
            "The system provides a clear outcome when the flow succeeds or fails.",
        ]
        story_questions = [
            "Which roles or permissions are allowed to complete this flow?",
            "What validation and error behavior should users see?",
        ]
        functional_requirements = [
            f"The system supports the user goal described in: {title}.",
            "The system validates required inputs before completing the primary flow.",
            "The system communicates completion or failure to the user.",
        ]
        business_rules = ["Only valid inputs may advance the workflow.", "The outcome should preserve the stated user intent."]
        missing_requirements = ["Define field-level validation and boundary limits.", "Specify access permissions, persistence, and recovery behavior."]
        positive_scenarios = ["Complete the primary flow with valid, representative inputs.", "Verify the successful outcome and confirmation are visible."]
        negative_scenarios = ["Submit missing or malformed required inputs and verify clear validation.", "Attempt the flow without the required permission and verify access is denied."]
        edge_cases = ["Submit values at the minimum and maximum permitted boundaries.", "Retry after an interrupted request and verify no duplicate outcome is created."]
        review_findings = ["The scenarios cover the primary flow and representative invalid inputs.", "Confirm boundary values, permissions, and persistence expectations with the product owner."]
        review_summary = "Demo review complete. Validate the open questions before treating these scenarios as release-ready."

    story_output = {
        "summary": summary,
        "acceptance_criteria": acceptance_criteria,
        "story_questions": story_questions,
    }
    requirement_output = {
        "functional_requirements": functional_requirements,
        "business_rules": business_rules,
        "missing_requirements": missing_requirements,
        "conflicts": [],
    }
    qa_output = {
        "positive_scenarios": positive_scenarios,
        "negative_scenarios": negative_scenarios,
        "edge_cases": edge_cases,
    }
    review_output = {
        "review_findings": [
            *review_findings,
        ],
        "review_summary": review_summary,
    }

    for agent_id, _, _, task in AGENT_STEPS:
        update_agent(agent_id, "Completed", task)
    update_agent("leader", "Completed", "Coordinated the demo analysis workflow")
    results = _assemble_results(story_output, requirement_output, qa_output, review_output)
    results["workflow_status"] = "complete"
    results["completed_agents"] = [step[2] for step in AGENT_STEPS]
    return results


def run_gemini_workflow(title: str, story: str, language: str = "en") -> dict:
    output_language = "Arabic" if language == "ar" else "English"
    usage_records: list[dict] = []
    outputs = {"story": {}, "requirements": {}, "qa": {}, "review": {}}
    completed_agents: list[str] = []

    def invoke_agent(
        agent_id: str,
        agent_name: str,
        task: str,
        context: dict,
        output_key: str,
        completion_task: str,
    ) -> None:
        try:
            response = generate_agent_output(agent_name, task, context)
        except Exception as error:
            update_agent(agent_id, "Error", "Gemini request failed")
            partial_results = _assemble_results(
                outputs["story"],
                outputs["requirements"],
                outputs["qa"],
                outputs["review"],
                _aggregate_gemini_usage(usage_records),
            )
            partial_results["workflow_status"] = "partial"
            partial_results["completed_agents"] = completed_agents.copy()
            partial_results["failed_agent"] = agent_name
            category = getattr(error, "category", "workflow_error")
            safe_message = getattr(
                error,
                "safe_message",
                "The Gemini workflow stopped before all agents completed.",
            )
            raise WorkflowExecutionError(
                category=category,
                safe_message=safe_message,
                partial_results=partial_results,
                failed_agent=agent_name,
                completed_agents=completed_agents.copy(),
                provider_code=getattr(error, "provider_code", None),
                provider_status=getattr(error, "provider_status", None),
                root_error=error,
            ) from None

        outputs[output_key] = response.content
        usage_records.append(response.usage)
        completed_agents.append(agent_name)
        update_agent(agent_id, "Completed", completion_task)

    invoke_agent(
        "story",
        "Story Analyst",
        f"Analyze the story in {output_language}. Return keys: summary (string), acceptance_criteria (array of strings), story_questions (array of strings).",
        {"title": title, "story": story},
        "story",
        "Story analysis complete",
    )
    invoke_agent(
        "requirements",
        "Requirement Analyst",
        f"Extract requirements in {output_language}. Return keys: functional_requirements, business_rules, missing_requirements, conflicts (arrays of strings).",
        {"title": title, "story": story, "story_analysis": outputs["story"]},
        "requirements",
        "Requirements mapped",
    )
    invoke_agent(
        "qa",
        "QA Engineer",
        f"Create test coverage in {output_language}. Return keys: positive_scenarios, negative_scenarios, edge_cases (arrays of strings).",
        {"story_analysis": outputs["story"], "requirements": outputs["requirements"]},
        "qa",
        "Test scenarios generated",
    )
    invoke_agent(
        "reviewer",
        "QA Reviewer",
        f"Review the analysis in {output_language} for gaps and inconsistencies. Return keys: review_findings (array of strings), review_summary (string).",
        {
            "story_analysis": outputs["story"],
            "requirements": outputs["requirements"],
            "test_scenarios": outputs["qa"],
        },
        "review",
        "Coverage review complete",
    )
    update_agent("leader", "Completed", "Coordinated the Gemini analysis workflow")
    results = _assemble_results(
        outputs["story"],
        outputs["requirements"],
        outputs["qa"],
        outputs["review"],
        _aggregate_gemini_usage(usage_records),
    )
    results["workflow_status"] = "complete"
    results["completed_agents"] = completed_agents
    return results


def _aggregate_gemini_usage(records: list[dict]) -> dict:
    token_fields = ("prompt_tokens", "output_tokens", "thought_tokens", "total_tokens")
    totals = {
        field: sum(record[field] for record in records if isinstance(record.get(field), int))
        if any(isinstance(record.get(field), int) for record in records)
        else None
        for field in token_fields
    }
    return {
        "provider": "gemini",
        "model": records[0]["model"] if records else None,
        "request_count": len(records),
        **totals,
        "per_agent": records,
    }


def _assemble_results(
    story: dict,
    requirements: dict,
    qa: dict,
    review: dict,
    usage: dict | None = None,
) -> dict:
    return {
        "summary": str(story.get("summary", "")),
        "acceptance_criteria": _as_list(story.get("acceptance_criteria"), []),
        "story_questions": _as_list(story.get("story_questions"), []),
        "functional_requirements": _as_list(requirements.get("functional_requirements"), []),
        "business_rules": _as_list(requirements.get("business_rules"), []),
        "missing_requirements": _as_list(requirements.get("missing_requirements"), []),
        "conflicts": _as_list(requirements.get("conflicts"), []),
        "positive_scenarios": _as_list(qa.get("positive_scenarios"), []),
        "negative_scenarios": _as_list(qa.get("negative_scenarios"), []),
        "edge_cases": _as_list(qa.get("edge_cases"), []),
        "review_findings": _as_list(review.get("review_findings"), []),
        "review_summary": str(review.get("review_summary", "")),
        "usage": usage or {
            "provider": "demo",
            "model": None,
            "request_count": 0,
            "prompt_tokens": None,
            "output_tokens": None,
            "thought_tokens": None,
            "total_tokens": None,
            "per_agent": [],
        },
    }


def run_workflow(
    title: str,
    story: str,
    language: str = "en",
    request_id: str | None = None,
) -> tuple[str, dict]:
    from app.services.structured_workflow import run_structured_workflow

    return run_structured_workflow(title, story, language, request_id)
