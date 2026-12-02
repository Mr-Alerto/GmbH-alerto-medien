"""Hörprobe und Zeitmessung: Prüfsatz mit Voice Design (ohne Vorlage-Aufnahme)."""
import sys
import time
from pathlib import Path

import soundfile as sf
import torch
from omnivoice import OmniVoice
from omnivoice.models.omnivoice import OmniVoiceGenerationConfig

ziel = Path(sys.argv[1] if len(sys.argv) > 1 else "/opt/omnivoice/proben")
ziel.mkdir(parents=True, exist_ok=True)
text = Path(__file__).with_name("pruefsatz.txt").read_text(encoding="utf-8").strip()
dtype = torch.float16 if "--fp32" not in sys.argv else torch.float32

t = time.time()
model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cuda:0", dtype=dtype)
print(f"Laden: {time.time() - t:.1f} s, dtype {dtype}")

stimmen = {
    "mann": "Male, Middle-aged, Low Pitch",
    "frau": "Female, Young Adult, Moderate Pitch",
}
cfg = OmniVoiceGenerationConfig(num_step=64)
for name, instruct in stimmen.items():
    torch.cuda.reset_peak_memory_stats()
    t = time.time()
    audio = model.generate(text=text, language="de", instruct=instruct, generation_config=cfg)
    dauer = time.time() - t
    laenge = len(audio[0]) / model.sampling_rate
    sf.write(ziel / f"probe-{name}.wav", audio[0], model.sampling_rate)
    print(f"{name}: {laenge:.1f} s Audio in {dauer:.1f} s (Faktor {dauer / laenge:.2f}), "
          f"VRAM max {torch.cuda.max_memory_allocated() / 2**30:.2f} GB")
