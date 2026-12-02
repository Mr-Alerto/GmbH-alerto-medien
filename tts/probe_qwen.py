"""Hörprobe und Zeitmessung: Prüfsatz mit Qwen3-TTS (fertige Sprecher und Voice Design).

Aufruf: probe_qwen.py <custom|design> <modell> <zielordner> [--fp32]
"""
import sys
import time
from pathlib import Path

import re

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

modus, modell, ziel = sys.argv[1], sys.argv[2], Path(sys.argv[3])
ziel.mkdir(parents=True, exist_ok=True)
text = Path(__file__).with_name("pruefsatz.txt").read_text(encoding="utf-8").strip()
dtype = torch.float32 if "--fp32" in sys.argv else torch.bfloat16 if "--bf16" in sys.argv else torch.float16
kurz = modell.split("-")[-2] + "-" + modell.split("-")[-1]

t = time.time()
model = Qwen3TTSModel.from_pretrained(modell, device_map="cuda:0", dtype=dtype, attn_implementation="sdpa")
print(f"{modell}: Laden {time.time() - t:.1f} s, dtype {dtype}", flush=True)

if modus == "custom":
    print("Sprecher:", model.get_supported_speakers(), "Sprachen:", model.get_supported_languages(), flush=True)
    laeufe = [(s, dict(speaker=s)) for s in model.get_supported_speakers()
              if len(sys.argv) < 5 or sys.argv[4].startswith("--") or s in sys.argv[4].split(",")]
    erzeugen = model.generate_custom_voice
else:
    stimmen = {
        "trainer-mann": "Ein freundlicher deutscher Sprecher mittleren Alters mit warmer, ruhiger, tiefer Stimme. "
                        "Spricht klar, deutlich und in angenehmem Tempo wie ein erfahrener Schulungsleiter.",
        "trainerin-frau": "Eine freundliche deutsche Sprecherin, etwa 35 Jahre alt, mit warmer, klarer Stimme. "
                          "Spricht ruhig, deutlich und sympathisch wie eine professionelle Trainerin.",
        "nachrichten-mann": "Ein professioneller deutscher Nachrichtensprecher mit sonorer, sachlicher Stimme, "
                            "neutralem Hochdeutsch und gleichmäßigem Tempo.",
    }
    laeufe = [(n, dict(instruct=i)) for n, i in stimmen.items()]
    erzeugen = model.generate_voice_design

for name, kw in laeufe:
    torch.cuda.reset_peak_memory_stats()
    t = time.time()
    try:
        teile = re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ])", text) if "--saetze" in sys.argv else [text]
        stuecke = []
        for teil in teile:
            wavs, sr = erzeugen(text=teil, language="German", max_new_tokens=1200, **kw)
            stuecke += [wavs[0], np.zeros(int(sr * 0.35), dtype=wavs[0].dtype)]
            torch.cuda.empty_cache()
        wavs = [np.concatenate(stuecke[:-1])]
    except Exception as e:
        print(f"{name}: FEHLER {type(e).__name__}: {str(e)[:120]}", flush=True)
        torch.cuda.empty_cache()
        continue
    dauer = time.time() - t
    laenge = len(wavs[0]) / sr
    sf.write(ziel / f"qwen-{kurz}-{name}.wav", wavs[0], sr)
    print(f"{name}: {laenge:.1f} s Audio in {dauer:.1f} s (Faktor {dauer / laenge:.2f}), "
          f"VRAM max {torch.cuda.max_memory_allocated() / 2**30:.2f} GB", flush=True)
