"""Text absatzweise vertonen: Stimme per Beschreibung entwerfen, dann mit dem Base-Modell klonen.

Aufruf: vertonen_qwen.py <text.txt> <ziel.wav> [beschreibung]
Absätze (Leerzeile) bekommen eine längere Pause als Sätze. Stimmvorlage wird neben dem Ziel abgelegt.
"""
import gc
import re
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

STANDARD = ("Ein professioneller deutscher Nachrichtensprecher mit sonorer, sachlicher Stimme, "
            "neutralem Hochdeutsch und gleichmäßigem, angenehmem Tempo.")
VORLAGE_TEXT = ("Guten Tag und herzlich willkommen. Heute schauen wir uns die wichtigsten Neuerungen "
                "der Woche an, kurz und verständlich zusammengefasst.")

quelle, ziel = Path(sys.argv[1]), Path(sys.argv[2])
beschreibung = sys.argv[3] if len(sys.argv) > 3 else STANDARD
vorlage = ziel.with_name(ziel.stem + "-vorlage.wav")
lade = dict(device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa")

if not vorlage.exists():
    design = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", **lade)
    wavs, sr = design.generate_voice_design(text=VORLAGE_TEXT, language="German", instruct=beschreibung,
                                            max_new_tokens=1200)
    sf.write(vorlage, wavs[0], sr)
    print(f"Vorlage: {len(wavs[0]) / sr:.1f} s", flush=True)
    del design
    gc.collect()
    torch.cuda.empty_cache()

model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-Base", **lade)
prompt = model.create_voice_clone_prompt(ref_audio=str(vorlage), ref_text=VORLAGE_TEXT)

absaetze = [a.strip() for a in quelle.read_text(encoding="utf-8").split("\n\n") if a.strip()]
stuecke, start = [], time.time()
for nr, absatz in enumerate(absaetze, 1):
    for satz in re.split(r"(?<=[.!?:])\s+(?=[A-ZÄÖÜ])", absatz):
        wavs, sr = model.generate_voice_clone(text=satz, language="German", voice_clone_prompt=prompt,
                                              max_new_tokens=1200)
        stuecke += [wavs[0], np.zeros(int(sr * 0.3), dtype=wavs[0].dtype)]
        torch.cuda.empty_cache()
    stuecke.append(np.zeros(int(sr * 0.5), dtype=stuecke[0].dtype))
    print(f"Absatz {nr}/{len(absaetze)} fertig nach {time.time() - start:.0f} s", flush=True)

audio = np.concatenate(stuecke)
sf.write(ziel, audio, sr)
dauer = time.time() - start
print(f"Fertig: {len(audio) / sr:.0f} s Audio in {dauer:.0f} s (Faktor {dauer / (len(audio) / sr):.2f}), "
      f"VRAM max {torch.cuda.max_memory_allocated() / 2**30:.2f} GB", flush=True)
