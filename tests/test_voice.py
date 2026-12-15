"""Offline voice: model discovery, TTS command, and real speech recognition.

The recognition tests need a Vosk model; CI downloads the small English and
Persian models and sets NYXOR_VOICE_MODELS. Without models they are skipped.
"""
import os
import shutil
import subprocess
import threading
import wave

import numpy as np
import pytest

from backend.ai import voice
from backend.ai.persian import has_persian

HAVE_EN = voice.vosk_available() and voice.find_model("en") is not None
HAVE_FA = voice.vosk_available() and voice.find_model("fa") is not None
ESPEAK = shutil.which("espeak-ng")


def test_status_explains_missing_model(monkeypatch, tmp_path):
    monkeypatch.setattr(voice, "model_dirs", lambda lang: [tmp_path / lang])
    st = voice.status("en")
    assert st["stt"] is False and st["reason"]


def test_tts_voice_follows_language():
    if not ESPEAK:
        pytest.skip("espeak-ng not installed")
    assert voice.tts_argv("سلام", "fa")[1:3] == ["-v", "fa"]
    assert voice.tts_argv("hello", "en")[1:3] == ["-v", "en-us"]
    assert voice.tts_argv("", "en") is None


def _speech_wav(text, lang, path):
    """Synthesise speech with espeak-ng and resample to 16 kHz mono for Vosk."""
    raw = path.with_suffix(".22k.wav")
    subprocess.run([ESPEAK, "-v", voice.TTS_VOICE[lang], "-s", "140", "-w", str(raw), text], check=True)
    with wave.open(str(raw)) as w:
        rate = w.getframerate()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    n = int(len(data) * 16000 / rate)
    res = np.interp(np.linspace(0, len(data) - 1, n), np.arange(len(data)), data).astype(np.int16)
    silence = np.zeros(8000, dtype=np.int16)
    out = np.concatenate([silence, res, silence, silence])
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(out.tobytes())
    return path


@pytest.mark.skipif(not (HAVE_EN and ESPEAK), reason="Vosk English model or espeak-ng missing")
def test_english_speech_is_recognised(tmp_path):
    wav = _speech_wav("show me the network status", "en", tmp_path / "en.wav")
    text = voice.transcribe_wav(wav, "en")
    assert "network" in text, text


@pytest.mark.skipif(not (HAVE_FA and ESPEAK), reason="Vosk Persian model or espeak-ng missing")
def test_persian_speech_is_recognised(tmp_path):
    wav = _speech_wav("سلام", "fa", tmp_path / "fa.wav")
    text = voice.transcribe_wav(wav, "fa")
    assert text and has_persian(text), text


@pytest.mark.skipif(not (HAVE_EN and ESPEAK), reason="Vosk English model or espeak-ng missing")
def test_listener_streams_recorder_output(tmp_path):
    wav = _speech_wav("what time is it", "en", tmp_path / "t.wav")
    raw = tmp_path / "t.raw"
    with wave.open(str(wav)) as w:
        raw.write_bytes(w.readframes(w.getnframes()))
    finals, errors, done = [], [], threading.Event()

    def on_final(t):
        finals.append(t)
        done.set()

    lst = voice.Listener("en", lambda p: None, on_final, errors.append, argv=["cat", str(raw)])
    lst.start()
    assert done.wait(30), errors
    lst.stop()
    assert "time" in " ".join(finals), finals


def test_tts_plan_prefers_piper(monkeypatch, tmp_path):
    vdir = tmp_path / "piper"
    (vdir / "voices" / "en").mkdir(parents=True)
    (vdir / "piper").write_text("#!/bin/sh\n")
    (vdir / "piper").chmod(0o755)
    onnx = vdir / "voices" / "en" / "en_US-lessac-medium.onnx"
    onnx.write_bytes(b"onnx")
    (onnx.with_suffix(".onnx.json")).write_text("{}")
    monkeypatch.setenv("NYXOR_PIPER", str(vdir))
    plan = voice.tts_plan("hello there", "en")
    assert plan["engine"] == "piper" and plan["stdin"] == "hello there"
    assert plan["bin"].endswith("/piper") and "--output-raw" in plan["args"]
    assert "--model" in plan["args"]


def test_tts_plan_falls_back_to_espeak(monkeypatch):
    monkeypatch.delenv("NYXOR_PIPER", raising=False)
    monkeypatch.setattr(voice, "PIPER_DIRS", [])
    monkeypatch.setattr(voice.proc, "which", lambda n: "/usr/bin/espeak-ng" if "espeak" in n else None)
    plan = voice.tts_plan("hi", "fa")
    assert plan["engine"] == "espeak" and plan["args"][:3] == ["-v", "fa", "-s"]
    monkeypatch.setattr(voice.proc, "which", lambda n: None)
    assert voice.tts_plan("hi", "fa") is None


def test_status_reports_tts_engine(monkeypatch):
    monkeypatch.delenv("NYXOR_PIPER", raising=False)
    monkeypatch.setattr(voice, "PIPER_DIRS", [])
    monkeypatch.setattr(voice.proc, "which", lambda n: "/usr/bin/espeak-ng" if "espeak" in n else None)
    assert voice.status("en")["tts_engine"] == "espeak-ng"


def test_rms_level_range():
    import numpy as np
    assert voice._rms_level(b"") == 0.0
    quiet = (np.zeros(2000, dtype=np.int16)).tobytes()
    loud = (np.full(2000, 20000, dtype=np.int16)).tobytes()
    assert voice._rms_level(quiet) == 0.0
    lv = voice._rms_level(loud)
    assert 0.0 < lv <= 1.0


def test_audio_player_argv_prefers_aplay(monkeypatch):
    monkeypatch.setattr(voice.proc, "which", lambda n: "/usr/bin/aplay" if n == "aplay" else None)
    argv = voice.audio_player_argv(22050)
    assert argv[0] == "aplay" and "22050" in argv
