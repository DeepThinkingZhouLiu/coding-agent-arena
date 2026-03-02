// App router and initialization

// View switching
const navTabs = document.querySelectorAll('.nav-tab');
const views = document.querySelectorAll('.view');

navTabs.forEach(tab => {
    tab.addEventListener('click', () => {
        const viewName = tab.dataset.view;

        navTabs.forEach(t => t.classList.remove('active'));
        tab.classList.add('active');

        views.forEach(v => {
            v.style.display = v.id === `view-${viewName}` ? 'block' : 'none';
        });

        if (viewName === 'history') {
            loadHistory();
        }
    });
});

// Load agent status on startup
async function loadAgentsStatus() {
    try {
        const status = await getAgentsStatus();
        const container = document.getElementById('agents-status');
        container.innerHTML = '';
        for (const [name, info] of Object.entries(status)) {
            const dot = document.createElement('span');
            dot.className = `status-dot ${info.available ? 'available' : ''}`;
            dot.textContent = name;
            dot.title = info.message;
            container.appendChild(dot);
        }
    } catch (e) {
        console.error('Failed to load agent status:', e);
    }
}

// Init
loadAgentsStatus();
