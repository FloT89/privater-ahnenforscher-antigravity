# Arbeitsstand für einen einzelnen Stammbaum

Diese private Textdatei in UTF-8 dient als Übergabe. Sie enthält nur den bewusst ausgewählten Teil des Projekts. Sie kann sensible Angaben enthalten. Prüfe jede Verwendung in einem Chat und behalte eine eigene Kopie. Originale, separate Berechtigungsliste und Sicherungen bleiben beim Eigentümer. In einer Lesefassung werden nur geprüfte, ausdrücklich gewählte Angaben sichtbar.

## Was muss ich selbst tun?

Gib deiner Assistenz einen kurzen Projektnamen ohne Familiennamen, zum Beispiel „Linde“. Lasse den Stand nach der Sitzung als neue Datei speichern, etwa `Linde-0003.json`. Prüfe die kurze Zusammenfassung. Beim nächsten Mal übergibst du nach eigener Freigabe den letzten Stand oder eine gekürzte Fortsetzungsnotiz. Du musst den folgenden Aufbau nicht von Hand schreiben.

## Für Werkzeuge und den Wechsel des Programms

Behalte das Format `ahnenforscher-1` und die Kennungen dauerhaft bei. Ändert sich das Format, bewahre das Original und wandle nur eine Kopie nach geprüftem Plan um. An einem leeren Muster müssen zuerst `projekt` und `datum` ausgefüllt werden. Ein Arbeitsstand braucht einen nicht leeren Projektnamen und das Datum dieser Fassung im Format Jahr-Monat-Tag. `version` beginnt bei 1 mit `vorgaenger` gleich null. Danach ist die Version um eins höher als der zuvor gelesene Stand. Bei zwei verschiedenen Dateien derselben Version beide behalten und Änderungen einzeln vergleichen. Automatisches Zusammenführen ist ungeeignet.

Folgende **erfundene Ausschnitte** zeigen je ein Element der gleichnamigen Listen. Nicht in ein echtes Archiv übernehmen. Das Feld `ausgang` auf oberster Ebene ist eine vorhandene P-Kennung oder null. `weiter` enthält die nächste erlaubte Handlung oder bleibt leer. Die Schlüssel in jeder Beispielzeile sind das Grundformat. In Beziehungen ist `gruppe` optional.

~~~json
{
  "personen": [
    {"id":"P0004","name":"Marta Lind","status":"verstorben","zeigen":false},
    {"id":"P0009","name":"Eva Falk","status":"verstorben","zeigen":false}
  ],
  "quellen": [
    {"id":"Q0002","titel":"Taufbuch B2","herkunft":"Erfundene Pfarre Papierbach"}
  ],
  "stellen": [
    {"id":"Z0002","quelle":"Q0002","stelle":"Seite 14, Aufnahme 18, Nr. 7","wortlaut":"Nr. 7 · Taufe 6. Mai 1888 · Marta Lind · Haus 12. Mutter Eva, geb. Falk.","kurzbeleg":"Taufbuch B2, S. 14, Nr. 7","zeigen":false}
  ],
  "aussagen": [
    {"id":"A0001","person":"P0004","art":"Taufe","datum":"6. Mai 1888","satz":"Marta wurde am 6. Mai 1888 getauft.","stellen":["Z0002"],"status":"belegt","zeigen":false}
  ],
  "beziehungen": [
    {"id":"B0001","von":"P0004","zu":"P0009","gruppe":"F0001","art":"elternteil","rolle":"Mutter laut Taufeintrag","stellen":["Z0002"],"status":"belegt","zeigen":false}
  ],
  "journal": ["Eintrag 9 betrifft das andere Kind. Vergleich vom 31.12.2026."]
}
~~~

- Vergib Kennungen mit passendem Buchstaben und mindestens vier Ziffern. Gib eine frühere Kennung niemals einer anderen Person. Programmnummern nur als separate Zuordnung führen. Änderungen, alte Kennungen, Abweichungen und Gründe in `journal` als Liste von Texten bewahren. Keine Passwörter, Zugangslinks oder Schlüssel ablegen.
- Personenstatus ist `lebend`, `verstorben` oder `unbekannt`. Ein fehlender Sterbeeintrag klärt den Status nicht. Beziehungsarten sind `elternteil` vom Kind zum Elternteil, `paar` und `andere`. Die Rolle beschreibt die zweite Person aus Sicht der ersten. Pflege, Adoption, im Eintrag genannte und biologische Elternschaft ausdrücklich unterscheiden. Eine gemeinsame Elternschaft allein ist keine Ehe.
- Aussagen und Beziehungen haben den Status `belegt`, `Hypothese`, `widersprüchlich` oder `unbekannt`. Eine belegte Angabe braucht mindestens eine gültige Fundstelle. In `wortlaut` nur zulässige Zitate festhalten. Ist nur der Verweis erlaubt, bleibt der Wortlaut leer. In `datum` bei einem Ereignis die ursprüngliche Genauigkeit erhalten, etwa „um 1900“ oder eine leere Zeichenkette. Keine stillen Umrechnungen.
- Ergänzende Arbeitsdetails wie Übersetzungen, andere Kalender, Namensvarianten, Hausnamen, Minderheitslesungen oder Herkunft aus einer Abschrift können in einem optionalen Objekt `privat` am jeweiligen Eintrag oder am Arbeitsstand stehen. Diese Erweiterungen vollständig erhalten. Keine versteckten Arbeitsdaten in sichtbare Felder schreiben.
- `zeigen` ist immer zuerst false. Setze es nur für einzeln geprüfte Einträge und den abgesprochenen Empfängerkreis auf true. Prüfe zuvor den gesamten Text von Name, Ereignisart, Datum, Satz, Rolle und Kurzbeleg. Spätere Änderungen müssen erneut freigegeben werden. Nur explizit gewählte Verstorbene, belegte Sätze und Beziehungen sowie freigegebene Kurzbelege kommen für die mitgelieferte Lesefassung infrage. Auch ein Satz über Verstorbene kann Daten Lebender enthalten. Die inhaltliche Prüfung ist unverzichtbar.
- Die Arbeitsdatei ist kein GEDCOM und ersetzt keinen Baumexport. Begleitmedien, Programmfelder und Rechte getrennt sichern. Nutze bei anderen Datenformaten zunächst eine verlustfreie Kopie und protokolliere nicht übertragbare Angaben.
