"""Offline voice for the assistant: speech-to-text with Vosk, text-to-speech with espeak-ng.

Nothing leaves the machine. Models are looked up in:
  $NYXOR_VOICE_MODELS/<lang>                (optional override)
  ~/.local/share/nyxor/voice/<lang>     (user-installed)
  /usr/share/nyxor/voice/<lang>         (shipped in the live image)
Languages: "en" (English) and "fa" (Persian).
"""
from __future__ import annotations

import json
import logging
import os
import subprocess
import threading
import wave
from pathlib import Path

from ..core import paths
from ..utils import proc

log = logging.getLogger("nyxor.voice")

LANGS = {"en": "English", "fa": "فارسی (Persian)"}
TTS_VOICE = {"en": "en-us", "fa": "fa"}
SAMPLE_RATE = 16000

# Piper (neural, natural-sounding, fully offline) is preferred for text-to-speech;
# espeak-ng is the always-available fallback. Voices live next to the binary.
PIPER_DIRS = [Path("/opt/nyxor/piper"), paths.data_dir() / "piper"]


def piper_dir() -> Path | None:
    env = os.environ.get("NYXOR_PIPER")
    for d in ([Path(env)] if env else []) + PIPER_DIRS:
        if d and (d / "piper").is_file():
            return d
    return None


def piper_bin() -> str | None:
    d = piper_dir()
    if d:
        return str(d / "piper")
    return proc.which("piper")


def piper_voice(lang: str) -> Path | None:
    """The .onnx voice model for a language (needs its .onnx.json next to it)."""
    import glob
    roots = []
    env = os.environ.get("NYXOR_PIPER")
    if env:
        roots.append(Path(env) / "voices")
    roots += [d / "voices" for d in PIPER_DIRS]
    for root in roots:
        for f in sorted(glob.glob(str(root / lang / "*.onnx"))):
            if Path(f + ".json").is_file():
                return Path(f)
    return None


def audio_player_argv(rate: int) -> list[str] | None:
    """Play raw 16-bit mono little-endian audio from stdin at the given rate."""
    if proc.which("aplay"):
        return ["aplay", "-q", "-r", str(rate), "-f", "S16_LE", "-c", "1", "-t", "raw", "-"]
    if proc.which("pw-cat"):
        return ["pw-cat", "-p", "--rate", str(rate), "--channels", "1", "--format", "s16", "-"]
    if proc.which("paplay"):
        return ["paplay", "--raw", "--rate", str(rate), "--channels", "1", "--format", "s16le"]
    return None


def model_dirs(lang: str) -> list[Path]:
    dirs = [paths.data_dir() / "voice" / lang, Path("/usr/share/nyxor/voice") / lang]
    extra = os.environ.get("NYXOR_VOICE_MODELS")
    if extra:
        dirs.insert(0, Path(extra) / lang)
    return dirs


def find_model(lang: str) -> Path | None:
    for d in model_dirs(lang):
        if (d / "am").is_dir() or (d / "conf").is_dir():
            return d
    return None


def vosk_available() -> bool:
    try:
        import vosk  # noqa: F401
        return True
    except Exception:
        return False


def recorder_argv() -> list[str] | None:
    """Raw 16 kHz mono S16LE audio on stdout from the default microphone."""
    if proc.which("arecord"):
        return ["arecord", "-q", "-f", "S16_LE", "-r", str(SAMPLE_RATE), "-c", "1", "-t", "raw"]
    if proc.which("pw-record"):
        return ["pw-record", "--rate", str(SAMPLE_RATE), "--channels", "1", "--format", "s16", "-"]
    if proc.which("parec"):
        return ["parec", "--rate", str(SAMPLE_RATE), "--channels", "1", "--format", "s16le", "--raw"]
    return None


def status(lang: str) -> dict:
    """What is available for voice input/output, with a human-readable reason when not."""
    model = find_model(lang)
    rec = recorder_argv()
    piper = piper_bin() and piper_voice(lang)
    espeak = proc.which("espeak-ng") or proc.which("espeak")
    reason = ""
    if not vosk_available():
        reason = "Vosk speech recognition is not installed"
    elif model is None:
        reason = f"No offline speech model for {LANGS.get(lang, lang)} (looked in {', '.join(map(str, model_dirs(lang)))})"
    elif rec is None:
        reason = "No audio recorder found (install alsa-utils or pipewire)"
    return {"stt": not reason, "tts": bool(piper or espeak), "reason": reason,
            "tts_engine": "piper" if piper else "espeak-ng" if espeak else "",
            "model": str(model) if model else "", "language": lang}


def _clean_for_tts(text: str) -> str:
    return text.replace("`", "").replace("*", "").replace("#", "")[:1000].strip()


def tts_plan(text: str, lang: str) -> dict | None:
    """How to speak `text`: Piper (neural) if available, else espeak-ng.

    Returns a dict the AI bridge turns into one or two processes:
      {"engine": "piper", "bin": ..., "args": [...], "stdin": text, "rate": 22050}
      {"engine": "espeak", "bin": ..., "args": [...]}            # plays by itself
    """
    clean = _clean_for_tts(text)
    if not clean:
        return None
    pbin, voice = piper_bin(), piper_voice(lang)
    if pbin and voice:
        return {"engine": "piper", "bin": pbin, "stdin": clean, "rate": 22050,
                "args": ["--model", str(voice), "--output-raw"]}
    exe = proc.which("espeak-ng") or proc.which("espeak")
    if exe:
        # Slightly slower with a small inter-word gap reads more clearly than the default.
        return {"engine": "espeak", "bin": exe,
                "args": ["-v", TTS_VOICE.get(lang, "en-us"), "-s", "150", "-g", "4", "-p", "45", clean]}
    return None


def tts_argv(text: str, lang: str) -> list[str] | None:
    """Back-compatible espeak-ng argv (used by tests)."""
    exe = proc.which("espeak-ng") or proc.which("espeak")
    if not exe or not _clean_for_tts(text):
        return None
    return [exe, "-v", TTS_VOICE.get(lang, "en-us"), "-s", "150", "-g", "4", "-p", "45", _clean_for_tts(text)]


class Recognizer:
    """Thin wrapper over a Vosk recognizer for one utterance stream."""

    def __init__(self, lang: str):
        from vosk import Model, KaldiRecognizer, SetLogLevel
        SetLogLevel(-1)
        model = find_model(lang)
        if model is None:
            raise RuntimeError(f"no speech model for {lang}")
        self._model = Model(str(model))
        self._rec = KaldiRecognizer(self._model, SAMPLE_RATE)

    def feed(self, chunk: bytes) -> tuple[str | None, str]:
        """Returns (final_text or None, partial_text)."""
        if self._rec.AcceptWaveform(chunk):
            return json.loads(self._rec.Result()).get("text", "").strip(), ""
        return None, json.loads(self._rec.PartialResult()).get("partial", "")

    def finish(self) -> str:
        return json.loads(self._rec.FinalResult()).get("text", "").strip()


def transcribe_wav(path: str | os.PathLike, lang: str) -> str:
    """Transcribe a 16 kHz mono 16-bit WAV file (used by tests and for audio evidence)."""
    rec = Recognizer(lang)
    parts = []
    with wave.open(str(path), "rb") as w:
        if w.getframerate() != SAMPLE_RATE or w.getnchannels() != 1 or w.getsampwidth() != 2:
            raise ValueError("WAV must be 16 kHz, mono, 16-bit")
        while True:
            data = w.readframes(4000)
            if not data:
                break
            final, _ = rec.feed(data)
            if final:
                parts.append(final)
    tail = rec.finish()
    if tail:
        parts.append(tail)
    return " ".join(parts).strip()


def _rms_level(chunk: bytes) -> float:
    """A 0..1 loudness estimate for a block of 16-bit mono PCM, for the UI meter."""
    import array
    import math
    if len(chunk) < 2:
        return 0.0
    a = array.array("h")
    a.frombytes(chunk[: len(chunk) - (len(chunk) % 2)])
    if not a:
        return 0.0
    rms = math.sqrt(sum(s * s for s in a) / len(a))
    # map ~full scale (32768) onto 0..1 with a gentle curve so quiet speech still shows
    return max(0.0, min(1.0, (rms / 32768.0) ** 0.5 * 2.2))


class Listener:
    """Streams the microphone into Vosk on a background thread.

    on_partial(text) and on_final(text) are called from that thread; Qt signals
    emitted from them are delivered to the UI thread automatically.
    """

    def __init__(self, lang: str, on_partial, on_final, on_error, argv: list[str] | None = None,
                 on_level=None):
        self.lang = lang
        self._on_partial, self._on_final, self._on_error = on_partial, on_final, on_error
        self._on_level = on_level
        self._argv = argv or recorder_argv()
        self._stop = threading.Event()
        self._proc: subprocess.Popen | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._argv is None:
            raise RuntimeError("no audio recorder available")
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="nyxor-voice", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        p = self._proc
        if p and p.poll() is None:
            p.terminate()

    @property
    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def _run(self) -> None:
        try:
            rec = Recognizer(self.lang)
            self._proc = subprocess.Popen(self._argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            last_partial = ""
            while not self._stop.is_set():
                chunk = self._proc.stdout.read(4000)
                if not chunk:
                    break
                if self._on_level:
                    self._on_level(_rms_level(chunk))
                final, partial = rec.feed(chunk)
                if final:
                    last_partial = ""
                    self._on_final(final)
                elif partial and partial != last_partial:
                    last_partial = partial
                    self._on_partial(partial)
            if not self._stop.is_set():
                tail = rec.finish()
                if tail:
                    self._on_final(tail)
                if self._proc.poll() not in (None, 0):
                    self._on_error("The microphone stopped (no input device?)")
        except Exception as exc:  # report, never crash the UI
            log.exception("voice listener failed")
            self._on_error(str(exc))
        finally:
            p = self._proc
            if p and p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    p.kill()
