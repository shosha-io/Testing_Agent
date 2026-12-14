const state = {
  view: "dashboard",
  agents: [],
  analyses: [],
  testCases: [],
  testCaseTotal: 0,
  defects: [],
  activities: [],
  selectedStory: null,
  selectedCase: null,
  pendingRequest: null,
  caseOffset: 0,
  caseLimit: 50,
  sortBy: "updated_at",
  sortOrder: "desc",
  mode: "table",
  selectedCases: new Set(),
  agentPoll: null,
  toastTimer: null,
  language: "en",
};
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const agentColor = { business_analyst: "mint", requirements_analyst: "coral", qa_engineer: "blue", qa_reviewer: "rose", test_data_specialist: "amber", api_integration_tester: "violet", ui_functional_tester: "pink", test_automation_engineer: "blue", defect_root_cause_analyst: "red", qa_lead: "green" };
const statusOrder = ["Not Run", "In Progress", "Passed", "Failed", "Blocked", "Retest", "N/A"];
const statusClass = (value) => String(value || "").toLowerCase().replace(/\s+/g, "-");

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[character]);
}

async function api(url, options = {}) {
  const response = await fetch(url, options);
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(payload.detail || `Request failed (${response.status})`);
    error.payload = payload;
    error.status = response.status;
    throw error;
  }
  return payload;
}

function toast(message, error = false) {
  const element = $("#toast");
  element.textContent = message;
  element.classList.toggle("error", error);
  element.classList.add("visible");
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => element.classList.remove("visible"), 3800);
}

function setView(name) {
  const target = $(`#view-${name}`);
  if (!target) return;
  state.view = name;
  $$(".view").forEach((view) => view.classList.toggle("active", view === target));
  $$(".nav-item").forEach((item) => item.classList.toggle("active", item.dataset.view === name));
  $("#breadcrumb").textContent = ({ dashboard: "Overview", office: "AI Office", stories: "User Stories", "test-management": "Test Management", quality: "QA Quality", approvals: "Approvals", defects: "Defects", reports: "Reports", activity: "Activity" })[name] || name;
  $("#sidebar").classList.remove("open");
  if (name === "test-management") loadTestCases();
  if (name === "quality") loadQuality();
  if (name === "approvals") loadApprovals();
  if (name === "defects") loadDefects();
  if (name === "reports") loadReports();
  if (name === "activity") loadActivities(true);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function requestId() {
  return globalThis.crypto?.randomUUID?.() || `story-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

async function loadAgents() {
  try {
    state.agents = await api("/api/agents");
    renderAgents();
  } catch (error) {
    toast(`Agent status unavailable: ${error.message}`, true);
  }
}

function renderWorkflowRail() {
  const rail = $("#workflow-rail");
  if (!rail) return;
  rail.innerHTML = state.agents.map(agent => `<div class="workflow-step ${statusClass(agent.status)}" title="${escapeHtml(agent.current_task || agent.status)}"><i></i><span>${escapeHtml(agent.name)} / ${escapeHtml(agent.role)}</span><small>${escapeHtml(agent.status)}</small></div>`).join("");
  const active = state.agents.find(agent => ["Working", "Failed"].includes(agent.status));
  const runState = active ? (active.status === "Failed" ? `${active.name} failed` : `${active.name} is working`) : state.agents.some(agent => agent.status === "Completed") ? "Latest run complete" : "Waiting for a story";
  $("#workflow-state").textContent = runState;
  $("#office-run-label").textContent = active ? "WORKFLOW IN PROGRESS" : "LIVE STATUS";
}

function renderAgents() {
  $("#agent-cards").innerHTML = state.agents.map(agent => `<article class="agent-row" data-agent-open="${escapeHtml(agent.id)}" tabindex="0"><span class="agent-avatar ${escapeHtml(agentColor[agent.id] || "mint")}">${escapeHtml(agent.initials)}</span><span class="agent-copy"><b>${escapeHtml(agent.name)} / ${escapeHtml(agent.role)}</b><small>${escapeHtml(agent.current_task || "Standing by")}</small></span><span class="status-pill ${escapeHtml(statusClass(agent.status))}"><i></i>${escapeHtml(agent.status)}</span></article>`).join("") || `<div class="empty-state">Agent status is not available.</div>`;
  const deskMarkup = agent => `<button type="button" class="station agent-station status-${escapeHtml(statusClass(agent.status))}" data-agent="${escapeHtml(agent.id)}" data-agent-open="${escapeHtml(agent.id)}" title="${escapeHtml(`${agent.name} / ${agent.role} / ${agent.status} / ${agent.current_task || "Standing by"}`)}" aria-label="${escapeHtml(`${agent.name}, ${agent.role}, ${agent.status}`)}"><span class="station-desk"><span class="screen screen-${escapeHtml(agentColor[agent.id] || "mint")}">${escapeHtml(agent.initials)}</span><span class="desk-keyboard"></span></span><span class="agent-figure"><i class="agent-hair"></i><i class="agent-shirt"></i></span><span class="station-name"><b>${escapeHtml(agent.name)}</b><small>${escapeHtml(agent.role)}</small></span><span class="station-indicator"></span><span class="station-live-status">${escapeHtml(agent.status)}</span></button>`;
  $$(".iso-floor").forEach(floor => {
    let grid = $(".office-agent-grid", floor);
    if (!grid) { grid = document.createElement("div"); grid.className = "office-agent-grid"; floor.prepend(grid); }
    grid.innerHTML = state.agents.map(deskMarkup).join("");
  });
  const details = $("#office-agent-details");
  if (details) details.innerHTML = state.agents.map(agent => `<article class="panel agent-detail-card" data-agent-open="${escapeHtml(agent.id)}" tabindex="0"><div class="agent-detail-title"><span class="agent-avatar ${escapeHtml(agentColor[agent.id] || "mint")}">${escapeHtml(agent.initials)}</span><div><h2>${escapeHtml(agent.name)}</h2><p>${escapeHtml(agent.role)}</p></div><span class="status-pill ${escapeHtml(statusClass(agent.status))}"><i></i>${escapeHtml(agent.status)}</span></div><p class="responsibility">${escapeHtml(agent.responsibilities || "QA analysis specialist")}</p><div class="agent-task"><small>SYSTEM INSTRUCTIONS</small><b>${escapeHtml(agent.instructions || "")}</b></div><div class="agent-task"><small>INPUTS</small><b>${escapeHtml((agent.inputs || []).join(", "))}</b></div><div class="agent-task"><small>OUTPUTS</small><b>${escapeHtml((agent.outputs || []).join(", "))}</b></div><div class="agent-task"><small>CURRENT TASK</small><b>${escapeHtml(agent.current_task || "Standing by")}</b></div><div class="agent-task"><small>COMPLETED TASKS</small><b>${escapeHtml((agent.completed_tasks || []).join(" / ") || "None in the current run")}</b></div><div class="agent-task"><small>GENERATED OUTPUTS</small><b>${escapeHtml((agent.generated_outputs || []).join(", ") || "None in the current run")}</b></div><div class="agent-usage"><span>Requests <b>${Number.isInteger(agent.usage?.request_count) ? agent.usage.request_count : agent.usage ? 1 : 0}</b></span><span>Tokens <b>${Number.isInteger(agent.usage?.total_tokens) ? agent.usage.total_tokens.toLocaleString() : "-"}</b></span></div></article>`).join("");
  renderWorkflowRail();
}

async function loadAnalyses() {
  state.analyses = await api("/api/analyses?limit=200");
  $("#nav-story-count").textContent = state.analyses.length;
  $("#kpi-stories").textContent = state.analyses.length.toLocaleString();
  $("#story-history-count").textContent = state.analyses.length;
  renderStoryLists();
  renderStoryFilters();
}

function progressText(record) {
  const result = record.results || {};
  const count = (result.completed_agents || []).length;
  if (result.workflow_status === "partial") return `Partial - ${count} agents completed`;
  if (result.workflow_status === "complete") return `Analysis complete - ${count} agents ran`;
  if (result.workflow_status === "demo") return "Demo mode - no AI agents ran";
  return record.source === "demo" ? "Demo analysis complete" : "Legacy analysis";
}

function renderStoryLists() {
  const rows = state.analyses.slice(0, 8).map((record) => `
    <article class="story-row" data-story-open="${record.id}" tabindex="0">
      <div><b>${escapeHtml(record.title)}</b><small>${new Date(record.created_at).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })} · ${record.source === "demo" ? "DEMO" : "GEMINI"}</small></div>
      <span class="story-progress"><i></i>${escapeHtml(progressText(record))}</span>
    </article>`).join("");
  const empty = `<div class="empty-panel"><b>No User Stories yet</b>Submit a story to generate traceable QA deliverables.</div>`;
  $("#dashboard-stories").innerHTML = rows || empty;
  $("#story-history").innerHTML = state.analyses.map((record) => `
    <article class="story-row" data-story-open="${record.id}" tabindex="0">
      <div><b>${escapeHtml(record.title)}</b><small>${escapeHtml(progressText(record))} · ${new Date(record.created_at).toLocaleString()}</small></div>
      <span class="story-chip">${record.source === "demo" ? "DEMO" : "GEMINI"}</span>
    </article>`).join("") || empty;
}

function renderStoryFilters() {
  ["filter-story", "quality-story-filter", "report-story-filter"].forEach((id) => {
    const select = $(`#${id}`);
    if (!select) return;
    const selected = select.value;
    const first = select.options[0]?.outerHTML || '<option value="">All stories</option>';
    select.innerHTML = first + state.analyses.map((record) => `<option value="${record.id}">${escapeHtml(record.title)}</option>`).join("");
    if (state.analyses.some((record) => String(record.id) === selected)) select.value = selected;
  });
}

function artifactSection(title, items, typeLabel) {
  if (!Array.isArray(items) || !items.length) return `<section class="artifact-card"><h3>${escapeHtml(title)}</h3><p>No ${escapeHtml(title.toLowerCase())} generated for this record.</p></section>`;
  return `<section class="artifact-card"><h3>${escapeHtml(title)} <span class="count-chip">${items.length}</span></h3>${items.map((item) => {
    const data = typeof item === "string" ? { title: item, description: item } : item;
    return `<article class="artifact-item"><b>${escapeHtml(data.title || data.artifact_key || typeLabel)}</b><p>${escapeHtml(data.description || data.text || "")}</p><small>${escapeHtml(data.artifact_key || "")}</small></article>`;
  }).join("")}</section>`;
}

async function openStory(analysisId) {
  try {
    const workspace = await api(`/api/analyses/${analysisId}/workspace`);
    state.selectedStory = workspace;
    setView("stories");
    renderStoryWorkspace(workspace);
  } catch (error) { toast(error.message, true); }
}

function renderStoryWorkspace(workspace) {
  const record = workspace.analysis;
  const result = record.results || {};
  const root = $("#story-workspace-content");
  const groups = [
    ["business_requirement", "Business Requirements"], ["business_rule", "Business Rules"],
    ["business_objective", "Business Objectives"], ["assumption", "Assumptions"],
    ["validated_requirement", "Validated Requirements"], ["acceptance_criterion", "Acceptance Criteria"],
    ["missing_information", "Missing Information"], ["ambiguity", "Ambiguities"],
    ["contradiction", "Contradictions"], ["requirement_gap", "Requirement Gaps"],
    ["test_scenario", "Test Scenarios"], ["review_finding", "QA Reviewer Findings"], ["recommendation", "Recommendations"],
  ];
  const byType = Object.groupBy ? Object.groupBy(workspace.artifacts || [], (item) => item.artifact_type) : (workspace.artifacts || []).reduce((groups, item) => { (groups[item.artifact_type] ||= []).push(item); return groups; }, {});
  const artifactHtml = groups.map(([kind, label]) => {
    const items = (byType[kind] || []).map((item) => ({ ...item, payload: item.payload || {} }));
    return artifactSection(label, items, kind);
  }).join("");
  const casesHtml = workspace.test_cases?.length ? workspace.test_cases.map((testCase) => caseCard(testCase)).join("") : `<div class="empty-panel"><b>No detailed test cases persisted</b>Legacy test scenarios were not converted into executable cases.</div>`;
  const leadSummary = result.qa_lead_summary || "";
  const audit = result.coverage_audit || {};
  const leadAuditHtml = leadSummary ? `<section class="panel qa-lead-result"><h3>Alex - QA Lead & Coverage Audit</h3><p>${escapeHtml(leadSummary)}</p><p>Risk: ${escapeHtml(audit.risk_level || "Not specified")} / Covered: ${escapeHtml((audit.covered_acceptance_criteria || []).join(", ") || "None reported")} / Uncovered: ${escapeHtml((audit.uncovered_acceptance_criteria || []).join(", ") || "None")}</p>${artifactSection("Final QA Recommendations", result.final_qa_recommendations || [], "recommendation")}</section>` : "";
  const specialistHtml = Object.entries(result.specialist_outputs || {}).map(([agentId, value]) => {
    const agent = state.agents.find(item => item.id === agentId);
    return `<section class="artifact-card"><h3>${escapeHtml(agent?.name || agentId)} - ${escapeHtml(agent?.role || "QA specialist")}</h3><pre>${escapeHtml(JSON.stringify(value, null, 2))}</pre></section>`;
  }).join("");
  root.innerHTML = `<div class="story-detail-head"><div><div class="eyebrow"><span></span>${record.source === "demo" ? "DEMO OUTPUT" : "REAL GEMINI OUTPUT"} · ${escapeHtml(progressText(record))}</div><h2>${escapeHtml(record.title)}</h2><p>${escapeHtml(result.summary || "")}</p></div><div class="toolbar-actions"><span class="story-chip">Story #${record.id}</span><button class="button secondary" data-view="test-management">Open Test Management</button></div></div><div class="artifact-tabs"><button class="artifact-tab selected" data-story-tab="artifacts">Generated artifacts</button><button class="artifact-tab" data-story-tab="cases">Test Cases (${workspace.test_cases?.length || 0})</button><button class="artifact-tab" data-story-tab="review">QA review & coverage</button></div><div class="story-tab-content" id="story-tab-artifacts"><div class="artifact-grid">${artifactHtml}</div></div><div class="story-tab-content" id="story-tab-cases" hidden><div class="test-case-card-list">${casesHtml}</div></div><div class="story-tab-content" id="story-tab-review" hidden>${artifactSection("Review Findings", result.review_finding_artifacts || result.review_findings || [], "review_finding")}${leadAuditHtml}${specialistHtml}<div class="coverage-breakdown" id="story-coverage"></div></div>`;
  const metrics = workspace.quality || {};
  $("#story-coverage").innerHTML = `<div class="coverage-row"><span>Acceptance Criteria</span><div class="bar-track"><i style="width:${metrics.acceptance_criteria_coverage_percent ?? 0}%"></i></div><b>${metrics.acceptance_criteria_coverage_percent == null ? "—" : `${metrics.acceptance_criteria_coverage_percent}%`}</b></div><p class="subtitle">${metrics.acceptance_criteria_covered || 0} of ${metrics.acceptance_criteria_total || 0} criteria have linked test cases.</p>`;
  $("#story-workspace-panel").hidden = false;
}

function caseCard(testCase) {
  return `<article class="case-summary-card" data-case-open="${testCase.id}" tabindex="0"><div class="case-summary-head"><b>${escapeHtml(testCase.test_case_key)} · ${escapeHtml(testCase.title)}</b><span class="execution-pill ${statusClass(testCase.execution_status)}">${escapeHtml(testCase.execution_status)}</span></div><p>${escapeHtml(testCase.description || "")}</p><div class="test-summary-meta"><span class="priority-pill ${statusClass(testCase.priority)}">${escapeHtml(testCase.priority)}</span><span class="test-type-tag">${escapeHtml(testCase.test_type)}</span><span class="approval-pill ${statusClass(testCase.approval_status)}">${escapeHtml(testCase.approval_status)}</span></div></article>`;
}

function newCaseRows(items) {
  return items.map((item) => `<tr data-case-open="${item.id}"><td><input type="checkbox" data-case-select="${item.id}" aria-label="Select ${escapeHtml(item.test_case_key)}"></td><td><span class="story-chip">${escapeHtml(item.test_case_key)}</span></td><td class="test-title-cell"><b>${escapeHtml(item.title)}</b><small>${escapeHtml(item.description || "")}</small></td><td><button class="link-button" data-story-open="${item.analysis_id}">Story #${item.analysis_id}</button></td><td><span class="priority-pill ${statusClass(item.priority)}">${escapeHtml(item.priority)}</span></td><td><span class="test-type-tag">${escapeHtml(item.test_type)}</span></td><td><span class="execution-pill ${statusClass(item.execution_status)}">${escapeHtml(item.execution_status)}</span></td><td><span class="approval-pill">${escapeHtml(item.ai_review_status)}</span></td><td><span class="approval-pill ${statusClass(item.approval_status)}">${escapeHtml(item.approval_status)}</span></td></tr>`).join("");
}

function renderKanban(items) {
  const root = $("#test-kanban");
  root.innerHTML = statusOrder.map((status) => {
    const cards = items.filter((item) => item.execution_status === status);
    return `<section class="kanban-column"><h3>${escapeHtml(status)} <span>${cards.length}</span></h3>${cards.map((item) => `<article class="kanban-card" data-case-open="${item.id}" tabindex="0"><b>${escapeHtml(item.test_case_key)} · ${escapeHtml(item.title)}</b><small>Story #${item.analysis_id} · ${escapeHtml(item.test_type)}</small><div class="test-summary-meta"><span class="priority-pill ${statusClass(item.priority)}">${escapeHtml(item.priority)}</span><span class="approval-pill">${escapeHtml(item.approval_status)}</span></div></article>`).join("") || `<div class="empty-state">No cases</div>`}</section>`;
  }).join("");
}

async function loadTestCases() {
  try {
    const params = new URLSearchParams({ offset: String(state.caseOffset), limit: String(state.caseLimit), sort_by: state.sortBy, order: state.sortOrder });
    for (const [control, key] of [["case-search", "search"], ["filter-status", "status"], ["filter-priority", "priority"], ["filter-type", "test_type"], ["filter-story", "analysis_id"]]) {
      const value = $(`#${control}`)?.value;
      if (value) params.set(key, value);
    }
    const data = await api(`/api/test-cases?${params}`);
    state.testCases = data.items;
    state.testCaseTotal = data.total;
    $("#test-case-rows").innerHTML = newCaseRows(data.items) || `<tr><td colspan="9"><div class="empty-panel"><b>No test cases match</b>Submit a story or adjust filters.</div></td></tr>`;
    renderKanban(data.items);
    $("#test-table-wrap").hidden = state.mode !== "table";
    $("#test-kanban").hidden = state.mode !== "kanban";
    const start = data.total ? state.caseOffset + 1 : 0;
    const end = Math.min(state.caseOffset + data.items.length, data.total);
    $("#case-range").textContent = `${start}–${end} of ${data.total} cases`;
    $("#case-prev").disabled = state.caseOffset === 0;
    $("#case-next").disabled = state.caseOffset + state.caseLimit >= data.total;
    $("#nav-case-count").textContent = data.total;
    syncSelectionToolbar();
  } catch (error) { toast(error.message, true); }
}

function syncSelectionToolbar() {
  const selected = [...state.selectedCases];
  $("#selection-toolbar").hidden = selected.length === 0;
  $("#selection-count").textContent = `${selected.length} selected`;
}

async function openCase(id) {
  try {
    const response = await api(`/api/test-cases/${id}`);
    state.selectedCase = response;
    renderCaseDialog(response);
    $("#case-dialog").showModal();
  } catch (error) { toast(error.message, true); }
}

function renderCaseDialog(response) {
  const item = response.test_case;
  const evidenceText = (item.evidence || []).map((entry) => typeof entry === "string" ? entry : JSON.stringify(entry)).join("\n");
  const preconditionsText = (item.preconditions || []).join("\n");
  const stepsText = JSON.stringify(item.steps || [], null, 2);
  const testDataText = JSON.stringify(item.test_data || [], null, 2);
  const canCreateDefect = item.execution_status === "Failed";
  $("#case-dialog-content").innerHTML = `<div class="dialog-head"><span class="story-chip">${escapeHtml(item.test_case_key)}</span><div><h2>${escapeHtml(item.title)}</h2><p>Story #${item.analysis_id} · ${escapeHtml(item.test_type)} · ${escapeHtml(item.priority)}</p></div><span class="execution-pill ${statusClass(item.execution_status)}">${escapeHtml(item.execution_status)}</span></div><div class="dialog-status"><span class="approval-pill ${statusClass(item.approval_status)}">${escapeHtml(item.approval_status)}</span><span class="approval-pill">AI review: ${escapeHtml(item.ai_review_status)}</span></div><div class="case-tabs"><button class="artifact-tab selected" data-case-tab="definition">Definition</button><button class="artifact-tab" data-case-tab="execution">Human Execution</button><button class="artifact-tab" data-case-tab="approval">Review / Approval</button>${canCreateDefect ? '<button class="artifact-tab" data-case-tab="defect">Create Defect</button>' : ""}</div>
    <section class="case-tab-content" id="case-tab-definition"><form class="dialog-form" id="case-edit-form"><label>Title<input name="title" value="${escapeHtml(item.title)}" required></label><label>Test type<input name="test_type" value="${escapeHtml(item.test_type)}"></label><label>Priority<select name="priority">${["Critical","High","Medium","Low"].map(value=>`<option ${item.priority===value?"selected":""}>${value}</option>`).join("")}</select></label><label>Description<input name="description" value="${escapeHtml(item.description)}"></label><label class="full">Preconditions (one per line)<textarea name="preconditions">${escapeHtml(preconditionsText)}</textarea></label><label class="full">Test Data (JSON)<textarea name="test_data">${escapeHtml(testDataText)}</textarea></label><label class="full">Ordered Steps with expected result per step (JSON)<textarea name="steps">${escapeHtml(stepsText)}</textarea></label><label class="full">Expected Result<textarea name="expected_result">${escapeHtml(item.expected_result)}</textarea></label><div class="full dialog-actions"><button class="button primary" type="submit">Save Test Case</button><span class="subtitle">Execution Status is changed only in Human Execution.</span></div></form><div class="dialog-section"><h3>Traceability</h3><p>Requirements: ${escapeHtml((item.related_requirement_keys||[]).join(", ")||"None linked")}</p><p>Acceptance Criteria: ${escapeHtml((item.related_acceptance_keys||[]).join(", ")||"None linked")}</p><p>Scenarios: ${escapeHtml((item.related_scenario_keys||[]).join(", ")||"None linked")}</p></div></section>
    <section class="case-tab-content" id="case-tab-execution" hidden><form class="dialog-form" id="case-execution-form"><label>Execution Status<select name="status">${statusOrder.map(value=>`<option ${item.execution_status===value?"selected":""}>${value}</option>`).join("")}</select></label><label>Tester<input name="tester" required value="${escapeHtml(item.tester||"")}"></label><label class="full">Actual Result<textarea name="actual_result" required>${escapeHtml(item.actual_result||"")}</textarea></label><label class="full">Evidence (one URL/path/description per line)<textarea name="evidence">${escapeHtml(evidenceText)}</textarea></label><div class="full dialog-actions"><button class="button primary" type="submit">Record Human Execution</button></div></form><div class="dialog-section"><h3>Execution History</h3>${(response.execution_history||[]).map(entry=>`<p>${escapeHtml(entry.new_status)} · ${escapeHtml(entry.tester)} · ${escapeHtml(new Date(entry.created_at).toLocaleString())}<br>${escapeHtml(entry.actual_result||"")}</p>`).join("")||'<p>No execution results have been recorded.</p>'}</div></section>
    <section class="case-tab-content" id="case-tab-approval" hidden><div class="dialog-form"><label>Reviewer<input id="case-reviewer" value="Ahmed Shosha" required></label><label>Decision reason<input id="case-review-reason" placeholder="Required for changes or rejection"></label></div><div class="dialog-actions"><button class="button primary" data-review-action="Approved">Approve</button><button class="button secondary" data-review-action="Changes Requested">Request Changes</button><button class="button secondary" data-review-action="Rejected">Reject</button><button class="button secondary" data-review-action="Approved for Stage">Approve for Stage</button><button class="button secondary" data-review-action="Approved Live">Approve Live</button></div><div class="dialog-section"><h3>Approval History</h3>${(response.reviews||[]).map(entry=>`<p>${escapeHtml(entry.action)} · ${escapeHtml(entry.reviewer)} · ${escapeHtml(new Date(entry.created_at).toLocaleString())}<br>${escapeHtml(entry.reason||"")}</p>`).join("")||'<p>No human approvals recorded.</p>'}</div></section>
    ${canCreateDefect ? `<section class="case-tab-content" id="case-tab-defect" hidden><form class="dialog-form" id="defect-form"><label>Defect title<input name="title" required value="${escapeHtml(item.title)} failed"></label><label>Created by<input name="created_by" required value="Ahmed Shosha"></label><label>Severity<select name="severity"><option>Critical</option><option>High</option><option selected>Medium</option><option>Low</option></select></label><label>Priority<select name="priority"><option>Critical</option><option>High</option><option selected>Medium</option><option>Low</option></select></label><label class="full">Failed step<input name="failed_step"></label><label class="full">Expected result<textarea name="expected_result">${escapeHtml(item.expected_result)}</textarea></label><label class="full">Actual result<textarea name="actual_result" required>${escapeHtml(item.actual_result)}</textarea></label><label class="full">Evidence (one URL/path per line)<textarea name="evidence">${escapeHtml(evidenceText)}</textarea></label><div class="full dialog-actions"><button class="button primary" type="submit">Create Confirmed Defect</button></div></form></section>` : ""}`;
  $("#case-execution-form [name='actual_result']").removeAttribute("required");
}

function switchCaseTab(tab) {
  $$(".case-tab-content").forEach((section) => { section.hidden = section.id !== `case-tab-${tab}`; });
  $$("[data-case-tab]").forEach((button) => button.classList.toggle("selected", button.dataset.caseTab === tab));
}

async function loadApprovals() {
  const status = $("#approval-filter").value;
  try {
    const data = await api(`/api/approvals?status=${encodeURIComponent(status)}&limit=200`);
    const items = data.items || [];
    $("#nav-approval-count").textContent = status === "Pending" ? data.total : "";
    $("#approval-list").innerHTML = items.map((item) => `<article class="approval-card"><div><h3>${escapeHtml(item.test_case_key)} · ${escapeHtml(item.title)}</h3><p>Story #${item.analysis_id} · ${escapeHtml(item.priority)} · ${escapeHtml(item.test_type)}</p><span class="approval-pill ${statusClass(item.approval_status)}">${escapeHtml(item.approval_status)}</span></div><div class="approval-actions"><button class="button primary" data-case-open="${item.id}">Review case</button></div></article>`).join("") || `<div class="empty-panel"><b>No ${escapeHtml(status)} cases</b>Review status is based on persisted human decisions.</div>`;
  } catch (error) { toast(error.message, true); }
}

async function loadDefects() {
  try {
    const status = $("#defect-filter").value;
    state.defects = await api(`/api/defects${status ? `?status=${encodeURIComponent(status)}` : ""}`);
    $("#nav-defect-count").textContent = state.defects.filter(defect => ["Open", "Reopened"].includes(defect.status)).length;
    $("#defect-rows").innerHTML = state.defects.map(defect => `<tr><td><b>${escapeHtml(defect.title)}</b><small class="table-sub">#${defect.id} · ${escapeHtml(defect.failed_step||"")}</small></td><td><button class="link-button" data-story-open="${defect.analysis_id}">Story #${defect.analysis_id}</button><br><span class="story-chip">Case #${defect.test_case_id}</span></td><td>${escapeHtml(defect.severity)}</td><td>${escapeHtml(defect.priority)}</td><td><span class="execution-pill ${statusClass(defect.status)}">${escapeHtml(defect.status)}</span></td><td>${escapeHtml(defect.created_by)}</td><td><select data-defect-status="${defect.id}">${["Open","In Progress","Fixed","Closed","Reopened"].map(status=>`<option ${status===defect.status?"selected":""}>${status}</option>`).join("")}</select></td></tr>`).join("");
    $("#defect-empty").hidden = state.defects.length > 0;
  } catch (error) { toast(error.message, true); }
}

async function loadQuality() {
  try {
    const analysisId = $("#quality-story-filter").value;
    const metrics = await api(`/api/qa/metrics${analysisId ? `?analysis_id=${analysisId}` : ""}`);
    const cards = [
      ["Acceptance Criteria Coverage", metrics.acceptance_criteria_coverage_percent, `${metrics.acceptance_criteria_covered} / ${metrics.acceptance_criteria_total} linked from saved cases`],
      ["Requirements Coverage", metrics.requirements_coverage_percent, `${metrics.requirements_covered} / ${metrics.requirements_total} linked from saved cases`],
      ["Test Case Completeness", metrics.test_case_completeness_percent, `${metrics.test_case_complete_count} / ${metrics.test_case_total} have required fields`],
      ["Duplicate Test Cases", metrics.duplicate_test_case_groups?.length || 0, "Exact normalized-title groups in stored cases"],
    ];
    $("#quality-kpis").innerHTML = cards.map(([label, value, detail]) => `<article class="quality-metric"><small>${escapeHtml(label)}</small><strong>${value == null ? "—" : typeof value === "number" && label.includes("Coverage") || label.includes("Completeness") ? `${value}%` : value}</strong><p>${escapeHtml(detail)}</p></article>`).join("");
    const statusCounts = metrics.execution_statuses || {};
    const scenarioCounts = metrics.scenario_counts || {};
    const statusRows = [...Object.entries(statusCounts).map(([label,count])=>[`Execution · ${label}`,count]), ...Object.entries(scenarioCounts).map(([label,count])=>[`Scenario · ${label}`,count])];
    $("#coverage-breakdown").innerHTML = statusRows.map(([label,count]) => `<div class="coverage-row"><span>${escapeHtml(label)}</span><div class="bar-track"><i class="status-${statusClass(label.split(" · ").pop())}" style="width:${metrics.test_case_total ? Math.min(100,count*100/metrics.test_case_total) : 0}%"></i></div><b>${count}</b></div>`).join("") || `<div class="empty-panel">No persisted test/criteria data yet.</div>`;
    const cases = (await api(`/api/test-cases?limit=200${analysisId ? `&analysis_id=${analysisId}` : ""}`)).items;
    const findings = [
      ["Uncovered Acceptance Criteria", metrics.acceptance_criteria_uncovered, "These criteria have no linked test case."],
      ["Uncovered Requirements", metrics.requirements_uncovered, "These requirements have no linked test case."],
      ["Missing Expected Results", metrics.missing_expected_results, "Cases need a verifiable expected result."],
      ["Missing Preconditions", metrics.missing_preconditions, "Cases need setup conditions."],
      ["Missing Test Data", metrics.missing_test_data, "Cases need explicit data or a reason none is required."],
    ];
    $("#quality-findings").innerHTML = findings.map(([title,count,description]) => `<article class="finding-item"><b>${escapeHtml(title)} · ${count}</b><p>${escapeHtml(description)}</p></article>`).join("") + (metrics.duplicate_test_case_groups || []).map(group => `<article class="finding-item"><b>Possible duplicate cases · ${group.length}</b><p>${group.map(escapeHtml).join(" / ")}</p></article>`).join("") + cases.filter(testCase => !(testCase.related_acceptance_keys||[]).length).slice(0,12).map(testCase => `<article class="finding-item"><b>${escapeHtml(testCase.test_case_key)} · unlinked</b><p>${escapeHtml(testCase.title)} has no Acceptance Criteria link.</p></article>`).join("");
  } catch (error) { toast(error.message, true); }
}

async function loadReports() {
  try {
    const analysisId = $("#report-story-filter").value;
    const report = await api(`/api/reports/summary${analysisId ? `?analysis_id=${analysisId}` : ""}`);
    const metrics = report.qa;
    const usage = report.ai_usage;
    const kpis = [
      ["Stories", report.story_count, "Stored analysis records"],
      ["Test Cases", metrics.test_case_total, "Detailed persisted cases"],
      ["Acceptance Coverage", metrics.acceptance_criteria_coverage_percent == null ? "—" : `${metrics.acceptance_criteria_coverage_percent}%`, `${metrics.acceptance_criteria_covered}/${metrics.acceptance_criteria_total} linked`],
      ["Gemini Tokens", usage.total_tokens.toLocaleString(), `${usage.request_count} reported requests`],
    ];
    $("#report-kpis").innerHTML = kpis.map(([label,value,detail]) => `<article class="report-metric"><small>${escapeHtml(label)}</small><strong>${escapeHtml(value)}</strong><p>${escapeHtml(detail)}</p></article>`).join("");
    const states = metrics.execution_statuses || {};
    const max = Math.max(1, ...Object.values(states));
    $("#report-status-chart").innerHTML = Object.entries(states).map(([status,count])=>`<div class="report-bar-row"><span>${escapeHtml(status)}</span><div class="bar-track"><i class="status-${statusClass(status)}" style="width:${count*100/max}%"></i></div><b>${count}</b></div>`).join("");
    const agents = report.agent_usage || {};
    $("#report-agent-usage").innerHTML = Object.entries(agents).map(([name,value])=>`<div class="report-agent-row"><b>${escapeHtml(name)}</b><span>${value.request_count} requests</span><span>${value.total_tokens.toLocaleString()} tokens</span></div>`).join("") || `<div class="empty-panel">No per-agent usage has been stored yet.</div>`;
    $("#nav-case-count").textContent = metrics.test_case_total;
    $("#kpi-cases").textContent = metrics.test_case_total.toLocaleString();
    const statuses = metrics.execution_statuses;
    $("#kpi-case-detail").textContent = `${statuses["Not Run"]||0} Not Run · ${statuses.Passed||0} Passed · ${statuses.Failed||0} Failed`;
    $("#kpi-coverage").textContent = metrics.acceptance_criteria_coverage_percent == null ? "—" : `${metrics.acceptance_criteria_coverage_percent}%`;
    $("#kpi-coverage-caption").textContent = metrics.acceptance_criteria_total ? `${metrics.acceptance_criteria_covered}/${metrics.acceptance_criteria_total} criteria` : "No criteria yet";
    $("#kpi-uncovered").textContent = metrics.acceptance_criteria_uncovered ? `${metrics.acceptance_criteria_uncovered} criteria lack linked tests` : "Coverage from persisted case links";
  } catch (error) { toast(error.message, true); }
}

async function loadActivities(refreshDashboard = false) {
  try {
    state.activities = await api("/api/activities?limit=50");
    const render = items => items.map(item => `<article class="timeline-item"><i class="timeline-marker ${escapeHtml(item.event_type)}"></i><div><b>${escapeHtml(item.label)}</b><small>${escapeHtml(item.event_type)} · ${escapeHtml(item.detail||"")} · Story #${item.analysis_id}</small><time>${new Date(item.event_at).toLocaleString()}</time></div></article>`).join("") || `<div class="empty-panel">No workspace events yet.</div>`;
    $("#activity-timeline").innerHTML = render(state.activities);
    $("#dashboard-activity").innerHTML = render(state.activities.slice(0,5));
  } catch (error) { toast(error.message, true); }
  if (refreshDashboard) await loadDashboard();
}

async function loadDashboard() {
  try {
    await Promise.all([loadAnalyses(), loadAgents()]);
    const [report, defects, pendingApprovals] = await Promise.all([api('/api/reports/summary'), api('/api/defects'), api('/api/approvals?status=Pending&limit=200')]);
    const metrics = report.qa;
    $("#kpi-cases").textContent = metrics.test_case_total.toLocaleString();
    const statuses = metrics.execution_statuses;
    $("#kpi-case-detail").textContent = `${statuses["Not Run"]||0} Not Run · ${statuses.Passed||0} Passed · ${statuses.Failed||0} Failed`;
    $("#kpi-coverage").textContent = metrics.acceptance_criteria_coverage_percent == null ? "—" : `${metrics.acceptance_criteria_coverage_percent}%`;
    $("#kpi-coverage-caption").textContent = metrics.acceptance_criteria_total ? `${metrics.acceptance_criteria_covered}/${metrics.acceptance_criteria_total} criteria` : "No criteria yet";
    $("#kpi-uncovered").textContent = metrics.acceptance_criteria_uncovered ? `${metrics.acceptance_criteria_uncovered} criteria lack linked tests` : "Coverage from persisted case links";
    state.defects = defects;
    const open = defects.filter(defect => ["Open","In Progress","Reopened"].includes(defect.status)).length;
    $("#kpi-defects").textContent = open;
    $("#kpi-defect-detail").textContent = `${defects.length} confirmed defect records`;
    const states = metrics.execution_statuses;
    const max = Math.max(1, ...Object.values(states));
    $("#dashboard-statuses").innerHTML = Object.entries(states).map(([status,count])=>`<div class="status-row"><label>${escapeHtml(status)}</label><div class="bar-track"><i class="status-${statusClass(status)}" style="width:${count*100/max}%"></i></div><b>${count}</b></div>`).join("");
    $("#nav-case-count").textContent = metrics.test_case_total;
    $("#nav-defect-count").textContent = open;
    $("#nav-approval-count").textContent = pendingApprovals.total;
    $("#notification-dot").classList.toggle("visible", pendingApprovals.total > 0);
    await loadActivities();
  } catch (error) { toast(error.message, true); }
}

async function refreshConnection() {
  const dot = $("#connection-dot");
  const label = $("#connection-label");
  try {
    const result = await api('/api/gemini/test', { method: 'POST' });
    label.textContent = result.status;
    dot.dataset.state = result.status === 'Connected' ? 'connected' : result.status === 'Not Configured' ? 'not-configured' : 'error';
    dot.title = result.message || result.status;
  } catch (error) { label.textContent = 'Connection Error'; dot.dataset.state = 'error'; }
}

async function openAgent(agentId) {
  const agent = state.agents.find(item => item.id === agentId);
  if (!agent) return;
  $("#agent-dialog-content").innerHTML = `<div class="dialog-head"><span class="agent-avatar ${escapeHtml(agentColor[agent.id] || "mint")}">${escapeHtml(agent.initials)}</span><div><h2>${escapeHtml(agent.name)} / ${escapeHtml(agent.role)}</h2><p><span class="status-pill ${escapeHtml(statusClass(agent.status))}"><i></i>${escapeHtml(agent.status)}</span> / ${escapeHtml(agent.current_task || "Waiting for work")}</p></div></div><section class="dialog-section"><h3>Responsibilities</h3><p>${escapeHtml(agent.responsibilities || "QA agent")}</p></section><section class="dialog-section"><h3>System Instructions</h3><p>${escapeHtml(agent.instructions || "")}</p></section><section class="dialog-section"><h3>Inputs</h3><p>${escapeHtml((agent.inputs || []).join(", "))}</p></section><section class="dialog-section"><h3>Outputs</h3><p>${escapeHtml((agent.outputs || []).join(", "))}</p></section><section class="dialog-section"><h3>Current Task</h3><p>${escapeHtml(agent.current_task || "No active task")}</p></section><section class="dialog-section"><h3>Completed Tasks</h3><p>${escapeHtml((agent.completed_tasks || []).join(" / ") || "None in the current run")}</p></section><section class="dialog-section"><h3>Generated Outputs</h3><p>${escapeHtml((agent.generated_outputs || []).join(", ") || "None in the current run")}</p></section><section class="dialog-section"><h3>Token Usage</h3><p>${agent.usage ? `${Number(agent.usage.prompt_tokens || 0).toLocaleString()} input / ${Number(agent.usage.output_tokens || 0).toLocaleString()} output / ${Number(agent.usage.total_tokens || 0).toLocaleString()} total` : "No token usage for the current run."}</p></section>`;
  $("#agent-dialog").showModal();
}

async function submitStory(event) {
  event.preventDefault();
  const title = $("#story-title").value.trim();
  const story = $("#story-text").value.trim();
  if (title.length < 3 || story.length < 20) { toast('Enter a title and at least 20 characters of story description.', true); return; }
  const fingerprint = JSON.stringify([title, story]);
  if (state.pendingRequest?.fingerprint !== fingerprint) state.pendingRequest = { fingerprint, id: requestId() };
  const stableId = state.pendingRequest.id;
  const button = $("#submit-analysis");
  button.disabled = true;
  $(".button-label", button).textContent = 'Generating deliverables…';
  $("#processing-state").hidden = false;
  $("#processing-label").textContent = 'Waiting for Ahmed · Business Analyst';
  await loadAgents();
  clearInterval(state.agentPoll);
  state.agentPoll = setInterval(async () => { await loadAgents(); const active = state.agents.find(agent => agent.status === 'Working'); $("#processing-label").textContent = active ? `${active.name} · ${active.role} is working` : 'Waiting for agent update…'; }, 800);
  try {
    const response = await api('/api/analyze', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Request-ID': stableId }, body: JSON.stringify({ title, story, language: state.language }) });
    state.pendingRequest = null;
    const workspace = await api(`/api/analyses/${response.id}/workspace`);
    renderStoryWorkspace(workspace);
    await Promise.all([loadAnalyses(), loadDashboard()]);
    toast(response.source === 'demo' ? 'Demo deliverables generated; no AI agents ran.' : `QA deliverables generated by ${(response.results?.completed_agents || []).length} agents and saved.`);
  } catch (error) {
    const preserved = error.payload?.partial_result || error.payload?.analysis_result;
    if (preserved) {
      if (preserved.id) {
        const workspace = await api(`/api/analyses/${preserved.id}/workspace`).catch(() => null);
        if (workspace) renderStoryWorkspace(workspace);
      } else {
        renderPartialResult(preserved);
      }
      await loadAnalyses();
    }
    toast(`${error.message} · Request ${error.payload?.request_id || stableId}`, true);
  } finally {
    clearInterval(state.agentPoll);
    state.agentPoll = null;
    $("#processing-state").hidden = true;
    button.disabled = false;
    $(".button-label", button).textContent = 'Generate QA deliverables';
    await loadAgents();
  }
}

function renderPartialResult(record) {
  const panel = $("#story-workspace-panel");
  panel.hidden = false;
  $("#story-workspace-content").innerHTML = `<div class="story-detail-head"><div><div class="eyebrow"><span></span>PARTIAL AI WORKFLOW</div><h2>${escapeHtml(record.title)}</h2><p>${escapeHtml(record.results?.summary||'Some agents completed; remaining outputs are unavailable.')}</p></div><span class="execution-pill blocked">PARTIAL</span></div><div class="artifact-grid">${artifactSection('Business Requirements',record.results?.business_requirements||[])}${artifactSection('Validated Requirements',record.results?.validated_requirements||[])}${artifactSection('Test Cases',record.results?.test_cases||[])}</div>`;
}

function exportCsv(cases) {
  const columns = ['test_case_key','title','description','analysis_id','priority','test_type','execution_status','approval_status','expected_result','actual_result'];
  const quote = value => `"${String(value??'').replaceAll('"','""')}"`;
  const csv = [columns.join(','), ...cases.map(item => columns.map(key => quote(item[key])).join(','))].join('\r\n');
  downloadFile(csv,'ai-qa-test-cases.csv','text/csv;charset=utf-8');
}

function downloadFile(content, filename, type) {
  const blob = new Blob([content], { type });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}

async function refreshAll() {
  await Promise.all([loadDashboard(), refreshConnection()]);
}

function bindEvents() {
  $("#analysis-form").addEventListener('submit',submitStory);
  $("#story-text").addEventListener('input',event=>$("#character-count").textContent=`${event.target.value.length.toLocaleString()} / 12,000`);
  $("#mobile-nav").addEventListener('click',()=>$("#sidebar").classList.toggle('open'));
  $("#notifications-button").addEventListener('click',()=>setView('approvals'));
  $("#connection-retry").addEventListener('click',refreshConnection);
  $("#language-toggle").addEventListener('click',()=>{state.language=state.language==='en'?'ar':'en';document.documentElement.dir=state.language==='ar'?'rtl':'ltr';$("#language-toggle").textContent=state.language==='ar'?'English':'عربي';});
  $("#case-search").addEventListener('input',debounce(()=>{state.caseOffset=0;loadTestCases();},250));
  ["filter-status","filter-priority","filter-type","filter-story"].forEach(id=>$("#"+id).addEventListener('change',()=>{state.caseOffset=0;loadTestCases();}));
  $("#reset-filters").addEventListener('click',()=>{["case-search","filter-status","filter-priority","filter-type","filter-story"].forEach(id=>$("#"+id).value='');state.caseOffset=0;loadTestCases();});
  $("#case-prev").addEventListener('click',()=>{state.caseOffset=Math.max(0,state.caseOffset-state.caseLimit);loadTestCases();});
  $("#case-next").addEventListener('click',()=>{state.caseOffset+=state.caseLimit;loadTestCases();});
  $("#approval-filter").addEventListener('change',loadApprovals);
  $("#defect-filter").addEventListener('change',loadDefects);
  $("#quality-story-filter").addEventListener('change',loadQuality);
  $("#report-story-filter").addEventListener('change',loadReports);
  $("#refresh-activity").addEventListener('click',()=>loadActivities(true));
  $("#export-report").addEventListener('click',async()=>{try{const data=await api(`/api/test-cases?limit=200${$("#report-story-filter").value?`&analysis_id=${$("#report-story-filter").value}`:''}`);exportCsv(data.items);}catch(error){toast(error.message,true);}});
  $("#export-selected").addEventListener('click',()=>exportCsv(state.testCases.filter(item=>state.selectedCases.has(item.id))));
  $("#select-all-cases").addEventListener('change',event=>{state.testCases.forEach(item=>event.target.checked?state.selectedCases.add(item.id):state.selectedCases.delete(item.id));$$("[data-case-select]").forEach(box=>box.checked=event.target.checked);syncSelectionToolbar();});
  $$("[data-mode]").forEach(button=>button.addEventListener('click',()=>{state.mode=button.dataset.mode;$$("[data-mode]").forEach(item=>item.classList.toggle('selected',item===button));loadTestCases();}));
  document.addEventListener('click',async event=>{
    if(event.target.matches('input[type="checkbox"]'))return;
    const nav=event.target.closest('[data-view]'); if(nav){setView(nav.dataset.view);return;}
    const go=event.target.closest('[data-go]'); if(go){setView(go.dataset.go);return;}
    const agent=event.target.closest('[data-agent-open]'); if(agent){openAgent(agent.dataset.agentOpen);return;}
    const story=event.target.closest('[data-story-open]'); if(story){await openStory(Number(story.dataset.storyOpen));return;}
    const caseOpen=event.target.closest('[data-case-open]'); if(caseOpen){await openCase(Number(caseOpen.dataset.caseOpen));return;}
    const caseTab=event.target.closest('[data-case-tab]'); if(caseTab){switchCaseTab(caseTab.dataset.caseTab);return;}
    const storyTab=event.target.closest('[data-story-tab]'); if(storyTab){$$('.artifact-tab[data-story-tab]').forEach(button=>button.classList.toggle('selected',button===storyTab));$$('.story-tab-content').forEach(section=>section.hidden=section.id!==`story-tab-${storyTab.dataset.storyTab}`);return;}
    const reviewAction=event.target.closest('[data-review-action]'); if(reviewAction){await submitReview(reviewAction.dataset.reviewAction);return;}
    if(event.target.matches('[data-close-dialog]'))event.target.closest('dialog').close();
  });
  document.addEventListener('change',async event=>{
    if(event.target.matches('[data-case-select]')){const id=Number(event.target.dataset.caseSelect);event.target.checked?state.selectedCases.add(id):state.selectedCases.delete(id);syncSelectionToolbar();}
    if(event.target.matches('[data-defect-status]')){try{await api(`/api/defects/${event.target.dataset.defectStatus}/status`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({status:event.target.value})});toast('Defect status updated.');await loadDefects();}catch(error){toast(error.message,true);}}
  });
  document.addEventListener('click',event=>{const sort=event.target.closest('[data-sort]');if(sort){const key=sort.dataset.sort;state.sortOrder=state.sortBy===key&&state.sortOrder==='asc'?'desc':'asc';state.sortBy=key;loadTestCases();}});
  document.addEventListener('submit',async event=>{
    if(event.target.id==='case-edit-form'){event.preventDefault();await saveCaseDefinition(event.target);}
    if(event.target.id==='case-execution-form'){event.preventDefault();await saveExecution(event.target);}
    if(event.target.id==='defect-form'){event.preventDefault();await submitDefect(event.target);}
  });
  document.addEventListener('keydown',event=>{if((event.key==='Enter'||event.key===' ')&&event.target.matches('[data-story-open],[data-case-open],[data-agent-open]'))event.target.click();});
}

function debounce(callback, delay){let timer;return()=>{clearTimeout(timer);timer=setTimeout(callback,delay);};}

async function saveCaseDefinition(form){
  const data=new FormData(form);const body={};
  for(const key of ['title','description','test_type','priority','expected_result'])if(data.has(key))body[key]=data.get(key);
  body.preconditions=String(data.get('preconditions')||'').split('\n').map(s=>s.trim()).filter(Boolean);
  for(const key of ['test_data','steps']){try{body[key]=JSON.parse(String(data.get(key)||'[]'));if(!Array.isArray(body[key]))throw new Error();}catch{toast(`${key} must be a JSON array.`,true);return;}}
  try{await api(`/api/test-cases/${state.selectedCase.test_case.id}`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});toast('Test Case definition saved.');await openCase(state.selectedCase.test_case.id);await loadTestCases();}catch(error){toast(error.message,true);}
}

async function saveExecution(form){
  const data=new FormData(form);const evidence=String(data.get('evidence')||'').split('\n').map(value=>value.trim()).filter(Boolean).map(uri=>({uri}));
  const body={status:data.get('status'),tester:String(data.get('tester')||'').trim(),actual_result:String(data.get('actual_result')||''),evidence,linked_defects:state.selectedCase.test_case.linked_defects||[]};
  if(["Passed","Failed"].includes(body.status)&&!body.actual_result.trim()){toast('Actual Result is required for Passed or Failed.',true);return;}
  try{await api(`/api/test-cases/${state.selectedCase.test_case.id}/execution`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});toast('Human execution result recorded.');await openCase(state.selectedCase.test_case.id);await Promise.all([loadTestCases(),loadDashboard(),loadActivities()]);}catch(error){toast(error.message,true);}
}

async function submitReview(action){
  const reviewer=$("#case-reviewer").value.trim();const reason=$("#case-review-reason").value.trim();
  try{await api(`/api/test-cases/${state.selectedCase.test_case.id}/review`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,reviewer,reason})});toast(`Human decision recorded: ${action}`);await openCase(state.selectedCase.test_case.id);await Promise.all([loadApprovals(),loadTestCases(),loadActivities()]);}catch(error){toast(error.message,true);}
}

async function submitDefect(form){
  const data=new FormData(form);const evidence=String(data.get('evidence')||'').split('\n').map(v=>v.trim()).filter(Boolean).map(uri=>({uri}));
  const body={title:data.get('title'),created_by:data.get('created_by'),severity:data.get('severity'),priority:data.get('priority'),failed_step:data.get('failed_step'),expected_result:data.get('expected_result'),actual_result:data.get('actual_result'),evidence,description:''};
  try{await api(`/api/test-cases/${state.selectedCase.test_case.id}/defects`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});toast('Confirmed defect created from the failed case.');$("#case-dialog").close();await Promise.all([loadDefects(),loadTestCases(),loadDashboard(),loadActivities()]);}catch(error){toast(error.message,true);}
}

async function init(){
  $("#today").textContent=new Intl.DateTimeFormat(undefined,{weekday:'short',month:'short',day:'numeric'}).format(new Date()).toUpperCase();
  bindEvents();
  await Promise.all([refreshAll(),loadTestCases(),loadApprovals(),loadDefects()]);
}

document.addEventListener('DOMContentLoaded',init);
