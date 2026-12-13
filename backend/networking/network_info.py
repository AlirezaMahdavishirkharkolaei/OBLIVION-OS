"""Network integration layer (read-only unless the user starts discovery).

Sources: psutil (interfaces/addresses/counters), iproute2 JSON output
(``ip -j route`` / ``ip -j neigh``), /etc/resolv.conf or nmcli for DNS.
"""
from __future__ import annotations

import ipaddress
import json
import logging
import socket
from pathlib import Path

import psutil

from ..utils import proc
from ..utils.validation import validate_target

log = logging.getLogger("oblivion.network")


def interfaces() -> list[dict]:
    stats = psutil.net_if_stats()
    addrs = psutil.net_if_addrs()
    counters = psutil.net_io_counters(pernic=True)
    out = []
    for name, st in stats.items():
        ipv4, ipv6, mac = [], [], None
        for a in addrs.get(name, []):
            if a.family == socket.AF_INET:
                ipv4.append(f"{a.address}/{_mask_bits(a.netmask)}" if a.netmask else a.address)
            elif a.family == socket.AF_INET6:
                ipv6.append(a.address.split("%")[0])
            elif a.family == psutil.AF_LINK:
                mac = a.address
        c = counters.get(name)
        kind = "loopback" if name == "lo" else ("wireless" if Path(f"/sys/class/net/{name}/wireless").exists() else "ethernet")
        if name.startswith(("docker", "br-", "veth", "virbr", "tun", "tap", "wg")):
            kind = "virtual"
        out.append({
            "name": name, "up": st.isup, "speed_mbps": st.speed or None, "mtu": st.mtu, "kind": kind,
            "ipv4": ipv4, "ipv6": ipv6, "mac": mac,
            "bytes_sent": c.bytes_sent if c else None, "bytes_recv": c.bytes_recv if c else None,
        })
    out.sort(key=lambda i: (i["kind"] == "loopback", not i["up"], i["name"]))
    return out


def _mask_bits(mask: str) -> int | str:
    try:
        return ipaddress.ip_network(f"0.0.0.0/{mask}").prefixlen
    except ValueError:
        return mask


def default_gateway() -> dict | None:
    res = proc.run(["ip", "-j", "route", "show", "default"], timeout=3)
    if res.ok:
        try:
            routes = json.loads(res.stdout or "[]")
            if routes:
                r = routes[0]
                return {"gateway": r.get("gateway"), "dev": r.get("dev")}
        except json.JSONDecodeError:
            pass
    # fallback: /proc/net/route
    try:
        for line in Path("/proc/net/route").read_text().splitlines()[1:]:
            f = line.split()
            if len(f) > 2 and f[1] == "00000000":
                gw = socket.inet_ntoa(bytes.fromhex(f[2])[::-1])
                return {"gateway": gw, "dev": f[0]}
    except OSError:
        pass
    return None


def dns_servers() -> list[str]:
    servers: list[str] = []
    res = proc.run(["nmcli", "-t", "-f", "IP4.DNS,IP6.DNS", "device", "show"], timeout=3)
    if res.ok:
        for line in res.stdout.splitlines():
            if ":" in line:
                v = line.split(":", 1)[1].strip()
                if v and v not in servers:
                    servers.append(v)
    if not servers:
        try:
            for line in Path("/etc/resolv.conf").read_text().splitlines():
                parts = line.split()
                if len(parts) >= 2 and parts[0] == "nameserver" and parts[1] not in servers:
                    servers.append(parts[1])
        except OSError:
            pass
    return servers


def connection_status() -> dict:
    gw = default_gateway()
    nm_state = None
    res = proc.run(["nmcli", "-t", "-f", "STATE,CONNECTIVITY", "general"], timeout=3)
    if res.ok and res.stdout.strip():
        parts = res.stdout.strip().split(":")
        nm_state = {"state": parts[0], "connectivity": parts[1] if len(parts) > 1 else None}
    up_ifaces = [i for i in interfaces() if i["up"] and i["kind"] != "loopback" and i["ipv4"]]
    connected = bool(gw) and bool(up_ifaces)
    return {"connected": connected, "gateway": gw, "networkmanager": nm_state,
            "active_interfaces": [i["name"] for i in up_ifaces]}


def neighbours() -> list[dict]:
    """Passive discovery: kernel neighbour (ARP/NDP) table. No packets sent."""
    res = proc.run(["ip", "-j", "neigh", "show"], timeout=3)
    out = []
    if res.ok:
        try:
            for n in json.loads(res.stdout or "[]"):
                if n.get("dst"):
                    out.append({"ip": n["dst"], "mac": n.get("lladdr"), "dev": n.get("dev"),
                                "state": ",".join(n.get("state", []))})
        except json.JSONDecodeError:
            pass
    return out


def active_discovery_args(subnet: str) -> tuple[bool, list[str] | str]:
    """Build an nmap ping-sweep command for a user-initiated discovery.

    Only private (RFC1918/ULA/link-local) networks are allowed here; anything
    else must go through the Penetration Testing workspace with authorization.
    """
    ok, norm = validate_target(subnet, allow_networks=True, max_prefix_hosts=1024)
    if not ok:
        return False, norm
    try:
        net = ipaddress.ip_network(norm, strict=False)
    except ValueError:
        return False, "Discovery requires an IP network (CIDR)"
    if not (net.is_private or net.is_link_local):
        return False, "Discovery is limited to local private networks"
    if not proc.which("nmap"):
        return False, "nmap is not installed"
    return True, ["nmap", "-sn", "-oX", "-", str(net)]


def local_subnet() -> str | None:
    gw = default_gateway()
    for i in interfaces():
        if gw and i["name"] == gw.get("dev") and i["ipv4"]:
            try:
                return str(ipaddress.ip_interface(i["ipv4"][0]).network)
            except ValueError:
                return None
    return None


def parse_nmap_hosts(xml_text: str) -> list[dict]:
    import xml.etree.ElementTree as ET
    hosts = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return hosts
    for h in root.findall("host"):
        status = h.find("status")
        if status is not None and status.get("state") != "up":
            continue
        entry = {"ip": None, "mac": None, "vendor": None, "hostname": None}
        for a in h.findall("address"):
            if a.get("addrtype") in ("ipv4", "ipv6"):
                entry["ip"] = a.get("addr")
            elif a.get("addrtype") == "mac":
                entry["mac"], entry["vendor"] = a.get("addr"), a.get("vendor")
        hn = h.find("hostnames/hostname")
        if hn is not None:
            entry["hostname"] = hn.get("name")
        hosts.append(entry)
    return hosts


def wifi_networks() -> list[dict] | None:
    """Visible Wi-Fi networks via nmcli (None when unsupported)."""
    res = proc.run(["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list"], timeout=8)
    if not res.ok:
        return None
    nets = []
    for line in res.stdout.splitlines():
        parts = line.split(":")
        if len(parts) >= 4:
            nets.append({"active": parts[0] == "*", "ssid": parts[1], "signal": int(parts[2] or 0),
                         "security": parts[3]})
    return nets
