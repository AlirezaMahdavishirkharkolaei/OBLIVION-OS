# OBLIVION OS Architecture

OBLIVION OS is **not** a new kernel or desktop environment. It is a Debian Stable (13
"trixie") live system with KDE Plasma, on top of which runs the **OBLIVION Command Center**:
a fullscreen Qt 6 / QML shell with a Python backend.

```
+---------------------------------------------------------------+
|  Boot: GRUB/isolinux -> Plymouth "oblivion" theme             |
|  Login: SDDM with "oblivion" QML greeter (PAM)                |
|  Session: "OBLIVION Command Center" (KWin + oblivion shell)   |
|           or Plasma with the shell autostarted                |
+---------------------------------------------------------------+
|  UI layer           frontend/qml  (screens, panels, widgets)  |
+------------------- context properties (QObject bridges) -----+
|  Application logic  backend/services  (Qt bridges, workers)   |
+---------------------------------------------------------------+
|  Monitoring         backend/monitoring    psutil, hwmon, /proc|
|  Network            backend/networking    psutil, iproute2, nmcli
|  Security tools     backend/security      checks, pentest     |
|  Forensics          backend/forensics     read-only analysis  |
|  Files              backend/files         safe ops + Trash    |
|  Terminal           backend/terminal      PTY + pyte          |
|  AI                 backend/ai            intents, safety, providers
|  Auth               backend/auth          libpam (ctypes)     |
|  Configuration      backend/core/config   YAML defaults+user  |
|  Logging/Storage    backend/core          rotating log, SQLite|
|  Process execution  backend/utils/proc    argv only, timeouts |
+---------------------------------------------------------------+
|  Linux: systemd, NetworkManager, PAM, KWin, Mesa              |
+---------------------------------------------------------------+
```

## Layers

| Layer | Location | Notes |
|---|---|---|
| UI | `frontend/qml` | `main.qml` hosts boot, lock and desktop layers; `screens/` one file per application screen; `components/` reusable design-system pieces; `themes/Theme.qml` singleton holds every token. |
| Application logic | `backend/services` | One QObject bridge per domain exposed as a context property (`App`, `Monitor`, `Terminal`, `Network`, `Security`, `Pentest`, `Forensics`, `Files`, `Apps`, `AI`). Long work runs on `QThreadPool` or `QProcess`, never on the UI thread. |
| System monitoring | `backend/monitoring/system_monitor.py` | `LiveSampler` (real) and `SimulatedSampler` (synthetic, labelled). Missing sensors return `None` -> "N/A". |
| Network | `backend/networking/network_info.py` | Read-only queries. Active discovery only on explicit click, only private subnets, nmap `-sn`. |
| Security tools | `backend/security` | `security_status.py` read-only posture checks; `pentest.py` tool registry, fixed scan profiles, authorization gate. |
| AI | `backend/ai` | `safety.py` classifies requests into 5 categories; `assistant.py` pipeline; `tools.py` read-only adapters; `providers.py` offline / OpenAI-compatible / Anthropic. |
| Configuration | `config/default.yaml` + `~/.config/oblivion-os/config.yaml` | Only known keys accepted; secrets never stored in config. |
| Logging | `~/.local/state/oblivion-os/oblivion.log` | Rotating, 3 x 1 MB. |
| Persistence | `~/.local/share/oblivion-os/oblivion.db` | SQLite: events, scans, AI history, app usage, evidence. Mode 0600. |

## Key decisions

1. **PySide6 rather than C++ Qt.** Faster iteration, the backend is Python anyway (psutil),
   and Debian 13 packages PySide6, so the live image needs no pip at runtime.
2. **Embedded terminal = real PTY + pyte, rendered in QML.** A `QTermWidget` QML binding is
   not packaged for Qt 6 in Debian; pyte gives full VT100/xterm emulation of a real shell.
   Konsole is still installed and launchable from the dock for heavy terminal work.
3. **Login is done by SDDM**, the real display manager, with an OBLIVION QML theme. The
   in-shell lock screen authenticates through PAM as well. No credentials are stored.
4. **Boot splash is a Plymouth theme**; the in-app boot sequence then runs *real* startup
   checks (hardware, network, firewall, session) and shows their actual results.
5. **Simulation mode is explicit** (`--simulate`, `OBLIVION_SIMULATION=1` or config) and the
   UI shows a permanent "SIMULATION" badge when active.
6. **No shell strings.** All external commands are argv lists via `backend/utils/proc.py` or
   `QProcess` with argument lists; privilege wrappers (`sudo`, `pkexec`) are refused.
7. **AI never executes privileged or system-changing commands.** It proposes a command; after
   explicit confirmation the command is *inserted* into the terminal for the user to run.
8. **Pentest gate.** Scans require a validated target, a fixed profile, operator name,
   engagement reference and the typed phrase `I AM AUTHORIZED`; every scan is logged.
9. **Assets are procedural** (no image generation available): SVG logos/icons and a
   QPainter generator (`scripts/generate_assets.py`) for wallpapers.

## Data flow example: CPU card

`MonitorBridge` QTimer (1 s) -> `LiveSampler.sample()` (psutil) -> `snapshot` property +
history deque -> `updated` signal -> QML `MetricCard` binds `Monitor.snapshot.cpu_percent` and
`SystemGraph` draws `Monitor.cpuHistory` on a Canvas.

## Data flow example: AI request

QML `AI.ask(text)` -> worker thread -> `safety.classify` -> (disallowed -> refuse) /
(security testing -> navigate to Pentest with target) / (system change/privileged ->
proposed command + confirm dialog) / (info/read-only -> read-only tool adapter, optional
provider call with read-only context) -> `reply` signal -> chat bubble.
