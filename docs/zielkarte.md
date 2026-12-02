# Zielkarte

## Ziel

Lokale, natürlich klingende deutsche Sprachausgabe (OmniVoice) für Schulungsvideos, Videokurse und
einen News-Podcast; später Material für Instagram/Facebook im bestehenden Stil. Alles läuft im Haus.

## Erfolgskriterien

1. Der Prüfsatz (`tts/pruefsatz.txt`) klingt mit der gewählten Vorlage natürlich, ohne Akzent und
   ohne Lesefehler. Abnahme durch: _offen_.
2. 5 Minuten Schulungstext werden in höchstens _offen_ Minuten als WAV/MP3 erzeugt.
3. Lizenzen und Einverständnisse sind in `docs/rechtliches.md` geklärt und belegt.
4. Der Ablauf ist hier dokumentiert und von einer zweiten Person (_offen_) wiederholbar.

## Entscheidungen

- Eigenes Repo statt Arbeits-Repo (eigenes Projekt mit Kursen, Podcast, Social Media).
- Läuft auf dem Proxmox-Host mit Quadro P2000 (siehe `docs/hardware.md`), eine zweite P2000 ist in Aussicht.
- Kurse zuerst vollautomatisch aus Folien/Markdown, später gemischt mit Bildschirmaufnahmen.
- Startstimme: Thorsten-Voice (frei lizenziert, Lizenz noch prüfen), langfristig eigene Firmenstimme.

## Nicht im Umfang

Cloud-Sprachdienste (ElevenLabs, Edge-TTS), Stimmumwandlung, Vorlagen aus XTTS oder anderen Diensten.

## Offene Punkte

- [ ] NVIDIA-Treiber am Host, LXC für TTS mit GPU
- [ ] OmniVoice auf der P2000 messen (float32, PyTorch-Version für Pascal)
- [ ] Lizenzen prüfen: OmniVoice Code und Gewichte, Thorsten-Voice
- [ ] Einverständniserklärung für eine Firmenstimme (inkl. Nutzung nach Austritt)
- [ ] Kennzeichnung „KI-generierte Stimme“ (EU AI Act) festlegen
- [ ] Export der Instagram/Facebook-Beiträge (Meta Business Suite), nur eigene Texte auswerten
