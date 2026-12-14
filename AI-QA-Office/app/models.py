from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class AnalysisRequest(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    story: str = Field(min_length=20, max_length=12000)
    language: Literal["en", "ar"] = "en"

    @field_validator("title", "story")
    @classmethod
    def trim_text(cls, value: str) -> str:
        return value.strip()


class AnalysisRecord(BaseModel):
    id: int
    title: str
    story: str
    created_at: datetime
    source: Literal["demo", "gemini"]
    results: dict


class TestExecutionRequest(BaseModel):
    status: Literal["Not Run", "In Progress", "Passed", "Failed", "Blocked", "Retest", "N/A"]
    tester: str = Field(min_length=1, max_length=120)
    actual_result: str = Field(default="", max_length=12000)
    evidence: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    linked_defects: list[int] = Field(default_factory=list, max_length=100)


class TestCaseUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=12000)
    test_type: str | None = Field(default=None, max_length=80)
    priority: Literal["Critical", "High", "Medium", "Low"] | None = None
    preconditions: list[str] | None = Field(default=None, max_length=100)
    test_data: list[dict[str, Any]] | None = Field(default=None, max_length=200)
    steps: list[dict[str, Any]] | None = Field(default=None, max_length=200)
    expected_result: str | None = Field(default=None, max_length=12000)
    related_requirement_keys: list[str] | None = Field(default=None, max_length=100)
    related_acceptance_keys: list[str] | None = Field(default=None, max_length=100)
    related_scenario_keys: list[str] | None = Field(default=None, max_length=100)


class TestCaseReviewRequest(BaseModel):
    action: Literal["Approved", "Changes Requested", "Rejected", "Approved for Stage", "Approved Live"]
    reviewer: str = Field(min_length=1, max_length=120)
    reason: str = Field(default="", max_length=4000)


class DefectCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=300)
    description: str = Field(default="", max_length=12000)
    failed_step: str = Field(default="", max_length=4000)
    expected_result: str = Field(default="", max_length=12000)
    actual_result: str = Field(min_length=1, max_length=12000)
    evidence: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    severity: Literal["Critical", "High", "Medium", "Low"] = "Medium"
    priority: Literal["Critical", "High", "Medium", "Low"] = "Medium"
    created_by: str = Field(min_length=1, max_length=120)


class DefectStatusUpdateRequest(BaseModel):
    status: Literal["Open", "In Progress", "Fixed", "Closed", "Reopened"]
