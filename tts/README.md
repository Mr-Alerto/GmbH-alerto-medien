# Sprachausgabe (OmniVoice)

Geplant: kleiner FastAPI-Server im OpenAI-Format `POST /v1/audio/speech` (`input`, `voice`,
`response_format` mp3/wav/opus/flac, `speed`), Stimmen als zwischengespeicherte `.pt`-Prompts.

## Textaufbereitung (vor jeder Vertonung)

- Datum und Uhrzeit ausschreiben („24. November 2026 um 3 Uhr“).
- Abkürzungen auflösen („z. B.“ → „zum Beispiel“).
- Wörter in GROSSBUCHSTABEN klein schreiben (sonst buchstabiert); Kürzel wie VPN/DNS bleiben.
- Englische Namen lautschriftlich schreiben.
- Jede Zeile mit Satzzeichen beenden (Pause).
