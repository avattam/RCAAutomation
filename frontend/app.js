/**
 * Self-Healing Data Pipeline — Dashboard Logic
 */

let currentThreadId = null;
let currentScenarios = {};

document.addEventListener("DOMContentLoaded", () => {
    fetchScenarios();
});

async function fetchScenarios() {
    try {
        const res = await fetch("/api/scenarios");
        currentScenarios = await res.json();
        loadSelectedScenario();
    } catch (err) {
        console.error("Failed to load scenarios:", err);
    }
}

function loadSelectedScenario() {
    const sel = document.getElementById("scenarioSelect").value;
    const input = document.getElementById("payloadInput");
    if (sel && currentScenarios[sel]) {
        input.value = currentScenarios[sel].payload;
    }
}

async function triggerRCA() {
    const payload = document.getElementById("payloadInput").value.trim();
    const scenarioKey = document.getElementById("scenarioSelect").value;
    const triggerBtn = document.getElementById("triggerBtn");

    if (!payload) return;

    triggerBtn.disabled = true;
    triggerBtn.classList.add("opacity-50");

    resetUI();
    appendLog("[Client]: Sending incident payload to FastAPI Agentic Workflow...");

    let reportName = null;
    if (scenarioKey && currentScenarios[scenarioKey]) {
        reportName = currentScenarios[scenarioKey].report_name;
    }

    try {
        const res = await fetch("/api/rca/trigger", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                user_payload: payload,
                report_name: reportName
            })
        });

        const data = await res.json();
        currentThreadId = data.thread_id;
        updateUIWithState(data.state);
    } catch (err) {
        appendLog(`[Client Error]: ${err.message}`);
    } finally {
        triggerBtn.disabled = false;
        triggerBtn.classList.remove("opacity-50");
    }
}

async function respondHumanGatekeeper(approved) {
    if (!currentThreadId) return;

    const feedback = document.getElementById("reviewerFeedback").value.trim();
    const approveBtn = document.getElementById("approveBtn");
    const rejectBtn = document.getElementById("rejectBtn");

    approveBtn.disabled = true;
    rejectBtn.disabled = true;

    appendLog(`[Client]: Sending Human Gatekeeper decision (Approved: ${approved})...`);

    try {
        const res = await fetch(`/api/rca/approve/${currentThreadId}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                approved: approved,
                feedback: feedback || (approved ? "Approved code fix and unit tests" : "Rejected by human reviewer"),
                reviewer: "Lead Data Engineer"
            })
        });

        const data = await res.json();
        updateUIWithState(data.state);
    } catch (err) {
        appendLog(`[Client Error]: ${err.message}`);
    }
}

function updateUIWithState(state) {
    if (!state) return;

    // Logs
    const consoleDiv = document.getElementById("logConsole");
    consoleDiv.innerHTML = "";
    (state.logs || []).forEach(log => {
        const line = document.createElement("div");
        line.textContent = log;
        if (log.includes("APPROVED")) line.className = "text-emerald-400 font-semibold";
        else if (log.includes("REJECTED")) line.className = "text-rose-400 font-semibold";
        else if (log.includes("Agent A")) line.className = "text-indigo-300";
        else if (log.includes("Agent B")) line.className = "text-cyan-300";
        else if (log.includes("Agent C")) line.className = "text-brand-400";
        else if (log.includes("Git Publisher")) line.className = "text-emerald-300";
        consoleDiv.appendChild(line);
    });
    consoleDiv.scrollTop = consoleDiv.scrollHeight;

    // Agent Nodes Trajectory Updates
    updateTrajectoryNode("triage", state.context_package ? "completed" : "active");
    updateTrajectoryNode("debugger", state.rca_report ? "completed" : (state.context_package ? "active" : "idle"));
    updateTrajectoryNode("coder", state.code_fix_package ? "completed" : (state.rca_report ? "active" : "idle"));
    updateTrajectoryNode("gatekeeper", state.human_approval ? "completed" : (state.status === "awaiting_human_approval" ? "active" : "idle"));
    updateTrajectoryNode("publisher", state.git_pr_package ? "completed" : (state.status === "approved" ? "active" : "idle"));

    // RCA Report
    const rca = state.rca_report;
    const rcaSummaryBox = document.getElementById("rcaSummaryBox");
    const techBox = document.getElementById("technicalFindingsBox");
    const confBadge = document.getElementById("rcaConfidenceBadge");

    if (rca) {
        confBadge.classList.remove("hidden");
        confBadge.textContent = `Confidence: ${Math.round((rca.confidence_score || 0.95) * 100)}%`;
        rcaSummaryBox.innerHTML = `
            <div class="font-semibold text-white mb-1">${rca.root_cause_summary || "Root Cause Analysis Complete"}</div>
            <div class="text-xs text-gray-300">${rca.technical_findings || ""}</div>
        `;
        techBox.classList.remove("hidden");
        techBox.textContent = `Queries Executed:\n${(rca.queries_executed || []).join('\n')}`;
    }

    // Code Diff & Fix
    const fix = state.code_fix_package;
    const diffViewer = document.getElementById("diffViewer");
    const targetFilePath = document.getElementById("targetFilePath");
    const explanationBox = document.getElementById("codeExplanationBox");

    if (fix) {
        targetFilePath.textContent = fix.file_path || "";
        explanationBox.classList.remove("hidden");
        explanationBox.textContent = `💡 Reason for Fix: ${fix.explanation || ''}`;
        
        // Formatted diff output
        const diffText = fix.diff || "";
        diffViewer.innerHTML = formatDiffSyntax(diffText);
    }

    // Gatekeeper Buttons
    const approveBtn = document.getElementById("approveBtn");
    const rejectBtn = document.getElementById("rejectBtn");
    const approvalStateLabel = document.getElementById("approvalStateLabel");

    if (state.status === "awaiting_human_approval") {
        approveBtn.disabled = false;
        rejectBtn.disabled = false;
        approvalStateLabel.textContent = "Awaiting Action";
        approvalStateLabel.className = "text-xs font-mono text-amber-400 animate-pulse font-bold";
    } else if (state.status === "completed" || state.status === "approved") {
        approveBtn.disabled = true;
        rejectBtn.disabled = true;
        approvalStateLabel.textContent = "Approved";
        approvalStateLabel.className = "text-xs font-mono text-emerald-400 font-bold";
    } else if (state.status === "rejected") {
        approveBtn.disabled = true;
        rejectBtn.disabled = true;
        approvalStateLabel.textContent = "Rejected";
        approvalStateLabel.className = "text-xs font-mono text-rose-400 font-bold";
    }

    // PR Result
    const prCard = document.getElementById("prResultCard");
    const pr = state.git_pr_package;
    if (pr) {
        prCard.classList.remove("hidden");
        document.getElementById("prBranchName").textContent = pr.branch_name || "rca-fix/branch";
        document.getElementById("prUrlLink").href = pr.pr_url || "#";
    }
}

function updateTrajectoryNode(nodeId, status) {
    const nodeEl = document.getElementById(`node-${nodeId}`);
    const dotEl = document.getElementById(`status-dot-${nodeId}`);
    const badgeEl = document.getElementById(`badge-${nodeId}`);

    if (!nodeEl) return;

    if (status === "completed") {
        nodeEl.className = "bg-dark-800 border border-emerald-500/40 rounded-xl p-4 flex flex-col justify-between space-y-2 shadow-sm";
        dotEl.className = "w-2 h-2 rounded-full bg-emerald-400";
        badgeEl.className = "text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 w-max";
        badgeEl.textContent = "Done";
    } else if (status === "active") {
        nodeEl.className = "bg-dark-800 border border-brand-500/60 rounded-xl p-4 flex flex-col justify-between space-y-2 glow-brand step-pulse";
        dotEl.className = "w-2 h-2 rounded-full bg-brand-400 animate-ping";
        badgeEl.className = "text-[10px] font-mono px-2 py-0.5 rounded bg-brand-500/20 text-brand-300 w-max font-semibold";
        badgeEl.textContent = "Active";
    } else {
        nodeEl.className = "bg-dark-800/80 border border-gray-800 rounded-xl p-4 flex flex-col justify-between space-y-2 opacity-60";
        dotEl.className = "w-2 h-2 rounded-full bg-gray-600";
        badgeEl.className = "text-[10px] font-mono px-2 py-0.5 rounded bg-gray-800 text-gray-400 w-max";
        badgeEl.textContent = "Idle";
    }
}

function formatDiffSyntax(diffText) {
    if (!diffText) return "No diff produced";
    const lines = diffText.split('\n');
    return lines.map(line => {
        if (line.startsWith('+') && !line.startsWith('+++')) {
            return `<span class="text-emerald-400 bg-emerald-950/40 block px-1">${escapeHtml(line)}</span>`;
        } else if (line.startsWith('-') && !line.startsWith('---')) {
            return `<span class="text-rose-400 bg-rose-950/40 block px-1">${escapeHtml(line)}</span>`;
        } else if (line.startsWith('@@')) {
            return `<span class="text-cyan-400 font-bold block px-1 py-0.5">${escapeHtml(line)}</span>`;
        }
        return `<span>${escapeHtml(line)}</span>`;
    }).join('\n');
}

function escapeHtml(text) {
    return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function resetUI() {
    document.getElementById("diffViewer").textContent = "Running agents...";
    document.getElementById("rcaSummaryBox").innerHTML = "<div class='animate-pulse text-brand-400'>Agents analyzing incident payload and running DuckDB queries...</div>";
    document.getElementById("technicalFindingsBox").classList.add("hidden");
    document.getElementById("prResultCard").classList.add("hidden");
    document.getElementById("codeExplanationBox").classList.add("hidden");
}

function appendLog(msg) {
    const consoleDiv = document.getElementById("logConsole");
    const line = document.createElement("div");
    line.textContent = msg;
    consoleDiv.appendChild(line);
    consoleDiv.scrollTop = consoleDiv.scrollHeight;
}
