"""Prüfe eine private Arbeitskopie und erstelle auf Wunsch eine neue Lesefassung."""
import argparse
from collections import defaultdict
from datetime import date
from graphlib import CycleError, TopologicalSorter
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import unicodedata

GRENZE = 8 * 1024 * 1024
LISTEN = {
    "personen": ("P", "id name status zeigen"),
    "quellen": ("Q", "id titel herkunft"),
    "stellen": ("Z", "id quelle stelle wortlaut kurzbeleg zeigen"),
    "aussagen": ("A", "id person art datum satz stellen status zeigen"),
    "beziehungen": ("B", "id von zu art rolle stellen status zeigen"),
}
BELEGSTATUS = ("belegt", "Hypothese", "widersprüchlich", "unbekannt")


def fordere(ok, grund):
    if not ok:
        raise ValueError(grund)


def eindeutig(paare):
    ergebnis = {}
    for key, wert in paare:
        fordere(key not in ergebnis, "Doppelter Feldname im Arbeitsstand.")
        ergebnis[key] = wert
    return ergebnis


def lesen(pfad):
    pfad = Path(pfad)
    fordere(not pfad.is_symlink() and pfad.is_file() and pfad.stat().st_size <= GRENZE,
            "Bitte eine reguläre Arbeitskopie bis 8 MiB wählen.")
    with pfad.open("rb") as f:
        daten = f.read(GRENZE + 1)
    fordere(len(daten) <= GRENZE, "Arbeitskopie größer als 8 MiB.")
    try:
        stand = json.loads(daten.decode("utf-8-sig"), object_pairs_hook=eindeutig,
                           parse_constant=lambda _: fordere(False, "Ungültige Zahl."))
        json.dumps(stand, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (UnicodeError, RecursionError, ValueError, OverflowError):
        raise ValueError("JSON oder UTF-8 ungültig. Auch doppelte Feldnamen prüfen.") from None
    pruefen(stand)
    return stand


def felder(obj, pflicht, stelle, optional=()):
    fordere(type(obj) is dict and set(pflicht) <= obj.keys()
            and not (obj.keys() - set(pflicht) - set(optional) - {"privat"})
            and type(obj.get("privat", {})) is dict, "Felder überprüfen bei " + stelle + ".")


def textfeld(s, leer=False):
    return type(s) is str and (leer or bool(s.strip()))


def kennung(wert, prefix):
    return type(wert) is str and re.fullmatch(prefix + "[0-9]{4,}", wert)


def pruefen(stand):
    pflicht = "format projekt version vorgaenger datum ausgang journal weiter".split() + list(LISTEN)
    felder(stand, pflicht, "Arbeitsstand")
    fordere(stand["format"] == "ahnenforscher-1" and textfeld(stand["projekt"]),
            "Format oder Projektkürzel fehlt oder ist unbekannt.")
    v, alt = stand["version"], stand["vorgaenger"]
    fordere(type(v) is int and v >= 1 and (alt is None if v == 1 else type(alt) is int and alt == v-1),
            "Version und Vorgänger passen nicht zusammen.")
    try:
        fordere(date.fromisoformat(stand["datum"]).isoformat() == stand["datum"], "Datum")
    except (ValueError, TypeError):
        raise ValueError("Bitte ein gültiges Fassungsdatum im Format JJJJ-MM-TT eintragen.") from None
    fordere(type(stand["journal"]) is list and all(textfeld(z) for z in stand["journal"])
            and textfeld(stand["weiter"], True), "Journal oder nächster Schritt nicht lesbar.")
    alle = set()
    for liste, (prefix, schluessel) in LISTEN.items():
        fordere(type(stand[liste]) is list, "Liste fehlt bei " + liste + ".")
        for nr, eintrag in enumerate(stand[liste], 1):
            ort = f"{liste} Nr. {nr}"
            felder(eintrag, schluessel.split(), ort, ("gruppe",) if liste == "beziehungen" else ())
            for feld, wert in eintrag.items():
                if feld == "zeigen":
                    ok = type(wert) is bool
                elif feld == "stellen":
                    ok = type(wert) is list and all(kennung(z, "Z") for z in wert) and len(set(wert)) == len(wert)
                elif feld == "gruppe":
                    ok = kennung(wert, "F")
                elif feld == "privat":
                    continue
                else:
                    ok = textfeld(wert, feld in ("wortlaut", "kurzbeleg", "datum"))
                fordere(ok, f"Ungültiges Feld {feld} bei {ort}.")
            key = eintrag["id"]
            fordere(kennung(key, prefix) and key not in alle, f"Kennung ungültig oder doppelt bei {ort}.")
            alle.add(key)
            if liste == "personen":
                fordere(eintrag["status"] in ("lebend", "verstorben", "unbekannt"),
                        f"Lebensstatus unklar bei {ort}.")
            if liste in ("aussagen", "beziehungen"):
                fordere(eintrag["status"] in BELEGSTATUS, f"Belegstatus fehlt bei {ort}.")
                fordere(eintrag["status"] != "belegt" or eintrag["stellen"],
                        f"Fundstelle einer belegten Angabe fehlt bei {ort}.")

    def ziel(wert, buchstabe):
        fordere(kennung(wert, buchstabe) and wert in alle, f"Ungültiger Verweis auf {buchstabe}-Kennung.")

    if stand["ausgang"] is not None:
        ziel(stand["ausgang"], "P")
    for z in stand["stellen"]:
        ziel(z["quelle"], "Q")
    graph = TopologicalSorter()
    for liste in ("aussagen", "beziehungen"):
        for t in stand[liste]:
            for z in t["stellen"]:
                ziel(z, "Z")
            if liste == "aussagen":
                ziel(t["person"], "P")
            else:
                ziel(t["von"], "P")
                ziel(t["zu"], "P")
                fordere(t["von"] != t["zu"] and t["art"] in ("elternteil", "paar", "andere"),
                        "Selbstverweis oder ungeklärte Beziehungsart.")
                if t["art"] == "elternteil" and t["status"] == "belegt":
                    graph.add(t["von"], t["zu"])
    try:
        graph.prepare()
    except CycleError:
        raise ValueError("Kreis in Elternverbindungen. Richtung, Identität und soziale Rollen prüfen.") from None


def vergleichen(alt, neu):
    fordere(alt["projekt"] == neu["projekt"], "Zwei Projektkürzel. Bestände getrennt halten.")
    fordere(alt["version"] == neu["vorgaenger"] and alt["datum"] <= neu["datum"],
            "Keine direkte Folge. Parallele oder fehlende Fassungen vorab klären.")
    zeilen = []
    for liste in LISTEN:
        a, b = ({x["id"]: x for x in s[liste]} for s in (alt, neu))
        zahl = sum(a[k] != b[k] for k in a.keys() & b.keys())
        zeilen.append(f"{liste.capitalize()} · neu {len(b.keys()-a.keys())}, geändert {zahl}, "
                      f"entfallen {len(a.keys()-b.keys())}")
    if any(alt.get(k) != neu.get(k) for k in ("privat", "journal", "weiter", "ausgang")):
        zeilen.append("Auch die Übergabe oder der Bezugspunkt hat sich geändert.")
    return "\n".join(zeilen)


def norm(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def namenswoerter(text):
    return " ".join(re.findall(r"[^\W_]+", norm(text)))


def auswahl(stand):
    """Erst eine neue, kleine erlaubte Sicht aufbauen. Kein Rohobjekt an den Renderer geben."""
    namen = {p["id"]: p["name"] for p in stand["personen"] if p["zeigen"] and p["status"] == "verstorben"}
    ziele = {z["id"]: z["kurzbeleg"] for z in stand["stellen"] if z["zeigen"] and z["kurzbeleg"].strip()}
    funde, saetze, linien = {}, [], []
    benutzt = set()

    def erlaubt(e):
        return (e["zeigen"] and e["status"] == "belegt" and bool(e["stellen"])
                and all(z in ziele for z in e["stellen"]))

    def nummern(e):
        return [funde.setdefault(z, len(funde)+1) for z in e["stellen"]]

    for a in stand["aussagen"]:
        if erlaubt(a) and a["person"] in namen:
            benutzt.add(a["person"])
            saetze.append((a["person"], a["art"], a["datum"], a["satz"], nummern(a)))
    for b in stand["beziehungen"]:
        if erlaubt(b) and b["von"] in namen and b["zu"] in namen:
            benutzt.update((b["von"], b["zu"]))
            linien.append((b["von"], b["zu"], b["rolle"], nummern(b), b["art"] == "elternteil"))

    fordere(benutzt, "Keine freigegebene, belegte Angabe zu ausgewählten Verstorbenen.")
    fordere(all(len(namen[pid]) <= 200 for pid in benutzt), "Bitte lange Namensfelder vorab prüfen.")
    sichtbar = [pid for pid in namen if pid in benutzt]
    if stand["ausgang"] in benutzt:
        sichtbar.remove(stand["ausgang"])
        sichtbar.insert(0, stand["ausgang"])
    index = {pid: n for n, pid in enumerate(sichtbar)}
    verborgene = {namenswoerter(p["name"]) for p in stand["personen"] if p["id"] not in benutzt}
    nach_wort = defaultdict(list)
    for name in verborgene:
        if len(name) > 2:
            nach_wort[name.split()[0]].append(name)

    def zeige(text):
        # Offensichtliche Verwechslungen auffangen. Keine semantische Freigabeprüfung.
        normal = norm(text)
        woerter = namenswoerter(text)
        privat = any(" " + name + " " in " " + woerter + " " for wort in set(woerter.split())
                     for name in nach_wort.get(wort, ()))
        fordere(not privat and not re.search(
            r"(?:[a-z][a-z0-9+.-]*://|www\.|@|[a-z]:[\\/]|\\\\|(?:^|\s)(?:/|~[/\\])|"
            r"\b(?:privat|work|backups|archive?)[/\\]|\b[pqzabf][0-9]{4,}\b)", normal)
            and not any(unicodedata.category(x) in ("Cc", "Cf") and x not in "\r\n\t" for x in text),
            "Mögliche private Angabe im sichtbaren Text. Vor der Ausgabe prüfen.")
        return text.strip()

    return ([zeige(namen[pid]) for pid in sichtbar],
            [(index[p], zeige(art), zeige(datum), zeige(satz), n) for p, art, datum, satz, n in saetze],
            [(index[a], index[b], zeige(rolle), n, eltern) for a, b, rolle, n, eltern in linien],
            [zeige(ziele[z]) for z in funde])


STIL = """
*{box-sizing:border-box}
:root{color-scheme:light;--tinte:#183d37;--gruen:#144f46;--rand:#cadace;--papier:#fffefa}
body{margin:0;background:#f5f4ed;color:var(--tinte);font:1.04rem/1.6 "Segoe UI",Arial,sans-serif}
main{width:min(59rem,94%);margin:2rem auto 3rem}
header{background:var(--gruen);color:#fffefa;padding:2.1rem 2.5rem;border-radius:1.25rem}
header p,section p{margin:.5rem 0}
h1,h2{font-family:Georgia,serif;font-weight:normal;line-height:1.16;margin:.35rem 0}
h1{font-size:clamp(2rem,4vw,3rem)}
h2{font-size:1.8rem}
small{display:block;font:bold .76rem/1.45 "Segoe UI",Arial,sans-serif;text-transform:uppercase;letter-spacing:.13em}
header small{color:#bce4c9}
nav{display:flex;flex-wrap:wrap;gap:.45rem;margin:1.1rem 0 1.65rem}
nav a{border:1px solid var(--rand);border-radius:1.5rem;background:var(--papier);padding:.32rem .93rem}
a{color:var(--gruen);text-underline-offset:.2em;text-decoration-thickness:1px}
a:focus-visible,:target{outline:3px solid #aa631e;outline-offset:3px}
section{margin:.9rem 0;background:var(--papier);padding:1.5rem 2rem;border:1px solid var(--rand);border-radius:1rem}
section,nav,li{overflow-wrap:anywhere;scroll-margin-top:1rem}
section small{color:#496d54}
.fakt{margin:1rem 0;padding-left:1rem;border-left:3px solid #99c6a9}
.fakt b{font-size:.92rem}
ul,ol{padding-left:1.4rem}
li+li{margin-top:.55rem}
.quelle{font-size:.84em;font-weight:600;white-space:nowrap}
.oben{font-size:.88rem}
.tafel{text-align:center;background:#edf5eb;padding:1.15rem;border-radius:.9rem;margin-bottom:1.2rem;break-inside:avoid}
.tafel ul{display:flex;flex-wrap:wrap;justify-content:center;align-items:flex-end;gap:1.1rem;list-style:none;padding:0;margin:0}
.tafel li{flex:1 1 13rem;position:relative;margin:0;padding:0 0 1.15rem;max-width:22rem}
.tafel li:after{content:"";position:absolute;left:50%;bottom:0;height:1.15rem;border-left:2px solid #6b977d}
.tafel .karte{border:1px solid #94b5a2;background:var(--papier);padding:.5rem .85rem;border-radius:.7rem;font-size:.88rem}
.tafel .karte a,.wurzel{display:block;font:1.18rem/1.35 Georgia,serif}
.tafel .wurzel{border-top:2px solid #6b977d;max-width:44rem;margin:0 auto;padding-top:.7rem;font-weight:bold}
.tafel small{margin-bottom:1rem}
.tafel a:focus-visible{outline-offset:1px}
footer{font-size:.9rem;padding:.5rem 0}
@media (max-width:38rem){header,section{padding:1.1rem}}
@page{size:A4;margin:16mm 18mm}
@media print{
 body,header,section,nav a{background:#fff;color:#152e27}
 body{font-size:10.5pt}main{margin:0;width:100%}header{padding:0 0 .4rem;border-bottom:2px solid #144f46;border-radius:0}
 h1{font-size:24pt}h2{font-size:17pt}header small{color:#144f46}
 section{padding:.75rem 1rem;margin:.5rem 0;break-inside:avoid}
 nav{margin:.5rem 0;gap:.25rem}nav a{padding:.12rem .45rem}
 h2,small{break-after:avoid}.oben{display:none}li,.fakt{break-inside:avoid}:target{outline:0}
 ul,ol,.fakt{margin:.55rem 0}
}
"""


def lesefassung(namen, saetze, linien, belege, uebung=False):
    """Navigation und Quellen verwenden eigene Nummern nur innerhalb der Ausgabe."""
    def person(n):
        return f'<a href="#m{n+1}">{escape(namen[n])}</a>'

    def verweise(ziele):
        return " ".join(f'<a class="quelle" href="#q{n}">[Beleg {n}]</a>' for n in ziele)

    fakten, beziehungen = defaultdict(list), defaultdict(list)
    for n, art, datum, satz, ziele in saetze:
        kopf = art + (" · " + datum if datum else "")
        fakten[n].append(f'<div class="fakt"><b>{escape(kopf)}</b>'
                         f'<p>{escape(satz)} {verweise(ziele)}</p></div>')
    eltern = defaultdict(list)
    for a, b, rolle, ziele, elt in linien:
        if elt:
            eltern[a].append((b, rolle))
        # Gleicher Satz auf beiden Seiten, ohne eine umgekehrte Rolle zu erfinden.
        for n in (a, b):
            links = escape(namen[a]) if n == a else person(a)
            rechts = escape(namen[b]) if n == b else person(b)
            beziehungen[n].append(f'<li>Für {links} ist {rechts} als „{escape(rolle)}“ verzeichnet. '
                                   f'{verweise(ziele)}</li>')
    def tafel(n):
        if not eltern[n]:
            return ""
        karten = "".join(f'<li><div class="karte">{person(k)}{escape(rolle)}</div></li>'
                         for k, rolle in eltern[n])
        return (f'<div class="tafel"><small>Eltern von {escape(namen[n])}</small>'
                f'<ul>{karten}</ul><div class="wurzel">{escape(namen[n])}</div></div>')

    titel = "Familienbuch aus Papierbach" if uebung else "Unser Familienbuch"
    rubrik = "Erfundene Übung · Papierbach" if uebung else "Familiengeschichte · Lesefassung"
    zeilen = [
        '<!doctype html><html lang="de"><head><meta charset="utf-8">',
        """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">""",
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f'<title>{titel}</title><style>{STIL}</style></head><body>',
        f'<main id="anfang"><header><small>{rubrik}</small><h1>{titel}</h1>',
        '<p>Über einen Namen gelangst du zum Porträt. Die Belege führen zu den Fundstellen.</p></header>',
        '<nav aria-label="Personen und Belege">', *(person(i) for i in range(len(namen))),
        '<a href="#belege">Belege</a></nav>',
    ]
    for n, name in enumerate(namen):
        zeilen.extend([f'<section id="m{n+1}" aria-labelledby="titel{n+1}">',
                       f'<small>Porträt {n+1:02d}</small><h2 id="titel{n+1}">{escape(name)}</h2>', tafel(n), *fakten[n]])
        if beziehungen[n]:
            zeilen.extend(['<ul>', *beziehungen[n], '</ul>'])
        zeilen.append('<a class="oben" href="#anfang">Zur Namensliste</a></section>')
    zeilen.extend(['<section id="belege"><small>Zum Nachlesen</small><h2>Belege</h2><ol>',
                   *(f'<li id="q{i}">{escape(text)}</li>' for i, text in enumerate(belege, 1)),
                   '</ol><a class="oben" href="#anfang">Zur Namensliste</a></section>',
                   '<footer>Diese Lesefassung enthält eine Auswahl belegter Angaben.</footer>',
                   '</main></body></html>'])
    return "\n".join(zeilen)


def ist_papierbach(stand):
    # Eine geänderte Kopie kann echte Daten enthalten, auch wenn sie noch „Übung“ sagt.
    muster = "a659ed7e80cceb60e5b47390320fd1278fa94708b83d89f7455eb16af8e119e4"
    return sha256(json.dumps(stand, sort_keys=True).encode()).hexdigest() == muster


def ausgeben(stand, ziel):
    pruefen(stand)
    ziel = Path(ziel)
    fordere(ziel.suffix.lower() == ".html", "Bitte einen neuen Dateinamen mit .html verwenden.")
    sicht = auswahl(stand)
    daten = lesefassung(*sicht, uebung=ist_papierbach(stand)).encode("utf-8")
    with ziel.open("xb") as f:
        f.write(daten)
    return tuple(map(len, sicht))


def zusammenfassung(zahlen):
    formen = (("Person", "Personen"), ("Aussage", "Aussagen"),
              ("Beziehung", "Beziehungen"), ("Beleg", "Belege"))
    return ", ".join(f"{n} {einzahl if n == 1 else mehrzahl}"
                     for n, (einzahl, mehrzahl) in zip(zahlen, formen, strict=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stand", type=Path)
    parser.add_argument("--vorher", type=Path, help="Direkte frühere Fassung desselben Projekts")
    parser.add_argument("--ausgabe", type=Path, help="Neuer Name für die Lesefassung .html")
    args = parser.parse_args()
    try:
        stand = lesen(args.stand)
        if args.vorher:
            print(vergleichen(lesen(args.vorher), stand))
        print("Struktur geprüft. Die Angaben selbst erfordern weiterhin einen Quellenvergleich.")
        if args.ausgabe:
            zahlen = ausgeben(stand, args.ausgabe)
            print(f"Lesefassung · {zusammenfassung(zahlen)}.")
            print("Vor einer Weitergabe Empfänger und jeden sichtbaren Text nochmals prüfen.")
    except FileExistsError:
        parser.error("Die Datei existiert bereits. Bitte einen anderen Namen wählen.")
    except OSError:
        parser.error("Datei nicht zugänglich. Bitte Pfad und Zugriffsrechte prüfen.")
    except ValueError as fehler:
        parser.error(str(fehler))


if __name__ == "__main__":
    main()
