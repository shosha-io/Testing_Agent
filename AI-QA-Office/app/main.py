import json
import logging
import re
import traceback
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.agents import get_agents
from app.database import (
    get_analysis,
    get_analysis_by_request_id,
    initialize_database,
    list_analyses,
    save_analysis,
)
from app.models import AnalysisRequest
from app.models import (
    DefectCreateRequest,
    DefectStatusUpdateRequest,
    TestCaseReviewRequest,
    TestCaseUpdateRequest,
    TestExecutionRequest,
)
from app import qa_repository
from app.services.gemini_service import (
    GeminiIntegrationError,
    check_gemini_connection,
    is_gemini_configured,
)
from app.services.workflow import WorkflowExecutionError, run_workflow


ROOT_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT_DIR / "static"
logger = logging.getLogger("app.analysis")
REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,79}\Z")


def _request_id(value: str | None) -> str:
    candidate = (value or "").strip()
    return candidate if REQUEST_ID_PATTERN.fullmatch(candidate) else uuid4().hex


def _exception_frames(error: BaseException) -> list[dict[str, str | int]]:
    frames: list[dict[str, str | int]] = []
    seen: set[int] = set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        frames.extend(
            {
                "file": Path(frame.filename).name,
                "line": frame.lineno,
                "function": frame.name,
            }
            for frame in traceback.extract_tb(current.__traceback__)
        )
        current = current.__cause__ or current.__context__
    return frames


def _log_failure(
    event: str,
    request_id: str,
    phase: str,
    error: BaseException,
) -> None:
    details: dict = {
        "event": event,
        "request_id": request_id,
        "phase": phase,
        "exception_type": type(error).__name__,
        "stack": _exception_frames(error),
    }
    if isinstance(error, WorkflowExecutionError):
        details.update(
            {
                "error_code": error.category,
                "failed_agent": error.failed_agent,
                "completed_agents": error.completed_agents,
                "provider_code": error.provider_code,
                "provider_status": error.provider_status,
            }
        )
        if error.root_error is not None:
            details["root_exception_type"] = type(error.root_error).__name__
            details["root_exception_stack"] = _exception_frames(error.root_error)
            details["internal_exception_type"] = getattr(
                error.root_error, "internal_exception_type", None
            )
    elif isinstance(error, GeminiIntegrationError):
        details.update(
            {
                "error_code": error.category,
                "provider_code": error.provider_code,
                "provider_status": error.provider_status,
                "internal_exception_type": error.internal_exception_type,
            }
        )
    logger.error(json.dumps(details, separators=(",", ":")))


def _http_status_for_error(category: str) -> int:
    if category == "quota_exceeded":
        return 429
    if category in ("unavailable", "network_error"):
        return 503
    if category == "invalid_key":
        return 401
    return 502


def _analysis_payload(
    title: str,
    story: str,
    request_id: str,
    source: str,
    results: dict,
    record: dict | None = None,
) -> dict:
    return record or {
        "id": None,
        "title": title,
        "story": story,
        "source": source,
        "request_id": request_id,
        "results": results,
    }


def _persist_qa_children(record: dict) -> dict:
    qa_repository.ensure_story_for_analysis(record, source_type="manual")
    results = record.get("results", {})
    bundle = dict(results.get("artifacts", {}))
    bundle["test_cases"] = results.get("test_cases", [])
    counts = qa_repository.persist_generated_artifacts(record["id"], bundle)
    return {"story_id": record["id"], **counts}


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="AI QA Office",
    description="A local-first workspace for transparent AI-assisted QA analysis.",
    version="0.1.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def correlate_requests(request: Request, call_next):
    request_id = _request_id(request.headers.get("X-Request-ID"))
    request.state.request_id = request_id
    try:
        response = await call_next(request)
    except Exception as error:
        _log_failure("unhandled_request_error", request_id, "request", error)
        response = JSONResponse(
            status_code=500,
            content={
                "detail": "The request could not be completed.",
                "error_code": "internal_error",
                "request_id": request_id,
            },
        )
    response.headers["X-Request-ID"] = request_id
    logger.info(
        json.dumps(
            {"event": "request_completed", "request_id": request_id, "status_code": response.status_code},
            separators=(",", ":"),
        )
    )
    return response


@app.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(STATIC_DIR / "qa-office.html")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "gemini_configured": is_gemini_configured()}


@app.post("/api/gemini/test")
def gemini_status() -> dict:
    """Test backend Gemini access and configured model support without returning secrets."""
    return check_gemini_connection()


@app.get("/api/agents")
def agents() -> list[dict]:
    return get_agents()


@app.get("/api/analyses")
def analyses(limit: int = Query(default=20, ge=1, le=10000)) -> list[dict]:
    return list_analyses(limit=limit)


@app.get("/api/analyses/{analysis_id}")
def analysis(analysis_id: int) -> dict:
    record = get_analysis(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return record


@app.get("/api/analyses/{analysis_id}/workspace")
def story_workspace(analysis_id: int) -> dict:
    record = get_analysis(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="User Story not found.")
    story = qa_repository.ensure_story_for_analysis(record, source_type="legacy")
    return {
        "story": story,
        "analysis": record,
        "artifacts": qa_repository.list_artifacts(analysis_id),
        "test_cases": qa_repository.list_test_cases(analysis_id=analysis_id, limit=200),
        "quality": qa_repository.qa_metrics(analysis_id),
    }


@app.get("/api/test-cases")
def test_cases(
    analysis_id: int | None = None,
    status: str | None = None,
    approval_status: str | None = None,
    priority: str | None = None,
    test_type: str | None = None,
    search: str | None = None,
    sort_by: str = "updated_at",
    order: str = "desc",
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> dict:
    filters = {
        "analysis_id": analysis_id,
        "status": status,
        "approval_status": approval_status,
        "priority": priority,
        "test_type": test_type,
        "search": search,
    }
    return {
        "items": qa_repository.list_test_cases(
            **filters,
            offset=offset,
            limit=limit,
            sort_by=sort_by,
            descending=order.lower() != "asc",
        ),
        "total": qa_repository.count_test_cases(**filters),
        "offset": offset,
        "limit": limit,
    }


@app.get("/api/approvals")
def approvals(status: str | None = None, offset: int = 0, limit: int = 100) -> dict:
    filters = {"approval_status": status, "offset": offset, "limit": limit}
    return {
        "items": qa_repository.list_test_cases(**filters),
        "total": qa_repository.count_test_cases(approval_status=status),
    }


@app.get("/api/test-cases/{test_case_id}")
def test_case(test_case_id: int) -> dict:
    case = qa_repository.get_test_case(test_case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Test Case not found.")
    return {
        "test_case": case,
        "story": get_analysis(case["analysis_id"]),
        "reviews": qa_repository.list_reviews(test_case_id),
        "execution_history": qa_repository.list_execution_history(test_case_id),
    }


@app.patch("/api/test-cases/{test_case_id}")
def update_test_case(test_case_id: int, request: TestCaseUpdateRequest) -> dict:
    try:
        case = qa_repository.update_test_case_definition(
            test_case_id,
            request.model_dump(exclude_unset=True, exclude_none=True),
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    if case is None:
        raise HTTPException(status_code=404, detail="Test Case not found.")
    return {"test_case": case}


@app.post("/api/test-cases/{test_case_id}/execution")
def record_test_execution(test_case_id: int, request: TestExecutionRequest) -> dict:
    if request.status in ("Passed", "Failed") and not request.actual_result.strip():
        raise HTTPException(status_code=422, detail="Actual Result is required for Passed or Failed execution.")
    try:
        case = qa_repository.update_test_case_execution(
            test_case_id,
            status=request.status,
            actual_result=request.actual_result,
            tester=request.tester,
            evidence=request.evidence,
            linked_defects=request.linked_defects,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    if case is None:
        raise HTTPException(status_code=404, detail="Test Case not found.")
    return {"test_case": case}


@app.post("/api/test-cases/{test_case_id}/review")
def review_test_case(test_case_id: int, request: TestCaseReviewRequest) -> dict:
    try:
        case = qa_repository.review_test_case(
            test_case_id,
            action=request.action,
            reviewer=request.reviewer,
            reason=request.reason,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    if case is None:
        raise HTTPException(status_code=404, detail="Test Case not found.")
    return {"test_case": case}


@app.get("/api/defects")
def defects(analysis_id: int | None = None, status: str | None = None) -> list[dict]:
    return qa_repository.list_defects(analysis_id=analysis_id, status=status)


@app.post("/api/test-cases/{test_case_id}/defects", status_code=201)
def create_test_case_defect(test_case_id: int, request: DefectCreateRequest) -> dict:
    case = qa_repository.get_test_case(test_case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Test Case not found.")
    try:
        defect = qa_repository.create_defect(
            analysis_id=case["analysis_id"],
            test_case_id=test_case_id,
            title=request.title,
            description=request.description,
            failed_step=request.failed_step,
            expected_result=request.expected_result or case["expected_result"],
            actual_result=request.actual_result,
            evidence=request.evidence,
            severity=request.severity,
            priority=request.priority,
            created_by=request.created_by,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    return {"defect": defect}


@app.patch("/api/defects/{defect_id}/status")
def update_defect(defect_id: int, request: DefectStatusUpdateRequest) -> dict:
    try:
        defect = qa_repository.update_defect_status(defect_id, request.status)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    if defect is None:
        raise HTTPException(status_code=404, detail="Defect not found.")
    return {"defect": defect}


@app.get("/api/qa/metrics")
def quality_metrics(analysis_id: int | None = None) -> dict:
    return qa_repository.qa_metrics(analysis_id)


@app.get("/api/activities")
def activities(limit: int = Query(default=50, ge=1, le=200)) -> list[dict]:
    return qa_repository.activity_feed(limit)


@app.get("/api/reports/summary")
def reports_summary(analysis_id: int | None = None) -> dict:
    records = [get_analysis(analysis_id)] if analysis_id is not None else list_analyses(limit=10000)
    records = [record for record in records if record is not None]
    token_totals = {"request_count": 0, "prompt_tokens": 0, "output_tokens": 0, "thought_tokens": 0, "total_tokens": 0}
    agent_totals: dict[str, dict[str, int]] = {}
    for record in records:
        usage = record["results"].get("usage", {})
        for field in token_totals:
            value = usage.get(field)
            if isinstance(value, int):
                token_totals[field] += value
        for agent_usage in usage.get("per_agent", []):
            if not isinstance(agent_usage, dict):
                continue
            name = str(agent_usage.get("agent", "Unknown"))
            totals = agent_totals.setdefault(name, {"request_count": 0, "prompt_tokens": 0, "output_tokens": 0, "total_tokens": 0})
            totals["request_count"] += 1
            for field in ("prompt_tokens", "output_tokens", "total_tokens"):
                if isinstance(agent_usage.get(field), int):
                    totals[field] += agent_usage[field]
    metrics = qa_repository.qa_metrics(analysis_id)
    return {
        "story_count": len(records),
        "qa": metrics,
        "ai_usage": token_totals,
        "agent_usage": agent_totals,
        "source_counts": {
            "gemini": sum(record["source"] == "gemini" for record in records),
            "demo": sum(record["source"] == "demo" for record in records),
        },
    }


@app.post("/api/analyze", status_code=201)
def analyze(request: AnalysisRequest, http_request: Request, response: Response):
    request_id = http_request.state.request_id
    title = request.title
    story = request.story

    try:
        existing = get_analysis_by_request_id(request_id)
    except Exception as error:
        _log_failure("analysis_lookup_failed", request_id, "lookup", error)
        response.status_code = 503
        return {
            "detail": "Analysis history is temporarily unavailable. Retry with this request ID.",
            "error_code": "persistence_unavailable",
            "request_id": request_id,
        }
    if existing is not None:
        if existing["results"].get("workflow_status") == "partial":
            response.status_code = 409
            return {
                "detail": "A partial result is already saved for this request. Use a new request ID to start a new analysis.",
                "error_code": "partial_already_saved",
                "request_id": request_id,
                "analysis_id": existing["id"],
                "partial_result": existing,
            }
        response.status_code = 200
        logger.info(
            json.dumps(
                {"event": "analysis_replayed", "request_id": request_id, "analysis_id": existing["id"]},
                separators=(",", ":"),
            )
        )
        return existing

    logger.info(json.dumps({"event": "analysis_started", "request_id": request_id}, separators=(",", ":")))
    try:
        source, results = run_workflow(title, story, request.language, request_id=request_id)
    except WorkflowExecutionError as error:
        _log_failure("analysis_workflow_failed", request_id, "gemini_workflow", error)
        results = error.partial_results
        try:
            saved = save_analysis(title, story, "gemini", results, request_id)
            artifact_counts = _persist_qa_children(saved)
        except Exception as persist_error:
            _log_failure("analysis_partial_persist_failed", request_id, "persist_partial", persist_error)
            saved = None
            artifact_counts = None
        response.status_code = _http_status_for_error(error.category)
        return {
            "detail": error.safe_message,
            "error_code": error.category,
            "request_id": request_id,
            "analysis_id": saved["id"] if saved else None,
            "persisted_artifacts": artifact_counts,
            "partial_result": _analysis_payload(title, story, request_id, "gemini", results, saved),
        }
    except GeminiIntegrationError as error:
        _log_failure("analysis_gemini_failed", request_id, "gemini_setup", error)
        response.status_code = _http_status_for_error(error.category)
        return {"detail": error.safe_message, "error_code": error.category, "request_id": request_id}
    except Exception as error:
        _log_failure("analysis_workflow_failed", request_id, "workflow", error)
        response.status_code = 502
        return {
            "detail": "The analysis workflow failed unexpectedly. Use the request ID when reporting this issue.",
            "error_code": "workflow_failed",
            "request_id": request_id,
        }

    results["workflow_status"] = "complete"
    try:
        record = save_analysis(title, story, source, results, request_id)
        artifact_counts = _persist_qa_children(record)
    except Exception as error:
        _log_failure("analysis_persist_failed", request_id, "persist_complete", error)
        response.status_code = 503
        return {
            "detail": "Analysis completed, but could not be saved to local history. Retry with this request ID.",
            "error_code": "persistence_failed",
            "request_id": request_id,
            "analysis_id": None,
            "analysis_result": _analysis_payload(title, story, request_id, source, results),
        }
    record["persisted_artifacts"] = artifact_counts
    logger.info(
        json.dumps(
            {"event": "analysis_saved", "request_id": request_id, "analysis_id": record["id"], "source": source},
            separators=(",", ":"),
        )
    )
    return record
