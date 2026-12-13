"""Offline CVE database: build from NVD JSON feeds, look up by CPE and version.

The database is a compact SQLite file built at image-build time
(scripts/build-cve-db.py) and shipped in the live image, so matching works
without internet. Matching is by CPE vendor/product and version ranges, the
same data NVD uses. Distribution backports can fix a CVE without changing the
upstream version string, so every match is reported as "possible".
"""
from __future__ import annotations

import json
import lzma
import os
import re
import sqlite3
from pathlib import Path
from typing import Iterable, Iterator

from ..core import paths

SCHEMA = """
CREATE TABLE IF NOT EXISTS cve (id TEXT PRIMARY KEY, score REAL, severity TEXT, published TEXT, summary TEXT);
CREATE TABLE IF NOT EXISTS cpe (vendor TEXT, product TEXT, version TEXT, vs_inc TEXT, vs_exc TEXT,
                                ve_inc TEXT, ve_exc TEXT, cve_id TEXT);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
"""


def db_paths() -> list[Path]:
    out = []
    if os.environ.get("NYXOR_CVE_DB"):
        out.append(Path(os.environ["NYXOR_CVE_DB"]))
    out += [paths.data_dir() / "cve" / "nvd.sqlite", Path("/usr/share/nyxor/cve/nvd.sqlite")]
    return out


def find_db() -> Path | None:
    return next((p for p in db_paths() if p.is_file()), None)


# ------------------------------------------------------------------ versions
_TOK = re.compile(r"\d+|[a-z]+")


def _vkey(v: str) -> list:
    """Comparable key: '8.9p1' -> [(0,8),(0,9),(1,'p'),(0,1)]."""
    out = []
    for t in _TOK.findall((v or "").lower()):
        out.append((0, int(t)) if t.isdigit() else (1, t))
    return out


def vcmp(a: str, b: str) -> int:
    ka, kb = _vkey(a), _vkey(b)
    n = max(len(ka), len(kb))
    ka += [(0, 0)] * (n - len(ka))
    kb += [(0, 0)] * (n - len(kb))
    return (ka > kb) - (ka < kb)


def _numeric_base(version: str, bound: str) -> str:
    """'7.2p2' vs bound '7.2' -> '7.2': a patch suffix (p1, a, rc) belongs to the release it extends."""
    if re.search(r"[a-z]", bound, re.I):
        return version
    m = re.match(r"\d+(?:\.\d+)*", version)
    return m.group(0) if m else version


def clean_version(v: str) -> str:
    """'8.9p1 Ubuntu 3ubuntu0.10' -> '8.9p1'; '2.4.52 ((Ubuntu))' -> '2.4.52'."""
    m = re.match(r"\s*v?(\d+(?:[.\-_]?[0-9a-z]+)*)", v or "", re.I)
    return m.group(1) if m else ""


def in_range(version: str, row: dict) -> bool:
    if not version:
        return False
    exact = row.get("version") or "*"
    if exact not in ("*", "-", ""):
        return vcmp(version, exact) == 0
    if not any(row.get(k) for k in ("vs_inc", "vs_exc", "ve_inc", "ve_exc")):
        return False            # "all versions" entries are too broad to be useful
    if row.get("vs_inc") and vcmp(version, row["vs_inc"]) < 0:
        return False
    if row.get("vs_exc") and vcmp(version, row["vs_exc"]) <= 0:
        return False
    if row.get("ve_inc") and vcmp(_numeric_base(version, row["ve_inc"]), row["ve_inc"]) > 0:
        return False
    if row.get("ve_exc") and vcmp(version, row["ve_exc"]) >= 0:
        return False
    return True


# ------------------------------------------------------------------ building
def _items(doc) -> Iterator[dict]:
    """Yield NVD 2.0-style 'cve' objects from the known feed layouts."""
    if isinstance(doc, list):
        for x in doc:
            yield from _items(x)
        return
    if not isinstance(doc, dict):
        return
    for key in ("cve_items", "vulnerabilities", "CVE_Items"):
        if key in doc:
            for it in doc[key]:
                if key == "vulnerabilities" and isinstance(it, dict) and "cve" in it:
                    yield it["cve"]          # NVD API 2.0
                else:
                    yield it                 # fkie mirror (cve objects) or legacy 1.1 items
            return
    if "id" in doc or "CVE_data_meta" in doc.get("cve", {}):
        yield doc


def _score(c: dict) -> tuple[float | None, str]:
    m = c.get("metrics") or {}
    for key in ("cvssMetricV40", "cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
        for x in m.get(key) or []:
            d = x.get("cvssData", {})
            if d.get("baseScore") is not None:
                return float(d["baseScore"]), (d.get("baseSeverity") or x.get("baseSeverity") or "").upper()
    imp = c.get("impact") or {}                                       # legacy 1.1 feeds
    v3 = (imp.get("baseMetricV3") or {}).get("cvssV3") or {}
    if v3.get("baseScore") is not None:
        return float(v3["baseScore"]), v3.get("baseSeverity", "").upper()
    v2 = imp.get("baseMetricV2") or {}
    if (v2.get("cvssV2") or {}).get("baseScore") is not None:
        return float(v2["cvssV2"]["baseScore"]), v2.get("severity", "").upper()
    return None, ""


def _cpe_matches(c: dict) -> Iterator[dict]:
    confs = c.get("configurations")
    if isinstance(confs, dict):                                       # legacy layout
        confs = [confs]
    for conf in confs or []:
        for node in conf.get("nodes", []):
            stack = [node]
            while stack:
                n = stack.pop()
                stack.extend(n.get("children", []))
                for m in n.get("cpeMatch", []) + n.get("cpe_match", []):
                    if m.get("vulnerable", True):
                        yield m


def convert(c: dict) -> tuple[tuple, list[tuple]] | None:
    cid = c.get("id") or c.get("cve", {}).get("CVE_data_meta", {}).get("ID")
    if not cid:
        return None
    if (c.get("vulnStatus") or "").lower() == "rejected":
        return None
    descs = c.get("descriptions") or c.get("cve", {}).get("description", {}).get("description_data", [])
    summary = next((d.get("value", "") for d in descs if d.get("lang", "en") == "en"), "")
    score, sev = _score(c)
    rows = []
    for m in _cpe_matches(c):
        crit = m.get("criteria") or m.get("cpe23Uri") or ""
        parts = crit.split(":")
        if len(parts) < 6 or parts[2] not in ("a", "o", "h"):
            continue
        rows.append((parts[3], parts[4], parts[5], m.get("versionStartIncluding"), m.get("versionStartExcluding"),
                     m.get("versionEndIncluding"), m.get("versionEndExcluding"), cid))
    if not rows:
        return None
    return (cid, score, sev, (c.get("published") or "")[:10], summary[:300]), rows


def build_db(feeds: Iterable[str | Path], out: str | Path) -> dict:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    db = sqlite3.connect(str(out))
    db.executescript(SCHEMA)
    n_cve = n_cpe = 0
    for f in feeds:
        f = Path(f)
        opener = lzma.open if f.suffix == ".xz" else open
        with opener(f, "rt", encoding="utf-8") as fh:
            doc = json.load(fh)
        batch_c, batch_p = [], []
        for c in _items(doc):
            r = convert(c)
            if r:
                batch_c.append(r[0])
                batch_p.extend(r[1])
        db.executemany("INSERT OR REPLACE INTO cve VALUES (?,?,?,?,?)", batch_c)
        db.executemany("INSERT INTO cpe VALUES (?,?,?,?,?,?,?,?)", batch_p)
        n_cve += len(batch_c)
        n_cpe += len(batch_p)
        db.commit()
    db.execute("CREATE INDEX IF NOT EXISTS cpe_prod ON cpe(product, vendor)")
    import time
    db.executemany("INSERT OR REPLACE INTO meta VALUES (?,?)",
                   [("built", time.strftime("%Y-%m-%d")), ("cves", str(n_cve)), ("cpes", str(n_cpe))])
    db.commit()
    db.execute("VACUUM")
    db.close()
    return {"cves": n_cve, "cpe_rows": n_cpe, "path": str(out)}


# ------------------------------------------------------------------ lookup
# nmap product names that differ from NVD CPE product names
PRODUCT_ALIASES = {
    "openssh": ("openbsd", "openssh"), "apache httpd": ("apache", "http_server"), "nginx": ("f5", "nginx"),
    "vsftpd": ("vsftpd_project", "vsftpd"), "proftpd": ("proftpd", "proftpd"), "mysql": ("oracle", "mysql"),
    "mariadb": ("mariadb", "mariadb"), "postgresql": ("postgresql", "postgresql"), "samba smbd": ("samba", "samba"),
    "microsoft iis httpd": ("microsoft", "internet_information_services"), "isc bind": ("isc", "bind"),
    "dnsmasq": ("thekelleys", "dnsmasq"), "exim smtpd": ("exim", "exim"), "postfix smtpd": ("postfix", "postfix"),
    "dovecot pop3d": ("dovecot", "dovecot"), "dovecot imapd": ("dovecot", "dovecot"), "lighttpd": ("lighttpd", "lighttpd"),
    "apache tomcat": ("apache", "tomcat"), "redis key-value store": ("redis", "redis"), "mongodb": ("mongodb", "mongodb"),
    "openssl": ("openssl", "openssl"), "php": ("php", "php"), "squid http proxy": ("squid-cache", "squid"),
    "cups": ("apple", "cups"), "elasticsearch": ("elastic", "elasticsearch"), "jenkins": ("jenkins", "jenkins"),
}


class CveDB:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else find_db()
        if self.path and not self.path.is_file():
            self.path = None
        self._db = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True, check_same_thread=False) if self.path else None

    @property
    def available(self) -> bool:
        return self._db is not None

    def info(self) -> dict:
        if not self._db:
            return {"available": False}
        meta = dict(self._db.execute("SELECT key, value FROM meta").fetchall())
        return {"available": True, "path": str(self.path), **meta}

    def lookup(self, vendor: str | None, product: str, version: str, limit: int = 25) -> list[dict]:
        if not self._db or not product or not version:
            return []
        product = product.lower()
        q = "SELECT vendor, product, version, vs_inc, vs_exc, ve_inc, ve_exc, cve_id FROM cpe WHERE product = ?"
        args: list = [product]
        if vendor:
            q += " AND vendor = ?"
            args.append(vendor.lower())
        hits = set()
        for r in self._db.execute(q, args):
            row = dict(zip(("vendor", "product", "version", "vs_inc", "vs_exc", "ve_inc", "ve_exc", "cve_id"), r))
            if in_range(version, row):
                hits.add(row["cve_id"])
        if not hits:
            return []
        marks = ",".join("?" * len(hits))
        rows = self._db.execute(f"SELECT id, score, severity, published, summary FROM cve WHERE id IN ({marks})",
                                list(hits)).fetchall()
        res = [dict(zip(("id", "score", "severity", "published", "summary"), r)) for r in rows]
        res.sort(key=lambda x: (x["score"] or 0, x["published"] or ""), reverse=True)
        return res[:limit]

    def lookup_service(self, svc: dict, limit: int = 25) -> list[dict]:
        """Match an nmap service (product/version/CPE) against the database."""
        version = clean_version(svc.get("version", ""))
        for cpe in svc.get("cpe") or []:                          # cpe:/a:openbsd:openssh:8.9p1
            parts = cpe.replace("cpe:/", "").split(":")
            if len(parts) >= 3 and parts[0] in ("a", "o"):
                v = clean_version(parts[3]) if len(parts) > 3 else version
                found = self.lookup(parts[1], parts[2], v or version, limit)
                if found:
                    return found
        prod = (svc.get("product") or "").lower().strip()
        if prod in PRODUCT_ALIASES:
            vend, p = PRODUCT_ALIASES[prod]
            return self.lookup(vend, p, version, limit)
        if prod:
            return self.lookup(None, re.sub(r"\W+", "_", prod), version, limit)
        return []
