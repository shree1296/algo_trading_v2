<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Target Dashboard · 3 Rows</title>
    <style>
        :root {
            --bg-main: #0d1117;
            --bg-card: #161b22;
            --bg-card-lighter: #1c2433;
            --border-color: #30363d;
            --text-main: #f0f6fc;
            --text-muted: #8b949e;

            --accent-cyan: #58a6ff;
            --accent-green: #3fb950;
            --accent-red: #f85149;
            --accent-purple: #bc8cff;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            background-color: var(--bg-main);
            color: var(--text-main);
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
            font-size: 12px;
            padding: 20px;
            display: flex;
            justify-content: center;
            min-height: 100vh;
        }

        .dashboard-wrapper {
            max-width: 1400px;
            width: 100%;
        }

        /* --- MAIN DASHBOARD GRID --- */
        .main-content {
            display: flex;
            flex-direction: column;
            gap: 15px;
        }

        /* Grid System */
        .grid-row {
            display: grid;
            gap: 15px;
        }
        .grid-row-1 {
            grid-template-columns: 1fr 1fr;
        }
        .grid-row-2 {
            grid-template-columns: 1fr 1fr 1fr;
        }
        .grid-row-3 {
            grid-template-columns: 1fr;
        }

        /* Card Base */
        .card {
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 15px;
            display: flex;
            flex-direction: column;
            gap: 12px;
        }
        .card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-weight: 600;
            font-size: 13px;
            color: var(--text-main);
            letter-spacing: 0.5px;
        }
        .badge {
            font-size: 10px;
            padding: 2px 8px;
            border-radius: 10px;
            background: #21262d;
            color: var(--text-muted);
        }
        .badge.green {
            background: #23863626;
            color: var(--accent-green);
            border: 1px solid #23863640;
        }
        .badge.red {
            background: #da363326;
            color: var(--accent-red);
            border: 1px solid #da363340;
        }

        /* --- SCANNER HEADER --- */
        .scanner-header-right {
            color: var(--text-muted);
            font-family: monospace;
            font-size: 12px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .scanner-header-right strong {
            color: var(--text-main);
        }

        /* --- WIDGET: CURRENT DECISION --- */
        .header-icons {
            display: flex;
            gap: 10px;
            align-items: center;
            color: var(--text-muted);
        }
        .decision-main-grid {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr;
            gap: 24px;
            padding: 10px 0;
        }
        .decision-block {
            display: flex;
            flex-direction: column;
            gap: 6px;
        }
        .decision-block .label {
            font-size: 10px;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .decision-block .value-lg {
            font-size: 22px;
            font-weight: 500;
            color: var(--text-main);
        }
        .decision-block .sub-value {
            font-size: 12px;
            color: var(--text-muted);
        }
        .decision-block .sub-value.red {
            color: var(--accent-red);
        }

        .pill {
            display: inline-block;
            padding: 4px 14px;
            border-radius: 16px;
            font-size: 14px;
            font-weight: 600;
            width: fit-content;
        }
        .pill.green {
            background: var(--accent-green);
            color: #000;
        }
        .pill.red {
            background: var(--accent-red);
            color: #000;
        }
        .layer-tag {
            color: var(--text-muted);
            font-size: 11px;
            margin-top: 2px;
        }

        .stats-6-grid {
            display: grid;
            grid-template-columns: repeat(6, 1fr);
            gap: 10px;
            background: var(--bg-card-lighter);
            padding: 12px 10px;
            border-radius: 6px;
        }
        .stat-item {
            display: flex;
            flex-direction: column;
            gap: 6px;
        }
        .stat-item .s-label {
            font-size: 9px;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            font-weight: 500;
        }
        .stat-item .s-value {
            font-size: 15px;
            font-weight: 500;
        }
        .stat-item .s-value.green {
            color: var(--accent-green);
        }
        .stat-item .s-value.blue {
            color: var(--accent-cyan);
        }
        .stat-item .s-value.purple {
            color: var(--accent-purple);
        }
        .stat-item .s-value.cyan {
            color: #22d3ee;
        }
        .stat-item .s-value.red {
            color: var(--accent-red);
        }
        .stat-bar {
            width: 100%;
            height: 2px;
            background: #1c2433;
            border-radius: 2px;
        }
        .stat-bar .fill {
            height: 100%;
            border-radius: 2px;
        }
        .stat-bar .fill.green {
            background: var(--accent-green);
        }
        .stat-bar .fill.blue {
            background: var(--accent-cyan);
        }
        .stat-bar .fill.purple {
            background: var(--accent-purple);
        }
        .stat-bar .fill.cyan {
            background: #22d3ee;
        }
        .stat-bar .fill.red {
            background: var(--accent-red);
        }

        .pipeline-container {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            position: relative;
            padding: 5px 0;
        }
        .pipeline-steps {
            display: flex;
            flex: 1;
            justify-content: space-between;
            position: relative;
        }
        .pipeline-steps::before {
            content: '';
            position: absolute;
            top: 11px;
            left: 30px;
            right: 30px;
            height: 2px;
            background: #30363d;
            z-index: 0;
        }
        .pipeline-step {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 4px;
            position: relative;
            z-index: 1;
            width: 20px;
        }
        .step-circle {
            width: 22px;
            height: 22px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            background: var(--bg-card);
            border: 2px solid #30363d;
            font-size: 10px;
            font-weight: bold;
            color: transparent;
        }
        .step-circle.success {
            border-color: var(--accent-green);
            color: var(--accent-green);
            background: var(--bg-card);
        }
        .step-circle.fail {
            border-color: var(--accent-red);
            color: var(--accent-red);
            background: var(--bg-card);
        }
        .pipeline-label {
            font-size: 9px;
            color: var(--text-muted);
            white-space: nowrap;
            margin-top: 4px;
        }
        .pipeline-count {
            color: var(--text-muted);
            font-size: 11px;
            font-weight: 500;
            padding-left: 10px;
        }

        .rejection-details-box {
            background: var(--bg-card-lighter);
            padding: 12px;
            border-radius: 6px;
            display: flex;
            flex-direction: column;
            gap: 10px;
        }
        .rej-header {
            font-size: 10px;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 4px;
        }
        .rej-row-1 {
            display: grid;
            grid-template-columns: 1fr 1fr 2fr;
            gap: 15px;
        }
        .rej-row-2 {
            display: flex;
            gap: 30px;
            padding-top: 10px;
            border-top: 1px solid #30363d;
        }
        .rej-item {
            display: flex;
            flex-direction: column;
            gap: 2px;
        }
        .rej-item .label {
            font-size: 10px;
            color: var(--text-muted);
        }
        .rej-item .value {
            font-size: 12px;
            font-weight: 500;
            color: var(--text-main);
        }
        .rej-item .value.red {
            color: var(--accent-red);
        }

        /* --- WIDGET: LIVE SCANNER --- */
        .scanner-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 11px;
        }
        .scanner-table th {
            text-align: left;
            color: var(--text-muted);
            padding: 6px 8px;
            border-bottom: 1px solid var(--border-color);
            font-weight: 500;
        }
        .scanner-table td {
            padding: 8px;
            border-bottom: 1px solid #161b22;
        }
        .scanner-table tr:nth-child(even) {
            background: #0d1117;
        }
        .rank-1 {
            color: #ffca28;
            font-weight: bold;
        }
        .rank-2 {
            color: #ccc;
            font-weight: bold;
        }
        .rank-3 {
            color: #cd7f32;
            font-weight: bold;
        }
        .score-stars {
            color: #ffca28;
            letter-spacing: 1px;
            font-size: 10px;
        }
        .trend-up {
            color: var(--accent-green);
        }
        .trend-down {
            color: var(--accent-red);
        }

        /* --- WIDGET: PORTFOLIO --- */
        .portfolio-grid {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr 1fr;
            gap: 10px;
        }
        .p-item {
            background: var(--bg-card-lighter);
            padding: 8px;
            border-radius: 6px;
            text-align: center;
        }
        .p-item .p-val {
            font-size: 13px;
            font-weight: 600;
            color: var(--text-main);
        }
        .p-item .p-label {
            font-size: 9px;
            color: var(--text-muted);
            text-transform: uppercase;
        }
        .p-item .p-val.green {
            color: var(--accent-green);
        }
        .pnl-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin-top: 10px;
        }
        .pnl-box {
            background: var(--bg-card-lighter);
            padding: 10px;
            border-radius: 6px;
            display: flex;
            flex-direction: column;
        }
        .pnl-box .label {
            font-size: 9px;
            color: var(--text-muted);
        }

        /* --- WIDGET: WINNING EDGE --- */
        .edge-stats {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr 1fr;
            gap: 8px;
            margin-bottom: 10px;
        }
        .edge-stat-box {
            background: var(--bg-card-lighter);
            padding: 8px;
            border-radius: 6px;
            text-align: center;
        }
        .edge-stat-box .num {
            font-size: 16px;
            font-weight: 700;
            color: var(--accent-cyan);
        }
        .edge-stat-box .desc {
            font-size: 9px;
            color: var(--text-muted);
            text-transform: uppercase;
        }
        .edge-chart {
            display: flex;
            align-items: flex-end;
            justify-content: space-between;
            height: 50px;
            padding-top: 5px;
            border-top: 1px solid var(--border-color);
        }
        .edge-bar {
            width: 6px;
            border-radius: 2px;
            background: var(--accent-cyan);
            opacity: 0.7;
        }
        .edge-bar:nth-child(1) {
            height: 70%;
        }
        .edge-bar:nth-child(2) {
            height: 50%;
        }
        .edge-bar:nth-child(3) {
            height: 80%;
        }
        .edge-bar:nth-child(4) {
            height: 40%;
        }
        .edge-bar:nth-child(5) {
            height: 90%;
        }
        .edge-bar:nth-child(6) {
            height: 60%;
        }
        .edge-bar:nth-child(7) {
            height: 30%;
        }
        .edge-bar:nth-child(8) {
            height: 75%;
        }
        .edge-bar:nth-child(9) {
            height: 55%;
        }
        .edge-bar:nth-child(10) {
            height: 85%;
        }
        .edge-bar:nth-child(11) {
            height: 45%;
        }
        .edge-bar:nth-child(12) {
            height: 65%;
        }
        .edge-bar:nth-child(13) {
            height: 72%;
        }
        .edge-bar:nth-child(14) {
            height: 48%;
        }
        .edge-bar:nth-child(15) {
            height: 88%;
        }
        .edge-bar:nth-child(16) {
            height: 38%;
        }
        .edge-bar:nth-child(17) {
            height: 92%;
        }
        .edge-bar:nth-child(18) {
            height: 56%;
        }
        .edge-bar:nth-child(19) {
            height: 34%;
        }
        .edge-bar:nth-child(20) {
            height: 78%;
        }
        .edge-bar:nth-child(21) {
            height: 52%;
        }
        .edge-bar:nth-child(22) {
            height: 82%;
        }
        .edge-bar:nth-child(23) {
            height: 44%;
        }
        .edge-bar:nth-child(24) {
            height: 68%;
        }
        .edge-bar:nth-child(25) {
            height: 95%;
        }

        /* --- WIDGET: EXECUTION STATUS --- */
        .exec-summary {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr 1fr;
            gap: 10px;
        }
        .exec-item {
            background: var(--bg-card-lighter);
            padding: 8px;
            border-radius: 6px;
            text-align: center;
        }
        .exec-item .val {
            font-size: 16px;
            font-weight: 700;
        }
        .exec-item .val.green {
            color: var(--accent-green);
        }
        .exec-item .val.yellow {
            color: #d29922;
        }
        .exec-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 11px;
            margin-top: 5px;
        }
        .exec-table th,
        .exec-table td {
            padding: 6px 4px;
            text-align: center;
            border-bottom: 1px solid #161b22;
        }
        .exec-table th {
            color: var(--text-muted);
            font-weight: 400;
        }
        .exec-table tr:nth-child(even) {
            background: #0d1117;
        }
        .pending {
            color: var(--accent-red);
        }

        /* --- WIDGET: AI REASONING --- */
        .ai-grid {
            display: flex;
            flex-wrap: nowrap;
            justify-content: space-between;
            gap: 12px;
        }
        .ai-box {
            background: var(--bg-card-lighter);
            padding: 10px 12px;
            border-radius: 6px;
            flex: 1;
            text-align: center;
            min-width: 0;
        }
        .ai-box .ai-title {
            font-size: 10px;
            color: var(--text-muted);
            text-transform: uppercase;
            white-space: nowrap;
        }
        .ai-box .ai-val {
            font-size: 12px;
            font-weight: 500;
            margin-top: 4px;
            white-space: nowrap;
        }

        /* --- RESPONSIVE --- */
        @media (max-width: 1024px) {
            .grid-row-1 {
                grid-template-columns: 1fr;
            }
            .grid-row-2 {
                grid-template-columns: 1fr 1fr;
            }
            .ai-grid {
                flex-wrap: wrap;
            }
            .stats-6-grid {
                grid-template-columns: repeat(3, 1fr);
            }
            .decision-main-grid {
                grid-template-columns: 1fr;
                gap: 15px;
            }
            .rej-row-1 {
                grid-template-columns: 1fr 1fr;
            }
            .rej-row-2 {
                flex-wrap: wrap;
                gap: 15px;
            }
            .pipeline-steps::before {
                display: none;
            }
        }
        @media (max-width: 768px) {
            .grid-row-2 {
                grid-template-columns: 1fr;
            }
            .stats-6-grid {
                grid-template-columns: repeat(2, 1fr);
            }
            .rej-row-1 {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>

    <div class="dashboard-wrapper">
        <div class="main-content">

            <!-- ROW 1: Decision + Scanner -->
            <div class="grid-row grid-row-1">

                <!-- CURRENT DECISION -->
                <div class="card">
                    <div class="card-header">
                        <span>CURRENT DECISION <span class="badge green">LIVE</span></span>
                        <div class="header-icons">
                            <span>🕒 15:32:02</span>
                            <span>🔔</span>
                        </div>
                    </div>

                    <div class="decision-main-grid">
                        <div class="decision-block">
                            <div class="label">INSTRUMENT</div>
                            <div class="value-lg">NIFTY CE</div>
                            <div class="sub-value">25000 CE • 31 JUL 2026</div>
                        </div>
                        <div class="decision-block">
                            <div class="label">AI SIGNAL</div>
                            <div class="pill green">BUY CALL</div>
                            <div class="sub-value">Signal Strength<br /><strong>82.4</strong></div>
                        </div>
                        <div class="decision-block">
                            <div class="label">EXECUTION DECISION</div>
                            <div class="pill red">NO TRADE</div>
                            <div class="sub-value red">Rejected by Risk Engine</div>
                            <div class="layer-tag">LAYER 7</div>
                        </div>
                    </div>

                    <div class="stats-6-grid">
                        <div class="stat-item">
                            <div class="s-label">PROBABILITY</div>
                            <div class="s-value green">74.8%</div>
                            <div class="stat-bar"><div class="fill green"></div></div>
                        </div>
                        <div class="stat-item">
                            <div class="s-label">BRAIN SCORE</div>
                            <div class="s-value blue">81.6</div>
                            <div class="stat-bar"><div class="fill blue"></div></div>
                        </div>
                        <div class="stat-item">
                            <div class="s-label">CONFIDENCE</div>
                            <div class="s-value purple">73.2%</div>
                            <div class="stat-bar"><div class="fill purple"></div></div>
                        </div>
                        <div class="stat-item">
                            <div class="s-label">SCANNER</div>
                            <div class="s-value cyan">86.0</div>
                            <div class="stat-bar"><div class="fill cyan"></div></div>
                        </div>
                        <div class="stat-item">
                            <div class="s-label">RISK</div>
                            <div class="s-value red">FAIL</div>
                            <div class="stat-bar"><div class="fill red"></div></div>
                        </div>
                        <div class="stat-item">
                            <div class="s-label">LIQUIDITY</div>
                            <div class="s-value green">PASS</div>
                            <div class="stat-bar"><div class="fill green"></div></div>
                        </div>
                    </div>

                    <div style="font-size:10px; color:var(--text-muted); text-transform:uppercase; margin-top:4px;">PIPELINE PROGRESS</div>
                    <div class="pipeline-container">
                        <div class="pipeline-steps">
                            <div class="pipeline-step"><div class="step-circle success">✓</div><div class="pipeline-label">Scorer</div></div>
                            <div class="pipeline-step"><div class="step-circle success">✓</div><div class="pipeline-label">Probability</div></div>
                            <div class="pipeline-step"><div class="step-circle success">✓</div><div class="pipeline-label">Brain</div></div>
                            <div class="pipeline-step"><div class="step-circle success">✓</div><div class="pipeline-label">Signal</div></div>
                            <div class="pipeline-step"><div class="step-circle fail">✕</div><div class="pipeline-label">Risk</div></div>
                            <div class="pipeline-step"><div class="step-circle" style="border-color:#30363d;"></div><div class="pipeline-label">Liquidity</div></div>
                            <div class="pipeline-step"><div class="step-circle" style="border-color:#30363d;"></div><div class="pipeline-label">Capital</div></div>
                            <div class="pipeline-step"><div class="step-circle" style="border-color:#30363d;"></div><div class="pipeline-label">Execution</div></div>
                            <div class="pipeline-step"><div class="step-circle" style="border-color:#30363d;"></div><div class="pipeline-label">Broker</div></div>
                        </div>
                        <div class="pipeline-count">7 / 9</div>
                    </div>

                    <div class="rejection-details-box">
                        <div class="rej-header">REJECTION DETAILS</div>
                        <div class="rej-row-1">
                            <div class="rej-item"><div class="label">Stage</div><div class="value red">Risk Engine</div></div>
                            <div class="rej-item"><div class="label">Rule</div><div class="value red">INVALID_ACTION</div></div>
                            <div class="rej-item"><div class="label">Reason</div><div class="value red">BUY/SELL only. Signal received: NEUTRAL</div></div>
                        </div>
                        <div class="rej-row-2">
                            <div class="rej-item"><div class="label">Trace ID</div><div class="value">2926...9918218</div></div>
                            <div class="rej-item"><div class="label">Latency</div><div class="value">18 ms</div></div>
                            <div class="rej-item"><div class="label">Event</div><div class="value">SIGNAL_GEN</div></div>
                        </div>
                    </div>
                </div>

                <!-- LIVE SCANNER -->
                <div class="card">
                    <div class="card-header">
                        <div>
                            <span>LIVE SCANNER LEADERBOARD</span>
                            <span class="badge green">LIVE</span>
                        </div>
                        <div class="scanner-header-right">
                            15:32:02 <strong>▸ 3 CANDIDATES</strong>
                        </div>
                    </div>
                    <table class="scanner-table">
                        <thead>
                            <tr><th>RANK</th><th>INSTRUMENT</th><th>STRATEGY</th><th>SCORE</th><th>STRENGTH</th><th>LTP</th><th>OI</th><th>TREND</th></tr>
                        </thead>
                        <tbody>
                            <tr><td class="rank-1">1</td><td>NIFTY 25000 CE</td><td>Momentum Breakout</td><td style="color:#58a6ff;">86.0</td><td><span class="score-stars">★★★★★</span><span style="font-size:10px;color:#58a6ff;"> Very Strong</span></td><td style="color:#d29922;">128.45</td><td>1.24M</td><td class="trend-up">↑</td></tr>
                            <tr><td class="rank-2">2</td><td>BANKNIFTY 57000 CE</td><td>OI Build Up</td><td style="color:#d29922;">83.1</td><td><span class="score-stars">★★★★☆</span><span style="font-size:10px;color:#d29922;"> Very Strong</span></td><td>215.60</td><td>3.11M</td><td class="trend-up">↑</td></tr>
                            <tr><td class="rank-3">3</td><td>NIFTY 25000 PE</td><td>Reversal</td><td style="color:#bc8cff;">79.4</td><td><span class="score-stars">★★★☆☆</span><span style="font-size:10px;color:#bc8cff;"> Strong</span></td><td>96.20</td><td>98.4K</td><td class="trend-down">↓</td></tr>
                            <tr><td class="rank-other">4</td><td>BANKNIFTY 57500 PE</td><td>VWAP Pullback</td><td style="color:#8b949e;">74.8</td><td><span style="font-size:10px;color:#8b949e;"> Strong</span></td><td>142.35</td><td>87.1K</td><td class="trend-up">↑</td></tr>
                            <tr><td class="rank-other">5</td><td>NIFTY 24950 PE</td><td>Support Bounce</td><td style="color:#8b949e;">71.3</td><td><span style="font-size:10px;color:#8b949e;"> Moderate</span></td><td>62.15</td><td>76.2K</td><td class="trend-down">↓</td></tr>
                            <tr><td class="rank-other">6</td><td>FINNIFTY 21200 CE</td><td>Trend Continuation</td><td style="color:#8b949e;">69.7</td><td><span style="font-size:10px;color:#8b949e;"> Moderate</span></td><td>180.60</td><td>64.1K</td><td class="trend-up">↑</td></tr>
                            <tr><td class="rank-other">7</td><td>NIFTY 24850 CE</td><td>OI - Price Action</td><td style="color:#8b949e;">66.2</td><td><span style="font-size:10px;color:#8b949e;"> Moderate</span></td><td>48.90</td><td>59.1K</td><td class="trend-down">↓</td></tr>
                            <tr><td class="rank-other">8</td><td>BANKNIFTY 56800 CE</td><td>Breakout + Volume</td><td style="color:#8b949e;">63.5</td><td><span style="font-size:10px;color:#8b949e;"> Moderate</span></td><td>98.75</td><td>55.6K</td><td class="trend-up">↑</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>

            <!-- ROW 2: Portfolio + Edge + Execution -->
            <div class="grid-row grid-row-2">

                <!-- PORTFOLIO -->
                <div class="card">
                    <div class="card-header"><span>PORTFOLIO SUMMARY</span><span class="badge">LIVE</span></div>
                    <div class="portfolio-grid">
                        <div class="p-item"><div class="p-val">₹12,45,320</div><div class="p-label">NET CAPITAL</div></div>
                        <div class="p-item"><div class="p-val green">+₹18,400</div><div class="p-label">DAY P&L</div></div>
                        <div class="p-item"><div class="p-val">4</div><div class="p-label">OPEN POSITIONS</div></div>
                        <div class="p-item"><div class="p-val">₹2,34,550</div><div class="p-label">UTILIZED MARGIN</div></div>
                    </div>
                    <div class="pnl-grid">
                        <div class="pnl-box"><span class="label">REALIZED P&L</span><span style="font-weight:600;color:var(--accent-green);">+₹1,24,300</span></div>
                        <div class="pnl-box"><span class="label">UNREALIZED P&L</span><span style="font-weight:600;color:var(--accent-red);">-₹12,150</span></div>
                        <div class="pnl-box" style="grid-column:1/-1; flex-direction:row; justify-content:space-between; align-items:center;">
                            <span class="label">TOTAL P&L</span><span style="font-weight:600; color:var(--accent-green);">+₹1,12,150</span>
                        </div>
                    </div>
                </div>

                <!-- WINNING EDGE -->
                <div class="card">
                    <div class="card-header"><span>WINNING EDGE</span><span class="badge">LIVE</span></div>
                    <div class="edge-stats">
                        <div class="edge-stat-box"><div class="num">62.4%</div><div class="desc">STATISTICAL EDGE</div></div>
                        <div class="edge-stat-box"><div class="num">58.7%</div><div class="desc">AVG WIN RATIO</div></div>
                        <div class="edge-stat-box"><div class="num">1:2.35</div><div class="desc">R/R RATIO</div></div>
                        <div class="edge-stat-box"><div class="num">+1.18R</div><div class="desc">EXPECTANCY</div></div>
                    </div>
                    <div style="font-size:10px; color:var(--text-muted); text-transform:uppercase;">Edge Consistency (1200K)</div>
                    <div class="edge-chart">
                        <div class="edge-bar"></div><div class="edge-bar"></div><div class="edge-bar"></div>
                        <div class="edge-bar"></div><div class="edge-bar"></div><div class="edge-bar"></div>
                        <div class="edge-bar"></div><div class="edge-bar"></div><div class="edge-bar"></div>
                        <div class="edge-bar"></div><div class="edge-bar"></div><div class="edge-bar"></div>
                        <div class="edge-bar"></div><div class="edge-bar"></div><div class="edge-bar"></div>
                        <div class="edge-bar"></div><div class="edge-bar"></div><div class="edge-bar"></div>
                        <div class="edge-bar"></div><div class="edge-bar"></div><div class="edge-bar"></div>
                        <div class="edge-bar"></div><div class="edge-bar"></div><div class="edge-bar"></div>
                        <div class="edge-bar"></div>
                    </div>
                </div>

                <!-- EXECUTION STATUS -->
                <div class="card" style="border-right:3px solid var(--accent-red);">
                    <div class="card-header"><span>EXECUTION STATUS</span><span class="badge">LIVE</span></div>
                    <div class="exec-summary">
                        <div class="exec-item"><div class="val yellow">ACTIVE</div><div style="font-size:10px;color:var(--text-muted);">BROKER</div></div>
                        <div class="exec-item"><div class="val">2</div><div style="font-size:10px;color:var(--text-muted);">ORDERS</div></div>
                        <div class="exec-item"><div class="val">2</div><div style="font-size:10px;color:var(--text-muted);">POSITIONS</div></div>
                        <div class="exec-item"><div class="val green">18</div><div style="font-size:10px;color:var(--text-muted);">EXECUTION HEALTH</div></div>
                    </div>
                    <table class="exec-table">
                        <thead><tr><th>ORDERS</th><th>TODAY</th><th>SELL</th><th>REJECTED</th><th>PENDING</th><th>Avg. FILL TIME</th></tr></thead>
                        <tbody><tr><td>12</td><td>11</td><td>1</td><td>0</td><td class="pending">2</td><td>320 ms</td></tr></tbody>
                    </table>
                </div>
            </div>

            <!-- ROW 3: AI Reasoning (full width) -->
            <div class="grid-row grid-row-3">
                <div class="card" style="border-left:3px solid var(--accent-purple);">
                    <div class="card-header"><span>AI REASONING</span><span class="badge">LIVE</span></div>
                    <div class="ai-grid">
                        <div class="ai-box"><div class="ai-title">Market Context</div><div class="ai-val">Bullish Momentum</div></div>
                        <div class="ai-box"><div class="ai-title">Why This Signal</div><div class="ai-val">High Score + Strong Scanner</div></div>
                        <div class="ai-box"><div class="ai-title">Risk View</div><div class="ai-val">Acceptable Risk</div></div>
                        <div class="ai-box"><div class="ai-title">Liquidity Check</div><div class="ai-val">Sufficient Depth</div></div>
                        <div class="ai-box"><div class="ai-title">Execution Readiness</div><div class="ai-val">Ready for Execution</div></div>
                        <div class="ai-box"><div class="ai-title">Confidence</div><div class="ai-val" style="color:var(--accent-green);">73.2%</div></div>
                    </div>
                </div>
            </div>

        </div>
        <!-- end main-content -->
    </div>
    <!-- end dashboard-wrapper -->

</body>
</html>