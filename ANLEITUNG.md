# Diktiertool – Anleitung

Ein lokales Diktier-Tool für Windows (und macOS, siehe unten): **F9 gedrückt halten, sprechen, loslassen**. Kurz danach liegt dein Text in der Zwischenablage und du fügst ihn mit **Strg+V** ein. Alles läuft auf diesem Rechner, ohne Cloud, ohne API-Key und ohne Internet.

## Starten

- Doppelklick auf **Diktiertool** auf dem Desktop (oder `Diktiertool.lnk` in diesem Ordner).
- Unten rechts im Infobereich der Taskleiste erscheint ein Mikrofon-Symbol (eventuell hinter dem kleinen Pfeil **^**; du kannst es von dort in die Taskleiste ziehen).
- Beim Start lädt das Tool etwa 10 Sekunden lang die Modelle (Symbol grau). Danach ist es bereit (grün).

| Symbol | Bedeutung |
|---|---|
| grün | bereit |
| rot | nimmt auf (Taste gedrückt) |
| orange mit Punkt | verarbeitet |
| grau | lädt noch / Fehler (Hinweis beachten) |

## Benutzen

1. In irgendeinem Programm (Notepad, Word, Outlook, Browser …) **F9 gedrückt halten**. Ein kurzer Ton signalisiert den Start.
2. Sprechen.
3. **Loslassen**. Ein zweiter Ton signalisiert das Ende. Nach 1–2 Sekunden liegt der Text in der Zwischenablage.
4. Mit **Strg+V** einfügen.

Tipp: Mit **Auto-Einfügen** (Rechtsklick auf das Symbol) wird der Text direkt an der Cursorposition eingefügt, und deine vorherige Zwischenablage wird danach wiederhergestellt.

## Modi (Rechtsklick auf das Symbol > Modus)

- **Wortgetreu**: reine Transkription mit Satzzeichen.
- **Geglättet** (Standard): ohne Füllwörter (äh, ähm, also, ne), Versprecher, Wortwiederholungen und abgebrochene Satzanfänge; Satzbau und Zeichensetzung korrigiert. Inhalt, Tonfall und Wortwahl bleiben.
- **Förmlich**: wie Geglättet, aber in professionellem Schriftdeutsch, z. B. für E-Mails.
- **Stichpunkte**: der Inhalt als kurze Aufzählung.
- **Übersetzen**: du sprichst Deutsch, heraus kommt der bereinigte Text in der Zielsprache. Die Zielsprache wählst du per Rechtsklick > *Zielsprache (Übersetzen)* oder in den Einstellungen (z. B. Englisch, Portugiesisch, Persisch, Französisch …).
- **E-Mail**: das Diktat als fertige E-Mail mit Anrede, Absätzen und Grußformel. Sag Anrede und Gruß einfach mit („Hallo Anna, … Viele Grüße, Max“); fehlen sie, setzt das Tool eine neutrale Anrede und einen Gruß ohne Namen. Sagst du „Betreff …“, steht oben eine Betreffzeile.

Die Anweisungen für jeden Modus stehen in **`modi.yaml`** (Rechtsklick > *Modi bearbeiten …*). Du kannst sie ändern oder neue Modi ergänzen; nach dem Speichern sind sie sofort im Menü. Die Datei erklärt oben, wie ein Modus aufgebaut ist.

Ist das Sprachmodell nicht erreichbar, bekommst du automatisch den wortgetreuen Text und einen kurzen Hinweis.

## Einstellungen

Rechtsklick auf das Symbol > **Einstellungen …** (oder einfacher Linksklick auf das Symbol). Dort stellst du ein:

- Push-to-Talk-Taste (F1–F24, Pause, Rollen, Einfg, Menü, Strg rechts, Alt Gr). Bei **Strg rechts** und **Alt Gr** startet die Aufnahme erst nach einer Viertelsekunde alleinigem Halten; drückst du eine weitere Taste dazu (z. B. Alt Gr+Q für @), bleibt es ein normales Tastenkürzel und es wird nichts aufgenommen. Buchstaben, Leertaste und Kombinationen wie Strg+Alt+Leertaste sind bewusst nicht wählbar, damit nichts mit gängigen Tastenkürzeln kollidiert. Hältst du Strg, Alt oder Win zusätzlich gedrückt (z. B. Alt+F4), reagiert das Tool nicht.
- **Sprache der Oberfläche**: Deutsch, Englisch oder Persisch (فارسی), auch direkt per Rechtsklick > *Sprache der Oberfläche*. Menü, Einstellungen, Hinweise und Anleitung (`GUIDE_EN.md`, `GUIDE_FA.md`) wechseln mit.
- Modus, Sprache, Zielsprache (Übersetzen), Mikrofon
- Whisper-Modell und Rechengerät (Grafikkarte oder CPU)
- Sprachmodell (Ollama) und ob es auf der Grafikkarte läuft
- Auto-Einfügen, Töne, **Mit Windows starten**

Alle Einstellungen stehen auch lesbar in **`einstellungen.yaml`**; Änderungen dort übernimmt das Tool automatisch.

**Sprache:** Standard ist „Automatisch (Deutsch bevorzugt)“. Deutsch ist der Normalfall; sprichst du Englisch oder eine andere Sprache, erkennt das Tool das selbst und die Modi antworten in derselben Sprache. Wählbar sind rund 30 Sprachen, u. a. Englisch, Französisch, Spanisch, Italienisch, Portugiesisch, Persisch, Türkisch, Arabisch, Russisch, Ukrainisch und Polnisch. Eine feste Sprache lohnt sich, wenn die automatische Erkennung bei kurzen Sätzen danebenliegt.

## Technik (kurz)

- Spracherkennung: **Whisper large-v3-turbo** (int8) über Intel OpenVINO, läuft auf einer Intel-Grafik (z. B. Intel Arc), sonst auf der CPU; auf dem Mac über MLX. Auf Rechnern mit NVIDIA-Karte kann ein faster-whisper-Modell (Ordner mit `model.bin`) in `models` gelegt werden.
- Sprachmodell: **Gemma 4 (E4B, bei wenig Arbeitsspeicher E2B)** in **Ollama**. Das Tool startet dafür einen eigenen kleinen Ollama-Dienst (Port 11435) mit Grafikkarten-Beschleunigung und beendet ihn beim Beenden wieder. Deine normale Ollama-Installation bleibt unverändert (unter Windows; auf dem Mac nutzt das Tool Ollama direkt). Der Dienst hat keinen Internetzugang.
- Nach der Einrichtung wird nichts mehr aus dem Internet geladen.

## Häufige Probleme

- **„Kein Mikrofon gefunden“ / „Mikrofon liefert keinen Ton“**: Windows-Einstellungen > Datenschutz und Sicherheit > Mikrofon: Zugriff für Desktop-Apps erlauben. In den Einstellungen des Tools ggf. das richtige Mikrofon wählen.
- **„Es war nichts zu hören“**: näher ans Mikrofon oder lauter sprechen.
- **F9 reagiert nicht in einem bestimmten Programm**: Programme, die als Administrator laufen, lassen sich von normalen Programmen nicht abhören. Dort funktioniert das Tool nicht (Windows-Schutzmechanismus).
- **„Läuft bereits“**: Das Tool ist schon gestartet; schau im Infobereich nach dem Mikrofon-Symbol.
- Protokoll für die Fehlersuche: `logs\diktiertool.log` (enthält keine diktierten Texte).

## Testen ohne Mikrofon

```
.venv\Scripts\python.exe tests\test_modi.py tests\test_de.wav
```
spielt eine Beispiel-Aufnahme durch alle Modi.

## Ordner

| Datei/Ordner | Inhalt |
|---|---|
| `Diktiertool.pyw` / `Diktiertool.lnk` | Programmstart |
| `einstellungen.yaml` | Einstellungen |
| `modi.yaml` | Anweisungen der Modi |
| `diktat\` | Programmcode |
| `models\` | Whisper-Modell |
| `.venv\` | Python-Umgebung |
| `logs\`, `cache\` | Protokoll, Grafikkarten-Cache |
| `tests\` | Testdateien und Testskripte |

Deinstallieren: Tool beenden, ggf. „Mit Windows starten“ ausschalten, Desktop-Verknüpfung und diesen Ordner löschen.

## Auf dem Mac

- Start über **Diktiertool** im Ordner *Programme* deines Benutzerordners (`~/Applications`). Das Mikrofon-Symbol erscheint oben rechts in der **Menüleiste**.
- Standardtaste: **Option rechts (⌥)**, kurz halten, sprechen, loslassen. Einfügen mit **Cmd+V**.
- Beim ersten Start fragt macOS nach dem **Mikrofon**: erlauben. Danach unter *Systemeinstellungen > Datenschutz & Sicherheit > Bedienungshilfen* **Diktiertool** einschalten (nötig für die Taste und für Auto-Einfügen). Das Tool merkt das von selbst.
- Einrichtung: siehe `README.md` (Setup-Mac.command).
