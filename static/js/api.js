// WebSocket + HTTP helpers

function getWsUrl(path) {
    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    return `${proto}//${location.host}${path}`;
}

function createArenaWs() {
    return new WebSocket(getWsUrl('/api/arena/ws'));
}

function createPipelineWs() {
    return new WebSocket(getWsUrl('/api/pipeline/ws'));
}

async function fetchJson(url) {
    const resp = await fetch(url);
    return resp.json();
}

async function getAgentsStatus() {
    return fetchJson('/api/agents/status');
}

async function getTaskHistory(limit = 50) {
    return fetchJson(`/api/tasks?limit=${limit}`);
}

async function getTaskDetail(taskId) {
    return fetchJson(`/api/tasks/${taskId}`);
}
