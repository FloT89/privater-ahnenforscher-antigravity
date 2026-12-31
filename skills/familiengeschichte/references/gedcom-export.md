# Vom Arbeitsstand in ein Stammbaumprogramm

Der Arbeitsstand ist die führende private Datei, solange kein anderes Programm als führender Baum gewählt ist. Mit [gedcom_export.py](../scripts/gedcom_export.py) entsteht daraus eine neue GEDCOM-Datei. Sie lässt sich in Programme einlesen, die GEDCOM 5.5.1 unterstützen, etwa Gramps, webtrees, Ahnenblatt oder MyHeritage. Das Plugin meldet sich dort nicht an und überträgt nichts.

~~~text
python3 -B scripts/gedcom_export.py Stand.json Linde-0003.ged
python3 -B scripts/gedcom_export.py assets/papierbach.json Papierbach.ged
~~~

Die Befehle sind für die Assistenz und gelten vom Ordner dieser Fähigkeit aus. Ein vorhandener Dateiname wird abgewiesen, der Arbeitsstand bleibt unverändert.

## Was übertragen wird

- Personen, belegte Aussagen und belegte Beziehungen mit Quelle, genauer Stelle und zulässigem Wortlaut. Hypothesen, Widersprüche und Unbekanntes bleiben im Arbeitsstand. Das Programm nennt ihre Zahl. Journal, nächster Schritt, Kurzbelege und die übrigen privaten Zusatzfelder werden nicht übertragen.
- Personen mit dem Status `lebend` oder `unbekannt` erscheinen ohne Namen und Angaben als „Geschützte Person“. Ihre Verbindung bleibt erhalten. Steht ihr vollständiger Name noch in einem anderen Text, bricht der Export ab. Er erkennt keine Umschreibungen, Kosenamen oder einzelnen Vornamen. Lies die Datei vor einer Weitergabe.
- `--vollstaendig` nimmt auch diese Personen mit Namen auf. Nur auf ausdrücklichen Wunsch und für ein privates Programm auf dem eigenen Gerät verwenden, nie für einen Onlinedienst oder eine Weitergabe.
- Eine Familie entsteht nur aus den Eltern, die für das jeweilige Kind belegt sind. Geschwister können deshalb in getrennten Familien stehen. Adoption und Pflege werden als solche gekennzeichnet. Stiefeltern und andere Verbindungen stehen als Notiz bei der Person. Aus gemeinsamer Elternschaft wird keine Ehe.
- Eine Rolle wie „Ehemann“ belegt eine Ehe. „Braut“, „Bräutigam“ und ein Aufgebot reichen dafür nicht aus. Lässt sich eine Trauung keinem eindeutig als verheiratet erfassten Paar zuordnen, bleibt sie als Ereignis bei der Person erhalten.
- GEDCOM 5.5.1 kennt je Familie nur die Plätze HUSB und WIFE. Bei zwei Männern, zwei Frauen oder unbekanntem Geschlecht belegen sie bloß einen technischen Platz. Das Geschlecht wird nur eingetragen, wenn eine belegte Rolle wie „Mutter“ oder „Ehemann“ es nennt.

## Namen, Daten und Orte genauer angeben

Der Arbeitsstand hat keine eigenen Felder für Nachnamen und Orte. Ohne Zusatz gilt das letzte Wort als Nachname, bei „geb.“ der Geburtsname. Die Meldung nennt die Zahl dieser Annahmen. Prüfe sie mit dem Nutzer. Genauere Angaben gehören in ein optionales Objekt `gedcom` unter `privat` des jeweiligen Eintrags. Übernimm nur, was die Quelle hergibt, und zeige die neue Fassung des Arbeitsstands vor dem Speichern.

~~~json
{"id":"P0004","name":"Marta Lind","status":"verstorben","zeigen":false,
 "privat":{"gedcom":{"nachname":"Lind"}}}
~~~

- Bei Personen ist `nachname` möglich. Er muss am Ende des Namens stehen.
- Bei Aussagen sind `ort`, `datum` und beim Beruf `wert` möglich, etwa `{"ort":"Papierbach"}` oder `{"wert":"Tischler"}`. `datum` ist ein fertiger GEDCOM-Wert wie `ABT 1850` oder `@#DJULIAN@ 6 MAY 1690`. Er wird ungeprüft übernommen.

Verstanden werden Angaben wie „6. Mai 1888“, „Mai 1888“, „1888“, „um 1850“, „vor 1900“ und „zwischen 1850 und 1855“. Alles andere bleibt als Wortlaut in Klammern stehen, bei langen Texten gekürzt. Der volle Text steht zusätzlich in der Notiz. Es findet keine Kalenderumrechnung statt.

## Danach prüfen

1. Prüfe die neue Datei mit [gedcom_pruefen.py](../../stammbaum-pruefen/scripts/gedcom_pruefen.py) und nenne die Meldungen beider Programme verständlich.
2. Der Nutzer importiert sie zuerst in einen **leeren Testbaum**. Ein zweiter Import in einen gefüllten Baum erzeugt meist Dubletten. Manche Programme übernehmen Quellen, Notizen oder die Kennung aus REFN nur teilweise.
3. Vergleiche ein Kind mit beiden Eltern, eine Trauung, eine ungenaue Datierung, einen Umlaut und eine Quelle mit Seitenangabe. Kontrolliere die Verbindung von beiden Seiten.
4. Lege fest, wo künftig geändert wird. Bleibt der Arbeitsstand führend, wird nach Änderungen neu exportiert. Wird das Programm führend, dient sein Rückexport der Kontrolle. Eine GEDCOM-Datei lässt sich nicht automatisch in den Arbeitsstand zurückführen.
