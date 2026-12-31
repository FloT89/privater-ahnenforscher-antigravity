# Eine GEDCOM-Datei lesen

Die Ziffer am Zeilenanfang zeigt die Ebene. Eine 0 beginnt einen neuen Datensatz. Der Text zwischen zwei @-Zeichen ist ein Verweis innerhalb der Datei. Kennungen unterschiedlicher Exporte können neu vergeben sein. [FamilySearch GEDCOM 7](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html) beschreibt die Strukturen. Berücksichtige die jeweilige Version und produktspezifische Abweichungen.

## Kleines Beispiel, frei erfunden

~~~text
0 @I1@ INDI
1 FAMC @F1@
1 CHR
2 DATE 8 JUN 1890
0 @I2@ INDI
1 FAMS @F1@
0 @F1@ FAM
1 HUSB @I2@
1 CHIL @I1@
~~~

I1 zeigt als Kind auf F1. Die Familie verweist unter CHIL zurück. I2 verweist als Partner auf dieselbe Gruppe. Aus dem Feld HUSB allein ergeben sich weder die genaue Elternrolle noch das Geschlecht der Person. Erfasst sein kann auch nur ein Elternteil. Vergleiche die Rolle im Baumprogramm mit dem Eintrag der Quelle. CHR ist eine Taufe. Für eine Geburt bräuchte man einen weiteren Nachweis. Die Zeilen sind ein Ausschnitt ohne Kopf- und Schlussdatensatz.

## Kontrolle und Grenzen des mitgelieferten Lesers

`python3 -B scripts/gedcom_pruefen.py DATEI.ged` liest einen unkomprimierten UTF-8-Text, auch mit BOM, bis 32 MiB. Es schreibt nichts. Der Pfad ist relativ zum Ordner dieser Fähigkeit. Bei Nichtverfügbarkeit greift die manuelle Prüfung.

- Geprüft werden Kopf und Abschluss, mehrfach vergebene Satzkennungen, direkte Familienverweise von INDI und FAM, einzelne Quellenverweise auf SOUR, Gegenrichtung und mögliche Kreise in den Familienverbindungen. Der Bericht enthält Zählungen und einige Beispielzeilen je Hinweisart. Eine Zahl bei „Personensätze“ zählt Datensätze und keine nachgewiesenen Individuen.
- FAMC verweist auf eine Familie als Kind, FAMS als Partner. CHIL und HUSB oder WIFE sind die Rückverweise. Bei leeren Platzhaltern besteht kein Beweis für einen fehlenden Datensatz. Gekennzeichnete ADOP- oder PEDI-Verhältnisse bedürfen der inhaltlichen Kontrolle. Ein Kreis kann auch aus unterschiedlichen sozialen Rollen entstehen.
- Verschachtelte Verweise etwa unter ADOP sowie Zeugenschaft, Medien, vollständige Satzgrammatik, Datumslogik, Namen, Gleichheit zweier Personen und die inhaltliche Richtigkeit von Quellen werden nicht vollständig geprüft. Keine externen Dateien öffnen. Bei einem Ausschnitt oder Strukturfehlern keine Aussage über den Gesamtbaum treffen.
- Ohne Skript gehe von einem INDI über FAMC zum FAM, dann über CHIL zurück. Folge den Partnerzeilen und suche dort das passende FAMS. Vergleiche im Ereignis den Quellensatz und den genauen Seitenverweis. Prüfe bei abweichenden Notizen auch Fortsetzungszeilen. Bewahre die Datei im Original.
