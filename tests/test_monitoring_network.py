from backend.monitoring import system_monitor as sm
from backend.networking import network_info as ni


def test_live_sampler_returns_real_values():
    s = sm.LiveSampler()
    snap = s.sample()
    assert snap.source == "live"
    assert 0 <= snap.cpu_percent <= 100
    assert 0 < snap.mem_percent <= 100
    assert snap.mem_total > 0
    assert snap.process_count > 0
    # temperatures are either real numbers or None (N/A) - never invented
    assert snap.gpu_temp_c is None or isinstance(snap.gpu_temp_c, float)


def test_simulation_is_labelled():
    snap = sm.SimulatedSampler().sample()
    assert snap.source == "simulation"


def test_health_score_rules():
    assert sm.compute_health(10, 20, 30, 40)[0] == 100
    score, reasons = sm.compute_health(95, 95, 95, 95)
    assert score == 10 and len(reasons) == 4
    assert sm.compute_health(None, None, None, None)[0] is None


def test_processes_and_hardware():
    procs = sm.top_processes(5)
    assert procs and {"pid", "name", "cpu", "mem"} <= set(procs[0])
    hw = sm.hardware_info()
    assert hw["cpu_cores_logical"] >= 1 and hw["mem_total"] > 0


def test_network_interfaces_include_loopback():
    names = [i["name"] for i in ni.interfaces()]
    assert "lo" in names


def test_discovery_refuses_public_and_large_networks():
    ok, msg = ni.active_discovery_args("8.8.8.0/24")
    assert not ok and "private" in msg
    ok, msg = ni.active_discovery_args("10.0.0.0/8")
    assert not ok
    ok, msg = ni.active_discovery_args("192.168.1.0/24; rm -rf /")
    assert not ok


def test_parse_nmap_hosts():
    xml = """<nmaprun><host><status state="up"/><address addr="192.168.1.10" addrtype="ipv4"/>
    <address addr="AA:BB:CC:DD:EE:FF" addrtype="mac" vendor="Acme"/><hostnames><hostname name="pc"/></hostnames></host>
    <host><status state="down"/><address addr="192.168.1.11" addrtype="ipv4"/></host></nmaprun>"""
    hosts = ni.parse_nmap_hosts(xml)
    assert hosts == [{"ip": "192.168.1.10", "mac": "AA:BB:CC:DD:EE:FF", "vendor": "Acme", "hostname": "pc"}]
