"""Lies eine unkomprimierte GEDCOM-Kopie. Keine Änderungen oder externen Zugriffe."""
import argparse
from collections import Counter, defaultdict
from graphlib import CycleError, TopologicalSorter
from io import StringIO
from pathlib import Path
import re

GRENZE = 32 * 1024 * 1024
ZEILE = re.compile(r"([0-9]{1,2}) +(?:(@[^@\s]+@) +)?([A-Za-z0-9_]+)(?: +(.*))?")
ZEIGER = re.compile(r"@[^@\s]+@")
RICHTUNG = {("INDI", "FAMC"): ("FAM", "Kind"), ("INDI", "FAMS"): ("FAM", "Partner"),
             ("FAM", "CHIL"): ("INDI", "Kind"), ("FAM", "HUSB"): ("INDI", "Partner"),
             ("FAM", "WIFE"): ("INDI", "Partner")}


def pruefen(pfad):
    pfad = Path(pfad)
    if pfad.is_symlink() or not pfad.is_file() or pfad.stat().st_size > GRENZE:
        raise ValueError("Bitte eine reguläre GEDCOM-Kopie bis 32 MiB auswählen.")
    with pfad.open("rb") as quelle:
        daten = quelle.read(GRENZE + 1)
    if not daten or len(daten) > GRENZE or b"\0" in daten or daten.startswith(b"PK\x03\x04"):
        raise ValueError("Keine lesbare, unkomprimierte UTF-8-Kopie bis 32 MiB.")
    try:
        inhalt = daten.decode("utf-8-sig")
    except UnicodeError:
        raise ValueError("Zeichensatz nicht lesbar. Bitte eine UTF-8-Kopie exportieren.") from None
    del daten
    zaehler, fehler, beispiele = Counter(), Counter(), defaultdict(list)
    register, ziele, doppelt = {}, [], set()
    typ = nummer = anfang = ende = None
    letzte_ebene = -1

    def hinweis(grund, zeile=None):
        fehler[grund] += 1
        if zeile and len(beispiele[grund]) < 4:
            beispiele[grund].append(zeile)

    for nr, zeile in enumerate(StringIO(inhalt, newline=None), 1):
        if nr > 750_000 or len(zeile) > 1024 * 1024:
            raise ValueError("Ausschnitt zu umfangreich. Bitte einen kleineren Export verwenden.")
        if not zeile.strip():
            continue
        m = ZEILE.fullmatch(zeile.rstrip("\n"))
        if not m:
            hinweis("Zeile nicht erkannt", nr)
            continue
        ebene, nr_satz, tag, wert = m.groups()
        ebene, tag, wert = int(ebene), tag.upper(), (wert or "").strip()
        if ebene > letzte_ebene + 1:
            hinweis("Sprung der Ebenen", nr)
        letzte_ebene = ebene
        if ebene == 0:
            typ, nummer = tag, nr_satz
            anfang = anfang or tag
            ende = tag
            zaehler[tag] += 1
            if tag in ("INDI", "FAM", "SOUR") and not nummer:
                hinweis("Kennung des Datensatzes fehlt", nr)
            if nummer:
                if nummer == "@VOID@":
                    hinweis("Platzhalter als Satzkennung", nr)
                if nummer in register:
                    hinweis("Kennung mehrfach belegt", nr)
                    doppelt.add(nummer)
                else:
                    register[nummer] = tag, nr
            continue
        if typ is None or typ == "TRLR" or nr_satz:
            hinweis("Unerwartete Position", nr)
            continue
        if typ == "HEAD" and ebene == 1 and tag == "CHAR" and wert.upper() not in ("UTF-8", "UTF8", "ASCII"):
            raise ValueError("Abweichende Zeichensatzangabe. Bitte als UTF-8 exportieren.")
        if tag == "SOUR" and typ != "HEAD" and ZEIGER.fullmatch(wert) and wert != "@VOID@":
            ziele.append((nr, nummer, wert, "SOUR", None))
        elif ebene == 1 and (typ, tag) in RICHTUNG and wert and wert != "@VOID@":
            if ZEIGER.fullmatch(wert):
                ziele.append((nr, nummer, wert, *RICHTUNG[typ, tag]))
            else:
                hinweis("Familienverweis nicht lesbar", nr)

    if not any(zaehler[k] for k in ("HEAD", "INDI", "FAM", "SOUR", "TRLR")):
        raise ValueError("Keine unterstützten GEDCOM-Sätze gefunden.")
    if anfang != "HEAD" or zaehler["HEAD"] != 1:
        hinweis("Kopf fehlt oder ist uneindeutig")
    if ende != "TRLR" or zaehler["TRLR"] != 1:
        hinweis("Abschluss fehlt oder ist uneindeutig")

    verweise = {}
    for nr, von, zu, zieltyp, rolle in ziele:
        if zu not in register:
            hinweis("Ziel fehlt in diesem Ausschnitt", nr)
        elif zu in doppelt:
            hinweis("Ziel ist mehrdeutig", nr)
        elif register[zu][0] != zieltyp:
            hinweis("Ziel hat falschen Satztyp", nr)
        elif rolle and von and von not in doppelt:
            schluessel = von, zu, rolle
            if schluessel in verweise:
                hinweis("Gleicher Rollenverweis wiederholt", nr)
            else:
                verweise[schluessel] = nr

    # Familien bleiben eigene Knoten. So wächst die Prüfung auch bei großen
    # Familien linear mit der Zahl der Verweise. Ein Zweig darf mehrfach vorkommen.
    weg = TopologicalSorter()
    for (von, zu, rolle), nr in verweise.items():
        if (zu, von, rolle) not in verweise:
            hinweis("Gegenverweis fehlt", nr)
        person, familie = (von, zu) if register[von][0] == "INDI" else (zu, von)
        if rolle == "Kind":
            weg.add(person, familie)
        else:
            weg.add(familie, person)
    try:
        weg.prepare()
    except CycleError as kreis:
        hinweis("Möglicher Kreis der Familienrollen", register[kreis.args[1][0]][1])

    antwort = [f"Personensätze {zaehler['INDI']} · Familien {zaehler['FAM']} · Quellen {zaehler['SOUR']}"]
    for grund, menge in sorted(fehler.items()):
        beispiel = ", ".join(str(n) for n in beispiele[grund])
        antwort.append(f"{grund} · {menge}" + (f" · Zeile(n) {beispiel}" if beispiel else ""))
    if not fehler:
        antwort.append("In den geprüften Verweisen ist kein Strukturhinweis aufgefallen.")
    antwort.append("Nur Strukturprüfung. Rollen, Lebensdaten und Verwandtschaft an den Quellen prüfen.")
    return "\n".join(antwort)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("datei", type=Path)
    try:
        print(pruefen(parser.parse_args().datei))
    except OSError:
        parser.error("Die Kopie konnte nicht gelesen werden.")
    except ValueError as fehler:
        parser.error(str(fehler))
