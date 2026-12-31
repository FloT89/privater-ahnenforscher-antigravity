"""Leere Familienmappe nur aus den mitgelieferten, namentlich gewählten Vorlagen."""
import argparse
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ASSETS = Path(__file__).resolve().parents[1] / "assets"
VORLAGEN = (
    "Abschluss Abschrift Android Auftrag Familie Familienausgabe Frage Gespraech Journal "
    "Kontrollstand Ort Person Projektregeln Pruefplan Quelle Sicherung Webseite"
).split()
ORDNER = (
    "docs vorlagen privat/personen privat/familien privat/orte privat/interviews "
    "privat/quellen/originale privat/quellen/transkripte privat/forschung "
    "privat/stammbaum privat/exporte privat/uebersichten privat/nur-lokal "
    "privat/web-release kontextpakete work recherche web Auswertungen backups"
).split()


def inhalt():
    ziele = {"Hier-beginnen.txt": "00-Hier-beginnen.txt"}
    for name in VORLAGEN:
        ziele[name + ".txt"] = "vorlagen/" + name + ".txt"
    for name in ("Arbeitsstand.json", "Arbeitsstand.md"):
        ziele[name] = "vorlagen/" + name
    for name in ("Kennungen.txt", "Freigaben.txt", "Weiterarbeit.txt"):
        ziele[name] = "privat/" + name
    for name in ("Handbuch.pdf", "KI-Arbeitsauftrag.txt"):
        if (ASSETS / name).is_file():
            ziele[name] = "01-Handbuch.pdf" if name.endswith(".pdf") else "02-KI-Arbeitsauftrag.txt"
    for name, ziel in ziele.items():
        quelle = ASSETS / name
        if quelle.is_symlink() or quelle.resolve().parent != ASSETS.resolve():
            raise ValueError("Unerwartete Quelle für eine Vorlage.")
        data = quelle.read_bytes()
        if name.endswith(".txt"):
            data = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8-sig")
        yield ziel, data


def erstellen(ziel):
    daten = dict(inhalt())
    archiv = BytesIO()
    with ZipFile(archiv, "w") as paket:
        for name, data in [(ordner + "/", b"") for ordner in ORDNER] + list(daten.items()):
            info = ZipInfo("MeinStammbaum/" + name)
            info.create_system = 3
            info.external_attr = (0o40700 << 16 | 16) if name.endswith("/") else (0o100600 << 16)
            paket.writestr(info, data, compress_type=ZIP_DEFLATED)
    with ZipFile(archiv) as paket:
        if paket.testzip() is not None or any(paket.read("MeinStammbaum/" + n) != b for n, b in daten.items()):
            raise ValueError("Die Arbeitsmappe konnte nicht geprüft werden.")
    with Path(ziel).open("xb") as datei:
        datei.write(archiv.getvalue())
    return len(daten)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ziel", type=Path, help="Freier Name einer ZIP-Datei")
    args = parser.parse_args()
    if args.ziel.suffix.lower() != ".zip":
        parser.error("Bitte einen neuen Dateinamen mit der Endung .zip wählen.")
    try:
        zahl = erstellen(args.ziel)
    except FileExistsError:
        parser.error("Zieldatei vorhanden. Wähle eine neue Kopie.")
    except (OSError, ValueError):
        parser.error("Vorlagen oder Ziel nicht verwendbar. Prüfe den Ordner und die Berechtigung.")
    print(f"Leere Arbeitsmappe mit {zahl} Dateien erstellt und geprüft.")
