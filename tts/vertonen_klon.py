"""Text mit einer festen Stimme vertonen: Vorlage einmal per Beschreibung erzeugen (oder vorhandene WAV),
dann jeden Absatz mit dem Base-Modell klonen (0,6B; 1,7B passt nicht in 5 GB). Eine Vorlage für alles hält die Stimmlage stabil.

Aufruf: vertonen_klon.py <text.txt> <ziel.wav> <vorlage.wav> [beschreibung]
Fehlt vorlage.wav, wird sie aus der Beschreibung erzeugt; liegt ihre Grundtonhöhe über MAX_F0 (Standard 150 Hz),
wird bis zu fünfmal neu erzeugt (das Entwurfsmodell hält „tief“ nicht immer ein). „[ernst]“-Marker werden entfernt (Ernst nur über den Text).
"""
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

VORLAGE_TEXT = ("Guten Tag und herzlich willkommen. In den nächsten Minuten fassen wir die wichtigsten "
                "Neuerungen der Woche zusammen, ruhig, sachlich und verständlich.")
MAX_ZEICHEN = int(os.environ.get("MAX_ZEICHEN", "160"))
TEMPERATUR = float(os.environ.get("TEMPERATUR", "0.6"))
PAUSE_STUECK, PAUSE_ABSATZ = 0.2, 0.5
MAX_F0 = float(os.environ.get("MAX_F0", "150"))
lade = dict(device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa")
sampling = dict(temperature=TEMPERATUR, subtalker_temperature=TEMPERATUR, top_k=30, max_new_tokens=2000)



def grundton(audio, sr):
    """Median der Grundfrequenz in Hz (Autokorrelation, nur laute Abschnitte)."""
    werte = []
    for s in range(0, len(audio) - 2048, sr // 10):
        x = audio[s:s + 2048]
        if np.sqrt((x ** 2).mean()) < 0.02:
            continue
        x = x - x.mean()
        c = np.correlate(x, x, "full")[2047:]
        lo, hi = sr // 400, sr // 60
        k = lo + int(np.argmax(c[lo:hi]))
        if c[k] > 0.3 * c[0]:
            werte.append(sr / k)
    return float(np.median(werte)) if werte else 0.0


quelle, ziel, vorlage = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
if not vorlage.exists():
    design = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", **lade)
    for versuch in range(1, 6):
        wavs, sr = design.generate_voice_design(text=VORLAGE_TEXT, language="German", instruct=sys.argv[4], **sampling)
        f0 = grundton(wavs[0].astype(np.float32), sr)
        print(f"Vorlage {vorlage.name}, Versuch {versuch}: {len(wavs[0]) / sr:.1f} s, Grundton {f0:.0f} Hz", flush=True)
        if f0 <= MAX_F0:
            break
    else:
        sys.exit(f"Keine Vorlage unter {MAX_F0:.0f} Hz nach 5 Versuchen")
    sf.write(vorlage, wavs[0], sr)
    # Frischer Prozess für das Klonen, sonst bleibt der Speicher des Entwurfsmodells belegt.
    os.execv(sys.executable, [sys.executable, "-I", *sys.argv])

model = Qwen3TTSModel.from_pretrained(os.environ.get("KLON_MODELL", "Qwen/Qwen3-TTS-12Hz-0.6B-Base"), **lade)
prompt = model.create_voice_clone_prompt(ref_audio=str(vorlage), ref_text=VORLAGE_TEXT)


def stuecke(absatz):
    aktuell = ""
    for satz in re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ])", absatz):
        if aktuell and len(aktuell) + len(satz) > MAX_ZEICHEN:
            yield aktuell
            aktuell = satz
        else:
            aktuell = f"{aktuell} {satz}".strip()
    if aktuell:
        yield aktuell


def ohne_rand(audio, sr, schwelle=0.01, rest=0.05):
    laut = np.flatnonzero(np.abs(audio) > schwelle)
    if not len(laut):
        return audio
    return audio[max(laut[0] - int(sr * rest), 0):min(laut[-1] + int(sr * rest), len(audio))]


absaetze = [a.replace("[ernst]", "").strip() for a in quelle.read_text(encoding="utf-8").split("\n\n") if a.strip()]
teile, start, sr = [], time.time(), None
for nr, absatz in enumerate(absaetze, 1):
    for i, stueck in enumerate(stuecke(absatz)):
        wavs, sr = model.generate_voice_clone(text=stueck, language="German", voice_clone_prompt=prompt, **sampling)
        if i:
            teile.append(np.zeros(int(sr * PAUSE_STUECK), dtype=np.float32))
        teile.append(ohne_rand(wavs[0].astype(np.float32), sr))
        torch.cuda.empty_cache()
    teile.append(np.zeros(int(sr * PAUSE_ABSATZ), dtype=np.float32))
    print(f"Absatz {nr}/{len(absaetze)} fertig nach {time.time() - start:.0f} s", flush=True)

audio = np.concatenate(teile)
audio *= 0.89 / max(np.abs(audio).max(), 1e-6)
sf.write(ziel, audio, sr)
dauer = time.time() - start
print(f"Fertig: {len(audio) / sr:.0f} s Audio in {dauer:.0f} s (Faktor {dauer / (len(audio) / sr):.2f}), "
      f"VRAM max {torch.cuda.max_memory_allocated() / 2**30:.2f} GB", flush=True)
