// Pipeline mode logic
let pipelineWs = null;
let pipelineTimer = null;

const DEFAULT_STAGES = [
    { agent: 'claude', role: 'Planner', prompt_template: 'Create a detailed implementation plan for the following task:\n\n{input}\n\nProvide a step-by-step plan with file changes needed.' },
    { agent: 'codex', role: 'Implementer', prompt_template: 'Implement the following plan. Write the actual code:\n\n{input}' },
];

function initStages() {
    const list = document.getElementById('stage-list');
    list.innerHTML = '';
    DEFAULT_STAGES.forEach((s, i) => addStageItem(s.agent, s.role, s.prompt_template));
}

function addStageItem(agent = 'claude', role = '', template = '{input}') {
    const list = document.getElementById('stage-list');
    const idx = list.children.length;
    const item = document.createElement('div');
    item.className = 'stage-item';
    item.innerHTML = `
        <span class="stage-num">${idx + 1}</span>
        <select class="stage-agent">
            <option value="claude" ${agent === 'claude' ? 'selected' : ''}>Claude</option>
            <option value="codex" ${agent === 'codex' ? 'selected' : ''}>Codex</option>
            <option value="opencode" ${agent === 'opencode' ? 'selected' : ''}>OpenCode</option>
        </select>
        <input type="text" class="stage-role" value="${escapeHtml(role)}" placeholder="Role name (e.g. Planner)">
        <button class="stage-remove" title="Remove">&times;</button>
    `;
    // Store template as data attribute
    item.dataset.template = template;
    item.querySelector('.stage-remove').addEventListener('click', () => {
        item.remove();
        renumberStages();
    });
    list.appendChild(item);
}

function renumberStages() {
    const items = document.querySelectorAll('#stage-list .stage-item');
    items.forEach((item, i) => {
        item.querySelector('.stage-num').textContent = i + 1;
    });
}

function getPipelineConfig() {
    const prompt = document.getElementById('pipeline-prompt').value.trim();
    if (!prompt) {
        alert('Please enter an initial prompt');
        return null;
    }

    const stageItems = document.querySelectorAll('#stage-list .stage-item');
    if (stageItems.length === 0) {
        alert('Add at least one stage');
        return null;
    }

    const stages = [];
    const agents = new Set();
    stageItems.forEach(item => {
        const agent = item.querySelector('.stage-agent').value;
        const role = item.querySelector('.stage-role').value.trim() || `Stage ${stages.length}`;
        const template = item.dataset.template || '{input}';
        stages.push({ agent, role, prompt_template: template });
        agents.add(agent);
    });

    const workDir = document.getElementById('pipeline-workdir').value.trim() || null;

    return {
        prompt,
        mode: 'pipeline',
        agents: Array.from(agents),
        working_dir: workDir,
        model_overrides: null,
        pipeline_stages: stages,
    };
}

function startPipeline() {
    const config = getPipelineConfig();
    if (!config) return;

    const startBtn = document.getElementById('pipeline-start');
    const cancelBtn = document.getElementById('pipeline-cancel');
    const resultsDiv = document.getElementById('pipeline-results');

    startBtn.disabled = true;
    cancelBtn.style.display = 'inline-block';
    resultsDiv.innerHTML = '';

    pipelineTimer = new Timer(document.getElementById('pipeline-timer'));
    pipelineTimer.begin();

    pipelineWs = createPipelineWs();

    pipelineWs.onopen = () => {
        pipelineWs.send(JSON.stringify(config));
    };

    pipelineWs.onmessage = (event) => {
        const msg = JSON.parse(event.data);

        if (msg.type === 'pipeline_stage_start') {
            const panel = createStagePanel(msg.stage, msg.role, msg.agent);
            resultsDiv.appendChild(panel);
        } else if (msg.type === 'agent_event') {
            const outputId = `stage-output-${msg.stage}`;
            appendToOutput(outputId, msg.content, msg.event_type);
        } else if (msg.type === 'pipeline_stage_complete') {
            const panel = document.getElementById(`stage-panel-${msg.stage}`);
            if (panel) {
                const badge = panel.querySelector('.stage-badge');
                badge.className = 'stage-badge completed';
                badge.textContent = `Stage ${msg.stage} - Done`;
                const meta = panel.querySelector('.agent-panel-meta');
                if (meta) {
                    const r = msg.result || {};
                    const parts = [];
                    if (r.duration_ms) parts.push(formatDuration(r.duration_ms));
                    if (r.cost_usd) parts.push(formatCost(r.cost_usd));
                    meta.innerHTML = `<span style="color: var(--success)">${parts.join(' | ') || 'Done'}</span>`;
                }
            }
        } else if (msg.type === 'pipeline_complete') {
            pipelineTimer.stop();
            startBtn.disabled = false;
            cancelBtn.style.display = 'none';
        } else if (msg.type === 'pipeline_failed') {
            pipelineTimer.stop();
            startBtn.disabled = false;
            cancelBtn.style.display = 'none';
            const panel = document.getElementById(`stage-panel-${msg.failed_stage}`);
            if (panel) {
                const badge = panel.querySelector('.stage-badge');
                badge.className = 'stage-badge failed';
                badge.textContent = `Stage ${msg.failed_stage} - Failed`;
            }
        } else if (msg.type === 'error') {
            pipelineTimer.stop();
            startBtn.disabled = false;
            cancelBtn.style.display = 'none';
            alert('Error: ' + msg.content);
        }
    };

    pipelineWs.onclose = () => {
        if (pipelineTimer) pipelineTimer.stop();
        startBtn.disabled = false;
        cancelBtn.style.display = 'none';
    };

    pipelineWs.onerror = () => {
        pipelineTimer.stop();
        startBtn.disabled = false;
        cancelBtn.style.display = 'none';
    };
}

function cancelPipeline() {
    if (pipelineWs) {
        pipelineWs.close();
        pipelineWs = null;
    }
    if (pipelineTimer) pipelineTimer.stop();
}

// Bind events
document.getElementById('pipeline-start').addEventListener('click', startPipeline);
document.getElementById('pipeline-cancel').addEventListener('click', cancelPipeline);
document.getElementById('add-stage').addEventListener('click', () => addStageItem());

// Init default stages
initStages();
