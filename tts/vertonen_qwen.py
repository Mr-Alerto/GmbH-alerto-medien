"""Text vertonen mit Qwen3-TTS, direkt mit einem fertigen Sprecher oder einer Stimme per Beschreibung.

Aufruf: vertonen_qwen.py <text.txt> <ziel.wav> sprecher:<name> | design:<beschreibung>
Absätze mit „[ernst]“ am Anfang werden ernster gesprochen, alle anderen sachlich-freundlich; beide Stile
verlangen akzentfreies Hochdeutsch. Erzeugt absatzweise (lange Absätze in Stücke bis ca. 300 Zeichen), schneidet Stille an den Rändern
ab und setzt kurze, gleichmäßige Pausen. So bleibt der Fluss erhalten und es entstehen keine Stopps.
"""
import re
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

MAX_ZEICHEN = int(__import__("os").environ.get("MAX_ZEICHEN", "300"))
PAUSE_STUECK, PAUSE_ABSATZ = 0.2, 0.5
STIL = {
    "normal": "Native German speaker, standard High German without any foreign accent. "
              "Calm, friendly and factual tone, natural and fluent pace.",
    "ernst": "Native German speaker, standard High German without any foreign accent. "
             "Serious and focused tone, slightly slower and emphatic, but calm and not dramatic.",
}

quelle, ziel, stimme = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
art, wert = stimme.split(":", 1)
lade = dict(device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa")
if art == "sprecher":
    model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", **lade)
    erzeugen = lambda t, stil: model.generate_custom_voice(text=t, language="German", speaker=wert,
                                                           instruct=STIL[stil], max_new_tokens=2000)
else:
    model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", **lade)
    erzeugen = lambda t, stil: model.generate_voice_design(text=t, language="German",
                                                           instruct=f"{wert} {STIL[stil]}", max_new_tokens=2000)


def stuecke(absatz):
    saetze, aktuell = re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ])", absatz), ""
    for satz in saetze:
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
    a, e = max(laut[0] - int(sr * rest), 0), min(laut[-1] + int(sr * rest), len(audio))
    return audio[a:e]


absaetze = [a.strip() for a in quelle.read_text(encoding="utf-8").split("\n\n") if a.strip()]
teile, start, sr = [], time.time(), None
for nr, absatz in enumerate(absaetze, 1):
    stil = "ernst" if absatz.startswith("[ernst]") else "normal"
    absatz = absatz.removeprefix("[ernst]").strip()
    for i, stueck in enumerate(stuecke(absatz)):
        wavs, sr = erzeugen(stueck, stil)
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
