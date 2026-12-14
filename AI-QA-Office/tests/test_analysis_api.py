import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import app.database as database
from app.main import app
from app.services.gemini_service import GeminiAgentResponse, GeminiIntegrationError


STORY = "As an employee, I want my attendance recorded accurately for payroll processing."
RESULTS = {
    "summary": "Mock Gemini summary",
    "acceptance_criteria": ["Attendance is recorded."],
    "story_questions": [],
    "functional_requirements": ["Record attendance."],
    "business_rules": [],
    "missing_requirements": [],
    "conflicts": [],
    "positive_scenarios": ["Record a valid shift."],
    "negative_scenarios": [],
    "edge_cases": [],
    "review_findings": [],
    "review_summary": "Reviewed.",
    "usage": {
        "provider": "gemini",
        "model": "mock-model",
        "request_count": 4,
        "prompt_tokens": 30,
        "output_tokens": 15,
        "thought_tokens": None,
        "total_tokens": 45,
        "per_agent": [],
    },
    "workflow_status": "complete",
    "completed_agents": [
        "Story Analyst",
        "Requirement Analyst",
        "QA Engineer",
        "QA Reviewer",
    ],
}


class AnalyzeApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        database.DATA_DIR = Path(self.temp_dir.name)
        database.DATABASE_PATH = Path(self.temp_dir.name) / "test-analyses.sqlite3"
        self.client = TestClient(app)
        self.client.__enter__()

    def tearDown(self) -> None:
        self.client.__exit__(None, None, None)
        self.temp_dir.cleanup()

    def _submit(self, request_id: str, title: str = "HTTP analysis test"):
        return self.client.post(
            "/api/analyze",
            headers={"X-Request-ID": request_id},
            json={"title": title, "story": STORY, "language": "en"},
        )

    def test_ten_agent_catalog_and_conditional_specialist_qa_lead(self) -> None:
        from app.agents import AGENT_CATALOG

        self.assertEqual(len(AGENT_CATALOG), 10)
        self.assertEqual(len({agent["role"] for agent in AGENT_CATALOG}), 10)
        self.assertTrue(all(agent["instructions"] and agent["inputs"] and agent["outputs"] for agent in AGENT_CATALOG))
        outputs = {
            "Business Analyst": {"summary": "Payment integration", "business_requirements": [{"title": "Payment", "description": "Connect to payment service."}], "business_rules": [], "business_objectives": [], "assumptions": [], "missing_information": []},
            "Requirements Analyst": {"validated_requirements": [{"title": "Send request", "description": "Send a payment request."}], "acceptance_criteria": [{"title": "Response handled", "description": "Show the returned status."}], "ambiguities": [], "contradictions": [], "requirement_gaps": []},
            "QA Engineer": {"test_scenarios": [{"title": "Payment response", "description": "Handle the service response.", "scenario_type": "Positive", "related_requirement_keys": ["REQ-001"], "related_acceptance_keys": ["AC-001"]}], "test_cases": [{"title": "Payment accepted", "description": "Submit payment and inspect response.", "test_type": "Integration", "priority": "High", "preconditions": ["Service is available."], "test_data": [{"amount": 10}], "steps": [{"action": "Submit request", "expected_result": "Accepted status appears."}], "expected_result": "Accepted status appears.", "related_requirement_keys": ["REQ-001"], "related_acceptance_keys": ["AC-001"], "related_scenario_keys": ["TS-001"]}]},
            "QA Reviewer": {"test_case_reviews": [], "review_findings": [], "duplicate_test_cases": [], "uncovered_acceptance_criteria": [], "recommendations": [], "review_summary": "Reviewed."},
            "API & Integration Tester": {"api_contract_checks": [{"title": "Status contract", "description": "Verify response status mapping.", "related_acceptance_keys": ["AC-001", "AC-999"]}], "integration_scenarios": [], "error_path_checks": ["Reject a timeout."], "contract_questions": []},
            "QA Lead & Coverage Auditor": {"qa_lead_summary": "Payment response coverage reviewed.", "coverage_audit": {"covered_acceptance_criteria": ["AC-001"], "uncovered_acceptance_criteria": [], "traceability_gaps": [], "risk_level": "Low"}, "final_qa_recommendations": []},
        }

        calls = []
        def fake_generate(agent_name, task, context):
            calls.append(agent_name)
            return GeminiAgentResponse(
                content=outputs.get(agent_name, {}),
                usage={"agent": agent_name, "model": "mock-model", "prompt_tokens": 7, "output_tokens": 3, "thought_tokens": None, "total_tokens": 10},
            )

        with patch("app.services.structured_workflow.is_gemini_configured", return_value=True), patch(
            "app.services.structured_workflow.generate_agent_output", side_effect=fake_generate
        ):
            response = self.client.post(
                "/api/analyze",
                headers={"X-Request-ID": "test-ten-agent-007"},
                json={"title": "Payment service integration", "story": "As a buyer, I want the API to integrate with the payment service, so I can pay securely.", "language": "en"},
            )

        self.assertEqual(response.status_code, 201)
        result = response.json()["results"]
        self.assertEqual(result["specialist_selection"], ["api_integration_tester"])
        self.assertIn("api_integration_tester", result["specialist_outputs"])
        self.assertEqual(result["specialist_outputs"]["api_integration_tester"]["api_contract_checks"][0]["related_acceptance_keys"], ["AC-001"])
        self.assertEqual(result["qa_lead_summary"], "Payment response coverage reviewed.")
        self.assertEqual(result["coverage_audit"]["covered_acceptance_criteria"], ["AC-001"])
        self.assertEqual(len(calls), 6)  # Four core calls, one relevant specialist, final Alex audit.
        self.assertEqual(result["usage"]["request_count"], 6)
        agents = {agent["id"]: agent for agent in self.client.get("/api/agents").json()}
        self.assertEqual(agents["api_integration_tester"]["status"], "Completed")
        self.assertEqual(agents["test_data_specialist"]["status"], "Skipped")
        self.assertFalse(agents["test_data_specialist"]["generated_outputs"])
        stored = self.client.get(f"/api/analyses/{response.json()['id']}").json()
        self.assertEqual(stored["results"]["specialist_outputs"]["api_integration_tester"]["api_contract_checks"][0]["related_acceptance_keys"], ["AC-001"])

    def test_completed_analysis_saves_and_replay_does_not_duplicate(self) -> None:
        with patch("app.main.run_workflow", return_value=("gemini", dict(RESULTS))) as workflow:
            first = self._submit("test-success-001")
            replay = self._submit("test-success-001")

        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.headers["x-request-id"], "test-success-001")
        self.assertEqual(first.json()["source"], "gemini")
        self.assertEqual(first.json()["results"]["usage"]["request_count"], 4)
        self.assertEqual(replay.status_code, 200)
        self.assertEqual(replay.json()["id"], first.json()["id"])
        self.assertEqual(len(self.client.get("/api/analyses").json()), 1)
        self.assertEqual(workflow.call_count, 1)

    def test_core_and_conditional_agents_execute_through_http_and_persist(self) -> None:
        outputs = {
            "Business Analyst": {
                "summary": "Story summary",
                "business_requirements": [{"title": "Record attendance", "description": "Capture shift punches."}],
                "business_rules": [{"title": "Calculate hours", "description": "Calculate payable shift time."}],
                "business_objectives": [],
                "assumptions": [],
                "missing_information": [],
            },
            "Requirements Analyst": {
                "validated_requirements": [{"title": "Save punches", "description": "Store employee start and end punches."}],
                "acceptance_criteria": [{"title": "Hours visible", "description": "Show calculated hours."}],
                "ambiguities": [],
                "contradictions": [],
                "requirement_gaps": [],
            },
            "QA Engineer": {
                "test_scenarios": [{"title": "Valid shift", "description": "Record valid start and end punches.", "scenario_type": "Positive", "related_requirement_keys": ["REQ-001"], "related_acceptance_keys": ["AC-001"]}],
                "test_cases": [{"title": "Calculate a valid shift", "description": "Verify paid hours.", "test_type": "Functional", "priority": "High", "preconditions": ["Employee has a shift."], "test_data": [{"clock_in": "09:00", "clock_out": "17:00"}], "steps": [{"action": "Enter start and end punches", "expected_result": "Punches are recorded."}], "expected_result": "Eight payable hours are calculated.", "related_requirement_keys": ["REQ-001"], "related_acceptance_keys": ["AC-001"], "related_scenario_keys": ["TS-001"], "execution_status": "Passed", "actual_result": "Untrusted AI field"}],
            },
            "QA Reviewer": {
                "test_case_reviews": [{"test_case_key": "TC-0001", "quality_status": "Reviewed", "findings": []}],
                "review_findings": [{"title": "No critical gaps", "description": "The case has steps and expected results."}],
                "duplicate_test_cases": [],
                "uncovered_acceptance_criteria": [],
                "recommendations": [],
                "review_summary": "Reviewed",
            },
        }
        def fake_generate(agent_name, task, context):
            if agent_name not in outputs:
                # Conditional specialists and the final QA lead have separate prompts.
                return GeminiAgentResponse(
                    content={"qa_lead_summary": "Coverage reviewed."} if agent_name == "QA Lead & Coverage Auditor" else {},
                    usage={"agent": agent_name, "model": "mock-model", "prompt_tokens": 5, "output_tokens": 3, "thought_tokens": None, "total_tokens": 8},
                )
            return GeminiAgentResponse(
                content=outputs[agent_name],
                usage={
                    "agent": agent_name,
                    "model": "mock-model",
                    "prompt_tokens": 5,
                    "output_tokens": 3,
                    "thought_tokens": None,
                    "total_tokens": 8,
                },
            )

        with patch("app.services.structured_workflow.is_gemini_configured", return_value=True), patch(
            "app.services.structured_workflow.generate_agent_output", side_effect=fake_generate
        ) as generate:
            response = self._submit("test-four-agents-005")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["source"], "gemini")
        self.assertEqual(response.json()["results"]["completed_agents"], ["Ahmed (Business Analyst)", "Nora (Requirements Analyst)", "Adam (QA Engineer)", "Sara (QA Reviewer)", "Daniel (Test Data Specialist)", "Alex (QA Lead & Coverage Auditor)"])
        self.assertEqual(response.json()["results"]["specialist_selection"], ["test_data_specialist"])
        self.assertEqual(response.json()["results"]["usage"]["request_count"], 6)
        self.assertEqual(response.json()["results"]["usage"]["total_tokens"], 48)
        self.assertEqual(response.json()["results"]["test_cases"][0]["execution_status"], "Not Run")
        self.assertEqual(response.json()["persisted_artifacts"]["test_cases"], 1)
        self.assertEqual(generate.call_count, 6)
        stored = self.client.get("/api/analyses").json()
        self.assertEqual(len(stored), 1)
        self.assertEqual(stored[0]["results"]["review_summary"], "Reviewed")
        stored_cases = self.client.get("/api/test-cases", params={"analysis_id": stored[0]["id"]}).json()
        self.assertEqual(stored_cases["total"], 1)
        self.assertEqual(stored_cases["items"][0]["execution_status"], "Not Run")
        table_view = self.client.get("/api/test-cases", params={"analysis_id": stored[0]["id"], "limit": 10}).json()
        kanban_view = self.client.get("/api/test-cases", params={"analysis_id": stored[0]["id"], "status": "Not Run", "sort_by": "priority", "order": "asc"}).json()
        self.assertEqual([item["id"] for item in table_view["items"]], [item["id"] for item in kanban_view["items"]])
        self.assertEqual(table_view["total"], kanban_view["total"])

    def test_partial_agent_failure_is_saved_and_replay_is_deduplicated(self) -> None:
        outputs = {
            "Business Analyst": {"summary": "Partial story summary", "business_requirements": [{"title": "Preserved requirement", "description": "Completed Business Analyst output"}], "business_rules": [], "business_objectives": [], "assumptions": [], "missing_information": []},
            "Requirements Analyst": {"validated_requirements": [{"title": "Validated", "description": "Requirement available."}], "acceptance_criteria": [], "ambiguities": [], "contradictions": [], "requirement_gaps": []},
        }
        def fail_on_qa(agent_name, task, context):
            if agent_name == "QA Engineer":
                raise GeminiIntegrationError(
                    "unavailable",
                    "Gemini is temporarily unavailable.",
                    provider_code=503,
                    provider_status="UNAVAILABLE",
                )
            return GeminiAgentResponse(
                content=outputs[agent_name],
                usage={"agent": agent_name, "model": "mock-model", "prompt_tokens": 5, "output_tokens": 3, "thought_tokens": None, "total_tokens": 8},
            )

        with patch("app.services.structured_workflow.is_gemini_configured", return_value=True), patch(
            "app.services.structured_workflow.generate_agent_output", side_effect=fail_on_qa
        ) as workflow:
            headers = {"X-Request-ID": "test-partial-002"}
            body = {"title": "Partial test", "story": STORY, "language": "en"}
            first = self.client.post("/api/analyze", headers=headers, json=body)
            replay = self.client.post("/api/analyze", headers=headers, json=body)

        self.assertEqual(first.status_code, 503)
        self.assertEqual(first.json()["partial_result"]["results"]["summary"], "Partial story summary")
        self.assertEqual(first.json()["partial_result"]["results"]["usage"]["request_count"], 2)
        self.assertEqual(first.json()["partial_result"]["results"]["completed_agents"], ["Ahmed (Business Analyst)", "Nora (Requirements Analyst)"])
        self.assertEqual(replay.status_code, 409)
        self.assertEqual(replay.json()["analysis_id"], first.json()["analysis_id"])
        self.assertEqual(len(self.client.get("/api/analyses").json()), 1)
        self.assertEqual(workflow.call_count, 3)

    def test_database_failure_returns_completed_output_and_safe_log(self) -> None:
        private_story_marker = "PRIVATE_STORY_MARKER_91"
        body = {"title": "Private test", "story": f"{STORY} {private_story_marker}", "language": "en"}
        with self.assertLogs("app.analysis", level="ERROR") as captured:
            with patch("app.main.run_workflow", return_value=("gemini", dict(RESULTS))), patch(
                "app.main.save_analysis",
                side_effect=sqlite3.OperationalError(
                    "simulated local persistence failure API_KEY=FAKE_SECRET_MARKER"
                ),
            ):
                response = self.client.post(
                    "/api/analyze",
                    headers={"X-Request-ID": "test-persist-003"},
                    json=body,
                )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["analysis_result"]["results"]["summary"], "Mock Gemini summary")
        self.assertEqual(response.json()["request_id"], "test-persist-003")
        self.assertNotIn(private_story_marker, "\n".join(captured.output))
        self.assertNotIn("simulated local persistence failure", "\n".join(captured.output))
        self.assertNotIn("FAKE_SECRET_MARKER", "\n".join(captured.output))

    def test_validation_error_also_returns_request_id(self) -> None:
        response = self.client.post(
            "/api/analyze",
            headers={"X-Request-ID": "test-validation-004"},
            json={"title": "x", "story": "short"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.headers["x-request-id"], "test-validation-004")

    def test_legacy_database_schema_migrates_request_id(self) -> None:
        legacy_path = Path(self.temp_dir.name) / "legacy.sqlite3"
        connection = sqlite3.connect(legacy_path)
        try:
            connection.execute(
                """CREATE TABLE analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    story TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    source TEXT NOT NULL CHECK (source IN ('demo', 'gemini')),
                    results_json TEXT NOT NULL
                )"""
            )
            connection.commit()
        finally:
            connection.close()
        database.DATABASE_PATH = legacy_path
        database.initialize_database()
        first = database.save_analysis("Legacy", STORY, "gemini", dict(RESULTS), "legacy-request")
        duplicate = database.save_analysis("Ignored duplicate", STORY, "gemini", dict(RESULTS), "legacy-request")
        self.assertEqual(first["id"], duplicate["id"])
        self.assertEqual(len(database.list_analyses()), 1)

    def test_human_execution_approval_defect_and_quality_routes(self) -> None:
        outputs = {
            "Business Analyst": {
                "business_requirements": [{"title": "Record shift", "description": "Capture attendance."}],
                "business_rules": [], "business_objectives": [], "assumptions": [], "missing_information": [],
            },
            "Requirements Analyst": {
                "validated_requirements": [{"title": "Store punches", "description": "Save punches."}],
                "acceptance_criteria": [{"title": "Hours calculated", "description": "Compute shift hours."}],
                "ambiguities": [], "contradictions": [], "requirement_gaps": [],
            },
            "QA Engineer": {
                "test_scenarios": [{"title": "Normal shift", "description": "Record regular punches.", "scenario_type": "Positive", "related_requirement_keys": ["REQ-001"], "related_acceptance_keys": ["AC-001"]}],
                "test_cases": [{"title": "Calculate regular shift", "description": "Validate hours.", "test_type": "Functional", "priority": "High", "preconditions": ["Employee has a shift."], "test_data": [{"clock_in": "09:00", "clock_out": "17:00"}], "steps": [{"action": "Enter punches", "expected_result": "Punches saved."}], "expected_result": "Eight payable hours calculated.", "related_requirement_keys": ["REQ-001"], "related_acceptance_keys": ["AC-001"], "related_scenario_keys": ["TS-001"], "execution_status": "Passed", "actual_result": "AI cannot set this."}],
            },
            "QA Reviewer": {
                "test_case_reviews": [], "review_findings": [], "duplicate_test_cases": [],
                "uncovered_acceptance_criteria": [], "recommendations": [], "review_summary": "Reviewed.",
            },
        }

        def fake_generate(agent_name, task, context):
            if agent_name not in outputs:
                return GeminiAgentResponse(
                    content={"qa_lead_summary": "Coverage reviewed."} if agent_name == "QA Lead & Coverage Auditor" else {},
                    usage={"agent": agent_name, "model": "mock-model", "prompt_tokens": 4, "output_tokens": 2, "thought_tokens": None, "total_tokens": 6},
                )
            return GeminiAgentResponse(
                content=outputs[agent_name],
                usage={"agent": agent_name, "model": "mock-model", "prompt_tokens": 4, "output_tokens": 2, "thought_tokens": None, "total_tokens": 6},
            )

        with patch("app.services.structured_workflow.is_gemini_configured", return_value=True), patch(
            "app.services.structured_workflow.generate_agent_output", side_effect=fake_generate
        ):
            generated = self._submit("test-human-control-006")
        self.assertEqual(generated.status_code, 201)
        test_case = self.client.get("/api/test-cases", params={"analysis_id": generated.json()["id"]}).json()["items"][0]
        case_id = test_case["id"]
        self.assertEqual(test_case["execution_status"], "Not Run")
        self.assertEqual(test_case["actual_result"], "")
        self.assertEqual(test_case["approval_status"], "Pending")
        self.assertEqual(self.client.get("/api/qa/metrics", params={"analysis_id": generated.json()["id"]}).json()["acceptance_criteria_coverage_percent"], 100.0)
        self.assertEqual(self.client.post(f"/api/test-cases/{case_id}/execution", json={"status": "Passed", "tester": "QA"}).status_code, 422)
        self.assertEqual(self.client.post(f"/api/test-cases/{case_id}/review", json={"action": "Rejected", "reviewer": "QA"}).status_code, 422)
        self.assertEqual(self.client.post(f"/api/test-cases/{case_id}/review", json={"action": "Approved Live", "reviewer": "QA"}).status_code, 422)
        stage = self.client.post(f"/api/test-cases/{case_id}/review", json={"action": "Approved for Stage", "reviewer": "QA"})
        self.assertEqual(stage.status_code, 200)
        live = self.client.post(f"/api/test-cases/{case_id}/review", json={"action": "Approved Live", "reviewer": "QA"})
        self.assertEqual(live.json()["test_case"]["approval_status"], "Approved Live")
        defect_body = {"title": "Hours mismatch", "actual_result": "Incorrect hours", "created_by": "QA"}
        self.assertEqual(self.client.post(f"/api/test-cases/{case_id}/defects", json=defect_body).status_code, 422)
        failed = self.client.post(f"/api/test-cases/{case_id}/execution", json={"status": "Failed", "tester": "QA", "actual_result": "Seven hours shown instead of eight."})
        self.assertEqual(failed.status_code, 200)
        defect = self.client.post(f"/api/test-cases/{case_id}/defects", json=defect_body)
        self.assertEqual(defect.status_code, 201)
        self.assertEqual(defect.json()["defect"]["status"], "Open")
        self.assertEqual(self.client.get("/api/activities").status_code, 200)
        self.assertEqual(self.client.get("/api/reports/summary").json()["qa"]["test_case_total"], 1)


if __name__ == "__main__":
    unittest.main()
