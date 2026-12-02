# Konzept: Alerto News (Website + Podcast)

Status: **Konzept, nicht umgesetzt.** Nichts ist eingerichtet oder deployt. Annahmen sind mit _(Annahme)_
markiert, nicht Geprüftes mit _(nicht geprüft)_.

## 1. Zielgruppe und Zweck

| | Phase 1: intern (Techniker) | Später: Kunden |
|---|---|---|
| Zweck | Wöchentliche Produkt-News nachlesen und unterwegs anhören, Archiv zum Nachschlagen („Wann kam die Datto-Variablen-Änderung?“) | Kundenbindung, Expertise zeigen |
| Inhalt | Voller Bericht inkl. interner Hinweise („bei Kunden prüfen“, Planner-Vorschlag) | Eigene, gekürzte Fassung ohne interne Arbeitsanweisungen, ohne Planner-Vorschlag, ohne Hinweise auf unsere Kundenumgebungen |
| Zugriff | Nur Firmennetz/VPN | Öffentlich oder mit Kundenlogin |
| Hosting | Löschserver (siehe 3) | **Nicht** auf dem Löschserver, sondern externes statisches Hosting (eigene Entscheidung später) |
| Recht | Kennzeichnung KI-Stimme, Quellenlinks | Zusätzlich Impressum, Datenschutzerklärung, Haftungsausschluss, redaktionelle Freigabe, Marken-/Logo-Nutzung prüfen |

Die Kundenfassung ist ein eigenes Produkt mit eigenem Freigabeprozess; der Generator soll sie später
aus demselben Bericht bauen können (Abschnitte per Markierung ausblenden), mehr nicht in Phase 1.

## 2. Funktionen (Phase 1)

- **Startseite:** neueste Ausgabe oben (Top der Woche, Player), darunter Archiv aller Ausgaben (KW, Zeitraum, Dauer).
- **Ausgabenseite:** Bericht als HTML, Player (HTML5 `<audio>`, kein externer Player), Kapitel je Hersteller
  als Sprungmarken unter dem Player, MP3-Download, Quellenlinks je Meldung, Hinweis „KI-generierte Stimme,
  Text KI-erstellt und von … geprüft“.
- **Suche/Filter:** clientseitig über einen beim Bauen erzeugten `suche.json` (Ausgabe, Hersteller,
  Bewertung, Titel, Kurztext); Filter nach Hersteller und Bewertung [Hoch]/[Mittel], Volltext einfach
  (Teilwort). Kleines eigenes JavaScript, keine Bibliothek, kein CDN.
- **Feeds:** RSS 2.0 mit `<enclosure>` (Podcast-tauglich, iTunes-Tags optional) und Kapitel als
  Podlove Simple Chapters bzw. `podcast:chapters`-JSON.
- **Kennzeichnung:** fester Hinweis im Seitenfuß, auf jeder Ausgabe beim Player, im Feed (`<description>`)
  und – wie schon in `podcast/probe-folge.txt` – gesprochen am Ende jeder Folge.
- **Bewusst nicht:** Kommentare, Benutzerkonten, Statistik/Tracking, externe Schriften oder Skripte.

## 3. Technische Varianten und Empfehlung

Grundsatz für alle Varianten: **statische Seite**, gebaut von einem Python-Skript im Repo
(Python 3 + `python3-markdown` aus Debian, sonst nur Standardbibliothek; Vorlagen mit `string.Template`).
Keine Datenbank, kein CMS, keine Node-Toolchain. Ein nginx liefert nur Dateien aus.

Vorgabe: Die Seite läuft auf dem Löschserver (Proxmox „pve“, 172.17.40.2, Werkstattnetz).

Stand Löschserver (lesend geprüft am 2026-12-02):

| | Wert |
|---|---|
| CPU/RAM | 8 Kerne, 15 GiB, davon ca. 5 GiB verfügbar (VM 104 und VM 105 je 4 GiB) |
| `local` (Verzeichnis, Backups/Templates) | 69 GB, **ca. 25 GB frei**; davon `dump` 30 GB (3 × VM 104, `keep-daily=3`) |
| `local-lvm` (thin) | 137 GB, 14 % belegt, ca. 123 GB frei (thin, überbuchbar) |
| Gäste | VM 104 `loeschtool-dev` (.3), VM 105 `nextcloud-test` (.4) |
| LXC-Templates | keins im Cache, müsste geladen werden (Debian 13, ca. 130 MB) |
| Backup | Job `loeschvm-taeglich` 02:40, nur VM 104, Ziel `local` |

Die Notiz „ca. 37 GB frei“ stimmt nicht mehr: der knappe Speicher ist `local` mit ca. 25 GB, weil dort die
Backups liegen. Die Website braucht selbst sehr wenig (s. u.), der Platz ist kein Hindernis, solange
Backups der News-LXC klein bleiben.

### Variante A (Empfehlung): eigener kleiner LXC auf dem Löschserver

- LXC z. B. 106 `news`, Debian 13, unprivilegiert, 1 Kern, 256–512 MB RAM, 4 GB Disk auf `local-lvm`,
  feste IP im Werkstattnetz (Vorschlag 172.17.40.6 _(Annahme: frei; .1, .4, .5 sind belegt, DHCP-Bereich
  der OPNsense nicht geprüft)_). Nur nginx + rsync, kein Python nötig (gebaut wird auf work-core).
- Platzbedarf: MP3 mit 96–128 kbit/s mono ≈ 1–3 MB pro 3-Minuten-Folge → **ca. 150 MB pro Jahr**,
  dazu einige MB HTML. Backup per vzdump (zstd) ebenfalls < 1 GB.
- Vorteile: klare Trennung von Kundendaten/Zertifikaten in VM 104, eigene Firewall-Regeln, eigenes Backup,
  später leicht verschiebbar. Kosten: ein weiterer Gast zu patchen.

### Variante B: in VM 104 mitlaufen (zweiter nginx-`server`)

- Kein neuer Gast, TLS und nginx sind schon da.
- **Nicht empfohlen:** VM 104 enthält Kundendaten, Löschzertifikate und den CA-Schlüssel. Jeder zusätzliche
  Dienst, jedes Hochladen von Dateien (MP3/HTML per SSH) und jeder zusätzliche Benutzer vergrößert die
  Angriffsfläche und vermischt Zuständigkeiten (ISO 27001 A.8.22 Netztrennung / A.8.31 Trennung von
  Umgebungen, Prinzip der minimalen Rechte). Fehler im News-Deploy könnten den Löschplatz stören.
  Außerdem wächst das tägliche Backup der Lösch-VM, das ohnehin den knappen `local`-Speicher füllt.

### Variante C: Alternativen im Servernetz (zum Vergleich)

- LXC 102 `work-dashboard` (nginx, schon mit IP-Allowlist): technisch am einfachsten, aber 4 GB-Disk,
  512 MB RAM und anderer Zweck; laut Vorgabe nicht gewünscht.
- Eigener LXC auf dem Haupt-Proxmox neben LXC 105: kurze Wege für die MP3s, aber ebenfalls nicht Vorgabe.

**Empfehlung: Variante A.** Aufwand gering, Wartung = Debian-Updates des LXC + Generator im Repo.

## 4. Ablauf pro Woche

```
Bericht (Markdown, KI)  ──►  Freigabe 1 (Mensch: Inhalt, keine Kundendaten)
        │
        ▼
Sprechtext (KI aus Bericht, mit [kapitel: …] und [ernst])  ──►  Freigabe 2 (Mensch: Aussprache, Länge)
        │
        ▼
Vertonung LXC 105 (vertonen_qwen.py, ca. 6 min) ─► WAV ─► ffmpeg (Lautheit, MP3, ID3) ─► Kapitelzeiten
        │
        ▼
Anhören (Mensch, Stichprobe Anfang/Ende/[ernst]-Stellen)  ──►  Freigabe 3 = „veröffentlichen“
        │
        ▼
work-core: Seite bauen (bauen.py) ─► rsync per SSH ─► LXC news (Werkstattnetz)
```

| Schritt | Automatisierbar | Mensch |
|---|---|---|
| Bericht erstellen | ja (wie heute) | prüft Fakten, streicht Kundenbezüge |
| Sprechtext erzeugen | ja (Regeln aus `tts/README.md`) | prüft Aussprache/Zahlen |
| Vertonung + MP3 + Kapitel | ja, per Skript über `ssh proxmox 'pct exec 105 …'` | – |
| Anhören | – | ja, kurze Abnahme |
| Bauen + Hochladen | ja, ein Befehl | löst ihn aus (= Freigabe) |

Kapitel: Der Sprechtext bekommt Marker `[kapitel: Acronis]` am Absatzanfang. `vertonen_qwen.py` kennt die
Dauer jedes Absatzes und schreibt zusätzlich eine kleine `kapitel.json` (Startzeit, Titel). Das ist eine
kleine Erweiterung des Skripts (vorher auf Test-Umgebung prüfen).

Richtung der Verbindungen: Laut Vorgabe darf das Servernetz ins Werkstattnetz, umgekehrt _(Annahme)_ nicht.
Deshalb **schiebt work-core** (Servernetz) die fertige Seite in den News-LXC; der News-LXC holt nichts aus
dem Servernetz. Die MP3 holt work-core vorher aus LXC 105 (gleiches Netz).

## 5. Ablage

Im Repo (`news/`, neu):

| Pfad | Inhalt |
|---|---|
| `news/ausgaben/ausgabe-001/bericht.md` | Freigegebener Bericht mit Kopfdaten (Ausgabe-Nr., KW, Zeitraum, Freigabe-Kürzel, Dauer) |
| `news/ausgaben/ausgabe-001/sprechtext.txt` | Sprechtext mit `[kapitel: …]`/`[ernst]` |
| `news/ausgaben/ausgabe-001/kapitel.json` | Kapitelzeiten (klein, Text) |
| `news/generator/bauen.py` | Generator (Markdown → HTML, Archiv, `suche.json`, `feed.xml`) |
| `news/vorlagen/` | HTML-Vorlagen, `stil.css`, `suche.js` |
| `news/nginx/news.conf` | nginx-Konfiguration als Vorlage (ohne Zertifikate/Schlüssel) |

Laufende Nummer statt KW/Datum im Ordnernamen (Repo-Regel „kein Datum im Dateinamen“); KW und Zeitraum
stehen in den Kopfdaten. Das gebaute HTML kommt **nicht** ins Repo (Build-Ordner außerhalb, z. B.
`~/news-build/`).

Außerhalb des Repos:

- **MP3 (Original):** LXC 105 unter `/srv/podcast/ausgabe-001.mp3` (WAV nach Abnahme löschen).
- **MP3 (ausgeliefert):** News-LXC `/var/www/news/audio/`. Damit liegen die Folgen an zwei Orten.
- **Backup:** News-LXC in einen eigenen vzdump-Job (wöchentlich, `keep-last=2`, Ziel `local`), damit er
  von der Abholung durch den anderen Proxmox mit erfasst wird. Ob LXC 105 gesichert wird, ist
  _(nicht geprüft)_; im Notfall lassen sich Folgen aus Sprechtext neu vertonen (Stimme kann leicht abweichen).
- **TLS-Schlüssel:** nur im News-LXC (`/etc/nginx/tls`), nie im Repo.

## 6. Zugriff und Sicherheit

**Phase 1: nur intern.**

- nginx im News-LXC mit IP-Allowlist (Werkstattnetz, Servernetz, Büro-LAN, VPN-Netz _(Netze nicht geprüft)_),
  wie bei LXC 102; Upload nur per SSH-Schlüssel von work-core (eigener Benutzer `news`, nur Schreibrecht
  auf `/var/www/news`, kein root-Login per Passwort).
- OPNsense: Regel „erlaubte Clients → News-LXC Port 443 (80 leitet um)“; keine Portweiterleitung von außen.
- **TLS:** Zertifikat von der bestehenden internen CA ausstellen (Clients, die dem Löschplatz vertrauen,
  vertrauen dann auch der News-Seite). Signieren einmalig in VM 104, nur Zertifikat + Schlüssel des
  News-LXC herauskopieren, CA-Schlüssel bleibt in VM 104. Hinweis: Eine CA in einer Entwicklungs-VM mit
  Kundendaten ist selbst ein Risiko; mittelfristig CA-Schlüssel offline/separat lagern.
- **Authentifizierung:** In Phase 1 reicht die IP-Allowlist, weil keine vertraulichen Daten auf der Seite
  liegen. Optional nginx-Basic-Auth mit gemeinsamem Konto; Zugangsdaten nur über das Passwort-Tool verteilen.
  Hinweis: Podcast-Apps am Handy vertrauen der internen CA meist nicht und kommen ohne VPN nicht ins Netz –
  intern ist der Browser-Player der Hauptweg, der Feed vor allem für Desktop-Feedreader.
- **Header:** wie LXC 102 (`X-Robots-Tag noindex`, CSP `default-src 'self'`, `nosniff`, `no-referrer`),
  zusätzlich `media-src 'self'`.

**Öffentlich (später, Kundenfassung):** nicht vom Löschserver aus. Ein öffentlich erreichbarer Dienst im
selben Netz/auf demselben Host wie der Löschplatz mit Kundendaten wäre eine unnötige Angriffsfläche (NIS2-
und ISO-27001-relevant). Stattdessen dieselbe statische Seite auf externes Hosting (z. B. Webspace der
Firmen-Website) mit echtem Zertifikat.

**Risiken und Gegenmaßnahmen**

| Risiko | Bezug | Maßnahme |
|---|---|---|
| Kundennamen/Kundendomains rutschen über den KI-Bericht in Seite und Audio | DSGVO, Vertraulichkeit | Freigabe 1 mit Prüfpunkt „keine Kunden/Personen“; Generator warnt bei Namen aus einer Sperrliste (Liste außerhalb des Repos) |
| Falsche Aussagen der KI (z. B. falsche Version, falsche Handlungsanweisung) | Qualität, Haftung | Menschliche Freigabe, Quellenlink an jeder Meldung, Hinweis „KI-erstellt, geprüft von …“ |
| Urheberrecht Hersteller-Texte | UrhG | Nur eigene Zusammenfassungen, keine kopierten Absätze, keine Hersteller-Logos/Bilder; Link auf die Original-Release-Notes |
| Zugriffsprotokolle mit IP-Adressen | DSGVO | nginx-Logs kurz halten (z. B. 7 Tage) oder IP kürzen; kein Tracking |
| Externe Ressourcen (Fonts, CDN) übertragen IPs an Dritte | DSGVO | alles lokal ausliefern (CSP erzwingt das) |
| Zusätzlicher Gast auf dem Löschserver | ISO 27001 Patch-Mgmt. | unattended-upgrades im LXC, im Dashboard aufnehmen |
| `local` läuft voll (Backups) | Verfügbarkeit Löschplatz | News-Backup klein halten, Belegung überwachen |

**Kennzeichnung (EU AI Act):** Art. 50 verlangt nach meinem Stand ab 2. August 2026 die Offenlegung
künstlich erzeugter/manipulierter Audioinhalte („Deepfakes“) und von KI-Text, der zur Information der
Öffentlichkeit veröffentlicht wird – Letzteres entfällt bei menschlicher Prüfung mit redaktioneller
Verantwortung. Eine synthetische Stimme, die keine reale Person nachahmt, ist eventuell kein Deepfake im
Sinn der Verordnung; trotzdem kennzeichnen wir immer (Text, Feed, gesprochen). _(Rechtslage nicht
abschließend geprüft; vor der Kundenfassung Text der Verordnung bzw. aktuelle Änderungen durch das
„digitale Omnibus“-Paket prüfen lassen.)_ Eintrag in `docs/rechtliches.md` ergänzen, sobald festgelegt.

## 7. Offene Entscheidungen

| # | Frage | Empfehlung |
|---|---|---|
| 1 | Hosting-Variante | A: eigener LXC `news` auf dem Löschserver |
| 2 | IP/Name des LXC | freie feste IP im Werkstattnetz (z. B. .6, vorher OPNsense-DHCP prüfen), Name `news` |
| 3 | Wer darf zugreifen (Netze) | Werkstatt-, Server-, Büronetz und VPN; nichts von außen |
| 4 | Zusätzlich Basic-Auth? | Nein in Phase 1 (nur IP-Allowlist) |
| 5 | TLS | Zertifikat von der bestehenden internen CA |
| 6 | Wer gibt frei (Freigabe 1–3) | eine feste Person + Vertretung; Kürzel in den Kopfdaten |
| 7 | Ordnernamen der Ausgaben | laufende Nummer (`ausgabe-001`), KW in den Kopfdaten |
| 8 | MP3-Qualität | 96 kbit/s mono, Lautheit −16 LUFS |
| 9 | Kundenfassung | erst nach 2–3 Monaten intern; dann eigenes Konzept, externes Hosting |
| 10 | Stimme | eine feste Qwen-Stimme (Sprecher oder Design) für alle Folgen festlegen |

## 8. Umsetzungsplan

| Schritt | Inhalt | Aufwand (grob) |
|---|---|---|
| 1 | Entscheidungen 1–8 treffen, IP und Netze klären | 0,5 h |
| 2 | Berichtsformat festziehen (Kopfdaten, Meldung = Überschrift + Hersteller + Bewertung + Quelle), Beispiel KW 49 als `ausgabe-001` ablegen | 1–2 h |
| 3 | `bauen.py` + Vorlagen (Archiv, Ausgabe, Player, Kapitel, Suche/Filter, RSS), lokal auf work-core testen | 1–1,5 Tage |
| 4 | `vertonen_qwen.py` um Kapitelmarker + `kapitel.json` erweitern, ffmpeg-Schritt (Lautheit, MP3, ID3) als Skript | 2–4 h |
| 5 | LXC `news` auf dem Löschserver anlegen (Template laden, nginx, Benutzer `news`, unattended-upgrades), TLS-Zertifikat, OPNsense-Regel | 2–3 h |
| 6 | Veröffentlichungsskript (MP3 holen, bauen, rsync), vzdump-Job, Logaufbewahrung, Dashboard-Eintrag | 2 h |
| 7 | Probelauf mit KW 49 und KW 50, Abnahme durch Techniker, Doku in `news/README.md` | 2 h |
| 8 | Optional: Ablauf bis zur Freigabe 3 automatisieren (geplanter Lauf erzeugt Entwurf, Mensch klickt/startet Veröffentlichung) | 0,5–1 Tag |

Summe Phase 1: **ca. 3–4 Arbeitstage**, danach ca. 15–20 Minuten Menschenzeit pro Woche (Prüfen, Anhören,
Veröffentlichen) plus ca. 6–10 Minuten Rechenzeit.

## Nicht geprüft / Annahmen

- Das echte Markdown-Format des Wochenberichts lag nicht vor; die Gliederung ist aus der Aufgabenbeschreibung
  und `podcast/probe-folge.txt` abgeleitet.
- Freie IP und DHCP-Bereich im Werkstattnetz, VPN-/Büronetze, genaue OPNsense-Regeln Werkstatt- ↔ Servernetz.
- Ob LXC 105 gesichert wird; Abholung der Backups durch den anderen Proxmox (Ablauf nicht angesehen).
- Rechtslage EU AI Act Art. 50 im Detail.
