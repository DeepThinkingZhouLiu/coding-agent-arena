// Markdown rendering helper
function renderMarkdown(text) {
    if (typeof marked !== 'undefined') {
        try {
            return marked.parse(text);
        } catch (e) {
            return escapeHtml(text);
        }
    }
    return escapeHtml(text);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Create an agent output panel for Arena mode
function createAgentPanel(agentName) {
    const panel = document.createElement('div');
    panel.className = 'agent-panel';
    panel.innerHTML = `
        <div class="agent-panel-header">
            <div class="agent-name">
                <span class="agent-badge ${agentName}"></span>
                ${agentName.charAt(0).toUpperCase() + agentName.slice(1)}
            </div>
            <div class="agent-panel-meta">
                <span class="spinner"></span> Running...
            </div>
        </div>
        <div class="agent-panel-output" id="output-${agentName}"></div>
        <div class="agent-panel-footer" id="footer-${agentName}"></div>
    `;
    return panel;
}

// Create a pipeline stage panel
function createStagePanel(stage, role, agentName) {
    const panel = document.createElement('div');
    panel.className = 'pipeline-stage-panel';
    panel.id = `stage-panel-${stage}`;
    panel.innerHTML = `
        <div class="pipeline-stage-header">
            <div class="stage-info">
                <span class="stage-badge running">Stage ${stage}</span>
                <strong>${role}</strong>
                <span style="color: var(--text-muted)">- ${agentName}</span>
            </div>
            <div class="agent-panel-meta">
                <span class="spinner"></span> Running...
            </div>
        </div>
        <div class="pipeline-stage-output" id="stage-output-${stage}"></div>
    `;
    return panel;
}

// Append text to an output element
function appendToOutput(elementId, content, type) {
    const el = document.getElementById(elementId);
    if (!el) return;

    const line = document.createElement('span');
    if (type === 'status') {
        line.className = 'status-line';
    } else if (type === 'error') {
        line.className = 'error-line';
    }
    line.textContent = content + '\n';
    el.appendChild(line);
    el.scrollTop = el.scrollHeight;
}

// Format duration
function formatDuration(ms) {
    if (!ms) return '-';
    if (ms < 1000) return `${ms}ms`;
    const s = (ms / 1000).toFixed(1);
    if (s < 60) return `${s}s`;
    const m = Math.floor(s / 60);
    const remainS = (s % 60).toFixed(0);
    return `${m}m ${remainS}s`;
}

// Format cost
function formatCost(usd) {
    if (!usd && usd !== 0) return '-';
    return `$${usd.toFixed(4)}`;
}

// Timer class
class Timer {
    constructor(element) {
        this.el = element;
        this.start = null;
        this.interval = null;
    }

    begin() {
        this.start = Date.now();
        this.interval = setInterval(() => {
            const elapsed = Date.now() - this.start;
            this.el.textContent = formatDuration(elapsed);
        }, 100);
    }

    stop() {
        if (this.interval) {
            clearInterval(this.interval);
            this.interval = null;
        }
    }
}
