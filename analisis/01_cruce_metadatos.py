"""Paso 1. Cruza candidatos codificados con metadatos de ParlaMint-ES (orador, grupo, condición) y cuenta referentes migratorios.
Uso: python3 analisis/01_cruce_metadatos.py (requiere ParlaMint-ES.txt en ~/parlamint).
El orador se sustituye por un seudónimo estable (hash); no se guarda ningún nombre.
"""
import csv, gzip, os, re, sys, glob, collections, json
import os
BASE_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA_V5 = os.path.join(BASE_REPO, "analisis", "resultados")
os.makedirs(SALIDA_V5, exist_ok=True)
REPO = BASE_REPO
OUT = SALIDA_V5
import hashlib
SEUD = lambda x: ("o" + hashlib.sha1(x.encode("utf-8")).hexdigest()[:8]) if x and x != "-" else x
PM = os.path.expanduser("~/parlamint/ParlaMint-ES.txt")
A = os.path.join(REPO, "analisis", "datos")

sub = list(csv.DictReader(gzip.open(os.path.join(A, "subcorpus_M.tsv.gz"), "rt", encoding="utf-8"), delimiter="\t"))
ids = {r["id"] for r in sub}
cand = list(csv.DictReader(open(os.path.join(A, "candidatos.tsv"), encoding="utf-8"), delimiter="\t"))
codes = {}
for f in ("codigos_manual.txt", "codigos_control.txt"):
    for line in open(os.path.join(A, f), encoding="utf-8"):
        k, v = line.split()
        codes[k] = v
first = {}
for f in ("codigos_primera_pasada.txt", "codigos_control_primera_pasada.txt"):
    for line in open(os.path.join(A, f), encoding="utf-8"):
        k, v = line.split()
        first[k] = v
coded = {r["cand_id"]: r for r in csv.DictReader(open(os.path.join(A, "candidatos_codificados.tsv"), encoding="utf-8"), delimiter="\t")}

sessions = {i.rsplit(".", 1)[0] for i in ids}
meta, text = {}, {}
REF = re.compile(r"\b(inmigrant\w*|migrant\w*|refugiad\w*|solicitantes? de asilo|pateras?|cayucos?|emigrant\w*|asilad\w*|desplazad\w*|menores no acompañados|menas?)\b", re.I)
for s in sessions:
    y = s.split("_")[1][:4]
    mf = os.path.join(PM, y, s + "-meta.tsv")
    for r in csv.DictReader(open(mf, encoding="utf-8"), delimiter="\t"):
        if r["ID"] in ids:
            meta[r["ID"]] = r
    for line in open(os.path.join(PM, y, s + ".txt"), encoding="utf-8"):
        k, _, t = line.rstrip("\n").partition("\t")
        if k in ids:
            text[k] = t

rows = []
for r in sub:
    m = meta.get(r["id"], {})
    t = text.get(r["id"], "")
    rows.append(dict(r, speaker=SEUD(m.get("Speaker_ID", "")), party=m.get("Speaker_party", ""), party_name=m.get("Speaker_party_name", ""),
                     status=m.get("Party_status", ""), role=m.get("Speaker_role", ""), minister=m.get("Speaker_minister", ""),
                     gender=m.get("Speaker_gender", ""), session=r["id"].rsplit(".", 1)[0],
                     n_ref=len(REF.findall(t)), ucrania=int(bool(re.search(r"Ucrania|ucranian", t)))))
with open(os.path.join(OUT, "subcorpus_meta.tsv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), delimiter="\t"); w.writeheader(); w.writerows(rows)
byid = {r["id"]: r for r in rows}
crow = []
for c in cand:
    m = byid[c["id"]]
    crow.append(dict(c, codigo=codes.get(c["cand_id"], ""), primera=first.get(c["cand_id"], ""),
                     estrato=coded.get(c["cand_id"], {}).get("estrato", ""),
                     speaker=m["speaker"], party=m["party"], status=m["status"], session=m["session"], ucrania=m["ucrania"]))
with open(os.path.join(OUT, "candidatos_meta.tsv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(crow[0].keys()), delimiter="\t"); w.writeheader(); w.writerows(crow)
print(len(rows), "interv;", sum(1 for r in rows if r["speaker"]), "con orador;", len(crow), "candidatos")
print(collections.Counter(r["party"] for r in rows).most_common(20))
print(collections.Counter(r["status"] for r in rows))
