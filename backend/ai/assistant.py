"""AI assistant service.

Pipeline:  user input -> intent processing -> permission & safety validation
-> approved tool adapter -> execution result -> AI response.

The offline engine below handles the common intents with real local data.
When a network provider is configured (and offline_only is off), free-form
questions go to it with a read-only context summary; any failure falls back
to the offline engine so the desktop stays fully usable without internet.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field, asdict

from . import tools, docs_search, providers, persian
from .safety import Category, classify, command_risk, is_destructive

log = logging.getLogger("nyxor.ai")


@dataclass
class Reply:
    text: str
    category: str
    source: str = "offline"              # offline | provider name
    tool: str | None = None
    action: dict | None = None           # proposed action needing confirmation
    suggestions: list[str] = field(default_factory=list)
    language: str = "en"                 # en | fa - also picks the speech voice

    def to_dict(self) -> dict:
        return asdict(self)


_INTENTS: list[tuple[str, re.Pattern]] = [
    ("greeting", re.compile(r"^\s*(hi|hello|hey|good (morning|evening|afternoon))\b", re.I)),
    ("help", re.compile(r"^\s*(help|what can you do|commands)\b", re.I)),
    ("analysis", re.compile(r"\b(most dangerous|riskiest|worst (issue|problem|finding)|vulnerabilit(y|ies)|cves?|findings?|"
                            r"risks?|biggest (issue|problem|threat)|what should i fix|scan results?)\b", re.I)),
    ("system", re.compile(r"\b(system|health|cpu|memory|ram|uptime|temperature|hardware|analy[sz]e (this|the) system)\b", re.I)),
    ("network", re.compile(r"\b(network|interfaces?|ip address|gateway|dns|connected|wi-?fi|network map)\b", re.I)),
    ("process", re.compile(r"\b(process(es)?|what.*running|top)\b", re.I)),
    ("security", re.compile(r"\b(security (status|posture|check)|firewall|threats?|harden|defen[cs]e|protect|secure)\b", re.I)),
    ("tools", re.compile(r"\b(tools?|installed|wireshark|burp|zap|metasploit)\b", re.I)),
    ("explain", re.compile(r"^\s*(explain|what does|what is|man)\s+(the\s+)?(command\s+)?`?([A-Za-z0-9._+-]+)`?", re.I)),
    ("time", re.compile(r"\b(time|date|today)\b", re.I)),
    ("docs", re.compile(r"\b(how (do|to|can)|docs?|documentation|guide|usb|iso|persistence|install)\b", re.I)),
]

_SUGGESTIONS = ["Analyze this system", "Show security status", "Show network information",
                "Recommend defensive actions", "Which security tools are installed?"]


class Assistant:
    def __init__(self, config, db=None, snapshot_getter=None, analysis_getter=None):
        self.config = config
        self.db = db
        self.snapshot_getter = snapshot_getter or (lambda: None)
        if analysis_getter is None:
            from ..analysis import store
            analysis_getter = store.load
        self.analysis_getter = analysis_getter
        self.history: list[dict] = []

    # ------------------------------------------------------------ helpers
    def provider_name(self) -> str:
        """Which engine answers open questions: local model, rules, or a network provider."""
        from . import llm
        p = self.config.get("ai.provider", "local")
        if p in ("openai_compatible", "anthropic") and not self.config.get("ai.offline_only", True):
            return p
        if p in ("local", "openai_compatible", "anthropic") and llm.status(self.config.get("ai.local", {}))["available"]:
            return "local"
        return "offline"

    def _remember(self, role: str, content: str) -> None:
        self.history.append({"role": role, "content": content})
        self.history = self.history[-20:]
        if self.db and self.config.get("privacy.save_ai_history", True):
            try:
                self.db.add_ai_message(role, content)
            except Exception:  # persistence must never break chat
                log.exception("could not save AI history")

    # ------------------------------------------------------------ pipeline
    def handle(self, text: str) -> Reply:
        text = (text or "").strip()[:4000]
        if not text:
            return Reply("Type a question or pick a suggestion.", Category.INFO.value, suggestions=_SUGGESTIONS)
        self._remember("user", text)
        fa = persian.has_persian(text)
        original, text = text, persian.expand(text)
        reply = self._handle(text, original, fa)
        reply.language = "fa" if fa else "en"
        self._remember("assistant", reply.text)
        return reply

    def _handle(self, text: str, original: str, fa: bool) -> Reply:
        cls = classify(text)
        if cls.disallowed:
            if fa:
                return Reply(persian.REFUSE, cls.category.value)
            reply = Reply("I can't help with that. NYXOR supports defensive work and *authorized* testing "
                          "only - no malware, credential theft, persistence, evasion or denial-of-service.",
                          cls.category.value)
            return reply

        if cls.category == Category.SECURITY_TESTING:
            target = _extract_target(original)
            reply = Reply(
                persian.route_to_pentest(target) if fa else
                "Active testing must be started from the Penetration Testing workspace, where you confirm the "
                "target and your written authorization. I've prepared it for you"
                + (f" with target {target}." if target else "."),
                cls.category.value, tool="route",
                action={"type": "navigate", "screen": "pentest", "target": target or "",
                        "requires_confirmation": True},
            )
            return reply

        if cls.category in (Category.SYSTEM_CHANGE, Category.PRIVILEGED):
            cmd = _propose_command(text)
            if cmd:
                risk = command_risk(cmd)
                reply = Reply(
                    persian.propose(cmd, risk == Category.PRIVILEGED) if fa else
                    f"This would {'require administrator privileges' if risk == Category.PRIVILEGED else 'change your system'}. "
                    f"Proposed command:\n\n    {cmd}\n\nNothing runs until you confirm; it will be inserted into the "
                    "terminal for you to review and run yourself.",
                    cls.category.value, tool="propose",
                    action={"type": "confirm_command", "command": cmd, "risk": risk.value,
                            "destructive": is_destructive(cmd), "requires_confirmation": True},
                )
                return reply

        intent = next((name for name, rx in _INTENTS if rx.search(text)), None)
        if intent == "analysis":
            return self._analysis(original, cls.category, fa)
        reply = self._offline_fa(text, cls.category) if fa else None
        if reply is None:
            reply = self._offline(text, cls.category)
        provider = self.provider_name()
        if provider != "offline" and reply.tool in (None, "docs", "fallback"):
            try:
                context = tools.system_summary(self.snapshot_getter())
                answer = providers.chat(provider, self.config.get(f"ai.{provider}", {}), self.history[-10:], context)
                reply = Reply(answer, cls.category.value, source=provider, tool="provider")
            except providers.ProviderError as exc:
                reply.text += f"\n\n(AI provider unavailable: {exc}. Answered offline.)"
            except Exception as exc:  # never let provider bugs break the UI
                log.exception("provider failure")
                reply.text += f"\n\n(AI provider error: {exc}. Answered offline.)"
        return reply

    def _analysis(self, question: str, category: Category, fa: bool) -> Reply:
        """Questions about scan/analysis results: ranked findings, optionally explained by the model."""
        from ..analysis import risk
        analysis = self.analysis_getter() or {}
        offline = risk.answer_question(analysis, question)
        if fa and analysis.get("findings"):
            top = analysis["findings"][0]
            offline = (f"خطرناک‌ترین مورد: {top['title']} روی {top['asset']} "
                       f"(شدت {top['severity']}، امتیاز {top['score']}).\nراه‌حل: {top['recommendation']}")
        elif fa:
            offline = "هنوز نتیجه‌ی تحلیلی وجود ندارد. ابتدا یک اسکن مجاز انجام دهید یا در بخش «تحلیل ریسک» داده اضافه کنید."
        reply = Reply(offline, category.value, tool="analysis", language="fa" if fa else "en")
        provider = self.provider_name()
        if provider != "offline" and analysis.get("findings"):
            try:
                ctx = risk.llm_context(analysis)
                answer = providers.chat(provider, self.config.get(f"ai.{provider}", {}),
                                        self.history[-6:], "Security analysis results:\n" + ctx)
                reply = Reply(answer, category.value, source=provider, tool="analysis", language="fa" if fa else "en")
            except Exception as exc:
                log.warning("model unavailable for analysis question: %s", exc)
        return reply

    def _offline_fa(self, text: str, category: Category) -> Reply | None:
        """Persian replies for the built-in intents; None falls back to the English engine."""
        intent = next((name for name, rx in _INTENTS if rx.search(text)), None)
        cat = category.value
        from ..monitoring import system_monitor as sm
        from ..networking import network_info as ni
        from ..security import security_status as ss, pentest
        if intent == "greeting":
            return Reply(persian.GREETING, cat, tool="greeting")
        if intent == "help":
            return Reply(persian.HELP, cat, tool="help")
        if intent == "system":
            snap = self.snapshot_getter() or sm.LiveSampler().sample().to_dict()
            return Reply(persian.system_summary(snap, sm.hardware_info()), cat, tool="system_summary")
        if intent == "network":
            return Reply(persian.network_summary(ni.connection_status(), ni.dns_servers(), ni.interfaces()),
                         cat, tool="network_summary")
        if intent == "process":
            return Reply(persian.process_summary(sm.top_processes(8)), cat, tool="process_summary")
        if intent == "security":
            if re.search(r"recommend", text):
                return Reply(tools.recommend_defense(), cat, tool="recommend_defense")
            checks = ss.run_all_checks()
            return Reply(persian.security_summary(checks, ss.overall_state(checks)), cat, tool="security_summary")
        if intent == "tools":
            return Reply(persian.tools_inventory(pentest.detect_tools()), cat, tool="tools_inventory")
        if intent == "time":
            return Reply(persian.now_text(), cat, tool="time")
        if intent is None:
            return Reply(persian.FALLBACK, cat, tool="fallback", suggestions=_SUGGESTIONS)
        return None

    def _offline(self, text: str, category: Category) -> Reply:
        intent = next((name for name, rx in _INTENTS if rx.search(text)), None)
        cat = category.value
        if intent == "greeting":
            return Reply("Hello. I'm the NYXOR assistant. I can summarise system health, explain network and "
                         "security state, explain commands and guide authorized testing.", cat, tool="greeting",
                         suggestions=_SUGGESTIONS)
        if intent == "help":
            return Reply("I can:\n- summarise system health (\"analyze this system\")\n- show network information\n"
                         "- show top processes\n- check security posture and recommend defensive actions\n"
                         "- explain commands (\"explain ss\")\n- list installed security tools\n"
                         "- search the local documentation (\"how do I build the ISO?\")\n"
                         "Actions that change the system always need your confirmation.", cat, tool="help",
                         suggestions=_SUGGESTIONS)
        if intent == "explain":
            m = dict(_INTENTS)['explain'].search(text)
            return Reply(tools.explain_command(m.group(4)), cat, tool="explain_command")
        if intent == "system":
            return Reply(tools.system_summary(self.snapshot_getter()), cat, tool="system_summary")
        if intent == "network":
            return Reply(tools.network_summary(), cat, tool="network_summary")
        if intent == "process":
            return Reply(tools.process_summary(), cat, tool="process_summary")
        if intent == "security":
            if re.search(r"recommend|harden|defen|protect|what should", text, re.I):
                return Reply(tools.recommend_defense(), cat, tool="recommend_defense")
            return Reply(tools.security_summary(), cat, tool="security_summary")
        if intent == "tools":
            return Reply(tools.tools_inventory(), cat, tool="tools_inventory")
        if intent == "time":
            return Reply(f"It is {tools.now_text()}.", cat, tool="time")
        hits = docs_search.search(text)
        if hits:
            h = hits[0]
            return Reply(f"From {h['file']} - {h['title']}:\n\n{h['excerpt']}", cat, tool="docs")
        return Reply("I don't have an offline answer for that. Configure an AI provider in Settings for open-ended "
                     "questions, or try one of the suggestions.", cat, tool="fallback", suggestions=_SUGGESTIONS)


_TARGET_RE = re.compile(r"\b((?:\d{1,3}\.){3}\d{1,3}(?:/\d{1,2})?|[a-z0-9-]+(?:\.[a-z0-9-]+)+)\b", re.I)


def _extract_target(text: str) -> str | None:
    m = _TARGET_RE.search(text)
    return m.group(1) if m else None


def _propose_command(text: str) -> str | None:
    t = text.lower()
    if re.search(r"enable.*firewall|turn on.*firewall", t):
        return "sudo ufw enable"
    if re.search(r"disable.*firewall|turn off.*firewall", t):
        return "sudo ufw disable"
    if re.search(r"update|upgrade", t) and re.search(r"system|packages?|apt", t):
        return "sudo apt update && sudo apt upgrade"
    m = re.search(r"install\s+([a-z0-9][a-z0-9+.-]{1,40})", t)
    if m:
        return f"sudo apt install {m.group(1)}"
    m = re.search(r"kill\s+(?:process\s+)?(\d{1,7})", t)
    if m:
        return f"kill {m.group(1)}"
    m = re.search(r"(?:create|make)\s+(?:a\s+)?(?:folder|directory)\s+(?:called\s+|named\s+)?([\w.-]{1,64})", t)
    if m:
        return f"mkdir -p ~/{m.group(1)}"
    m = re.search(r"restart\s+(?:the\s+)?([a-z0-9@._-]{2,40})(?:\s+service)?", t)
    if m:
        return f"sudo systemctl restart {m.group(1)}"
    return None
