"""Übertrage belegte Angaben eines Arbeitsstands in eine neue GEDCOM-Datei. Kein Netzwerk."""
import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import re

from familienbuch import fordere, lesen, namenswoerter, pruefen

MONATE = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
MONATSNAMEN = {name: nr for nr, namen in enumerate((
    "januar jänner jan", "februar feber feb", "märz mär", "april apr", "mai", "juni jun", "juli jul",
    "august aug", "september sept sep", "oktober okt", "november nov", "dezember dez"), 1) for name in namen.split()}
EREIGNISSE = {
    "geburt": "BIRT", "taufe": "CHR", "tod": "DEAT", "sterbefall": "DEAT", "begräbnis": "BURI",
    "beerdigung": "BURI", "bestattung": "BURI", "konfirmation": "CONF", "beruf": "OCCU",
    "wohnsitz": "RESI", "wohnort": "RESI", "auswanderung": "EMIG", "einwanderung": "IMMI",
    "einbürgerung": "NATU", "volkszählung": "CENS",
}
TRAUUNG = {"trauung", "heirat", "hochzeit", "eheschliessung"}  # nach casefold()
NAMENSTEILE = {"von", "vom", "van", "de", "der", "den", "zu", "zum", "zur", "ten", "ter", "della", "di", "da"}
FELDER = {"personen": {"nachname"}, "aussagen": {"datum", "ort", "wert"}}
SCHUTZNAME = "Geschützte Person"


def tag_gueltig(jahr, monat, tag):
    try:
        date(jahr, monat, tag)
        return True
    except ValueError:
        # Im julianischen Kalender gab es den 29. Februar auch 1700, 1800 und 1900.
        return (monat, tag) == (2, 29) and jahr % 4 == 0


def einzeldatum(text):
    """Nur vollständig verstandene Angaben umsetzen. Keine Kalenderumrechnung."""
    t = text.strip().casefold()
    if m := re.fullmatch(r"([0-9]{3,4})", t):
        return str(int(m[1]))
    if m := re.fullmatch(r"([a-zä]+)\.? ([0-9]{3,4})", t):
        monat = MONATSNAMEN.get(m[1])
        return f"{MONATE[monat - 1]} {int(m[2])}" if monat else None
    if m := re.fullmatch(r"([0-9]{1,2})\. ?([a-zä]+)\.? ([0-9]{3,4})", t):
        tag, monat, jahr = int(m[1]), MONATSNAMEN.get(m[2]), int(m[3])
    elif m := re.fullmatch(r"([0-9]{1,2})\. ?([0-9]{1,2})\. ?([0-9]{4})", t):
        tag, monat, jahr = map(int, m.groups())
    elif m := re.fullmatch(r"([0-9]{4})-([0-9]{2})-([0-9]{2})", t):
        jahr, monat, tag = map(int, m.groups())
    else:
        return None
    return f"{tag} {MONATE[monat - 1]} {jahr}" if monat and tag_gueltig(jahr, monat, tag) else None


def gedcomdatum(text):
    """Liefert den GEDCOM-Wert und ob die Angabe nur als Wortlaut übernommen werden konnte."""
    t = " ".join(text.split())
    for muster, vorsatz in ((r"(?:um|ca\.?|circa|etwa) (.+)", "ABT"), (r"vor (.+)", "BEF"), (r"nach (.+)", "AFT")):
        if (m := re.fullmatch(muster, t, re.I)) and (d := einzeldatum(m[1])):
            return f"{vorsatz} {d}", False
    for muster, form in ((r"zwischen (.+) und (.+)", "BET {} AND {}"), (r"von (.+) bis (.+)", "FROM {} TO {}"),
                         (r"([0-9]{4}) ?[–-] ?([0-9]{4})", "BET {} AND {}")):
        if m := re.fullmatch(muster, t, re.I):
            a, b = einzeldatum(m[1]), einzeldatum(m[2])
            if a and b:
                return form.format(a, b), False
    if d := einzeldatum(t):
        return d, False
    return "(" + t.replace("(", "[").replace(")", "]")[:33] + ")", True


def namensform(name, nachname=None):
    """Setze den Familiennamen zwischen Schrägstriche. Zweiter Wert nennt eine bloße Annahme."""
    name = " ".join(name.replace("/", " ").split())
    if nachname is not None:
        nachname = " ".join(nachname.replace("/", " ").split())
        fordere(nachname and (" " + name).endswith(" " + nachname),
                "Der eingetragene Nachname steht nicht am Ende des Personennamens.")
        return f"{name[:len(name) - len(nachname)]}/{nachname}/", False
    if m := re.fullmatch(r"(.+?),? \(?(?:geb\.|geborene[rn]?) ?([^()]+)\)?", name):
        vorn = m[1].split()
        # Bei „Eva Huber geb. Falk“ zählt der Geburtsname. Der spätere Name bleibt in der Notiz.
        return f"{' '.join(vorn[:-1] if len(vorn) > 1 and ',' not in name else vorn)} /{m[2].strip()}/", True
    teile = name.split()
    if len(teile) < 2:
        return name, True
    n = len(teile) - 1
    while n > 1 and teile[n - 1].casefold() in NAMENSTEILE:
        n -= 1
    return f"{' '.join(teile[:n])} /{' '.join(teile[n:])}/", True


def rollenkern(rolle):
    return re.split(r"\blaut\b|\bnach\b|\bgemäß\b|,|\(", rolle.casefold())[0]


def geschlecht(rollen):
    weiblich = any(re.search(r"mutter|frau\b|gattin\b|\bbraut\b", r) for r in rollen)
    maennlich = any(re.search(r"vater|mann\b|gatte\b|bräutigam", r) for r in rollen)
    return ("F" if weiblich else "M") if weiblich != maennlich else None


def ehe_belegt(rolle):
    """Nur eine ausdrückliche Eheangabe zählt. Brautleute können erst aufgeboten sein."""
    if re.search(r"aufgebot|ankündig|verlob|geplant|beabsichtigt|angeblich|nicht|\bkein\w*|\?",
                 rolle.casefold()):
        return False
    return bool(re.fullmatch(r"ehe(?:mann|frau|partner(?:in)?|paar|schliessung)|(?:ehe)?gatt(?:e|in)|"
                             r"verheiratet|heirat|trauung", rollenkern(rolle).strip()))


def elternart(rolle):
    r = rolle.casefold()
    for muster, art in ((r"stief", "stief"), (r"adopt", "adopted"), (r"pflege|zieh(?:mutter|vater|elter)", "foster"),
                        (r"leiblich|biologisch", "birth")):
        if re.search(muster, r):
            return art
    return ""


class Ausgabe:
    def __init__(self):
        self.zeilen = []

    def zeile(self, ebene, tag, wert="", kennung=None):
        kopf = f"{ebene} " + (f"{kennung} " if kennung else "") + tag
        self.zeilen.append(kopf + (" " + wert if wert else ""))

    def text(self, ebene, tag, wert):
        """Lange und mehrzeilige Texte nach GEDCOM 5.5.1 mit CONC und CONT fortsetzen."""
        for nr, absatz in enumerate(str(wert).replace("\r\n", "\n").replace("\r", "\n").split("\n")):
            absatz = "".join(c if c.isprintable() else " " for c in absatz).replace("@", "@@")
            erste = True
            while erste or absatz:
                laenge = min(len(absatz), 200)
                # Nie an einem Leerzeichen oder zwischen einem doppelten @ trennen.
                while 1 < laenge < len(absatz) and (
                        " " in absatz[laenge - 1:laenge + 1] or absatz[laenge - 1:laenge + 1] == "@@"):
                    laenge -= 1
                stueck, absatz = absatz[:laenge], absatz[laenge:]
                if erste:
                    self.zeile(ebene if nr == 0 else ebene + 1, tag if nr == 0 else "CONT", stueck)
                else:
                    self.zeile(ebene + 1, "CONC", stueck)
                erste = False


def zusatz(eintrag, liste):
    """Eigene Exportangaben aus privat.gedcom. Unbekannte Felder nicht still übergehen."""
    felder = eintrag.get("privat", {}).get("gedcom", {})
    fordere(type(felder) is dict and set(felder) <= FELDER[liste]
            and all(type(w) is str and w.strip() for w in felder.values()),
            f"Zusatzangaben für GEDCOM bei {eintrag['id']} prüfen.")
    return felder


def einzeilig(text, laenge):
    text = " ".join("".join(c if c.isprintable() else " " for c in text).split())
    return text[:laenge].replace("@", "@@")


def exportieren(stand, vollstaendig=False):
    pruefen(stand)
    zahlen = Counter()
    personen = {p["id"]: p for p in stand["personen"]}
    offen = {i for i, p in personen.items() if vollstaendig or p["status"] == "verstorben"}
    stellen = {z["id"]: z for z in stand["stellen"]}
    verwendet = []

    def xref(kennung):
        return f"@{kennung.replace('P', 'I', 1) if kennung[0] == 'P' else kennung}@"

    def belege(aus, ebene, kennungen):
        for z in kennungen:
            stelle = stellen[z]
            if stelle["quelle"] not in verwendet:
                verwendet.append(stelle["quelle"])
            aus.zeile(ebene, "SOUR", xref(stelle["quelle"]))
            aus.zeile(ebene + 1, "PAGE", einzeilig(stelle["stelle"], 240))
            if stelle["wortlaut"].strip():
                aus.zeile(ebene + 1, "DATA")
                aus.text(ebene + 2, "TEXT", stelle["wortlaut"])

    aussagen, beziehungen = [], []
    for liste, ziel in (("aussagen", aussagen), ("beziehungen", beziehungen)):
        for e in stand[liste]:
            if e["status"] != "belegt":
                zahlen["offen"] += 1
            elif liste == "aussagen" and e["person"] not in offen:
                zahlen["geschuetzt"] += 1
            else:
                ziel.append(e)

    # Eltern je Kind, Gruppe und Art sammeln. Eine Familie entsteht nur aus den Eltern, die für
    # dieses Kind wirklich belegt sind. Geschwister übernehmen keinen Elternteil voneinander.
    rollen, elternsaetze, familien, notizen, partner = {}, {}, {}, {}, {}
    for b in beziehungen:
        rollen.setdefault(b["zu"], []).append(rollenkern(b["rolle"]))

    def familie(paar):
        return familien.setdefault(frozenset(paar), {"kinder": {}, "saetze": [], "trauungen": {}, "ehe": False})

    for b in beziehungen:
        art = elternart(b["rolle"]) if b["art"] == "elternteil" else ""
        if b["art"] == "elternteil" and art != "stief":
            elternsaetze.setdefault((b["von"], b.get("gruppe"), art), []).append(b)
        elif b["art"] == "paar":
            f = familie((b["von"], b["zu"]))
            f["saetze"].append(b)
            f["ehe"] |= ehe_belegt(b["rolle"])
            for a, z in ((b["von"], b["zu"]), (b["zu"], b["von"])):
                partner.setdefault(a, set()).add(z)
        else:
            notizen.setdefault(b["von"], []).append(b)
            zahlen["notiz"] += 1
    kindfamilien = {}
    for (kind, _, art), saetze in elternsaetze.items():
        eltern = {b["zu"] for b in saetze}
        if len(eltern) > 2:
            zahlen["mehrere_eltern"] += 1
        for gruppe in ([eltern] if len(eltern) <= 2 else [{e} for e in sorted(eltern)]):
            f = familie(gruppe)
            f["saetze"].extend(b for b in saetze if b["zu"] in gruppe)
            frueher = f["kinder"].setdefault(kind, art)
            fordere(frueher == art, "Dieselben Eltern stehen für ein Kind mit verschiedenen Rollen. "
                                    "Zuordnung zuerst klären.")
            if all(f is not g for g in kindfamilien.setdefault(kind, [])):
                kindfamilien[kind].append(f)
    for nr, f in enumerate(familien.values(), 1):
        f["xref"] = f"@F{nr:04d}@"

    # Mehrere Trauungen bei nur einem erfassten Partner nicht demselben Paar zuschreiben.
    ereignisse, trautage = {}, {}
    for a in aussagen:
        if a["art"].strip().casefold() in TRAUUNG:
            trautage.setdefault(a["person"], set()).add(" ".join(a["datum"].casefold().split()))
    for a in aussagen:
        art = a["art"].strip().casefold()
        paare = partner.get(a["person"], set())
        # Auch eine einzige erfasste Paarbeziehung kann bloß ein späteres Aufgebot sein.
        f = familie((a["person"], *paare)) if art in TRAUUNG and len(paare) == 1 else None
        if f and f["ehe"] and len(trautage[a["person"]]) == 1:
            schluessel = " ".join(a["datum"].casefold().split())
            f["trauungen"].setdefault(schluessel, []).append(a)
        else:
            if art in TRAUUNG:
                zahlen["trauung_offen"] += 1
            ereignisse.setdefault(a["person"], []).append(a)

    def ereignis(aus, tag, eintraege):
        a = eintraege[0]
        extra = zusatz(a, "aussagen")
        if tag == "OCCU":
            aus.zeile(1, tag, einzeilig(extra.get("wert", a["satz"]), 90))
        elif tag == "EVEN":
            aus.zeile(1, tag)
            aus.zeile(2, "TYPE", einzeilig(a["art"], 90))
        else:
            aus.zeile(1, tag)
        if "datum" in extra:
            aus.zeile(2, "DATE", einzeilig(extra["datum"], 35))
        elif a["datum"].strip():
            wert, wortlaut = gedcomdatum(a["datum"])
            zahlen["datum_wortlaut"] += wortlaut
            aus.zeile(2, "DATE", einzeilig(wert, 35))
        if "ort" in extra:
            aus.zeile(2, "PLAC", einzeilig(extra["ort"], 120))
        gesehen = []
        for e in eintraege:
            zeitangabe = f"Datum laut Arbeitsstand: {e['datum']}. " if e["datum"].strip() else ""
            aus.text(2, "NOTE", zeitangabe + e["satz"])
            gesehen.extend(z for z in e["stellen"] if z not in gesehen)
        belege(aus, 2, gesehen)
        zahlen["aussagen"] += len(eintraege)

    def anzeigename(pid):
        return personen[pid]["name"] if pid in offen else SCHUTZNAME

    aus = Ausgabe()
    for z in ("0 HEAD", "1 SOUR AHNENFORSCHER", "2 NAME Privater Ahnenforscher", "1 SUBM @U1@", "1 GEDC",
              "2 VERS 5.5.1", "2 FORM LINEAGE-LINKED", "1 CHAR UTF-8", "1 LANG German",
              "0 @U1@ SUBM", "1 NAME Nicht angegeben"):
        aus.zeilen.append(z)
    for pid, p in personen.items():
        aus.zeile(0, "INDI", kennung=xref(pid))
        if pid not in offen:
            aus.zeile(1, "NAME", SCHUTZNAME)
            zahlen["geschuetzte_personen"] += 1
        else:
            form, angenommen = namensform(p["name"], zusatz(p, "personen").get("nachname"))
            aus.zeile(1, "NAME", einzeilig(form, 120))
            zahlen["nachname_angenommen"] += angenommen
            if sex := geschlecht(rollen.get(pid, ())):
                aus.zeile(1, "SEX", sex)
            tot = False
            for a in ereignisse.get(pid, ()):
                tag = EREIGNISSE.get(a["art"].strip().casefold(), "EVEN")
                tot |= tag == "DEAT"
                ereignis(aus, tag, [a])
            if p["status"] == "verstorben" and not tot:
                aus.zeile(1, "DEAT", "Y")
            if re.search(r"geb\.|geborene|/", p["name"]):
                aus.text(1, "NOTE", "Name laut Arbeitsstand: " + p["name"])
            for b in notizen.get(pid, ()):
                if b["zu"] in offen:
                    aus.text(1, "NOTE", f"Verbindung zu {personen[b['zu']]['name']}: {b['rolle']}")
                    belege(aus, 1, b["stellen"])
        for f in kindfamilien.get(pid, ()):
            aus.zeile(1, "FAMC", f["xref"])
            if f["kinder"][pid]:
                aus.zeile(2, "PEDI", f["kinder"][pid])
        for paar, f in familien.items():
            if pid in paar:
                aus.zeile(1, "FAMS", f["xref"])
        aus.zeile(1, "REFN", pid)
        aus.zeile(2, "TYPE", "Ahnenforscher-Kennung")
    for paar, f in familien.items():
        aus.zeile(0, "FAM", kennung=f["xref"])
        # HUSB und WIFE sind in GEDCOM 5.5.1 die einzigen beiden Plätze.
        plaetze = sorted(paar, key=lambda i: ({"M": 0, None: 1, "F": 2}[geschlecht(rollen.get(i, ()))], i))
        nur_frau = len(plaetze) == 1 and geschlecht(rollen.get(plaetze[0], ())) == "F"
        for tag, pid in zip(("WIFE",) if nur_frau else ("HUSB", "WIFE"), plaetze):
            aus.zeile(1, tag, xref(pid))
        for kind in f["kinder"]:
            aus.zeile(1, "CHIL", xref(kind))
        if paar <= offen:
            for eintraege in f["trauungen"].values():
                ereignis(aus, "MARR", eintraege)
            if f["ehe"] and not f["trauungen"]:
                aus.zeile(1, "MARR", "Y")
        else:
            zahlen["geschuetzt"] += sum(map(len, f["trauungen"].values()))
        for b in f["saetze"]:
            if b["von"] in offen and b["zu"] in offen:
                aus.text(1, "NOTE", f"{anzeigename(b['zu'])} ist für {anzeigename(b['von'])} als "
                                    f"„{b['rolle']}“ verzeichnet.")
                belege(aus, 1, b["stellen"])
    for q in stand["quellen"]:
        if q["id"] in verwendet:
            aus.zeile(0, "SOUR", kennung=xref(q["id"]))
            aus.text(1, "TITL", q["titel"])
            aus.text(1, "NOTE", "Herkunft: " + q["herkunft"])
            zahlen["quellen"] += 1
    aus.zeile(0, "TRLR")

    # Vollständige Namen Geschützter auch in Notizen und Abschriften suchen. Kein Ersatz fürs Gegenlesen.
    bekannt = {namenswoerter(personen[i]["name"]) for i in offen}
    ganzer_text = f" {namenswoerter(' '.join(re.sub(r'^[0-9]+ (?:@[^@]+@ )?[A-Z]+ ?', '', z) for z in aus.zeilen))} "
    for pid in personen.keys() - offen:
        name = namenswoerter(personen[pid]["name"])
        fordere(len(name.split()) < 2 or name in bekannt or f" {name} " not in ganzer_text,
                f"Der Name zu {pid} steht noch in einem Text oder einer Abschrift. Person ist lebend oder ihr "
                "Status unbekannt. Text in einer Kopie kürzen oder den Lebensstatus klären.")
    zahlen.update(personen=len(personen), familien=len(familien))
    return "\ufeff" + "\r\n".join(aus.zeilen) + "\r\n", zahlen


HINWEISE = (
    ("geschuetzte_personen", "Personen ohne Namen, weil lebend oder Status unbekannt"),
    ("geschuetzt", "Aussagen zu diesen Personen ausgelassen"),
    ("offen", "nicht belegte Aussagen oder Beziehungen ausgelassen"),
    ("nachname_angenommen", "Nachnamen nach der Wortstellung angenommen"),
    ("datum_wortlaut", "Daten nur als Wortlaut übernommen"),
    ("trauung_offen", "Trauungen ohne eindeutigen Partner als Ereignis der Person"),
    ("notiz", "Stief- oder sonstige Verbindungen nur als Notiz"),
    ("mehrere_eltern", "Kinder mit mehr als zwei Eltern gleicher Art auf Einzelfamilien verteilt"),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stand", type=Path)
    parser.add_argument("ziel", type=Path, help="Neuer Dateiname mit der Endung .ged")
    parser.add_argument("--vollstaendig", action="store_true",
                        help="Auch Lebende und Personen mit unbekanntem Status. Nur für das eigene, private Programm.")
    args = parser.parse_args()
    try:
        fordere(args.ziel.suffix.lower() == ".ged", "Bitte einen neuen Dateinamen mit .ged verwenden.")
        text, zahlen = exportieren(lesen(args.stand), args.vollstaendig)
        with args.ziel.open("xb") as f:
            f.write(text.encode("utf-8"))
    except FileExistsError:
        parser.error("Die Datei existiert bereits. Bitte einen anderen Namen wählen.")
    except OSError:
        parser.error("Datei nicht zugänglich. Bitte Pfad und Zugriffsrechte prüfen.")
    except ValueError as fehler:
        parser.error(str(fehler))
    print(f"GEDCOM 5.5.1 · {zahlen['personen']} Personen, {zahlen['familien']} Familien, "
          f"{zahlen['aussagen']} Aussagen, {zahlen['quellen']} Quellen.")
    for schluessel, satz in HINWEISE:
        if zahlen[schluessel]:
            print(f"{zahlen[schluessel]} · {satz}.")
    print("Zuerst in einen leeren Testbaum importieren und an den Quellen gegenprüfen.")


if __name__ == "__main__":
    main()
