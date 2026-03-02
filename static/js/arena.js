// Arena mode logic
let arenaWs = null;
let arenaTimer = null;

function getArenaConfig() {
    const prompt = document.getElementById('arena-prompt').value.trim();
    if (!prompt) {
        alert('Please enter a task prompt');
        return null;
    }

    const agents = [];
    document.querySelectorAll('#arena-agents input:checked').forEach(cb => {
        agents.push(cb.value);
    });
    if (agents.length < 1) {
        alert('Select at least one agent');
        return null;
    }

    const workDir = document.getElementById('arena-workdir').value.trim() || null;
    const modelOverrides = {};
    const claudeModel = document.getElementById('arena-model-claude').value.trim();
    const codexModel = document.getElementById('arena-model-codex').value.trim();
    if (claudeModel) modelOverrides.claude = claudeModel;
    if (codexModel) modelOverrides.codex = codexModel;

    return {
        prompt,
        mode: 'arena',
        agents,
        working_dir: workDir,
        model_overrides: Object.keys(modelOverrides).length > 0 ? modelOverrides : null,
        pipeline_stages: null,
    };
}

function startArena() {
    const config = getArenaConfig();
    if (!config) return;

    const startBtn = document.getElementById('arena-start');
    const cancelBtn = document.getElementById('arena-cancel');
    const resultsDiv = document.getElementById('arena-results');

    startBtn.disabled = true;
    cancelBtn.style.display = 'inline-block';
    resultsDiv.innerHTML = '';

    // Create panels for each agent
    const panels = {};
    config.agents.forEach(agent => {
        const panel = createAgentPanel(agent);
        resultsDiv.appendChild(panel);
        panels[agent] = panel;
    });

    // Start timer
    arenaTimer = new Timer(document.getElementById('arena-timer'));
    arenaTimer.begin();

    // Connect WebSocket
    arenaWs = createArenaWs();

    arenaWs.onopen = () => {
        arenaWs.send(JSON.stringify(config));
    };

    arenaWs.onmessage = (event) => {
        const msg = JSON.parse(event.data);

        if (msg.type === 'agent_event') {
            const outputId = `output-${msg.agent}`;
            appendToOutput(outputId, msg.content, msg.event_type);
        } else if (msg.type === 'arena_complete') {
            arenaTimer.stop();
            startBtn.disabled = false;
            cancelBtn.style.display = 'none';

            // Update panel footers with results
            for (const [agent, result] of Object.entries(msg.results || {})) {
                const metaEl = panels[agent]?.querySelector('.agent-panel-meta');
                if (metaEl) metaEl.innerHTML = '<span style="color: var(--success)">Done</span>';

                const footerEl = document.getElementById(`footer-${agent}`);
                if (footerEl) {
                    const parts = [];
                    if (result.duration_ms) parts.push(`Time: ${formatDuration(result.duration_ms)}`);
                    if (result.cost_usd) parts.push(`Cost: ${formatCost(result.cost_usd)}`);
                    if (result.num_turns) parts.push(`Turns: ${result.num_turns}`);
                    if (result.error) parts.push(`Error: ${result.error}`);
                    footerEl.textContent = parts.join('  |  ');
                }
            }
        } else if (msg.type === 'error') {
            arenaTimer.stop();
            startBtn.disabled = false;
            cancelBtn.style.display = 'none';
            alert('Error: ' + msg.content);
        }
    };

    arenaWs.onclose = () => {
        if (arenaTimer) arenaTimer.stop();
        startBtn.disabled = false;
        cancelBtn.style.display = 'none';
    };

    arenaWs.onerror = () => {
        arenaTimer.stop();
        startBtn.disabled = false;
        cancelBtn.style.display = 'none';
    };
}

function cancelArena() {
    if (arenaWs) {
        arenaWs.close();
        arenaWs = null;
    }
    if (arenaTimer) arenaTimer.stop();
}

// Bind events
document.getElementById('arena-start').addEventListener('click', startArena);
document.getElementById('arena-cancel').addEventListener('click', cancelArena);
