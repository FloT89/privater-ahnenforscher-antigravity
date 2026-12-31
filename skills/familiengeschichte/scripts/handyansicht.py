"""Erzeuge eine eigenständige Handyansicht als ZIP. Es wird nichts veröffentlicht."""
import argparse
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from struct import unpack
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from familienbuch import auswahl, fordere, ist_papierbach, lesen, pruefen, zusammenfassung

ASSETS = Path(__file__).resolve().parents[1] / "assets"
GROESSEN = (192, 512)


def vorlage(name):
    pfad = ASSETS / name
    fordere(not pfad.is_symlink() and pfad.is_file() and pfad.resolve().parent == ASSETS
            and pfad.stat().st_size <= 1024 * 1024, "Bitte die vollständige Plugin-Kopie entpacken.")
    return pfad.read_bytes()


def symbol(groesse):
    daten = vorlage(f"app-{groesse}.png")
    fordere(daten.startswith(b"\x89PNG\r\n\x1a\n") and len(daten) > 32
            and daten[12:16] == b"IHDR" and unpack(">II", daten[16:24]) == (groesse, groesse),
            "Ungültiges App-Symbol.")
    return daten


def manifest(uebung):
    # Kein Projektname, kein Gerätetoken und keine Personen in Installationsdaten oder Adressen.
    return {
        "name": "Papierbach · Erfundene Familie" if uebung else "Familienbuch",
        "short_name": "Papierbach" if uebung else "Familienbuch",
        "description": "Personen, Beziehungen und Belege in einer Lesefassung.",
        "lang": "de", "display": "standalone", "start_url": "./index.html", "scope": "./",
        "background_color": "#fcfaf4", "theme_color": "#103e35",
        "icons": [{"src": f"./app-{n}.png", "sizes": f"{n}x{n}", "type": "image/png"} for n in GROESSEN],
    }


def hashwert(text):
    return "'sha256-" + b64encode(sha256(text.encode("utf-8")).digest()).decode("ascii") + "'"


def ansicht(sicht, uebung):
    # Ausschließlich die eingeschränkte Sicht des Buchs, keinerlei Arbeitsdaten oder Originale.
    daten = json.dumps(sicht, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    daten = daten.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    stil = vorlage("handy.css").decode("utf-8").replace("\r\n", "\n")
    code = vorlage("handy.js").decode("utf-8").replace("\r\n", "\n")
    fordere("</script" not in code.lower() and "</style" not in stil.lower(), "Fehlerhafte Vorlage.")
    schutz = (f"default-src 'none'; script-src {hashwert(code)}; style-src {hashwert(stil)}; "
              "img-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'none'; connect-src 'none'")
    titel = manifest(uebung)["short_name"]
    hinweis = "Erfundene Übung" if uebung else "Lesefassung"
    return f"""<!doctype html>
<html lang="de"><head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{schutz}">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="referrer" content="no-referrer">
<meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="#103e35">
<title>{titel} · {hinweis}</title>
<link rel="icon" href="./app-192.png">
<style>{stil}</style></head>
<body>
<a class="skip" href="#inhalt">Zum Inhalt</a>
<header><div class="wrap"><a class="brand" href="#person-1"><img src="./app-192.png" alt="" width="42" height="42">
<span><b>{titel}</b><small>{hinweis}</small></span></a>
<a href="#hilfe" class="help">App &amp; Hilfe</a></div></header>
<main id="inhalt" class="wrap" tabindex="-1">
<noscript>Für die Handyansicht bitte JavaScript einschalten oder die gedruckte Lesefassung verwenden.</noscript>
</main>
<nav aria-label="Ansichten"><div class="wrap">
<a href="#person-1" id="familie">Familie</a>
<a href="#personen">Personen</a>
<a href="#ereignisse">Ereignisse</a>
<a href="#belege">Belege</a>
</div></nav>
<script id="lesefassung" type="application/json">{daten}</script>
<script>{code}</script></body></html>""".encode("utf-8")


def inhalt(stand):
    pruefen(stand)
    sicht = auswahl(stand)
    uebung = ist_papierbach(stand)
    dateien = {"index.html": ansicht(sicht, uebung),
               "app.webmanifest": (json.dumps(manifest(uebung), ensure_ascii=False, indent=2) + "\n").encode()}
    for n in GROESSEN:
        dateien[f"app-{n}.png"] = symbol(n)
    return dateien, tuple(map(len, sicht))


def erstellen(stand, ziel):
    ziel = Path(ziel)
    fordere(ziel.suffix.lower() == ".zip", "Bitte einen neuen Dateinamen mit .zip wählen.")
    dateien, zahlen = inhalt(stand)
    puffer = BytesIO()
    with ZipFile(puffer, "w") as archiv:
        for name, daten in sorted(dateien.items()):
            info = ZipInfo(name, (2026, 12, 31, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            archiv.writestr(info, daten, compress_type=ZIP_DEFLATED)
    with ZipFile(puffer) as archiv:
        fordere(archiv.namelist() == sorted(dateien) and
                all(archiv.read(n) == d for n, d in dateien.items()), "ZIP-Prüfung fehlgeschlagen.")
    with ziel.open("xb") as f:
        f.write(puffer.getvalue())
    fordere(ziel.read_bytes() == puffer.getvalue(), "Gespeicherte Datei weicht ab.")
    return zahlen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stand", type=Path, help="Freigegebene Kopie oder mitgeliefertes papierbach.json")
    parser.add_argument("ziel", type=Path, help="Neuer Name für die Handyansicht als ZIP")
    args = parser.parse_args()
    try:
        zahlen = erstellen(lesen(args.stand), args.ziel)
    except FileExistsError:
        parser.error("Die Datei existiert bereits. Bitte einen anderen Namen wählen.")
    except OSError:
        parser.error("Datei nicht zugänglich. Bitte vollständiges Plugin, Pfad und Rechte prüfen.")
    except ValueError as fehler:
        parser.error(str(fehler))
    print(f"Handyansicht · {zusammenfassung(zahlen)}.")
    print("Nur eine Lesefassung. Das ZIP enthält personenbezogene Klartexte und keinen Zugangsschutz.")
    print("Vor jeder Weitergabe alle Texte, Berechtigungen und Zugänge prüfen.")


if __name__ == "__main__":
    main()
