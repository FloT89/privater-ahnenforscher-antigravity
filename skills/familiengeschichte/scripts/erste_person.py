"""Eine einzelne belegte Angabe lokal und ohne manuelles Bearbeiten von JSON vorbereiten."""
from datetime import date
import json
from pathlib import Path
import sys

from familienbuch import auswahl, fordere, pruefen


def eingabe(frage, optional=False):
    while True:
        antwort = input(frage + "\n> ").strip()
        if antwort or optional:
            return antwort
        print("Bitte ausfüllen oder mit Strg+C abbrechen.")


def zustimmung(frage):
    if eingabe(frage + " Nur ja bestätigt.", optional=True).casefold() != "ja":
        raise ValueError("Keine Bestätigung. Es wurde nichts gespeichert.")


def anlegen(ziel):
    if ziel.exists() or ziel.is_symlink():
        raise FileExistsError
    print("Ein eigenes, neues Projekt mit einer Person. Kein Upload. Die Eingaben bleiben im Terminal sichtbar.")
    print("Nur auf einem privaten Gerät arbeiten. Bei Unsicherheit mit Strg+C abbrechen.")
    zustimmung("Ist die Person sicher verstorben und darfst du ihre Angaben für diesen Zweck verwenden?")
    projekt = eingabe("Welches eigene Projektkürzel möchtest du verwenden? Nimm ein neues Wort ohne Familiennamen.")
    name = eingabe("Welcher freigegebene Name oder welches Kürzel soll erscheinen?")
    art = eingabe("Welches Ereignis belegt deine Quelle, etwa eine Taufe?")
    datum = eingabe("Welches Datum steht dafür im Eintrag? Unbekanntes leer lassen.", optional=True)
    satz = eingabe("Welche kurze Aussage kannst du mit dem Eintrag belegen?")
    titel = eingabe("Wie heißt die Quelle, etwa Taufbuch B2?")
    herkunft = eingabe("Wo wird sie aufbewahrt, etwa im Pfarrarchiv des Ortes?")
    ort = eingabe("Wo genau steht die Angabe? Nenne Seite, Aufnahme, Nummer oder Zeile.")
    beleg = f"{herkunft}, {titel}, {ort}"
    stand = {
        "format": "ahnenforscher-1", "projekt": projekt, "version": 1, "vorgaenger": None,
        "datum": date.today().isoformat(), "ausgang": "P0001",
        "personen": [{"id": "P0001", "name": name, "status": "verstorben", "zeigen": False}],
        "quellen": [{"id": "Q0001", "titel": titel, "herkunft": herkunft}],
        "stellen": [{"id": "Z0001", "quelle": "Q0001", "stelle": ort, "wortlaut": "",
                     "kurzbeleg": beleg, "zeigen": False}],
        "aussagen": [{"id": "A0001", "person": "P0001", "art": art, "datum": datum, "satz": satz,
                      "stellen": ["Z0001"], "status": "belegt", "zeigen": False}],
        "beziehungen": [], "journal": [], "weiter": "",
    }
    print("Prüfe für deinen gewählten Leserkreis. Verzichte auf private Details und Namen Dritter.")
    for liste, text in [("personen", name), ("stellen", beleg), ("aussagen", f"{art} {datum}\n{satz}")]:
        print("\n" + text)
        zustimmung("Ist das so belegt und für diese Lesefassung freigegeben?")
        stand[liste][0]["zeigen"] = True
    pruefen(stand)
    auswahl(stand)
    with ziel.open("x", encoding="utf-8") as f:
        json.dump(stand, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    try:
        anlegen(Path("Auswahl.json"))
    except FileExistsError:
        sys.exit("Auswahl.json ist bereits vorhanden. Verwende einen neuen privaten Arbeitsordner.")
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nEingabe abgebrochen.")
    except ValueError as fehler:
        sys.exit(str(fehler))
    except OSError:
        sys.exit("Speichern fehlgeschlagen. Prüfe den privaten Arbeitsordner.")
    print("Auswahl.json ist eine private Arbeitsdatei. Prüfe sie, bevor du die Lesefassung erzeugst.")
