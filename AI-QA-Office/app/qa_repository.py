"""Additive QA artifact storage layered over the existing analyses table."""

import json
from datetime import UTC, datetime
from typing import Any

from app import database


EXECUTION_STATUSES = (
    "Not Run",
    "In Progress",
    "Passed",
    "Failed",
    "Blocked",
    "Retest",
    "N/A",
)
APPROVAL_STATUSES = (
    "Pending",
    "Approved",
    "Changes Requested",
    "Rejected",
    "Approved for Stage",
    "Approved Live",
)
ARTIFACT_TYPES = (
    "business_requirement",
    "business_rule",
    "business_objective",
    "assumption",
    "validated_requirement",
    "acceptance_criterion",
    "ambiguity",
    "contradiction",
    "requirement_gap",
    "test_scenario",
    "review_finding",
    "recommendation",
)


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _loads(value: str | None, fallback: Any) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback


def initialize_schema() -> None:
    """Create new tables and backfill source-story shells without editing analyses."""
    with database._connection() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS user_stories (
                story_id INTEGER PRIMARY KEY,
                analysis_id INTEGER NOT NULL UNIQUE,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                source_type TEXT NOT NULL DEFAULT 'manual',
                source_ref TEXT,
                source_revision TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE RESTRICT
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS qa_artifacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_id INTEGER NOT NULL,
                artifact_type TEXT NOT NULL,
                artifact_key TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                payload_json TEXT NOT NULL DEFAULT '{}',
                source_agent TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE (analysis_id, artifact_type, artifact_key),
                FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE RESTRICT
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS test_cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_id INTEGER NOT NULL,
                test_case_key TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                test_type TEXT NOT NULL DEFAULT 'Functional',
                priority TEXT NOT NULL DEFAULT 'Medium',
                preconditions_json TEXT NOT NULL DEFAULT '[]',
                test_data_json TEXT NOT NULL DEFAULT '[]',
                steps_json TEXT NOT NULL DEFAULT '[]',
                expected_result TEXT NOT NULL DEFAULT '',
                related_requirement_keys_json TEXT NOT NULL DEFAULT '[]',
                related_acceptance_keys_json TEXT NOT NULL DEFAULT '[]',
                related_scenario_keys_json TEXT NOT NULL DEFAULT '[]',
                execution_status TEXT NOT NULL DEFAULT 'Not Run'
                    CHECK (execution_status IN ('Not Run','In Progress','Passed','Failed','Blocked','Retest','N/A')),
                actual_result TEXT NOT NULL DEFAULT '',
                tester TEXT NOT NULL DEFAULT '',
                evidence_json TEXT NOT NULL DEFAULT '[]',
                linked_defects_json TEXT NOT NULL DEFAULT '[]',
                ai_review_status TEXT NOT NULL DEFAULT 'Pending',
                approval_status TEXT NOT NULL DEFAULT 'Pending'
                    CHECK (approval_status IN ('Pending','Approved','Changes Requested','Rejected','Approved for Stage','Approved Live')),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE (analysis_id, test_case_key),
                FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE RESTRICT
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS test_case_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_case_id INTEGER NOT NULL,
                action TEXT NOT NULL CHECK (action IN ('Approved','Changes Requested','Rejected','Approved for Stage','Approved Live')),
                reviewer TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE RESTRICT
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS test_case_execution_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_case_id INTEGER NOT NULL,
                prior_status TEXT NOT NULL,
                new_status TEXT NOT NULL CHECK (new_status IN ('Not Run','In Progress','Passed','Failed','Blocked','Retest','N/A')),
                actual_result TEXT NOT NULL DEFAULT '',
                tester TEXT NOT NULL,
                evidence_json TEXT NOT NULL DEFAULT '[]',
                linked_defects_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE RESTRICT
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS defects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_id INTEGER NOT NULL,
                test_case_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                failed_step TEXT NOT NULL DEFAULT '',
                expected_result TEXT NOT NULL DEFAULT '',
                actual_result TEXT NOT NULL DEFAULT '',
                evidence_json TEXT NOT NULL DEFAULT '[]',
                severity TEXT NOT NULL DEFAULT 'Medium',
                priority TEXT NOT NULL DEFAULT 'Medium',
                status TEXT NOT NULL DEFAULT 'Open',
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE RESTRICT,
                FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE RESTRICT
            )"""
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_qa_artifacts_analysis ON qa_artifacts (analysis_id, artifact_type)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_test_cases_analysis_status ON test_cases (analysis_id, execution_status)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_test_cases_priority ON test_cases (priority)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_defects_status ON defects (status, priority)"
        )
        now = _now()
        connection.execute(
            """INSERT OR IGNORE INTO user_stories
               (story_id, analysis_id, title, description, source_type, created_at, updated_at)
               SELECT id, id, title, story, 'legacy', created_at, ? FROM analyses""",
            (now,),
        )


def ensure_story_for_analysis(analysis: dict, source_type: str = "manual") -> dict:
    now = _now()
    with database._connection() as connection:
        connection.execute(
            """INSERT OR IGNORE INTO user_stories
               (story_id, analysis_id, title, description, source_type, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                analysis["id"],
                analysis["id"],
                analysis["title"],
                analysis["story"],
                source_type,
                analysis["created_at"],
                now,
            ),
        )
        row = connection.execute(
            "SELECT * FROM user_stories WHERE analysis_id = ?",
            (analysis["id"],),
        ).fetchone()
    return dict(row)


def _artifact_rows(analysis_id: int, artifacts: list[dict], agent: str) -> int:
    inserted = 0
    now = _now()
    for artifact in artifacts:
        artifact_type = artifact.get("type")
        artifact_key = str(artifact.get("artifact_key", "")).strip()
        if artifact_type not in ARTIFACT_TYPES or not artifact_key:
            continue
        with database._connection() as connection:
            result = connection.execute(
                """INSERT OR IGNORE INTO qa_artifacts
                   (analysis_id, artifact_type, artifact_key, title, description, payload_json,
                    source_agent, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    analysis_id,
                    artifact_type,
                    artifact_key,
                    str(artifact.get("title", artifact_key)),
                    str(artifact.get("description", "")),
                    _json(artifact.get("payload", {})),
                    agent,
                    now,
                    now,
                ),
            )
            inserted += max(result.rowcount, 0)
    return inserted


def persist_generated_artifacts(analysis_id: int, bundle: dict) -> dict:
    """Idempotently save generated child artifacts; test execution defaults are server-owned."""
    counts = {"artifacts": 0, "test_cases": 0}
    agents_by_type = {
        "business_requirement": "Business Analyst",
        "business_rule": "Business Analyst",
        "business_objective": "Business Analyst",
        "assumption": "Business Analyst",
        "validated_requirement": "Requirements Analyst",
        "acceptance_criterion": "Requirements Analyst",
        "ambiguity": "Requirements Analyst",
        "contradiction": "Requirements Analyst",
        "requirement_gap": "Requirements Analyst",
        "test_scenario": "QA Engineer",
        "review_finding": "QA Reviewer",
        "recommendation": "QA Reviewer",
    }
    for kind in ARTIFACT_TYPES:
        items = bundle.get(kind, [])
        counts["artifacts"] += _artifact_rows(
            analysis_id,
            [{**item, "type": kind} for item in items if isinstance(item, dict)],
            agents_by_type[kind],
        )

    now = _now()
    for test_case in bundle.get("test_cases", []):
        if not isinstance(test_case, dict):
            continue
        key = str(test_case.get("test_case_key", "")).strip()
        title = str(test_case.get("title", "")).strip()
        if not key or not title:
            continue
        with database._connection() as connection:
            cursor = connection.execute(
                """INSERT OR IGNORE INTO test_cases
                   (analysis_id, test_case_key, title, description, test_type, priority,
                    preconditions_json, test_data_json, steps_json, expected_result,
                    related_requirement_keys_json, related_acceptance_keys_json,
                    related_scenario_keys_json, execution_status, actual_result, tester,
                    evidence_json, linked_defects_json, ai_review_status, approval_status,
                    created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Not Run', '', '', '[]', '[]', ?, 'Pending', ?, ?)""",
                (
                    analysis_id,
                    key,
                    title,
                    str(test_case.get("description", "")),
                    str(test_case.get("test_type", "Functional")),
                    str(test_case.get("priority", "Medium")),
                    _json(test_case.get("preconditions", [])),
                    _json(test_case.get("test_data", [])),
                    _json(test_case.get("steps", [])),
                    str(test_case.get("expected_result", "")),
                    _json(test_case.get("related_requirement_keys", [])),
                    _json(test_case.get("related_acceptance_keys", [])),
                    _json(test_case.get("related_scenario_keys", [])),
                    str(test_case.get("ai_review_status", "Pending")),
                    now,
                    now,
                ),
            )
            counts["test_cases"] += max(cursor.rowcount, 0)
    return counts


def _test_case_from_row(row) -> dict:
    record = dict(row)
    for column, key in (
        ("preconditions_json", "preconditions"),
        ("test_data_json", "test_data"),
        ("steps_json", "steps"),
        ("related_requirement_keys_json", "related_requirement_keys"),
        ("related_acceptance_keys_json", "related_acceptance_keys"),
        ("related_scenario_keys_json", "related_scenario_keys"),
        ("evidence_json", "evidence"),
        ("linked_defects_json", "linked_defects"),
    ):
        record[key] = _loads(record.pop(column), [])
    return record


def list_test_cases(
    *,
    analysis_id: int | None = None,
    status: str | None = None,
    approval_status: str | None = None,
    priority: str | None = None,
    test_type: str | None = None,
    search: str | None = None,
    offset: int = 0,
    limit: int = 50,
    sort_by: str = "updated_at",
    descending: bool = True,
) -> list[dict]:
    conditions: list[str] = []
    params: list[Any] = []
    for column, value in (("analysis_id", analysis_id), ("execution_status", status), ("approval_status", approval_status), ("priority", priority), ("test_type", test_type)):
        if value:
            conditions.append(f"{column} = ?")
            params.append(value)
    if search:
        conditions.append("(title LIKE ? OR description LIKE ? OR test_case_key LIKE ?)")
        term = f"%{search}%"
        params.extend((term, term, term))
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sort_columns = {
        "id": "id",
        "test_case_key": "test_case_key",
        "title": "title",
        "test_type": "test_type",
        "priority": "priority",
        "execution_status": "execution_status",
        "approval_status": "approval_status",
        "created_at": "created_at",
        "updated_at": "updated_at",
    }
    order_column = sort_columns.get(sort_by, "updated_at")
    order_direction = "DESC" if descending else "ASC"
    params.extend((max(1, min(limit, 200)), max(0, min(offset, 1000000))))
    with database._connection() as connection:
        rows = connection.execute(
            f"SELECT * FROM test_cases {where} ORDER BY {order_column} {order_direction}, id DESC LIMIT ? OFFSET ?",
            params,
        ).fetchall()
    return [_test_case_from_row(row) for row in rows]


def count_test_cases(
    *,
    analysis_id: int | None = None,
    status: str | None = None,
    approval_status: str | None = None,
    priority: str | None = None,
    test_type: str | None = None,
    search: str | None = None,
) -> int:
    conditions: list[str] = []
    params: list[Any] = []
    for column, value in (("analysis_id", analysis_id), ("execution_status", status), ("approval_status", approval_status), ("priority", priority), ("test_type", test_type)):
        if value:
            conditions.append(f"{column} = ?")
            params.append(value)
    if search:
        conditions.append("(title LIKE ? OR description LIKE ? OR test_case_key LIKE ?)")
        term = f"%{search}%"
        params.extend((term, term, term))
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    with database._connection() as connection:
        return int(connection.execute(f"SELECT COUNT(*) FROM test_cases {where}", params).fetchone()[0])


def get_test_case(test_case_id: int) -> dict | None:
    with database._connection() as connection:
        row = connection.execute("SELECT * FROM test_cases WHERE id = ?", (test_case_id,)).fetchone()
    return _test_case_from_row(row) if row is not None else None


def update_test_case_execution(
    test_case_id: int,
    *,
    status: str,
    actual_result: str,
    tester: str,
    evidence: list[dict],
    linked_defects: list[int],
) -> dict | None:
    if status not in EXECUTION_STATUSES:
        raise ValueError("Unsupported execution status")
    now = _now()
    with database._connection() as connection:
        current = connection.execute("SELECT execution_status FROM test_cases WHERE id = ?", (test_case_id,)).fetchone()
        if current is None:
            return None
        for defect_id in linked_defects:
            linked = connection.execute(
                "SELECT test_case_id FROM defects WHERE id = ?",
                (defect_id,),
            ).fetchone()
            if linked is None or linked["test_case_id"] != test_case_id:
                raise ValueError("Linked defects must belong to this Test Case")
        connection.execute(
            """UPDATE test_cases SET execution_status = ?, actual_result = ?, tester = ?,
               evidence_json = ?, linked_defects_json = ?, updated_at = ? WHERE id = ?""",
            (status, actual_result, tester, _json(evidence), _json(linked_defects), now, test_case_id),
        )
        connection.execute(
            """INSERT INTO test_case_execution_history
               (test_case_id, prior_status, new_status, actual_result, tester, evidence_json,
                linked_defects_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (test_case_id, current["execution_status"], status, actual_result, tester, _json(evidence), _json(linked_defects), now),
        )
    return get_test_case(test_case_id)


def update_test_case_definition(test_case_id: int, updates: dict) -> dict | None:
    allowed = {
        "title": ("title", str),
        "description": ("description", str),
        "test_type": ("test_type", str),
        "priority": ("priority", str),
        "preconditions": ("preconditions_json", _json),
        "test_data": ("test_data_json", _json),
        "steps": ("steps_json", _json),
        "expected_result": ("expected_result", str),
        "related_requirement_keys": ("related_requirement_keys_json", _json),
        "related_acceptance_keys": ("related_acceptance_keys_json", _json),
        "related_scenario_keys": ("related_scenario_keys_json", _json),
    }
    assignments = []
    values = []
    for key, value in updates.items():
        if key not in allowed:
            continue
        column, converter = allowed[key]
        assignments.append(f"{column} = ?")
        values.append(converter(value))
    if not assignments:
        return get_test_case(test_case_id)
    assignments.append("updated_at = ?")
    values.extend((_now(), test_case_id))
    with database._connection() as connection:
        connection.execute(f"UPDATE test_cases SET {', '.join(assignments)} WHERE id = ?", values)
    return get_test_case(test_case_id)


def review_test_case(
    test_case_id: int,
    *,
    action: str,
    reviewer: str,
    reason: str = "",
) -> dict | None:
    if action not in APPROVAL_STATUSES[1:]:
        raise ValueError("Unsupported review action")
    if action in ("Changes Requested", "Rejected") and not reason.strip():
        raise ValueError("A reason is required for this review action")
    now = _now()
    with database._connection() as connection:
        current = connection.execute("SELECT approval_status FROM test_cases WHERE id = ?", (test_case_id,)).fetchone()
        if current is None:
            return None
        if action == "Approved Live" and current["approval_status"] != "Approved for Stage":
            raise ValueError("Approve for Stage before approving Live")
        connection.execute(
            "UPDATE test_cases SET approval_status = ?, updated_at = ? WHERE id = ?",
            (action, now, test_case_id),
        )
        connection.execute(
            "INSERT INTO test_case_reviews (test_case_id, action, reviewer, reason, created_at) VALUES (?, ?, ?, ?, ?)",
            (test_case_id, action, reviewer, reason.strip(), now),
        )
    return get_test_case(test_case_id)


def create_defect(
    *,
    analysis_id: int,
    test_case_id: int,
    title: str,
    description: str,
    failed_step: str,
    expected_result: str,
    actual_result: str,
    evidence: list[dict],
    severity: str,
    priority: str,
    created_by: str,
) -> dict:
    now = _now()
    with database._connection() as connection:
        case = connection.execute(
            "SELECT analysis_id, execution_status FROM test_cases WHERE id = ?",
            (test_case_id,),
        ).fetchone()
        if case is None or case["analysis_id"] != analysis_id:
            raise ValueError("Test case does not belong to this story")
        if case["execution_status"] != "Failed":
            raise ValueError("Defects can only be created from a human-recorded Failed test case")
        cursor = connection.execute(
            """INSERT INTO defects
               (analysis_id, test_case_id, title, description, failed_step, expected_result,
                actual_result, evidence_json, severity, priority, status, created_by, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Open', ?, ?, ?)""",
            (analysis_id, test_case_id, title, description, failed_step, expected_result, actual_result,
             _json(evidence), severity, priority, created_by, now, now),
        )
        defect_id = cursor.lastrowid
        current_links_row = connection.execute("SELECT linked_defects_json FROM test_cases WHERE id = ?", (test_case_id,)).fetchone()
        if current_links_row is not None:
            links = _loads(current_links_row["linked_defects_json"], [])
            if defect_id not in links:
                links.append(defect_id)
            connection.execute(
                "UPDATE test_cases SET linked_defects_json = ?, updated_at = ? WHERE id = ?",
                (_json(links), now, test_case_id),
            )
        row = connection.execute("SELECT * FROM defects WHERE id = ?", (defect_id,)).fetchone()
    result = dict(row)
    result["evidence"] = _loads(result.pop("evidence_json"), [])
    return result


def update_defect_status(defect_id: int, status: str) -> dict | None:
    allowed = {"Open", "In Progress", "Fixed", "Closed", "Reopened"}
    if status not in allowed:
        raise ValueError("Unsupported defect status")
    with database._connection() as connection:
        connection.execute(
            "UPDATE defects SET status = ?, updated_at = ? WHERE id = ?",
            (status, _now(), defect_id),
        )
        row = connection.execute("SELECT * FROM defects WHERE id = ?", (defect_id,)).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["evidence"] = _loads(result.pop("evidence_json"), [])
    return result


def qa_metrics(analysis_id: int | None = None) -> dict:
    case_filter = "WHERE analysis_id = ?" if analysis_id is not None else ""
    params = (analysis_id,) if analysis_id is not None else ()
    with database._connection() as connection:
        status_rows = connection.execute(
            f"SELECT execution_status, COUNT(*) AS count FROM test_cases {case_filter} GROUP BY execution_status",
            params,
        ).fetchall()
        totals = connection.execute(
            "SELECT COUNT(*) AS total, SUM(CASE WHEN expected_result = '' THEN 1 ELSE 0 END) AS missing_expected, "
            "SUM(CASE WHEN preconditions_json IN ('[]','null') THEN 1 ELSE 0 END) AS missing_preconditions, "
            "SUM(CASE WHEN test_data_json IN ('[]','null') THEN 1 ELSE 0 END) AS missing_test_data, "
            "SUM(CASE WHEN steps_json IN ('[]','null') THEN 1 ELSE 0 END) AS missing_steps "
            f"FROM test_cases {case_filter}",
            params,
        ).fetchone()
        artifact_filter = "WHERE analysis_id = ?" if analysis_id is not None else ""
        artifact_counts = {
            row["artifact_type"]: row["count"]
            for row in connection.execute(
                f"SELECT artifact_type, COUNT(*) AS count FROM qa_artifacts {artifact_filter} GROUP BY artifact_type",
                params,
            ).fetchall()
        }
        defects = connection.execute(
            f"SELECT status, COUNT(*) AS count FROM defects {artifact_filter.replace('analysis_id', 'analysis_id')} GROUP BY status",
            params,
        ).fetchall()
        case_rows = connection.execute(
            f"SELECT title, description, preconditions_json, test_data_json, steps_json, expected_result, "
            f"related_acceptance_keys_json, related_requirement_keys_json FROM test_cases {case_filter}",
            params,
        ).fetchall()
        acceptance_rows = connection.execute(
            f"SELECT artifact_key, title FROM qa_artifacts WHERE artifact_type = 'acceptance_criterion' "
            + ("AND analysis_id = ?" if analysis_id is not None else ""),
            params,
        ).fetchall()
        requirement_rows = connection.execute(
            f"SELECT artifact_key, title FROM qa_artifacts WHERE artifact_type = 'validated_requirement' "
            + ("AND analysis_id = ?" if analysis_id is not None else ""),
            params,
        ).fetchall()
    status_counts = {status: 0 for status in EXECUTION_STATUSES}
    status_counts.update({row["execution_status"]: row["count"] for row in status_rows})
    criteria_total = artifact_counts.get("acceptance_criterion", 0)
    covered_keys: set[str] = set()
    covered_requirement_keys: set[str] = set()
    complete_case_count = 0
    duplicates: dict[str, list[str]] = {}
    for row in case_rows:
        covered_keys.update(str(key) for key in _loads(row["related_acceptance_keys_json"], []))
        covered_requirement_keys.update(str(key) for key in _loads(row["related_requirement_keys_json"], []))
        complete_case_count += int(
            bool(row["description"].strip())
            and bool(_loads(row["preconditions_json"], []))
            and bool(_loads(row["test_data_json"], []))
            and bool(_loads(row["steps_json"], []))
            and bool(row["expected_result"].strip())
            and bool(_loads(row["related_acceptance_keys_json"], []))
        )
        normalized = "".join(character.lower() for character in row["title"] if character.isalnum())
        duplicates.setdefault(normalized, []).append(row["title"])
    covered = min(criteria_total, len(covered_keys))
    requirement_total = artifact_counts.get("validated_requirement", 0)
    duplicate_groups = [titles for titles in duplicates.values() if len(titles) > 1]
    uncovered_acceptance = [dict(row) for row in acceptance_rows if row["artifact_key"] not in covered_keys]
    uncovered_requirements = [dict(row) for row in requirement_rows if row["artifact_key"] not in covered_requirement_keys]
    scenario_counts = {"Positive": 0, "Negative": 0, "Boundary": 0, "Edge": 0, "Validation": 0, "Integration": 0}
    for artifact in list_artifacts_for_type("test_scenario", analysis_id):
        category = str(artifact["payload"].get("scenario_type", ""))
        if category in scenario_counts:
            scenario_counts[category] += 1
    return {
        "test_case_total": totals["total"] or 0,
        "execution_statuses": status_counts,
        "missing_expected_results": totals["missing_expected"] or 0,
        "missing_preconditions": totals["missing_preconditions"] or 0,
        "missing_test_data": totals["missing_test_data"] or 0,
        "missing_steps": totals["missing_steps"] or 0,
        "test_case_complete_count": complete_case_count,
        "test_case_completeness_percent": round(complete_case_count * 100 / totals["total"], 1) if totals["total"] else None,
        "acceptance_criteria_total": criteria_total,
        "acceptance_criteria_covered": covered,
        "acceptance_criteria_uncovered": max(criteria_total - covered, 0),
        "uncovered_acceptance_criteria": uncovered_acceptance,
        "acceptance_criteria_coverage_percent": round(covered * 100 / criteria_total, 1) if criteria_total else None,
        "requirements_total": requirement_total,
        "requirements_covered": min(requirement_total, len(covered_requirement_keys)),
        "requirements_uncovered": max(requirement_total - len(covered_requirement_keys), 0),
        "uncovered_requirements": uncovered_requirements,
        "requirements_coverage_percent": round(min(requirement_total, len(covered_requirement_keys)) * 100 / requirement_total, 1) if requirement_total else None,
        "artifact_counts": artifact_counts,
        "scenario_counts": scenario_counts,
        "duplicate_test_case_groups": duplicate_groups,
        "defect_statuses": {row["status"]: row["count"] for row in defects},
    }


def list_artifacts(analysis_id: int) -> list[dict]:
    with database._connection() as connection:
        rows = connection.execute(
            "SELECT * FROM qa_artifacts WHERE analysis_id = ? ORDER BY artifact_type, id",
            (analysis_id,),
        ).fetchall()
    artifacts = []
    for row in rows:
        item = dict(row)
        item["payload"] = _loads(item.pop("payload_json"), {})
        artifacts.append(item)
    return artifacts


def list_artifacts_for_type(artifact_type: str, analysis_id: int | None = None) -> list[dict]:
    conditions = ["artifact_type = ?"]
    values: list[Any] = [artifact_type]
    if analysis_id is not None:
        conditions.append("analysis_id = ?")
        values.append(analysis_id)
    with database._connection() as connection:
        rows = connection.execute(
            f"SELECT * FROM qa_artifacts WHERE {' AND '.join(conditions)} ORDER BY id",
            values,
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["payload"] = _loads(item.pop("payload_json"), {})
        result.append(item)
    return result


def list_reviews(test_case_id: int) -> list[dict]:
    with database._connection() as connection:
        rows = connection.execute(
            "SELECT id, test_case_id, action, reviewer, reason, created_at FROM test_case_reviews WHERE test_case_id = ? ORDER BY id",
            (test_case_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def list_execution_history(test_case_id: int) -> list[dict]:
    with database._connection() as connection:
        rows = connection.execute(
            """SELECT id, test_case_id, prior_status, new_status, actual_result, tester,
                      evidence_json, linked_defects_json, created_at
               FROM test_case_execution_history WHERE test_case_id = ? ORDER BY id""",
            (test_case_id,),
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["evidence"] = _loads(item.pop("evidence_json"), [])
        item["linked_defects"] = _loads(item.pop("linked_defects_json"), [])
        result.append(item)
    return result


def list_defects(*, analysis_id: int | None = None, status: str | None = None) -> list[dict]:
    conditions = []
    values: list[Any] = []
    if analysis_id is not None:
        conditions.append("analysis_id = ?")
        values.append(analysis_id)
    if status:
        conditions.append("status = ?")
        values.append(status)
    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    with database._connection() as connection:
        rows = connection.execute(f"SELECT * FROM defects {where} ORDER BY updated_at DESC, id DESC", values).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["evidence"] = _loads(item.pop("evidence_json"), [])
        result.append(item)
    return result


def activity_feed(limit: int = 50) -> list[dict]:
    with database._connection() as connection:
        rows = connection.execute(
            """SELECT * FROM (
                 SELECT created_at AS event_at, 'story' AS event_type, id AS record_id,
                        id AS analysis_id, title AS label, source AS detail
                 FROM analyses
                 UNION ALL
                 SELECT r.created_at, 'approval', r.id, c.analysis_id,
                        c.test_case_key || ' · ' || c.title, r.action || ' by ' || r.reviewer
                 FROM test_case_reviews r JOIN test_cases c ON c.id = r.test_case_id
                 UNION ALL
                 SELECT h.created_at, 'execution', h.id, c.analysis_id,
                        c.test_case_key || ' · ' || c.title, h.new_status || ' by ' || h.tester
                 FROM test_case_execution_history h JOIN test_cases c ON c.id = h.test_case_id
                 UNION ALL
                 SELECT d.created_at, 'defect', d.id, d.analysis_id,
                        d.title, d.status || ' · ' || d.priority
                 FROM defects d
               ) ORDER BY event_at DESC, record_id DESC LIMIT ?""",
            (max(1, min(limit, 200)),),
        ).fetchall()
    return [dict(row) for row in rows]
