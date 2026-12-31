# Privater Ahnenforscher

Familienforschung mit Google Antigravity, Schritt für Schritt und mit Belegen. Das Plugin hilft dir, den nächsten Nachweis für deinen Stammbaum zu finden, alte Einträge zu lesen, Verwechslungen zu erkennen und daraus eine Familiengeschichte zu machen. Du brauchst keine Vorkenntnisse.

*Genealogy research with Google Antigravity in German: find records in Austria, Germany, Switzerland and Czechia, read old documents, check a GEDCOM file, export your tree and turn it into a family book. [English summary](#english-summary)*

## Ausprobieren

Diese Sätze funktionieren ohne eigene Unterlagen:

- „Starte mit der Übung Papierbach.“
- „Wo kann ich nach einem Wiener Wohnsitz von 1920 suchen?“
- „Auf welches Datum fiel der Pfingstsonntag 1890 im gregorianischen Kalender?“
- „Mach aus der Papierbach-Familie eine GEDCOM-Datei und erkläre mir, was darin steht.“

## Was enthalten ist

| Skill | Wofür |
| --- | --- |
| `stammbaum-start` | Erste Schritte, Familiengespräch, leere Arbeitsmappe, Übung mit einer erfundenen Familie |
| `familienquellen` | Urkunden und Kirchenbücher lesen, Belege vergleichen, gleichnamige Personen trennen |
| `archivsuche` | Den passenden Bestand für Ort, Zeit und Ereignis finden |
| `stammbaum-pruefen` | GEDCOM-Datei prüfen, Dubletten klären, Baum pflegen und sichern |
| `familiengeschichte` | Familienbuch, Handyansicht und GEDCOM-Export aus deinem Arbeitsstand |

Dazu kommt der Recherchedienst `ahnenforscher_recherche` mit fünf Werkzeugen, die nur lesen: Archivfinder, Historische Ortssuche, Kirchenbuchfinder, Historischer Kalender und Quellenverzeichnis. Er kennt eine Auswahl von Orten und Beständen in Österreich, Deutschland, der Schweiz und Tschechien. Er durchsucht keine Archive live und findet keine Personen.

## Einrichten

In der Antigravity CLI:

```text
agy plugin install https://github.com/FloT89/privater-ahnenforscher-antigravity
```

Alternativ kannst du das Plugin in der Antigravity App unter **Plugins** oder in einer interaktiven CLI-Sitzung über `/plugin` verwalten. Der Recherchedienst braucht weder Konto noch Passwort und ist nach dem Installieren sofort aktiv.

Familienbuch, Handyansicht, Arbeitsmappe, GEDCOM-Prüfung und GEDCOM-Export sind kleine Python-Programme im Plugin. Auf dem eigenen Rechner genügt Python 3.11 oder neuer. Es werden keine weiteren Pakete installiert.

## Wo dein Stammbaum liegt

Es gibt keinen Server für Stammbäume. Dein Baum steht in einer Datei, dem Arbeitsstand. Nach einer Sitzung speicherst du die neue Fassung und gibst sie beim nächsten Mal wieder mit. Über den GEDCOM-Export kommt er in ein Stammbaumprogramm deiner Wahl.

## Was das Plugin sendet und ausführt

- **Recherchedienst.** Ein Aufruf geht an `https://ahnenforscher.ftfuture89.com/mcp`. Übertragen werden nur Auswahlwerte wie Ort, Land, Ereignis oder Buchart sowie historische Jahreszahlen, Daten und Altersangaben. Für Namen, Adressen, Dateien und Notizen gibt es keine Eingabefelder. Der Dienst speichert keine Suchhistorie. Beim Betrieb fallen technische Verbindungsdaten an.
- **Python-Programme.** Sie lesen nur die angegebene Datei, schreiben nur eine neue Ausgabedatei und greifen nicht auf das Netzwerk zu.
- **Keine Hintergrundarbeit.** Das Plugin enthält keine Hooks, keine Sidecars, keine Zeitpläne und keine Zugangsdaten. Es veröffentlicht, bestellt und verschickt nichts.
- **Deine Eingaben in Antigravity** verarbeitet Google nach den Einstellungen deines Kontos. Gib keine Daten Minderjähriger, Adressen, Ausweisnummern oder Passwörter ein. Verwende für Lebende Kürzel.

[Datenschutz / Privacy policy](https://ahnenforscher.florian-tiefenbacher.chatgpt.site/datenschutz) · [Nutzungsbedingungen](https://ahnenforscher.florian-tiefenbacher.chatgpt.site/nutzung)

## Hilfe

- **Die fünf Werkzeuge fehlen.** Prüfe unter **Plugins** oder in den MCP-Server-Einstellungen, ob der Server `ahnenforscher_recherche` aktiv ist, oder nutze die Archivwege im Skill `archivsuche`.
- **Dein Ort steht nicht in der Auswahl.** Frage nach dem Quellenverzeichnis für das heutige Land.
- **Der GEDCOM-Export bricht ab.** Meist steht der Name einer lebenden Person noch in einer Notiz. Die Meldung nennt die Kennung.

Weitere Antworten und Kontakt stehen auf der [Hilfeseite](https://ahnenforscher.florian-tiefenbacher.chatgpt.site/hilfe). Bitte schicke keine Stammbäume, Fotos oder Dokumente mit.

KI kann Namen falsch lesen und Menschen verwechseln. Prüfe jede Zuordnung am Original.

## English summary

Privater Ahnenforscher is a German-language plugin for family history research with Google Antigravity. Five skills cover getting started, reading historical records, planning archive searches, checking a GEDCOM file, and producing a family book, a mobile reading copy or a GEDCOM 5.5.1 export. Antigravity can answer in your language, while templates and output are in German.

A read-only research service at `ahnenforscher.ftfuture89.com` suggests archives, historical place names and parish registers and converts Julian and Gregorian dates. It receives catalogue choices and historical numbers only, needs no account and does not look up people. The bundled Python scripts run locally, use only the standard library and make no network requests.

Try: "Start with the Papierbach exercise", "Which records could show where my great-grandfather lived in Vienna in 1920?" or "Convert 18 February 1700 from the Julian to the Gregorian calendar."

## Lizenz

Kostenlos nutzbar und unverändert mit Namensnennung weiterzugeben. Einzelheiten stehen in der [Lizenz](LICENSE). Ein unabhängiges Projekt von Florian Tiefenbacher, ohne Verbindung zu Google. Papierbach ist frei erfunden.
