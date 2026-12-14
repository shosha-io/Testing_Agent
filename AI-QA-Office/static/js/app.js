const translations = {
  en: {
    workspace: "WORKSPACE", overview: "Overview", virtualOffice: "Virtual office", storyAnalysis: "Story analysis", activity: "Activity",
    localWorkspace: "Local workspace", geminiConnection: "Gemini connection", connectionConnected: "Connected", connectionNotConfigured: "Not Configured", connectionError: "Connection Error", testConnection: "Test Gemini connection", connectionErrorNote: "Gemini could not be reached or the model is unavailable", usageHeading: "Gemini usage", apiRequests: "API requests", inputTokens: "Input tokens", outputTokens: "Output tokens", thoughtTokens: "Thought tokens", totalTokens: "Total tokens", usageUnavailable: "Not reported by API", perAgentUsage: "Per-agent usage", noGeminiRequests: "Demo mode made no Gemini API requests.", partialWorkflow: "PARTIAL WORKFLOW", workspaceOwner: "Workspace owner", qaCommandCenter: "QA COMMAND CENTER", goodMorning: "Good morning, Ahmed",
    overviewSub: "Your virtual QA team is ready to turn stories into confidence.", newAnalysis: "New analysis", teamCapacity: "TEAM CAPACITY", specialistsOnline: "specialists online",
    allAgentsReady: "All agents ready", storiesReviewed: "STORIES REVIEWED", thisWorkspace: "in this workspace", storedLocally: "Stored locally", workflowMode: "WORKFLOW MODE",
    demoModeNote: "Transparent, rule-based sample outputs", geminiModeNote: "Gemini API connected", geminiOptional: "Gemini is optional", liveFloor: "LIVE FLOOR", teamAtWork: "Your team at work",
    viewOffice: "View office", live: "LIVE", virtualQaOffice: "Virtual QA office", floorOne: "Floor 01", idle: "Idle", working: "Working", completed: "Completed", error: "Error",
    selectWorkstation: "Select a workstation for agent details", yourSpecialists: "YOUR SPECIALISTS", agentRoster: "Agent roster", latestUpdates: "LATEST UPDATES", activityFeed: "Activity feed",
    seeAll: "See all", activityEmpty: "Your team's work will appear here.", teamFloor: "TEAM FLOOR", officeSub: "Five specialists, one shared QA workflow.", analysisWorkspace: "ANALYSIS WORKSPACE",
    analysisSub: "Turn a product story into structured, reviewable QA coverage.", localOnly: "Local storage", storyInput: "Story input", storyInputSub: "Add the source story for your team to review.",
    storyTitle: "Story title", userStory: "User story", required: "REQUIRED", storyHint: "Include the user, goal, and expected outcome.", geminiPrivacy: "With Gemini enabled, story text is sent to Google for analysis.",
    runAnalysis: "Run analysis", awaitingStory: "AWAITING STORY", resultsAppear: "Your analysis will appear here", resultsPlaceholderSub: "Submit a story to see its requirements, test scenarios, and review findings.",
    workspaceHistory: "WORKSPACE HISTORY", activitySub: "A local record of recent analysis runs.", recentRuns: "RECENT RUNS", analysisHistory: "Analysis history", demoBadge: "DEMO WORKFLOW", geminiBadge: "REAL GEMINI MODE",
    summary: "Story summary", acceptance: "Acceptance criteria", questions: "Open questions", requirements: "Functional requirements", rules: "Business rules", missing: "Missing requirements",
    conflicts: "Conflicts", positive: "Positive scenarios", negative: "Negative scenarios", edgeCases: "Edge cases", review: "QA review findings", reviewSummary: "Review summary",
    noResults: "No saved analyses yet.", task: "CURRENT TASK", agent: "Agent", submitted: "Analysis saved locally", analyzeError: "Analysis could not be completed.", requiredError: "Add a title and a story of at least 20 characters.",
    loading: "Coordinating team...", emptyStory: "Please add a user story to analyze.", noTask: "Standing by", noHistory: "Your saved analyses will appear here."
  },
  ar: {
    workspace: "مساحة العمل", overview: "نظرة عامة", virtualOffice: "المكتب الافتراضي", storyAnalysis: "تحليل القصة", activity: "النشاط",
    localWorkspace: "مساحة عمل محلية", geminiConnection: "اتصال Gemini", connectionConnected: "متصل", connectionNotConfigured: "غير مُعد", connectionError: "خطأ في الاتصال", testConnection: "اختبار اتصال Gemini", connectionErrorNote: "تعذر الوصول إلى Gemini أو أن النموذج غير متاح", usageHeading: "استخدام Gemini", apiRequests: "طلبات API", inputTokens: "رموز الإدخال", outputTokens: "رموز الإخراج", thoughtTokens: "رموز التفكير", totalTokens: "إجمالي الرموز", usageUnavailable: "غير متاح من API", perAgentUsage: "الاستخدام حسب الوكيل", noGeminiRequests: "لم ينفذ الوضع التجريبي أي طلبات إلى Gemini.", partialWorkflow: "سير عمل جزئي", workspaceOwner: "مالك مساحة العمل", qaCommandCenter: "مركز عمليات ضمان الجودة", goodMorning: "صباح الخير، أحمد",
    overviewSub: "فريق ضمان الجودة الافتراضي جاهز لتحويل القصص إلى نتائج موثوقة.", newAnalysis: "تحليل جديد", teamCapacity: "سعة الفريق", specialistsOnline: "مختصون متاحون",
    allAgentsReady: "جميع الوكلاء جاهزون", storiesReviewed: "القصص التي تمت مراجعتها", thisWorkspace: "في مساحة العمل", storedLocally: "محفوظ محلياً", workflowMode: "وضع سير العمل",
    demoModeNote: "مخرجات تجريبية شفافة قائمة على قواعد", geminiModeNote: "واجهة Gemini متصلة", geminiOptional: "Gemini اختياري", liveFloor: "مساحة العمل المباشرة", teamAtWork: "فريقك أثناء العمل",
    viewOffice: "عرض المكتب", live: "مباشر", virtualQaOffice: "مكتب ضمان الجودة الافتراضي", floorOne: "الطابق 01", idle: "خامل", working: "يعمل", completed: "مكتمل", error: "خطأ",
    selectWorkstation: "اختر محطة عمل لعرض تفاصيل الوكيل", yourSpecialists: "المختصون", agentRoster: "قائمة الوكلاء", latestUpdates: "آخر التحديثات", activityFeed: "سجل النشاط",
    seeAll: "عرض الكل", activityEmpty: "سيظهر عمل الفريق هنا.", teamFloor: "طابق الفريق", officeSub: "خمسة مختصين، وسير عمل موحد لضمان الجودة.", analysisWorkspace: "مساحة تحليل القصص",
    analysisSub: "حوّل قصة المنتج إلى تغطية اختبار منظمة وقابلة للمراجعة.", localOnly: "تخزين محلي", storyInput: "إدخال القصة", storyInputSub: "أضف قصة المستخدم ليراجعها الفريق.",
    storyTitle: "عنوان القصة", userStory: "قصة المستخدم", required: "مطلوب", storyHint: "اذكر المستخدم والهدف والنتيجة المتوقعة.", geminiPrivacy: "عند تفعيل Gemini، يُرسل نص القصة إلى Google لتحليله.",
    runAnalysis: "بدء التحليل", awaitingStory: "بانتظار القصة", resultsAppear: "ستظهر نتائج التحليل هنا", resultsPlaceholderSub: "أرسل قصة لعرض المتطلبات وسيناريوهات الاختبار وملاحظات المراجعة.",
    workspaceHistory: "سجل مساحة العمل", activitySub: "سجل محلي لعمليات التحليل الأخيرة.", recentRuns: "التحليلات الأخيرة", analysisHistory: "سجل التحليلات", demoBadge: "سير عمل تجريبي", geminiBadge: "وضع Gemini الحقيقي",
    summary: "ملخص القصة", acceptance: "معايير القبول", questions: "أسئلة مفتوحة", requirements: "المتطلبات الوظيفية", rules: "قواعد العمل", missing: "المتطلبات الناقصة",
    conflicts: "التعارضات", positive: "سيناريوهات إيجابية", negative: "سيناريوهات سلبية", edgeCases: "الحالات الحدية", review: "ملاحظات مراجعة الجودة", reviewSummary: "ملخص المراجعة",
    noResults: "لا توجد تحليلات محفوظة بعد.", task: "المهمة الحالية", agent: "الوكيل", submitted: "تم حفظ التحليل محلياً", analyzeError: "تعذر إكمال التحليل.", requiredError: "أدخل عنواناً وقصة لا تقل عن 20 حرفاً.",
    loading: "جارٍ تنسيق عمل الفريق...", emptyStory: "يرجى إضافة قصة مستخدم لتحليلها.", noTask: "بانتظار مهمة", noHistory: "ستظهر التحليلات المحفوظة هنا."
  }
};

const agentNames = { leader: ["Mara", "قائدة الفريق"], story: ["Noah", "محلل القصص"], requirements: ["Layla", "محللة المتطلبات"], qa: ["Theo", "مهندس ضمان الجودة"], reviewer: ["Amira", "مراجعة الجودة"] };
const roleArabic = { "Team Leader": "قائد الفريق", "Story Analyst": "محلل القصص", "Requirement Analyst": "محلل المتطلبات", "QA Engineer": "مهندس ضمان الجودة", "QA Reviewer": "مراجع الجودة" };
const state = { language: "en", agents: [], analyses: [], activeAgent: null, currentRecord: null, pendingAnalysis: null, toastTimer: null, geminiPollTimer: null, geminiStatus: null, officeCloned: false };
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
}

function createRequestId() {
  return globalThis.crypto?.randomUUID?.() || `analysis-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function text(key) { return translations[state.language][key] || translations.en[key] || key; }

function renderGeminiStatus(statusData) {
  if (!statusData) return;
  const statusKey = ({ Connected: "connectionConnected", "Not Configured": "connectionNotConfigured", "Connection Error": "connectionError" })[statusData.status] || "connectionError";
  const label = $("#gemini-status-label");
  const dot = $("#gemini-status-dot");
  const retry = $("#gemini-status-retry");
  const mode = $("#workflow-mode-label");
  label.textContent = text(statusKey);
  dot.dataset.status = statusData.status === "Connected" ? "connected" : statusData.status === "Not Configured" ? "not-configured" : "error";
  dot.title = statusData.message || text(statusKey);
  retry.title = text("testConnection");
  retry.setAttribute("aria-label", text("testConnection"));
  mode.textContent = statusData.status === "Connected" ? "GEMINI API" : statusData.status === "Connection Error" ? text("connectionError") : (state.language === "ar" ? "وضع تجريبي" : "DEMO MODE");
  $("#workflow-mode-note").dataset.i18n = statusData.status === "Connected" ? "geminiModeNote" : statusData.status === "Connection Error" ? "connectionErrorNote" : "demoModeNote";
  $("#workflow-mode-note").textContent = text($("#workflow-mode-note").dataset.i18n);
}

async function refreshGeminiStatus() {
  clearTimeout(state.geminiPollTimer);
  state.geminiPollTimer = null;
  const retry = $("#gemini-status-retry");
  retry.disabled = true;
  try {
    const response = await fetch("/api/gemini/test", { method: "POST" });
    const statusData = await response.json();
    if (!response.ok) throw new Error("Gemini connection test failed");
    state.geminiStatus = statusData;
  } catch {
    state.geminiStatus = { status: "Connection Error", message: "Gemini connection test failed." };
  } finally {
    renderGeminiStatus(state.geminiStatus);
    retry.disabled = false;
    if (state.geminiStatus.status === "Not Configured") {
      state.geminiPollTimer = setTimeout(refreshGeminiStatus, 5000);
    }
  }
}

function applyLanguage() {
  const arabic = state.language === "ar";
  document.documentElement.lang = state.language;
  document.documentElement.dir = arabic ? "rtl" : "ltr";
  $$("[data-i18n]").forEach((node) => { node.textContent = text(node.dataset.i18n); });
  $("#language-toggle").textContent = arabic ? "English" : "عربي";
  $("#story-title").placeholder = arabic ? "مثال: استعادة كلمة المرور بأمان" : "e.g. Secure password reset";
  $("#story-text").placeholder = arabic ? "بصفتي مستخدماً مسجلاً، أريد إعادة تعيين كلمة المرور بأمان حتى أتمكن من استعادة الوصول إلى حسابي." : "As a registered user, I want to reset my password securely, so I can regain access to my account.";
  renderGeminiStatus(state.geminiStatus);
  renderAgents();
  if (state.currentRecord) renderAnalysis(state.currentRecord, false);
}

function statusText(status) { return text(({ Idle: "idle", Working: "working", Completed: "completed", Error: "error" })[status] || "idle"); }
function agentName(agent) { return state.language === "ar" ? (agentNames[agent.id]?.[1] || agent.name) : agent.name; }
function agentRole(agent) { return state.language === "ar" ? (roleArabic[agent.role] || agent.role) : agent.role; }

function renderAgents() {
  const roster = $("#agent-roster");
  const full = $("#agent-roster-full");
  const agentMarkup = state.agents.map((agent) => {
    const statusClass = agent.status.toLowerCase();
    const task = agent.current_task || text("noTask");
    return `<article class="agent-row" data-agent="${escapeHtml(agent.id)}" tabindex="0"><span class="agent-avatar color-${escapeHtml(agent.color)}">${escapeHtml(agent.initials)}</span><span class="agent-info"><strong>${escapeHtml(agentName(agent))}</strong><small>${escapeHtml(agentRole(agent))}</small></span><span class="status-pill ${escapeHtml(statusClass)}"><i></i>${escapeHtml(statusText(agent.status))}</span></article>`;
  }).join("");
  if (roster) roster.innerHTML = agentMarkup || `<div class="empty-activity">${escapeHtml(text("noResults"))}</div>`;
  if (full) full.innerHTML = state.agents.map((agent) => `<article class="agent-full-card" data-agent="${escapeHtml(agent.id)}" tabindex="0"><span class="agent-avatar color-${escapeHtml(agent.color)}">${escapeHtml(agent.initials)}</span><strong>${escapeHtml(agentName(agent))}</strong><small>${escapeHtml(agentRole(agent))}</small><span class="status-pill ${escapeHtml(agent.status.toLowerCase())}"><i></i>${escapeHtml(statusText(agent.status))}</span></article>`).join("");
  $$(".desk[data-agent]").forEach((desk) => {
    const agent = state.agents.find((item) => item.id === desk.dataset.agent);
    desk.classList.remove("status-working", "status-completed", "status-error");
    if (agent && agent.status !== "Idle") desk.classList.add(`status-${agent.status.toLowerCase()}`);
    if (agent) desk.title = `${agentName(agent)} · ${statusText(agent.status)} · ${agent.current_task || text("noTask")}`;
  });
}

async function refreshAgents() {
  try { state.agents = await (await fetch("/api/agents")).json(); renderAgents(); }
  catch { showToast(text("analyzeError"), true); }
}

function showView(name) {
  const target = document.getElementById(`${name}-view`);
  if (!target) return;
  $$(".page-section").forEach((section) => section.classList.toggle("active-section", section === target));
  $$(".nav-link").forEach((link) => link.classList.toggle("active", link.dataset.view === name));
  const labels = { overview: "overview", office: "virtualOffice", analysis: "storyAnalysis", activity: "activity" };
  const crumb = $("#breadcrumb-current");
  crumb.dataset.i18n = labels[name];
  crumb.textContent = text(labels[name]);
  $("#sidebar").classList.remove("open");
  if (name === "office") mountOfficeCopy();
  if (name === "activity") loadHistory();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function mountOfficeCopy() {
  if (state.officeCloned) return;
  const source = $(".office-panel");
  const clone = source.cloneNode(true);
  clone.classList.add("office-page-panel");
  $("#office-recenter", clone).dataset.officeAction = "recenter";
  $("#office-expand", clone).dataset.officeAction = "expand";
  clone.querySelectorAll("[id]").forEach((node) => node.removeAttribute("id"));
  $("#office-page-panel").replaceWith(clone);
  state.officeCloned = true;
  renderAgents();
}

function renderAnalysis(record, trackActivity = true) {
  state.currentRecord = record;
  const result = record.results;
  const sections = [
    ["acceptance", "acceptance_criteria", "✓", ""], ["questions", "story_questions", "?", "warning"],
    ["requirements", "functional_requirements", "01", ""], ["rules", "business_rules", "02", ""],
    ["missing", "missing_requirements", "!", "warning"], ["conflicts", "conflicts", "×", "warning"],
    ["positive", "positive_scenarios", "+", ""], ["negative", "negative_scenarios", "−", "warning"],
    ["edgeCases", "edge_cases", "◇", ""], ["review", "review_findings", "◉", "review"]
  ];
  const listSection = ([headingKey, field, icon, variant]) => {
    const items = result[field];
    if (!Array.isArray(items) || items.length === 0) return "";
    return `<section class="result-section ${variant}"><h3><span>${icon}</span>${escapeHtml(text(headingKey))}</h3><ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul></section>`;
  };
  const usage = result.usage || { provider: record.source, model: null, request_count: null, per_agent: [] };
  const isPartial = result.workflow_status === "partial";
  const usageValue = (value) => Number.isInteger(value) ? value.toLocaleString() : text("usageUnavailable");
  const usageRows = [["apiRequests", usage.request_count], ["inputTokens", usage.prompt_tokens], ["outputTokens", usage.output_tokens], ["thoughtTokens", usage.thought_tokens], ["totalTokens", usage.total_tokens]];
  const usageSection = usage.provider === "gemini"
    ? `<section class="result-section usage-section"><h3><span>↗</span>${escapeHtml(text("usageHeading"))}</h3><p class="usage-model">${escapeHtml(usage.model || "Gemini")}</p><div class="usage-grid">${usageRows.map(([label, value]) => `<div><small>${escapeHtml(text(label))}</small><strong>${escapeHtml(usageValue(value))}</strong></div>`).join("")}</div>${Array.isArray(usage.per_agent) && usage.per_agent.length ? `<details class="usage-details"><summary>${escapeHtml(text("perAgentUsage"))}</summary><ul>${usage.per_agent.map((entry) => `<li>${escapeHtml(entry.agent)}: ${escapeHtml(text("inputTokens"))} ${escapeHtml(usageValue(entry.prompt_tokens))}, ${escapeHtml(text("outputTokens"))} ${escapeHtml(usageValue(entry.output_tokens))}, ${escapeHtml(text("totalTokens"))} ${escapeHtml(usageValue(entry.total_tokens))}</li>`).join("")}</ul></details>` : ""}</section>`
    : `<section class="result-section usage-section"><h3><span>↗</span>${escapeHtml(text("usageHeading"))}</h3><p class="usage-model">${escapeHtml(text("noGeminiRequests"))}</p></section>`;
  $("#results-panel").innerHTML = `<div class="results-content"><div class="result-title-row"><div><p class="eyebrow"><span class="eyebrow-line"></span>${isPartial ? escapeHtml(text("partialWorkflow")) : record.source === "demo" ? escapeHtml(text("demoBadge")) : escapeHtml(text("geminiBadge"))}</p><h2>${escapeHtml(record.title)}</h2></div><span class="source-badge ${record.source === "gemini" ? "gemini" : ""}">${isPartial ? "PARTIAL" : record.source === "demo" ? "DEMO" : "GEMINI"}</span></div><div class="results-scroll"><p class="result-summary"><strong>${escapeHtml(text("summary"))}:</strong> ${escapeHtml(result.summary || "")}</p>${sections.slice(0, 2).map(listSection).join("")}${sections.slice(2).map(listSection).join("")}${result.review_summary ? `<section class="result-section"><h3><span>↳</span>${escapeHtml(text("reviewSummary"))}</h3><p class="result-review-summary">${escapeHtml(result.review_summary)}</p></section>` : ""}${usageSection}</div></div>`;
  refreshAgents();
  loadHistory();
  if (trackActivity) addActivity(record);
}

function addActivity(record) {
  const list = $("#activity-list");
  const empty = $(".empty-activity", list);
  if (empty) empty.remove();
  const item = document.createElement("div");
  item.className = "activity-item";
  const title = document.createElement("strong");
  title.textContent = `${record.title} · ${record.source === "demo" ? text("demoBadge") : text("geminiBadge")}`;
  const detail = document.createElement("small");
  detail.textContent = record.created_at ? new Date(record.created_at).toLocaleString(state.language === "ar" ? "ar" : "en", { dateStyle: "medium", timeStyle: "short" }) : text("partialWorkflow");
  const copy = document.createElement("span");
  copy.className = "activity-copy";
  copy.append(title, detail);
  const bullet = document.createElement("span");
  bullet.className = "activity-bullet";
  item.append(bullet, copy);
  list.prepend(item);
}

function renderHistory(records) {
  const list = $("#history-list");
  if (!list) return;
  if (!records.length) {
    list.innerHTML = `<div class="empty-history">${escapeHtml(text("noHistory"))}</div>`;
    return;
  }
  list.innerHTML = records.map((record) => `<article class="history-row" data-analysis="${record.id}" tabindex="0"><span class="history-icon">⌁</span><span class="history-info"><strong>${escapeHtml(record.title)}</strong><small>${new Date(record.created_at).toLocaleString(state.language === "ar" ? "ar" : "en", { dateStyle: "medium", timeStyle: "short" })} · ${record.source === "demo" ? escapeHtml(text("demoBadge")) : escapeHtml(text("geminiBadge"))}</small></span><span class="history-arrow">↗</span></article>`).join("");
}

async function loadHistory() {
  try {
    state.analyses = await (await fetch("/api/analyses?limit=20")).json();
    $("#reviewed-count").textContent = String(state.analyses.length).padStart(2, "0");
    renderHistory(state.analyses);
  } catch { /* History stays available on the current screen if the API is briefly offline. */ }
}

function showToast(message, isError = false) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.toggle("error", isError);
  toast.classList.add("visible");
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => toast.classList.remove("visible"), 3000);
}

function openAgent(agentId) {
  const agent = state.agents.find((item) => item.id === agentId);
  if (!agent) return;
  $("#agent-dialog-content").innerHTML = `<div class="dialog-agent-head"><span class="agent-avatar color-${escapeHtml(agent.color)}">${escapeHtml(agent.initials)}</span><div><h2>${escapeHtml(agentName(agent))}</h2><p>${escapeHtml(agentRole(agent))} · ${escapeHtml(statusText(agent.status))}</p></div></div><div class="dialog-task"><span>${escapeHtml(text("task"))}</span><strong>${escapeHtml(agent.current_task || text("noTask"))}</strong></div>`;
  $("#agent-dialog").showModal();
}

function setLocalProgress(step = -1) {
  state.agents = state.agents.map((agent, index) => {
    if (agent.id === "leader") return { ...agent, status: "Working", current_task: "Coordinating specialist agents" };
    const ordered = ["story", "requirements", "qa", "reviewer"];
    const agentIndex = ordered.indexOf(agent.id);
    if (agentIndex === step) return { ...agent, status: "Working" };
    if (agentIndex < step) return { ...agent, status: "Completed" };
    return { ...agent, status: "Idle" };
  });
  renderAgents();
}

async function handleSubmit(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const title = $("#story-title").value.trim();
  const story = $("#story-text").value.trim();
  if (!title || story.length < 20) {
    showToast(text("requiredError"), true);
    return;
  }
  const fingerprint = JSON.stringify([title, story, state.language]);
  if (state.pendingAnalysis?.fingerprint !== fingerprint) {
    state.pendingAnalysis = { fingerprint, requestId: createRequestId() };
  }
  const requestId = state.pendingAnalysis.requestId;
  const button = $("#submit-analysis");
  const label = $(".button-label", button);
  const priorLabel = label.textContent;
  button.disabled = true;
  label.textContent = text("loading");
  $(".button-arrow", button).innerHTML = '<span class="loading-spinner"></span>';
  setLocalProgress(0);
  const interval = setInterval(() => {
    const active = state.agents.find((agent) => agent.status === "Working" && agent.id !== "leader");
    const order = ["story", "requirements", "qa", "reviewer"];
    const current = active ? order.indexOf(active.id) : 0;
    setLocalProgress(Math.min(current + 1, order.length - 1));
  }, 1250);
  try {
    const response = await fetch("/api/analyze", { method: "POST", headers: { "Content-Type": "application/json", "X-Request-ID": requestId }, body: JSON.stringify({ title, story, language: state.language }) });
    const payload = await response.json();
    if (!response.ok) {
      const preserved = payload.partial_result || payload.analysis_result;
      if (preserved) {
        renderAnalysis(preserved);
        showView("analysis");
      }
      throw new Error(`${payload.detail || text("analyzeError")} · ${payload.request_id || requestId}`);
    }
    state.pendingAnalysis = null;
    renderAnalysis(payload);
    showView("analysis");
    showToast(text("submitted"));
  } catch (error) {
    showToast(error.message || text("analyzeError"), true);
    await refreshAgents();
  } finally {
    clearInterval(interval);
    button.disabled = false;
    label.textContent = priorLabel;
    $(".button-arrow", button).textContent = "→";
    await refreshAgents();
    form.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
}

async function init() {
  const date = new Intl.DateTimeFormat("en", { weekday: "short", month: "short", day: "numeric" }).format(new Date()).toUpperCase();
  $("#today-label").textContent = date;
  $("#story-text").addEventListener("input", (event) => { $("#character-count").textContent = `${event.target.value.length.toLocaleString()} / 12,000`; });
  $("#analysis-form").addEventListener("submit", handleSubmit);
  $("#language-toggle").addEventListener("click", () => { state.language = state.language === "en" ? "ar" : "en"; applyLanguage(); });
  $("#menu-toggle").addEventListener("click", () => $("#sidebar").classList.toggle("open"));
  $("#dialog-close").addEventListener("click", () => $("#agent-dialog").close());
  $("#agent-dialog").addEventListener("click", (event) => { if (event.target === event.currentTarget) event.currentTarget.close(); });
  document.addEventListener("click", (event) => {
    const officeAction = event.target.closest("[data-office-action]");
    if (officeAction) {
      event.stopPropagation();
      const panel = officeAction.closest(".office-panel");
      if (officeAction.dataset.officeAction === "recenter") panel.querySelector(".office-scene").style.transform = "";
      if (officeAction.dataset.officeAction === "expand") panel.classList.toggle("is-focus");
      return;
    }
    const nav = event.target.closest("[data-view], [data-nav]");
    if (nav) { event.preventDefault(); showView(nav.dataset.view || nav.dataset.nav); return; }
    const workstation = event.target.closest("[data-agent]");
    if (workstation) { openAgent(workstation.dataset.agent); return; }
    const historyRow = event.target.closest("[data-analysis]");
    if (historyRow) {
      const record = state.analyses.find((item) => item.id === Number(historyRow.dataset.analysis));
      if (record) { showView("analysis"); renderAnalysis(record); }
    }
  });
  document.addEventListener("keydown", (event) => {
    if ((event.key === "Enter" || event.key === " ") && event.target.matches("[data-agent], [data-analysis]")) event.target.click();
  });
  document.addEventListener("click", (event) => {
    if (event.target.closest("#office-recenter")) { const scene = event.target.closest(".office-panel").querySelector(".office-scene"); scene.style.transform = ""; }
    if (event.target.closest("#office-expand")) event.target.closest(".office-panel").classList.toggle("is-focus");
  });
  $("#office-recenter").addEventListener("click", (event) => { event.stopPropagation(); $("#office-scene").style.transform = ""; });
  $("#office-expand").addEventListener("click", (event) => { event.stopPropagation(); $(".office-panel").classList.toggle("is-focus"); });
  applyLanguage();
  $("#gemini-status-retry").addEventListener("click", refreshGeminiStatus);
  await Promise.all([refreshGeminiStatus(), refreshAgents(), loadHistory()]);
}

document.addEventListener("DOMContentLoaded", init);
