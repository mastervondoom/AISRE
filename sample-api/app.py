import time
import os
import asyncio
import threading
import multiprocessing
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from prometheus_client import Gauge
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="Sample API Service")

# Prometheus Custom Metrics
PROCESS_CPU_USAGE = Gauge('process_cpu_usage_percent', 'CPU usage percentage of the process')
CHAOS_ACTIVE = Gauge('chaos_active', 'Active chaos type: 0=none, 1=cpu, 2=latency, 3=secret_leak')

# Chaos state flags
cpu_chaos_active = False
latency_chaos_active = False
current_cpu_percent = 0.0
cpu_threads = []

# Background thread to compute real CPU percent of this process
def monitor_cpu():
    global current_cpu_percent
    import psutil
    p = psutil.Process()
    # Initialize CPU tracking
    p.cpu_percent(interval=None)
    while True:
        try:
            # Measure CPU percent over 1.0s interval
            current_cpu_percent = p.cpu_percent(interval=1.0)
            PROCESS_CPU_USAGE.set(current_cpu_percent)
        except Exception:
            pass
        time.sleep(1)

# Start CPU monitoring in background
monitor_thread = threading.Thread(target=monitor_cpu, daemon=True)
monitor_thread.start()

def cpu_heavy_loop():
    global cpu_chaos_active
    while cpu_chaos_active:
        # Perform arithmetic loop to generate CPU heat
        _ = 12345 * 67890

def reset_chaos_state():
    global cpu_chaos_active, latency_chaos_active, cpu_threads
    cpu_chaos_active = False
    latency_chaos_active = False
    CHAOS_ACTIVE.set(0)
    cpu_threads.clear()

@app.middleware("http")
async def latency_middleware(request: Request, call_next):
    # Apply latency spike to all requests, EXCEPT the chaos reset and HTML frontend/status routes
    if latency_chaos_active and request.url.path not in ["/chaos/reset", "/chaos/status", "/"]:
        await asyncio.sleep(0.6)  # add 600ms latency
    return await call_next(request)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/chaos/cpu")
def trigger_cpu_chaos():
    global cpu_chaos_active, cpu_threads
    if cpu_chaos_active:
        return {"status": "cpu chaos already active"}
    
    cpu_chaos_active = True
    CHAOS_ACTIVE.set(1)
    
    # Start thread count matching CPU core count
    num_cores = multiprocessing.cpu_count()
    for _ in range(num_cores):
        t = threading.Thread(target=cpu_heavy_loop, daemon=True)
        t.start()
        cpu_threads.append(t)
        
    # Auto-timeout chaos after 60 seconds
    def auto_reset():
        time.sleep(60)
        global cpu_chaos_active
        if cpu_chaos_active:
            reset_chaos_state()
            
    threading.Thread(target=auto_reset, daemon=True).start()
    return {"status": "cpu chaos triggered for 60s"}

@app.post("/chaos/latency")
def trigger_latency_chaos():
    global latency_chaos_active
    if latency_chaos_active:
        return {"status": "latency chaos already active"}
        
    latency_chaos_active = True
    CHAOS_ACTIVE.set(2)
    
    # Auto-timeout chaos after 60 seconds
    def auto_reset():
        time.sleep(60)
        global latency_chaos_active
        if latency_chaos_active:
            reset_chaos_state()
            
    threading.Thread(target=auto_reset, daemon=True).start()
    return {"status": "latency chaos triggered for 60s"}

@app.post("/chaos/leak")
def trigger_leak_chaos():
    global cpu_chaos_active, latency_chaos_active
    reset_chaos_state()
    # Log secret exposure to stdout
    print("[SECURITY_ALERT] Exposed API credential leaked: SECRET_KEY=AIzaSySecretLeakExample12345", flush=True)
    CHAOS_ACTIVE.set(3)
    return {"status": "api key leaked in logs"}

@app.post("/chaos/kill")
def trigger_kill_chaos():
    def kill_process():
        time.sleep(1)
        print("[CHAOS] Simulating production crash. Terminating container process...", flush=True)
        os._exit(1)
    threading.Thread(target=kill_process, daemon=True).start()
    return {"status": "process terminating in 1s"}

@app.post("/chaos/reset")
def trigger_reset():
    reset_chaos_state()
    return {"status": "chaos reset"}

@app.get("/chaos/status")
def get_chaos_status():
    active_state = int(CHAOS_ACTIVE._value.get())
    return {
        "cpu_chaos_active": cpu_chaos_active,
        "latency_chaos_active": latency_chaos_active,
        "chaos_active": active_state,
        "cpu_percent": current_cpu_percent
    }

# HTML Hacker Frontend Content
HTML_CONTENT = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SRE Chaos Control Portal</title>
    <link href="https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-color: #050505;
            --terminal-green: #39ff14;
            --glow-green: rgba(57, 255, 20, 0.4);
            --neon-red: #ff3131;
            --glow-red: rgba(255, 49, 49, 0.4);
            --neon-blue: #00d2ff;
            --glow-blue: rgba(0, 210, 255, 0.4);
            --neon-orange: #ff9000;
            --glow-orange: rgba(255, 144, 0, 0.4);
        }
        
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            background-color: var(--bg-color);
            color: var(--terminal-green);
            font-family: 'Share Tech Mono', monospace;
            height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            overflow: hidden;
            position: relative;
        }

        /* Scanlines Retro Overlay */
        body::before {
            content: " ";
            display: block;
            position: absolute;
            top: 0; left: 0; bottom: 0; right: 0;
            background: linear-gradient(rgba(18, 16, 16, 0) 50%, rgba(0, 0, 0, 0.25) 50%), linear-gradient(90deg, rgba(255, 0, 0, 0.06), rgba(0, 255, 0, 0.02), rgba(0, 0, 255, 0.06));
            z-index: 10;
            background-size: 100% 4px, 6px 100%;
            pointer-events: none;
        }

        .terminal-container {
            width: 90%;
            max-width: 800px;
            height: 85vh;
            border: 2px solid var(--terminal-green);
            box-shadow: 0 0 20px var(--glow-green);
            background-color: rgba(5, 5, 5, 0.95);
            border-radius: 8px;
            display: flex;
            flex-direction: column;
            overflow: hidden;
            z-index: 5;
            position: relative;
        }

        .terminal-header {
            background-color: rgba(57, 255, 20, 0.1);
            border-bottom: 2px solid var(--terminal-green);
            padding: 12px 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .terminal-title {
            font-size: 1.2rem;
            letter-spacing: 2px;
            text-transform: uppercase;
            animation: flicker 0.15s infinite;
        }

        .status-badge {
            padding: 4px 12px;
            border-radius: 4px;
            font-size: 0.9rem;
            border: 1px solid var(--terminal-green);
            background: rgba(57, 255, 20, 0.1);
        }

        .status-badge.spiced-cpu {
            color: var(--neon-red);
            border-color: var(--neon-red);
            background: rgba(255, 49, 49, 0.15);
            box-shadow: 0 0 10px var(--glow-red);
        }
        
        .status-badge.spiced-latency {
            color: var(--neon-orange);
            border-color: var(--neon-orange);
            background: rgba(255, 144, 0, 0.15);
            box-shadow: 0 0 10px var(--glow-orange);
        }

        .terminal-body {
            flex: 1;
            padding: 20px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            gap: 15px;
        }

        /* Comic Hacker Banner */
        .hacker-banner {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 20px;
            border: 1px dashed rgba(57, 255, 20, 0.3);
            padding: 12px;
            background: rgba(57, 255, 20, 0.02);
            border-radius: 6px;
        }

        .comic-icon {
            font-size: 3rem;
            filter: drop-shadow(0 0 10px var(--glow-green));
            animation: pulse 1.5s infinite alternate;
            user-select: none;
        }

        .banner-text h2 {
            font-size: 1.4rem;
            margin-bottom: 3px;
            color: var(--neon-blue);
            text-shadow: 0 0 5px var(--glow-blue);
        }

        .banner-text p {
            font-size: 0.85rem;
            color: rgba(57, 255, 20, 0.7);
        }

        /* Grid Controls */
        .controls-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
        }

        .btn-chaos {
            font-family: 'Share Tech Mono', monospace;
            font-size: 1rem;
            font-weight: bold;
            padding: 15px;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.2s ease;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 8px;
            text-transform: uppercase;
            letter-spacing: 1px;
            position: relative;
            overflow: hidden;
            background: transparent;
        }

        /* CPU Chaos Button */
        .btn-cpu {
            color: var(--neon-red);
            border: 2px solid var(--neon-red);
            box-shadow: inset 0 0 8px rgba(255, 49, 49, 0.2);
        }
        .btn-cpu:hover {
            background-color: var(--neon-red);
            color: #000;
            box-shadow: 0 0 15px var(--neon-red);
        }

        /* Latency Chaos Button */
        .btn-latency {
            color: var(--neon-orange);
            border: 2px solid var(--neon-orange);
            box-shadow: inset 0 0 8px rgba(255, 144, 0, 0.2);
        }
        .btn-latency:hover {
            background-color: var(--neon-orange);
            color: #000;
            box-shadow: 0 0 15px var(--neon-orange);
        }

        /* Leak Chaos Button */
        .btn-leak {
            color: var(--neon-orange);
            border: 2px solid var(--neon-orange);
            box-shadow: inset 0 0 8px rgba(255, 144, 0, 0.2);
        }
        .btn-leak:hover {
            background-color: var(--neon-orange);
            color: #000;
            box-shadow: 0 0 15px var(--neon-orange);
        }

        /* Kill Chaos Button */
        .btn-kill {
            color: var(--neon-red);
            border: 2px solid var(--neon-red);
            box-shadow: inset 0 0 8px rgba(255, 49, 49, 0.2);
        }
        .btn-kill:hover {
            background-color: var(--neon-red);
            color: #000;
            box-shadow: 0 0 15px var(--neon-red);
        }

        /* Reset Button */
        .btn-reset {
            grid-column: span 2;
            color: var(--neon-blue);
            border: 2px solid var(--neon-blue);
            box-shadow: inset 0 0 8px rgba(0, 210, 255, 0.2);
            padding: 12px;
        }
        .btn-reset:hover {
            background-color: var(--neon-blue);
            color: #000;
            box-shadow: 0 0 15px var(--neon-blue);
        }

        .btn-chaos:active {
            transform: scale(0.97);
        }

        .button-icon {
            font-size: 1.8rem;
            filter: drop-shadow(0 0 5px rgba(255, 255, 255, 0.3));
        }

        /* Live Terminal Monitor */
        .live-monitor {
            flex: 1;
            border: 1px solid rgba(57, 255, 20, 0.3);
            background: rgba(0, 0, 0, 0.6);
            border-radius: 6px;
            padding: 12px;
            overflow-y: auto;
            font-size: 0.85rem;
            display: flex;
            flex-direction: column;
            gap: 6px;
        }

        .log-line {
            line-height: 1.4;
            display: flex;
            gap: 10px;
        }

        .log-timestamp {
            color: var(--neon-blue);
        }

        .log-tag {
            color: var(--neon-orange);
        }

        /* Retro Arcade Remediation Overlay */
        .remediation-overlay {
            position: fixed;
            top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(5, 5, 5, 0.95);
            z-index: 100;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            opacity: 0;
            pointer-events: none;
            transition: opacity 0.4s ease;
        }

        .remediation-overlay.active {
            opacity: 1;
            pointer-events: auto;
        }

        .pacman-track {
            position: relative;
            width: 80%;
            max-width: 600px;
            height: 100px;
            border-bottom: 4px dashed var(--terminal-green);
            margin-bottom: 40px;
            overflow: hidden;
        }

        .pacman-sprite {
            width: 50px;
            height: 50px;
            background: #f3f307;
            border-radius: 50%;
            position: absolute;
            bottom: 10px;
            left: -60px;
        }

        .pacman-sprite::after {
            content: '';
            display: block;
            width: 0;
            height: 0;
            border: 25px solid transparent;
            border-right-color: #050505;
            border-radius: 50%;
            position: absolute;
            top: 0; left: 0;
            animation: pacman-chomp 0.25s infinite;
        }

        .ghost-sprite {
            position: absolute;
            bottom: 10px;
            font-size: 2.2rem;
            filter: drop-shadow(0 0 10px rgba(255, 255, 255, 0.4));
        }

        .ghost-cpu { left: 25%; color: var(--neon-red); }
        .ghost-latency { left: 50%; color: var(--neon-orange); }
        .ghost-leak { left: 75%; color: var(--neon-blue); }

        .arcade-banner {
            font-size: 2rem;
            color: var(--terminal-green);
            text-shadow: 0 0 15px var(--glow-green);
            text-transform: uppercase;
            text-align: center;
            opacity: 0;
            transform: translateY(20px);
            font-weight: bold;
            letter-spacing: 2px;
        }

        /* Animations */
        @keyframes pacman-chomp {
            0%, 100% { border-right-color: transparent; }
            50% { border-right-color: #050505; }
        }

        @keyframes pacman-run {
            0% { left: -60px; }
            100% { left: 100%; }
        }

        @keyframes ghost-pop {
            0% { transform: scale(1); opacity: 1; }
            100% { transform: scale(0); opacity: 0; }
        }

        @keyframes banner-reveal {
            0% { opacity: 0; transform: translateY(20px); }
            100% { opacity: 1; transform: translateY(0); }
        }

        @keyframes pulse {
            0% { transform: scale(1); filter: drop-shadow(0 0 3px var(--glow-green)); }
            100% { transform: scale(1.05); filter: drop-shadow(0 0 10px var(--glow-green)); }
        }

        @keyframes flicker {
            0% { opacity: 0.97; }
            50% { opacity: 1; }
            100% { opacity: 0.98; }
        }

        /* Responsive */
        @media (max-width: 600px) {
            .controls-grid {
                grid-template-columns: 1fr;
            }
            .btn-reset {
                grid-column: span 1;
            }
            .terminal-container {
                height: 95vh;
            }
        }
    </style>
</head>
<body>
    <div class="terminal-container">
        <div class="terminal-header">
            <div class="terminal-title">>_ CHAOS_INJECTOR_V2.0.0</div>
            <div class="status-badge" id="system-status">SYS_HEALTH: OK</div>
        </div>
        <div class="terminal-body">
            
            <div class="hacker-banner">
                <div class="comic-icon">💀👾</div>
                <div class="banner-text">
                    <h2>CHAOS INJECTION TERMINAL</h2>
                    <p>Trigger synthetic incident simulations. Watch the SRE agent auto-detect and remediate in real time.</p>
                </div>
            </div>

            <div class="live-monitor" id="log-monitor">
                <div class="log-line">
                    <span class="log-timestamp">[SYSTEM START]</span>
                    <span class="log-tag">[MONITOR]</span>
                    <span>Monitoring initialized. Steady state verified.</span>
                </div>
            </div>

            <div class="controls-grid">
                <button class="btn-chaos btn-cpu" onclick="triggerChaos('cpu')">
                    <span class="button-icon">💥💣</span>
                    <span>Crash Website CPU (Spike 60s)</span>
                </button>
                <button class="btn-chaos btn-latency" onclick="triggerChaos('latency')">
                    <span class="button-icon">🐢⏳</span>
                    <span>Inject Latency (+600ms)</span>
                </button>
                <button class="btn-chaos btn-leak" onclick="triggerChaos('leak')">
                    <span class="button-icon">🔑🔓</span>
                    <span>Expose API Secret</span>
                </button>
                <button class="btn-chaos btn-kill" onclick="triggerChaos('kill')">
                    <span class="button-icon">💀🛑</span>
                    <span>Crash Website (Kill)</span>
                </button>
                <button class="btn-chaos btn-reset" onclick="triggerChaos('reset')">
                    <span class="button-icon">🛡️⚡</span>
                    <span>Manual Override (Reset Stack)</span>
                </button>
            </div>

        </div>
    </div>

    <!-- Retro Pacman Overlay -->
    <div class="remediation-overlay" id="remediation-overlay">
        <div class="pacman-track">
            <div class="pacman-sprite" id="pacman-sprite"></div>
            <div class="ghost-sprite ghost-cpu" id="ghost-cpu">💥</div>
            <div class="ghost-sprite ghost-latency" id="ghost-latency">🐢</div>
            <div class="ghost-sprite ghost-leak" id="ghost-leak">🔑</div>
        </div>
        <div class="arcade-banner" id="arcade-banner">REMEDIATION SUCCESS: HACKER DEFEATED!</div>
    </div>

    <script>
        const logMonitor = document.getElementById('log-monitor');
        const systemStatusBadge = document.getElementById('system-status');
        let currentChaos = 'none';

        function addLog(tag, message, color = '') {
            const now = new Date();
            const timeStr = now.toTimeString().split(' ')[0];
            
            const line = document.createElement('div');
            line.className = 'log-line';
            if (color) line.style.color = color;
            
            line.innerHTML = `
                <span class="log-timestamp">[${timeStr}]</span>
                <span class="log-tag">[${tag}]</span>
                <span>${message}</span>
            `;
            
            logMonitor.appendChild(line);
            logMonitor.scrollTop = logMonitor.scrollHeight;
        }

        async function triggerChaos(type) {
            addLog('INJECTOR', `Executing payload command: ${type.toUpperCase()}...`, 'var(--neon-blue)');
            try {
                const response = await fetch(`/chaos/${type}`, { method: 'POST' });
                const data = await response.json();
                
                if (response.ok) {
                    addLog('INJECTOR', `INJECTION ACTION EXECUTED: ${JSON.stringify(data)}`, 'var(--terminal-green)');
                } else {
                    addLog('ERROR', `INJECTION ERROR: Status ${response.status}`, 'var(--neon-red)');
                }
            } catch (err) {
                addLog('ERROR', `CONNECTION LOST: ${err.message}`, 'var(--neon-red)');
            }
        }

        function triggerPacmanRemediationAnimation() {
            const overlay = document.getElementById('remediation-overlay');
            const pacman = document.getElementById('pacman-sprite');
            const ghostCpu = document.getElementById('ghost-cpu');
            const ghostLatency = document.getElementById('ghost-latency');
            const ghostLeak = document.getElementById('ghost-leak');
            const banner = document.getElementById('arcade-banner');
            
            // Reset animation states
            pacman.style.animation = 'none';
            ghostCpu.style.animation = 'none';
            ghostLatency.style.animation = 'none';
            ghostLeak.style.animation = 'none';
            banner.style.animation = 'none';
            
            // Force browser reflow to reset DOM animations
            void pacman.offsetWidth;
            
            // Activate screen overlay
            overlay.classList.add('active');
            addLog('SYSTEM', 'SRE AGENT REMEDIATION ACTIVE: COMMENCING HEALING SEQUENCE...', 'var(--neon-blue)');
            
            // Start chomper run
            pacman.style.animation = 'pacman-run 3s linear forwards';
            
            // Pop / eat icons as Pacman reaches their track coordinates
            setTimeout(() => {
                ghostCpu.style.animation = 'ghost-pop 0.2s ease forwards';
                addLog('REMEDY', 'CLEANING UP CORRUPTED CPU PROCESSES...', 'var(--neon-red)');
            }, 900); // 30% of 3s
            
            setTimeout(() => {
                ghostLatency.style.animation = 'ghost-pop 0.2s ease forwards';
                addLog('REMEDY', 'PURGING DELAYED LATENCY MIDDLEWARE...', 'var(--neon-orange)');
            }, 1650); // 55% of 3s
            
            setTimeout(() => {
                ghostLeak.style.animation = 'ghost-pop 0.2s ease forwards';
                addLog('REMEDY', 'ROTATING SECRETS & CLAMPING EXPOSED CREDENTIALS...', 'var(--neon-blue)');
            }, 2400); // 80% of 3s
            
            // Reveal retro victory banner
            setTimeout(() => {
                banner.style.animation = 'banner-reveal 0.5s ease forwards';
                addLog('SYSTEM', 'HACKER FAIL: OPERATIONAL INTEGRITY RESTORED.', 'var(--terminal-green)');
            }, 2800);
            
            // Dismiss overlay
            setTimeout(() => {
                overlay.classList.remove('active');
            }, 5500);
        }

        async function pollStatus() {
            try {
                const response = await fetch('/chaos/status');
                if (!response.ok) {
                    throw new Error('Unresponsive');
                }
                const data = await response.json();
                
                // Update badge state
                if (data.chaos_active === 1) {
                    if (currentChaos !== 'cpu') {
                        currentChaos = 'cpu';
                        addLog('MONITOR', 'ALERT! HIGH THREAD CPU SATURATION REGISTERED', 'var(--neon-red)');
                    }
                    systemStatusBadge.textContent = 'SYS_HEALTH: CPU_SPIKED';
                    systemStatusBadge.className = 'status-badge spiced-cpu';
                    if (Math.random() > 0.8) {
                        addLog('METRIC', `CPU CORE SATURATION: ${data.cpu_percent.toFixed(1)}%`, 'var(--neon-red)');
                    }
                } else if (data.chaos_active === 2) {
                    if (currentChaos !== 'latency') {
                        currentChaos = 'latency';
                        addLog('MONITOR', 'ALERT! INJECTED NETWORK INTERFERENCE DETECTED', 'var(--neon-orange)');
                    }
                    systemStatusBadge.textContent = 'SYS_HEALTH: LATENCY_DELAYED';
                    systemStatusBadge.className = 'status-badge spiced-latency';
                    if (Math.random() > 0.8) {
                        addLog('METRIC', `RESPONSE LATENCY: +600ms`, 'var(--neon-orange)');
                    }
                } else if (data.chaos_active === 3) {
                    if (currentChaos !== 'leak') {
                        currentChaos = 'leak';
                        addLog('SECURITY', 'CRITICAL! API CREDENTIAL EXPOSED IN PUBLIC LOG STREAM!', 'var(--neon-orange)');
                        addLog('SECURITY', 'KEY SCANNER HIT: SECRET_KEY=AIzaSySecretLeakExample12345', 'var(--neon-red)');
                    }
                    systemStatusBadge.textContent = 'SYS_HEALTH: SECRET_EXPOSED';
                    systemStatusBadge.className = 'status-badge spiced-cpu';
                } else {
                    if (currentChaos !== 'none') {
                        const previousChaos = currentChaos;
                        currentChaos = 'none';
                        addLog('MONITOR', 'REMEDIATION VERIFIED. STEADY STATE RESTORED.', 'var(--terminal-green)');
                        
                        // Trigger Pacman animation on recovery
                        if (previousChaos !== 'none') {
                            triggerPacmanRemediationAnimation();
                        }
                    }
                    systemStatusBadge.textContent = 'SYS_HEALTH: OK';
                    systemStatusBadge.className = 'status-badge';
                }
            } catch (err) {
                if (currentChaos !== 'down') {
                    currentChaos = 'down';
                    addLog('MONITOR', 'CRITICAL FATAL: TARGET ENDPOINT IS OFFLINE / UNREACHABLE!', 'var(--neon-red)');
                    addLog('MONITOR', 'DIAGNOSIS: PROCESS CRASH / CONTAINER STOPPED', 'var(--neon-red)');
                    systemStatusBadge.textContent = 'SYS_HEALTH: OFFLINE';
                    systemStatusBadge.className = 'status-badge spiced-cpu';
                }
            }
        }

        // Start status polling every 1.5s
        setInterval(pollStatus, 1500);
        addLog('SYSTEM', 'Chaos control shell active. Awaiting injection execution.');
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def index():
    return HTML_CONTENT

# Initialize Prometheus FastAPI Instrumentator
instrumentator = Instrumentator()
instrumentator.instrument(app).expose(app)
