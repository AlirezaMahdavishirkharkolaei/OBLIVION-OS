"""System monitoring layer.

``LiveSampler`` reads the real machine through psutil and Linux interfaces.
``SimulatedSampler`` produces synthetic data for UI development only; every
snapshot it produces carries ``source == "simulation"`` and the UI labels it.

Metrics that the hardware/kernel does not expose are returned as ``None``
and shown as "N/A" - values are never invented in live mode.
"""
from __future__ import annotations

import math
import os
import platform
import random
import socket
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path

import psutil


@dataclass
class Snapshot:
    source: str
    ts: float
    cpu_percent: float | None
    per_cpu: list[float]
    mem_percent: float | None
    mem_used: int | None
    mem_total: int | None
    swap_percent: float | None
    net_up_bps: float | None
    net_down_bps: float | None
    gpu_temp_c: float | None
    cpu_temp_c: float | None
    process_count: int | None
    load_avg: list[float] | None
    uptime_s: float | None
    disk_percent: float | None
    disk_read_bps: float | None
    disk_write_bps: float | None
    health: int | None
    health_reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def compute_health(cpu: float | None, mem: float | None, disk: float | None,
                   temp: float | None) -> tuple[int | None, list[str]]:
    """Transparent health score derived from real metrics (100 = no pressure).

    Deductions: CPU > 85 % (-20), memory > 90 % (-25), disk > 90 % (-20),
    temperature > 85 C (-25).  Returns None if no metrics are available.
    """
    if cpu is None and mem is None:
        return None, ["No metrics available"]
    score, reasons = 100, []
    if cpu is not None and cpu > 85:
        score -= 20; reasons.append(f"High CPU load ({cpu:.0f}%)")
    if mem is not None and mem > 90:
        score -= 25; reasons.append(f"Memory pressure ({mem:.0f}%)")
    if disk is not None and disk > 90:
        score -= 20; reasons.append(f"Root filesystem nearly full ({disk:.0f}%)")
    if temp is not None and temp > 85:
        score -= 25; reasons.append(f"High temperature ({temp:.0f} C)")
    return max(score, 0), reasons or ["All monitored metrics within normal range"]


def _read_sensor_temps() -> tuple[float | None, float | None]:
    """Return (cpu_temp, gpu_temp) from psutil / hwmon, or None when absent."""
    cpu_t = gpu_t = None
    try:
        temps = psutil.sensors_temperatures() if hasattr(psutil, "sensors_temperatures") else {}
    except (OSError, RuntimeError):
        temps = {}
    for name, entries in (temps or {}).items():
        if not entries:
            continue
        val = max((e.current for e in entries if e.current is not None), default=None)
        lname = name.lower()
        if lname in ("amdgpu", "nouveau", "radeon", "nvidia") or "gpu" in lname:
            gpu_t = val if gpu_t is None else max(gpu_t, val)
        elif lname in ("coretemp", "k10temp", "zenpower", "cpu_thermal", "acpitz", "x86_pkg_temp"):
            cpu_t = val if cpu_t is None else max(cpu_t, val)
    if gpu_t is None:
        # Intel/other GPUs expose hwmon under /sys/class/drm/card*/device/hwmon
        for p in Path("/sys/class/drm").glob("card*/device/hwmon/hwmon*/temp1_input"):
            try:
                gpu_t = int(p.read_text().strip()) / 1000.0
                break
            except (OSError, ValueError):
                continue
    return cpu_t, gpu_t


class LiveSampler:
    source = "live"

    def __init__(self) -> None:
        self._last_net = psutil.net_io_counters()
        self._last_disk = self._disk_counters()
        self._last_ts = time.monotonic()
        psutil.cpu_percent(interval=None)
        psutil.cpu_percent(interval=None, percpu=True)

    @staticmethod
    def _disk_counters():
        try:
            return psutil.disk_io_counters()
        except (OSError, RuntimeError):
            return None

    def sample(self) -> Snapshot:
        now = time.monotonic()
        dt = max(now - self._last_ts, 1e-3)
        cpu = psutil.cpu_percent(interval=None)
        per = psutil.cpu_percent(interval=None, percpu=True)
        vm = psutil.virtual_memory()
        try:
            sw = psutil.swap_memory().percent
        except (OSError, RuntimeError):
            sw = None
        net = psutil.net_io_counters()
        up = down = None
        if net and self._last_net:
            up = max(net.bytes_sent - self._last_net.bytes_sent, 0) / dt
            down = max(net.bytes_recv - self._last_net.bytes_recv, 0) / dt
        self._last_net = net
        disk = self._disk_counters()
        rd = wr = None
        if disk and self._last_disk:
            rd = max(disk.read_bytes - self._last_disk.read_bytes, 0) / dt
            wr = max(disk.write_bytes - self._last_disk.write_bytes, 0) / dt
        self._last_disk = disk
        self._last_ts = now
        try:
            disk_pct = psutil.disk_usage("/").percent
        except OSError:
            disk_pct = None
        cpu_t, gpu_t = _read_sensor_temps()
        try:
            load = list(os.getloadavg())
        except OSError:
            load = None
        health, reasons = compute_health(cpu, vm.percent, disk_pct, max(filter(None, [cpu_t, gpu_t]), default=None))
        return Snapshot(
            source=self.source, ts=time.time(), cpu_percent=cpu, per_cpu=per,
            mem_percent=vm.percent, mem_used=vm.total - vm.available, mem_total=vm.total,
            swap_percent=sw, net_up_bps=up, net_down_bps=down, gpu_temp_c=gpu_t, cpu_temp_c=cpu_t,
            process_count=len(psutil.pids()), load_avg=load,
            uptime_s=time.time() - psutil.boot_time(), disk_percent=disk_pct,
            disk_read_bps=rd, disk_write_bps=wr, health=health, health_reasons=reasons,
        )


class SimulatedSampler:
    """Synthetic metrics for UI development. Always labelled SIMULATED."""

    source = "simulation"

    def __init__(self, seed: int = 7) -> None:
        self._rng = random.Random(seed)
        self._t = 0.0

    def sample(self) -> Snapshot:
        self._t += 1
        r, t = self._rng, self._t
        cpu = 25 + 15 * math.sin(t / 7) + r.uniform(-5, 5)
        mem = 40 + 5 * math.sin(t / 20) + r.uniform(-1, 1)
        health, reasons = compute_health(cpu, mem, 55.0, 48.0)
        return Snapshot(
            source=self.source, ts=time.time(), cpu_percent=max(cpu, 0), per_cpu=[max(cpu + r.uniform(-10, 10), 0) for _ in range(4)],
            mem_percent=mem, mem_used=int(8e9 * mem / 100), mem_total=int(8e9), swap_percent=0.0,
            net_up_bps=abs(2e5 + 1.5e5 * math.sin(t / 3)), net_down_bps=abs(8e5 + 6e5 * math.sin(t / 5)),
            gpu_temp_c=48 + r.uniform(-1, 1), cpu_temp_c=52 + r.uniform(-1, 1), process_count=210,
            load_avg=[0.8, 0.7, 0.6], uptime_s=t * 60, disk_percent=55.0,
            disk_read_bps=1e5, disk_write_bps=5e4, health=health, health_reasons=reasons,
        )


def make_sampler(simulation: bool):
    return SimulatedSampler() if simulation else LiveSampler()


def top_processes(limit: int = 50, sort_by: str = "cpu") -> list[dict]:
    """Real process list (pid, name, user, cpu, mem, status)."""
    procs = []
    for p in psutil.process_iter(["pid", "name", "username", "cpu_percent", "memory_percent", "status"]):
        info = p.info
        procs.append({
            "pid": info["pid"], "name": info.get("name") or "?", "user": info.get("username") or "?",
            "cpu": round(info.get("cpu_percent") or 0.0, 1),
            "mem": round(info.get("memory_percent") or 0.0, 1), "status": info.get("status") or "",
        })
    key = "mem" if sort_by == "mem" else "cpu"
    procs.sort(key=lambda x: x[key], reverse=True)
    return procs[:limit]


def disk_partitions() -> list[dict]:
    out = []
    for part in psutil.disk_partitions(all=False):
        try:
            u = psutil.disk_usage(part.mountpoint)
        except (PermissionError, OSError):
            continue
        out.append({"device": part.device, "mount": part.mountpoint, "fstype": part.fstype,
                    "total": u.total, "used": u.used, "percent": u.percent})
    return out


def _read(path: str) -> str | None:
    try:
        return Path(path).read_text(errors="replace").strip()
    except OSError:
        return None


def hardware_info() -> dict:
    cpu_model = None
    txt = _read("/proc/cpuinfo") or ""
    for line in txt.splitlines():
        if line.lower().startswith("model name"):
            cpu_model = line.split(":", 1)[1].strip()
            break
    freq = None
    try:
        f = psutil.cpu_freq()
        freq = round(f.current) if f else None
    except (OSError, RuntimeError, NotImplementedError):
        freq = None
    os_name = None
    osr = _read("/etc/os-release") or ""
    for line in osr.splitlines():
        if line.startswith("PRETTY_NAME="):
            os_name = line.split("=", 1)[1].strip('"')
    gpus = []
    for p in sorted(Path("/sys/class/drm").glob("card[0-9]")):
        vendor = _read(str(p / "device/vendor"))
        driver = None
        try:
            driver = os.path.basename(os.readlink(p / "device/driver"))
        except OSError:
            pass
        gpus.append({"card": p.name, "vendor_id": vendor, "driver": driver})
    battery = None
    try:
        b = psutil.sensors_battery()
        if b:
            battery = {"percent": b.percent, "plugged": b.power_plugged}
    except (OSError, RuntimeError, AttributeError):
        battery = None
    return {
        "hostname": socket.gethostname(),
        "os": os_name or platform.platform(),
        "kernel": platform.release(),
        "arch": platform.machine(),
        "cpu_model": cpu_model,
        "cpu_cores_physical": psutil.cpu_count(logical=False),
        "cpu_cores_logical": psutil.cpu_count(logical=True),
        "cpu_freq_mhz": freq,
        "mem_total": psutil.virtual_memory().total,
        "gpus": gpus,
        "battery": battery,
        "live_session": os.path.exists("/run/live/medium") or os.path.exists("/lib/live/mount/medium"),
        "virtualization": _read("/sys/class/dmi/id/product_name"),
    }
