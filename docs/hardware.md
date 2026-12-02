# Hardware

Proxmox-Host (PVE 9.2): Intel i5-9400 (6 Kerne), 31 GB RAM, NVIDIA Quadro P2000 (GP106GL, 5 GB, Pascal).

Stand bei Projektbeginn:

- Die P2000 hängt am Host (Treiber nouveau) und ist an keinen Gast durchgereicht.
- Keine IOMMU-Gruppen (VT-d vermutlich im BIOS aus) → Durchreichen an eine VM geht derzeit nicht.
- Plan: NVIDIA-Treiber am Host, TTS in einem LXC mit geteilter GPU. Eine zweite P2000 kann später dazukommen.

Zu beachten (nicht gemessen):

- Pascal rechnet float16 sehr langsam → OmniVoice vermutlich mit float32; ob das in 5 GB passt, ist offen.
- Neue PyTorch-Builds unterstützen ältere Karten teils nicht mehr → passende Version wählen.
- NVIDIA-Treiber 580 ist die letzte Reihe mit Pascal-Unterstützung.

## Treiber am Host

- Paketquellen auf `pve-no-subscription` + Debian `non-free` umgestellt (Sicherung `/root/apt-sicherung-20261202`).
- Debian-Treiber 550.163 (`nvidia-kernel-dkms`) baut **nicht** gegen Kernel 7.0 (`__vm_flags`, `in_irq`); Pakete sind halb installiert.
- Installiert: NVIDIA `.run` 580.196.11 mit DKMS (`/root/nvidia-580`), baut für 7.0.2-6 und 7.0.14-31.
  nouveau gesperrt (`/etc/modprobe.d/blacklist-nouveau.conf`), Module über `/etc/modules-load.d/nvidia.conf`,
  Gerätedateien über `/etc/udev/rules.d/70-nvidia.rules`. Kein Neustart nötig gewesen.

## LXC 105 `tts`

Debian 13, unprivilegiert, 4 Kerne, 8 GB RAM, 50 GB (ssd500), 10.17.0.12, GPU über `dev0`–`dev5`
(`/dev/nvidia*`). Darin Treiber-Bibliotheken 580.196.11 (`--no-kernel-module`), ffmpeg,
`/opt/omnivoice/venv` mit torch 2.8.0+cu126 und omnivoice 0.2.1, Modelle in `HF_HOME=/opt/omnivoice/hf`.

## Messung P2000 (Prüfsatz, num_step 64, Voice Design)

| | Wert |
|---|---|
| Matmul float32 / float16 | 1,85 / 2,09 TFLOPS (float16 ist auf Pascal hier nicht langsamer) |
| Laden (erstes Mal inkl. Download) | 156 s |
| 13,7 s Audio | 118 s → Faktor ≈ 8,5 (5 min Audio ≈ 43 min) |
| VRAM | 2,3 GB |

## Qwen3-TTS auf der P2000

Eigene Umgebung `/opt/qwentts/venv` (torch 2.8.0+cu126, qwen-tts 0.1.1, Apache-2.0). Skript `tts/probe_qwen.py`.

- float16 bricht ab (CUDA-Assert, Überlauf), float32 passt nicht in 5 GB → **bfloat16** verwenden; läuft auf Pascal
  emuliert, aber ausreichend schnell.
- 0,6B CustomVoice (9 Sprecher): Faktor ≈ 1,95, VRAM 3,0–3,1 GB.
- 1,7B VoiceDesign: am Stück Speicher voll; **satzweise** (`--saetze`, `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`)
  Faktor ≈ 1,9, VRAM 4,3 GB.
- Qwen spricht ruhiger: Prüfsatz ≈ 20 s statt 14 s bei OmniVoice.
