document.addEventListener('DOMContentLoaded', () => {
    // Tab switching logic
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');

    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            // Remove active class from all
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));

            // Add active class to clicked
            btn.classList.add('active');
            const targetId = btn.getAttribute('data-tab');
            document.getElementById(targetId).classList.add('active');
        });
    });

    // Fetch data
    fetch('../game_ops_output.json')
        .then(response => {
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            return response.json();
        })
        .then(data => {
            renderStats(data.stats);
            renderLeaderboard(data.leaderboard);
            renderFlagged(data.suspicious);
            renderMatchmaking(data.matchmaking);
        })
        .catch(error => {
            console.error('Error fetching data:', error);
            document.getElementById('dashboard-stats').innerHTML = `
                <div style="color: #a0a0a0; padding: 1rem; border: 1px solid #333; border-radius: 8px;">
                    Failed to load data. Make sure you are running a local server (e.g., <code>python -m http.server</code>) because of CORS restrictions with local files.
                </div>
            `;
        });
});

function renderStats(stats) {
    const statsContainer = document.getElementById('dashboard-stats');
    statsContainer.innerHTML = `
        <div class="stat-item">
            <span class="stat-value">${stats.total}</span>
            <span class="stat-label">Total Players</span>
        </div>
        <div class="stat-item">
            <span class="stat-value">${stats.clean}</span>
            <span class="stat-label">Ranked</span>
        </div>
        <div class="stat-item">
            <span class="stat-value">${stats.flagged}</span>
            <span class="stat-label">Flagged</span>
        </div>
        <div class="stat-item">
            <span class="stat-value">${stats.groups}</span>
            <span class="stat-label">Matches</span>
        </div>
    `;
}

function renderLeaderboard(leaderboardData) {
    const tbody = document.querySelector('#leaderboard-table tbody');
    tbody.innerHTML = '';

    leaderboardData.forEach(player => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td style="color: var(--text-secondary); font-weight: 600;">#${player.global_rank}</td>
            <td style="font-weight: 600;">${player.player_id}</td>
            <td style="color: var(--text-secondary);">${player.region}</td>
            <td style="font-weight: 700;">${player.score}</td>
            <td>${player.kills}</td>
            <td>${player.deaths}</td>
            <td>${player.kd_ratio}</td>
            <td style="color: var(--text-secondary);">${player.ping}ms</td>
        `;
        tbody.appendChild(tr);
    });
}

function renderFlagged(flaggedData) {
    const tbody = document.querySelector('#flagged-table tbody');
    tbody.innerHTML = '';

    flaggedData.forEach(player => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td style="font-weight: 600;">${player.player_id}</td>
            <td style="color: var(--text-secondary);">${player.match_id}</td>
            <td style="font-weight: 700;">${player.score}</td>
            <td>${player.kills}</td>
            <td>${player.deaths}</td>
            <td>${player.match_duration_seconds}</td>
            <td style="color: var(--text-secondary); font-size: 0.85rem; max-width: 300px;">${player.suspicious_reasons}</td>
        `;
        tbody.appendChild(tr);
    });
}

function renderMatchmaking(matchmakingData) {
    const container = document.getElementById('matchmaking-grid');
    container.innerHTML = '';

    matchmakingData.forEach(group => {
        const card = document.createElement('div');
        card.className = 'card';
        
        const playerTags = group.players.map(p => `<span class="player-tag">${p}</span>`).join('');

        card.innerHTML = `
            <div class="card-header">
                <span class="card-title">${group.group_id}</span>
                <span class="card-badge">${group.region}</span>
            </div>
            <div class="card-body">
                <p><span class="label">Skill Tier</span> <span class="value" style="text-transform: capitalize;">${group.skill_tier}</span></p>
                <p><span class="label">Ping Bucket</span> <span class="value" style="text-transform: capitalize;">${group.ping_bucket}</span></p>
                <p><span class="label">Avg Score</span> <span class="value">${group.avg_score}</span></p>
                <p><span class="label">Avg Ping</span> <span class="value">${group.avg_ping}ms</span></p>
                
                <div class="player-list">
                    <div style="margin-bottom: 0.5rem; color: var(--text-secondary); font-size: 0.85rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em;">Players (${group.player_count})</div>
                    ${playerTags}
                </div>
            </div>
        `;
        container.appendChild(card);
    });
}
