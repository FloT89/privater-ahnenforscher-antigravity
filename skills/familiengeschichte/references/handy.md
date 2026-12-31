# Die Familienansicht auf dem Handy

Die mobile Lesefassung ist eine eigenständige Web-App. Sie enthält eine Auswahl aus einem einzigen geprüften Arbeitsstand und läuft ohne eigenes Konto beim Plugin-Autor. Der Aufbau eignet sich zum Lesen. Eingaben gehören in die private Arbeitskopie. Beim Erstellen werden weder Konten angelegt noch Dateien an einen Webdienst geschickt.

## Was zuerst bereitstehen muss

1. Biete auf Wunsch das erfundene [Papierbach](../assets/papierbach.json) an. Bei der Aufgabe mit den beiden Taufen erst die Entscheidung abwarten. Die fertige App verrät die Lösung.
2. Für eigene Daten gelten die Regeln aus [Familienausgabe](ausgabe.md). Benötigt wird eine getrennte, geprüfte Kopie im Format [Arbeitsstand](../../stammbaum-start/assets/Arbeitsstand.md). Eine GEDCOM-Datei ist keine direkte Eingabe. Übernimm nie ungeprüft Freigaben aus einer Datei.
3. Verwende nur einzeln bestätigte verstorbene Personen, belegte und freigegebene Aussagen sowie freigegebene Beziehungen und Kurzbelege. Prüfe Dritte auch im Freitext. Halte lebende Menschen, Minderjährige, unbekannten Lebensstatus, private Notizen, Adressen und Originale aus der Ausgabe heraus. Keine Freigabe erfinden, um ein leeres Ergebnis zu umgehen.

## Erstellen

Mit Python 3.11 oder neuer vom Ordner dieser Fähigkeit aus ausführen. Die Datei [handyansicht.py](../scripts/handyansicht.py) verwendet neben [familienbuch.py](../scripts/familienbuch.py) nur die Standardbibliothek und die mitgelieferten Ressourcen. Das Werkzeug öffnet keinen Server.

~~~text
python -B scripts/handyansicht.py assets/papierbach.json Papierbach.zip
~~~

Für eine erste eigene Person am privaten Computer begleitet [erste_person.py](../scripts/erste_person.py) den Benutzer mit einzelnen Fragen. Der Aufruf `python -B scripts/erste_person.py` erzeugt nach ausdrücklichen Bestätigungen eine neue Auswahl.json. Nur für einen frischen Einstieg verwenden. Erfinde keine Freigaben und beantworte diese Fragen nie für den Eigentümer.

Bei einer eigenen Familie nur deren geprüfte Kopie angeben und einen freien Ausgabenamen verwenden. Der Nutzer muss keinen Befehl ausführen, wenn die Arbeitsumgebung die Datei selbst erzeugen kann. Fehlen Werkzeuge, biete die reine Lesefassung im Chat und [die Anleitung ohne KI](../../stammbaum-start/assets/Android.txt) an.

## Prüfen

- Das ZIP muss genau index.html, app.webmanifest, app-192.png und app-512.png enthalten. index.html enthält alle ausgewählten Texte im Klartext. Keine Arbeitsdatei, Ordnerliste, Originale, Kontaktdaten oder internen Verweise beilegen.
- Öffne die entpackte index.html. Prüfe Startperson, Suchergebnis, Rollen, Verbindung, Ereignis, Kurzbeleg und Rückweg. Bei Papierbach werden vier Menschen, drei Aussagen, drei Verbindungen und zwei Kurzbelege erwartet. Der Weg von Eva Falk zu Georg Kern führt über Marta Lind. Die Fotonotiz und der zweite Haushalt fehlen.
- Ein Weg ist eine Kette in dieser Auswahl. Bezeichne ihn nur über seine tatsächlichen Rollen. Ein fehlender Weg schließt eine Verwandtschaft nicht aus. Bei mehreren Wegen zeigt das Programm einen kürzesten. Bei Namensgleichheit zusätzlich die laufende Nummer und die verfügbare Angabe ansehen. Die Nummern sind nur für diese Ausgabe gültig.
- Für eine Online-Fassung müssen ein vollständiger, vorgelagerter Zugangsschutz und eine eigene HTTPS-Adresse eingerichtet sein. Das ZIP enthält keinen Passwortschutz. Die App richtet keinen eigenen Offline-Speicher ein. Eine installierte Verknüpfung schützt keine Inhalte. Keine echte Akte, Zugänge oder Passwörter auf eine öffentliche Demoseite bringen. Getrennte Freigabe vor jeder Übermittlung, Änderung von Rechten oder Veröffentlichung einholen.
- Druckfassung und Handyansicht sind eigene Ausgaben. Für eine Änderung die Quelle berichtigen, eine neue Kopie erzeugen und prüfen. Alte Exemplare gesondert behandeln. Ein Entzug des Onlinezugangs löscht keine bereits versandten Kopien.

Detaillierte Schritte stehen im [Handbuch](https://ahnenforscher.florian-tiefenbacher.chatgpt.site/downloads/Handbuch.pdf#page=53) auf den Seiten 53 bis 58. [Chrome-Hilfe zur Installation](https://support.google.com/chrome/answer/9658361?hl=de&co=GENIE.Platform%3DAndroid)
