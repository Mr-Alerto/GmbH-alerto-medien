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
- Nächster Versuch: NVIDIA `.run` 580.196.11 (neueste 580er), erst Probebau, dann Installation mit DKMS.
