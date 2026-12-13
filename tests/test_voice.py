"""Offline voice: model discovery, TTS command, and real speech recognition.

The recognition tests need a Vosk model; CI downloads the small English and
Persian models and sets OBLIVION_VOICE_MODELS. Without models they are skipped.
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
