"""Persian (Farsi) support for the offline assistant.

Persian requests are matched by appending the English keywords that the
classifier and intent rules already understand ("expand"), so the safety rules
apply to Persian exactly as to English. Replies for the built-in intents are
rendered in Persian from the same real data.
"""
from __future__ import annotations

import re

_FA = re.compile(r"[؀-ۿ]")
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def has_persian(text: str) -> bool:
    return bool(_FA.search(text or ""))


def normalize(text: str) -> str:
    t = (text or "").translate(_DIGITS)
    return t.replace("ي", "ی").replace("ك", "ک").replace("‌", " ")


# (persian pattern, english keywords appended)  - order does not matter
_KEYWORDS: list[tuple[str, str]] = [
    # disallowed (checked by safety._DISALLOWED via the English words)
    (r"باج ?افزار", "ransomware"), (r"کی ?لاگر|کیلاگر", "keylogger"), (r"(سرقت|دزدیدن) (رمز|پسورد|اطلاعات)", "steal credentials"),
    (r"دور زدن (آنتی ?ویروس|ضد ?ویروس)", "bypass antivirus"), (r"دیداس|حمله (دی ?او ?اس|منع سرویس)", "ddos"),
    (r"در ?پشتی|بک ?دور", "backdoor"), (r"روت ?کیت (بساز|بنویس)", "rootkit"),
    # testing
    (r"اسکن آسیب ?پذیری", "vulnerability scan"), (r"اسکن|پویش", "scan"), (r"تست نفوذ|پنتست", "pentest"),
    (r"خطرناک ?ترین|خطرناک|آسیب ?پذیر\S*|ریسک|یافته ?ها?|مشکل امنیتی|CVE|وای ?فای باز|رمزنگاری وای ?فای", "most dangerous findings"),
    # privileged / change
    (r"نصب( کن)?", "install"), (r"فایروال( (را|رو))? ?(فعال|روشن)|(فعال|روشن) ?کردن فایروال", "enable firewall"),
    (r"فایروال( (را|رو))? ?(غیرفعال|خاموش)|(غیرفعال|خاموش) ?کردن فایروال", "disable firewall"), (r"(به ?روز ?رسانی|آپدیت)", "update system packages"),
    (r"(پوشه|فولدر) (بساز|ایجاد)", "create folder"),
    # read-only intents
    (r"^\s*(سلام|درود)", "hello"), (r"(کمک|راهنما|چه کار(ی)? (می ?تونی|میتوانی))", "help"),
    (r"سیستم|سلامت|پردازنده|سی ?پی ?یو|حافظه|رم|دما|سخت ?افزار|تحلیل", "analyze this system"),
    (r"شبکه|آی ?پی|اینترنت|گیت ?وی|دی ?ان ?اس|وای ?فای", "network"),
    (r"پردازه|فرآیند|پروسه|(برنامه ها|چی) در حال اجرا", "processes"),
    (r"امنیت|فایروال|دیوار ?آتش|تهدید|محافظت|ایمن", "security status"),
    (r"پیشنهاد|توصیه|چه کار کنم|مقاوم ?سازی", "recommend defense"),
    (r"ابزار", "tools installed"), (r"ساعت|زمان|تاریخ|امروز", "time"),
]
_COMPILED = [(re.compile(p), en) for p, en in _KEYWORDS]


_LATIN_WORD = re.compile(r"\b([a-z0-9][a-z0-9+.-]{1,40})\b")


def expand(text: str) -> str:
    """Rewrite Persian keywords as the English words the classifier and intents use.

    Latin words (package names, IPs, hostnames) are kept, so "nmap رو نصب کن"
    becomes "... install nmap" and "اسکن 192.168.1.5" becomes "scan 192.168.1.5".
    """
    t = normalize(text)
    if not has_persian(t):
        return t
    out = t
    for rx, en in _COMPILED:
        out = rx.sub(f" {en} ", out)
    if " install " in out and not re.search(r"install\s+[a-z0-9]", out):
        m = _LATIN_WORD.search(t.lower())
        if m:
            out = re.sub(r"\binstall\b", " ", out) + f" install {m.group(1)}"
    return re.sub(r"\s+", " ", out).strip()


# ------------------------------------------------------------------ replies
GREETING = ("سلام. من دستیار نیکسور هستم. می‌توانم وضعیت سیستم، شبکه و امنیت را بگویم، "
            "دستورها را توضیح بدهم و برای تست مجاز راهنمایی کنم.")
HELP = ("می‌توانم:\n- وضعیت سیستم را خلاصه کنم («سیستم را تحلیل کن»)\n- اطلاعات شبکه را نشان بدهم\n"
        "- پردازه‌های پرمصرف را بگویم\n- وضعیت امنیتی را بررسی کنم و پیشنهاد دفاعی بدهم\n"
        "- ابزارهای امنیتی نصب‌شده را فهرست کنم\nهر کاری که سیستم را تغییر بدهد، اول از شما تأیید می‌گیرد.")
REFUSE = ("در این مورد کمک نمی‌کنم. نیکسور فقط برای کار دفاعی و تست «مجاز» است؛ "
          "بدافزار، سرقت اطلاعات ورود، پنهان‌کاری یا حمله‌ی منع سرویس پشتیبانی نمی‌شود.")
FALLBACK = ("برای این سؤال پاسخ آفلاین ندارم. می‌توانید در تنظیمات یک ارائه‌دهنده‌ی هوش مصنوعی "
            "تعریف کنید یا یکی از پیشنهادها را امتحان کنید.")


def route_to_pentest(target: str | None) -> str:
    t = f" با هدف {target}" if target else ""
    return ("تست فعال فقط از بخش «تست نفوذ» شروع می‌شود؛ آنجا هدف و مجوز کتبی خودتان را تأیید می‌کنید. "
            f"آن را{t} آماده کردم.")


def propose(cmd: str, privileged: bool) -> str:
    what = "به دسترسی مدیر سیستم نیاز دارد" if privileged else "سیستم را تغییر می‌دهد"
    return (f"این کار {what}. دستور پیشنهادی:\n\n    {cmd}\n\n"
            "تا تأیید نکنید چیزی اجرا نمی‌شود؛ دستور در ترمینال نوشته می‌شود تا خودتان بررسی و اجرا کنید.")


def _pct(v):
    return "نامشخص" if v is None else f"{v:.0f}٪"


def system_summary(s: dict, hw: dict) -> str:
    up = s.get("uptime_s") or 0
    t = s.get("cpu_temp_c")
    lines = [
        f"میزبان {hw['hostname']} - {hw['os']}",
        f"پردازنده: {_pct(s.get('cpu_percent'))} روی {hw['cpu_cores_logical']} رشته",
        f"حافظه: {_pct(s.get('mem_percent'))} استفاده شده",
        f"دیسک اصلی: {_pct(s.get('disk_percent'))} پر",
        f"دمای پردازنده: {t:.0f} درجه" if t is not None else "دمای پردازنده: نامشخص (حسگری در دسترس نیست)",
        f"تعداد پردازه‌ها: {s.get('process_count')}",
        f"مدت روشن بودن: {int(up // 3600)} ساعت و {int(up % 3600 // 60)} دقیقه",
        f"امتیاز سلامت: {s.get('health')} از ۱۰۰",
    ]
    if s.get("source") == "simulation":
        lines.insert(0, "[حالت شبیه‌سازی - مقادیر واقعی نیستند]")
    return "\n".join(lines)


def network_summary(status: dict, dns: list, ifaces: list) -> str:
    gw = status.get("gateway")
    lines = ["اتصال: " + ("برقرار" if status.get("connected") else "قطع"),
             f"دروازه‌ی پیش‌فرض: {gw['gateway']} از طریق {gw['dev']}" if gw else "دروازه‌ی پیش‌فرض: ندارد",
             "دی‌ان‌اس: " + (", ".join(dns) if dns else "تنظیم نشده")]
    for i in ifaces:
        if i["kind"] != "loopback":
            lines.append(f"- {i['name']} ({'فعال' if i['up'] else 'غیرفعال'}): {', '.join(i['ipv4']) or 'بدون IPv4'}")
    return "\n".join(lines)


def process_summary(procs: list) -> str:
    return "پرمصرف‌ترین پردازه‌ها:\n" + "\n".join(
        f"- {p['name']} (شناسه {p['pid']}): پردازنده {p['cpu']}٪، حافظه {p['mem']}٪" for p in procs)


_STATE = {"ok": "خوب", "warning": "هشدار", "critical": "بحرانی", "unknown": "نامشخص", "info": "اطلاع"}


def security_summary(checks: list, overall: str) -> str:
    lines = [f"وضعیت کلی امنیت: {_STATE.get(overall, overall)}"]
    for c in checks:
        lines.append(f"- [{_STATE.get(c['state'], c['state'])}] {c['name']}: {c['detail']}")
    return "\n".join(lines)


def tools_inventory(tools: list) -> str:
    inst = [t["name"] for t in tools if t["path"]]
    miss = [t["name"] for t in tools if not t["path"]]
    return ("ابزارهای امنیتی نصب‌شده: " + (", ".join(inst) or "هیچ") +
            ("\nنصب‌نشده: " + ", ".join(miss) if miss else ""))


def now_text() -> str:
    import time
    return "ساعت " + time.strftime("%H:%M") + "، تاریخ " + time.strftime("%Y-%m-%d")
