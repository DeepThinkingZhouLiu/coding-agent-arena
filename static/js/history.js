// History page logic

async function loadHistory() {
    const container = document.getElementById('history-list');
    container.innerHTML = '<div style="color: var(--text-muted)">Loading...</div>';

    try {
        const tasks = await getTaskHistory();
        if (tasks.length === 0) {
            container.innerHTML = '<div style="color: var(--text-muted); padding: 2rem; text-align: center">No tasks yet. Run an Arena or Pipeline to see history.</div>';
            return;
        }

        container.innerHTML = '';
        tasks.forEach(task => {
            const item = document.createElement('div');
            item.className = 'history-item';

            const agents = (task.agents || []).map(a => {
                return `<span class="agent-badge ${a}" title="${a}"></span>`;
            }).join('');

            const time = task.created_at ? new Date(task.created_at).toLocaleString() : '';
            const promptPreview = task.prompt.length > 80 ? task.prompt.slice(0, 80) + '...' : task.prompt;

            item.innerHTML = `
                <span class="history-mode ${task.mode}">${task.mode}</span>
                <span class="history-prompt">${escapeHtml(promptPreview)}</span>
                <span class="history-agents">${agents}</span>
                <span class="history-time">${time}</span>
            `;

            item.addEventListener('click', () => showTaskDetail(task.id));
            container.appendChild(item);
        });
    } catch (e) {
        container.innerHTML = `<div style="color: var(--danger)">Failed to load history: ${e.message}</div>`;
    }
}

async function showTaskDetail(taskId) {
    try {
        const data = await getTaskDetail(taskId);
        const task = data.task;
        const runs = data.runs || [];

        const container = document.getElementById('history-list');

        // Build detail view
        let html = `
            <div style="margin-bottom: 1rem">
                <button class="btn btn-secondary" onclick="loadHistory()">Back to list</button>
            </div>
            <div class="config-panel">
                <h2>${task.mode.toUpperCase()} - ${task.status}</h2>
                <pre style="background: var(--bg); padding: 1rem; border-radius: var(--radius); margin: 0.5rem 0; white-space: pre-wrap;">${escapeHtml(task.prompt)}</pre>
                <div style="color: var(--text-muted); font-size: 0.8rem; margin-top: 0.5rem">
                    Created: ${new Date(task.created_at).toLocaleString()} | Agents: ${task.agents.join(', ')}
                </div>
            </div>
        `;

        if (task.mode === 'arena') {
            html += '<div class="arena-grid">';
            runs.forEach(run => {
                html += `
                    <div class="agent-panel">
                        <div class="agent-panel-header">
                            <div class="agent-name">
                                <span class="agent-badge ${run.agent}"></span>
                                ${run.agent}
                            </div>
                            <span class="stage-badge ${run.status}">${run.status}</span>
                        </div>
                        <div class="agent-panel-output">${escapeHtml(run.output || '(no output)')}</div>
                        <div class="agent-panel-footer">
                            ${run.duration_ms ? 'Time: ' + formatDuration(run.duration_ms) : ''}
                            ${run.cost_usd ? ' | Cost: ' + formatCost(run.cost_usd) : ''}
                            ${run.error ? ' | Error: ' + run.error : ''}
                        </div>
                    </div>
                `;
            });
            html += '</div>';
        } else {
            runs.forEach(run => {
                html += `
                    <div class="pipeline-stage-panel">
                        <div class="pipeline-stage-header">
                            <div class="stage-info">
                                <span class="stage-badge ${run.status}">Stage ${run.stage}</span>
                                <strong>${run.stage_role || ''}</strong>
                                <span style="color: var(--text-muted)">- ${run.agent}</span>
                            </div>
                            <span>${run.duration_ms ? formatDuration(run.duration_ms) : ''}</span>
                        </div>
                        <div class="pipeline-stage-output">${escapeHtml(run.output || '(no output)')}</div>
                    </div>
                `;
            });
        }

        container.innerHTML = html;
    } catch (e) {
        alert('Failed to load task detail: ' + e.message);
    }
}
