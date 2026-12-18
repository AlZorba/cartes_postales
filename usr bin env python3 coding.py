#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Importe des métadonnées Arkindex sur des pages identifiées par leur nom.
Le fichier source doit contenir une colonne ``name`` et une ou plusieurs
colonnes de métadonnées déclarées dans ``METADATA_TYPES``. Le fichier source
est un CSV séparé par une virgule ou un point-virgule.
Exemples:
python import_metadata_hackathon.py --file donnees.csv --corpus UUID --dry-run
python test_clemence.py --file donnees.csv --corpus UUID
"""
from __future__ import annotations
import argparse
import math
import os
import re
import sys
from pathlib import Path
from typing import Any
import pandas as pd
from dotenv import load_dotenv
METADATA_TYPES = {
"titre": "text",
"date": "date",
"scopecontent": "text",
"geogname": "location",
"url_csv": "url",
"geoloc": "location",
}
COLONNES_MULTIPLES: set[str] = set()
NAME_COLUMN = "image"
ERROR_COLUMNS = ["ligne_excel", "colonne", "image", "type_erreur", "erreur"]
def est_vide(value: object) -> bool:
if value is None:
return True
if isinstance(value, str):
return not value.strip()
try:
return bool(pd.isna(value))
except (TypeError, ValueError):
return False
def normaliser_nom(value: object, line: int) -> str:
if est_vide(value):
raise ValueError(f"Ligne {line} : nom de page manquant")
return Path(str(value).strip()).name
def normaliser_colonne(column: str) -> str:
column = str(column).strip()
for base in COLONNES_MULTIPLES:
if re.fullmatch(rf"{re.escape(base)}(?:\.\d+)?", column):
return base
return column
def lire_fichier(filename: str | Path) -> pd.DataFrame:
path = Path(filename).expanduser()

if not path.is_file():
raise FileNotFoundError(f"Fichier introuvable : {path}")
suffix = path.suffix.lower()
if suffix == ".csv":
df = pd.read_csv(path, header=0, dtype=object, sep=None,
engine="python", encoding="utf-8-sig")

else:
raise ValueError("Format non supporté : utilisez un fichier .csv")
df.columns = [str(column).strip() for column in df.columns]
if len(df.columns) != len(set(df.columns)):
raise ValueError("Des noms de colonnes sont identiques après nettoyage")
if NAME_COLUMN not in df.columns:
raise ValueError("La colonne obligatoire 'name' est absente")
print(f"Fichier : {path.resolve()} ; lignes : {len(df)}")
return df
def preparer_mapping(df: pd.DataFrame) -> dict[str, str]:
mapping: dict[str, str] = {}
for column in df.columns:
if column == NAME_COLUMN:
continue
logical = normaliser_colonne(column)
if logical in METADATA_TYPES:
mapping[column] = logical
else:
print(f"Colonne ignorée : {column!r}")
if not mapping:
raise ValueError("Aucune colonne de métadonnées reconnue")
print("Colonnes importées :")
for source, logical in mapping.items():
print(f" {source} -> {logical} ({METADATA_TYPES[logical]})")
return mapping
def normaliser_valeur(value: object) -> str | None:
if est_vide(value):
return None
if isinstance(value, pd.Timestamp):
return value.isoformat()
if isinstance(value, float):
if not math.isfinite(value):
return None
if value.is_integer():
return str(int(value))
text = str(value).strip()
return text or None
def charger_configuration() -> tuple[str, str, str]:
for env_path in (Path(__file__).resolve().parent / ".env", Path.cwd() / ".env"):
if env_path.is_file():
load_dotenv(env_path, override=False)
break
names = ("ARKINDEX_TOKEN", "ARKINDEX_URL", "ARKINDEX_WORKER_RUN_ID")
missing = [name for name in names if not os.getenv(name)]
if missing:
raise ValueError("Variables d’environnement manquantes : " + ",
".join(missing))
return (os.environ["ARKINDEX_TOKEN"], os.environ["ARKINDEX_URL"].rstrip("/"),
os.environ["ARKINDEX_WORKER_RUN_ID"])
def preparer_client() -> tuple[Any, str]:
try:
from arkindex import ArkindexClient
except ImportError as exc:
raise RuntimeError("Module manquant : installer arkindex-client") from exc

token, url, worker_run_id = charger_configuration()
return ArkindexClient(token, base_url=url), worker_run_id
def indexer_pages(client: Any, corpus: str, page_type: str | None) -> dict[str,
list[str]]:
params: dict[str, Any] = {"corpus": corpus}
if page_type:
params["type"] = page_type
result: dict[str, list[str]] = {}
for element in client.paginate("ListElements", **params):
name, element_id = element.get("name"), element.get("id")
if name and element_id:
result.setdefault(Path(str(name)).name, []).append(element_id)
return result
def ajouter_erreur(errors: list[dict[str, object]], line: int, name: str,
kind: str, message: str, column: str = "") -> None:
errors.append({"ligne_excel": line, "colonne": column, "name": name,

"type_erreur": kind, "erreur": message})

def main() -> int:
parser = argparse.ArgumentParser(description="Import de métadonnées par nom de
page Arkindex")
parser.add_argument("--file", required=True, help="Fichier CSV à importer")
parser.add_argument("--corpus", required=True, help="UUID du corpus Arkindex")
parser.add_argument("--page-type", default="page", help="Type Arkindex (défaut:
page)")
parser.add_argument("--name-column", default="image", help="Colonne du nom de
page")
parser.add_argument("--limit", type=int, help="Nombre maximal de lignes")
parser.add_argument("--dry-run", action="store_true", help="N’effectue aucune
écriture")
parser.add_argument("--rapport",
default="rapport_erreurs_import_pages_arkindex.xlsx")
args = parser.parse_args()
errors: list[dict[str, object]] = []
try:
df = lire_fichier(args.file)
if args.name_column != NAME_COLUMN:
if args.name_column not in df.columns:
raise ValueError(f"Colonne absente : {args.name_column}")
df = df.rename(columns={args.name_column: NAME_COLUMN})
mapping = preparer_mapping(df)
if args.limit is not None:
if args.limit < 1:
raise ValueError("--limit doit être supérieur ou égal à 1")
df = df.head(args.limit).copy()
client = worker_run_id = None
pages: dict[str, list[str]] = {}
if not args.dry_run:
client, worker_run_id = preparer_client()
pages = indexer_pages(client, args.corpus, args.page_type or None)
print(f"Pages indexées : {sum(len(ids) for ids in pages.values())}")
counts = {"lignes": 0, "pages_importees": 0, "pages_simulees": 0,

"pages_introuvables": 0, "noms_ambigus": 0,
"pages_sans_metadata": 0, "metadonnees": 0}

seen: set[str] = set()
for index, row in df.iterrows():
line = int(index) + 2
counts["lignes"] += 1
try:
name = normaliser_nom(row[NAME_COLUMN], line)
except ValueError as exc:

ajouter_erreur(errors, line, "", "nom invalide", str(exc),

NAME_COLUMN)

continue
if name in seen:
ajouter_erreur(errors, line, name, "nom dupliqué",

"Nom déjà traité ; ligne ignorée", NAME_COLUMN)

continue
seen.add(name)
metadata = []
for column, logical in mapping.items():
value = normaliser_valeur(row[column])
if value is not None:
metadata.append({"name": logical, "type":

METADATA_TYPES[logical],

"value": value})

if not metadata:
counts["pages_sans_metadata"] += 1
continue
print(f"\n[Ligne {line}] {name} : {len(metadata)} métadonnée(s)")
if args.dry_run:
for item in metadata:
print(f" {item['name']} ({item['type']}) = {item['value']!r}")
counts["pages_simulees"] += 1
counts["metadonnees"] += len(metadata)
continue
matches = pages.get(name, [])
if not matches:
counts["pages_introuvables"] += 1
ajouter_erreur(errors, line, name, "page introuvable",

"Aucun élément de ce nom dans le corpus", NAME_COLUMN)

continue
if len(matches) > 1:
counts["noms_ambigus"] += 1
ajouter_erreur(errors, line, name, "nom ambigu",

f"{len(matches)} pages portent ce nom ; aucune

écriture effectuée",

NAME_COLUMN)

continue
try:
client.request("CreateMetaDataBulk", id=matches[0],

body={"worker_run_id": worker_run_id, "metadata_list":

metadata})

except Exception as exc:
ajouter_erreur(errors, line, name, "erreur API",
f"{type(exc).__name__}: {exc}")

continue
counts["pages_importees"] += 1
counts["metadonnees"] += len(metadata)
print(f" IMPORT RÉUSSI : UUID {matches[0]}")
print("\nBILAN", "(SIMULATION)" if args.dry_run else "(IMPORT RÉEL)")
for key, value in counts.items():
print(f" {key}: {value}")
if errors:
report = Path(args.rapport).expanduser()
pd.DataFrame(errors, columns=ERROR_COLUMNS).to_excel(report, index=False)
print(f"Rapport d’erreurs : {report.resolve()}")
return 1 if errors else 0
except Exception as exc:
print(f"ERREUR FATALE : {type(exc).__name__}: {exc}", file=sys.stderr)
return 1
if __name__ == "__main__":
sys.exit(main())