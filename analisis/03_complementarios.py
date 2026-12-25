"""Paso 3. Análisis complementarios: léxico de ataque por grupo, invasión usada/mencionada por grupo, repertorio canario, exhaustividad."""
import csv, sys, re, os, glob, collections, random, gzip
import os
BASE_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA_V5 = os.path.join(BASE_REPO, "analisis", "resultados")
os.makedirs(SALIDA_V5, exist_ok=True)
OUT = SALIDA_V5; REPO = BASE_REPO
PM = os.path.expanduser("~/parlamint/ParlaMint-ES.txt")
sub = list(csv.DictReader(open(f"{OUT}/subcorpus_meta.tsv", encoding="utf-8"), delimiter="\t"))
cand = list(csv.DictReader(open(f"{OUT}/candidatos_meta.tsv", encoding="utf-8"), delimiter="\t"))
iv = {r["id"]: r for r in sub}
def codigos_previos(fichero):
    """Conserva los códigos ya asignados a la muestra al regenerarla."""
    p = f"{OUT}/{fichero}"
    if not os.path.exists(p): return {}
    return {(r["id"], r["forma"], r["contexto"]): r["codigo"] for r in csv.DictReader(open(p, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)}
LOG = open(f"{OUT}/resultados_complementarios.txt", "w", encoding="utf-8")
pr = lambda *a: print(*a, file=LOG)
C = collections.Counter
ATQ = ("ataque", "asalto", "asaltar")
mk = [c for c in cand if c["codigo"] == "U" and c["estrato"] == "marcada"]
pr("== Léxico de ataque (U) por año, grupo y condición")
a = [c for c in mk if c["lema"] in ATQ]
pr(" por año", sorted(C(c["anio"] for c in a).items()))
pr(" 2022 por grupo", C(c["party"] for c in a if c["anio"] == "2022").most_common())
pr(" 2022 por condición", C(c["status"] for c in a if c["anio"] == "2022").most_common())
pr(" oradores distintos (2022)", len({c["speaker"] for c in a if c["anio"] == "2022"}))
pr("== Marcada B sin léxico de ataque, por grupo", C(c["party"] for c in mk if c["anio"] >= "2020" and c["lema"] not in ATQ).most_common())
pr("== invasión: U por grupo", C(c["party"] for c in cand if c["lema"] == "invasión" and c["codigo"] == "U").most_common())
pr("== invasión: M por grupo", C(c["party"] for c in cand if c["lema"] in ("invasión", "invadir", "invasor") and c["codigo"] == "M").most_common())
pr("== Marcada por lema y grupo (B)")
for lem, n in C(c["lema"] for c in mk if c["anio"] >= "2020").most_common():
    pr("  ", lem, n, C(c["party"] for c in mk if c["anio"] >= "2020" and c["lema"] == lem).most_common(4))
pr("== Menciones B por grupo", C(c["party"] for c in cand if c["codigo"] == "M" and c["anio"] >= "2020").most_common())

# textos del subcorpus
text = {}
for s in sorted({r["session"] for r in sub}):
    y = s.split("_")[1][:4]
    for line in open(os.path.join(PM, y, s + ".txt"), encoding="utf-8"):
        k, _, t = line.rstrip("\n").partition("\t")
        if k in iv: text[k] = t
pr("\n== Repertorio canario (formas leídas, ahora contadas): apariciones por subconjunto y grupo")
REP = {"cárcel": r"\bc[áa]rcel(?:es)?\b", "polvorín": r"\bpolvor[íi]n\b", "volcán": r"\bvolc[áa]n\b", "frontera sur": r"\bfrontera sur\b", "ratonera": r"\bratonera\b", "drama humano": r"\bdrama humano\b"}
for lab, rx in REP.items():
    cnt = C(); grp = C()
    for k, t in sorted(text.items()):
        n = len(re.findall(rx, t, re.I))
        if n:
            cnt[iv[k]["canarias"]] += n; grp[iv[k]["party"]] += n
    pr(f"  {lab:13s} Canarias={cnt['si']} resto={cnt['no']}  grupos={sorted(grp.items(), key=lambda x: (-x[1], x[0]))[:6]}")
pr("  Contextos de «cárcel» en el subconjunto canario:")
for k, t in sorted(text.items()):
    if iv[k]["canarias"] == "si":
        for m in re.finditer(r"\bc[áa]rcel(?:es)?\b", t, re.I):
            pr(f"   {iv[k]['fecha']} {iv[k]['party']:12s} …{t[max(0,m.start()-110):m.end()+70]}…")
pr("\n== Grupos que intervienen en el subconjunto canario (intervenciones)")
pr("  ", C(r["party"] for r in sub if r["canarias"] == "si").most_common(12))
for k, t in sorted(text.items()):
    if "hacinados como ganado" in t: pr("  «hacinados como ganado»:", iv[k]["fecha"], iv[k]["party"])
    if "De qué invasión" in t: pr("  «¿De qué invasión?»:", iv[k]["fecha"], iv[k]["party"])

# Exhaustividad: (a) formas del inventario fuera de la ventana dentro del subcorpus
inv = [l.rstrip("\n").split("\t") for l in open(f"{REPO}/analisis/inventario_lexico.tsv", encoding="utf-8")][1:]
MARK_RX = [(d, p) for d, p, *_ in inv if d != "control"]
REF = re.compile(r"\b(inmigrant\w*|migrant\w*|refugiad\w*|solicitantes? de asilo|pateras?|cayucos?)\b", re.I)
cand_keys = C((c["id"], c["forma"].lower()) for c in cand)
outside = []
for k, t in sorted(text.items()):
    for d, p in MARK_RX:
        for m in re.finditer(r"\b(?:" + p + r")\b", t, re.I):
            key = (k, m.group(0).lower())
            if cand_keys[key] > 0:
                cand_keys[key] -= 1; continue
            outside.append((d, m.group(0), k, t[max(0, m.start()-200):m.end()+200]))
pr(f"\n== Exhaustividad (a): apariciones del inventario en el subcorpus no recogidas como candidatas: {len(outside)}")
pr("  por dominio:", C(o[0] for o in outside).most_common())
rnd = random.Random(2027)
smp = rnd.sample(outside, min(60, len(outside)))
PREV = codigos_previos("muestra_exhaustividad_a.tsv")
with open(f"{OUT}/muestra_exhaustividad_a.tsv", "w", encoding="utf-8") as fh:
    fh.write("n\tdominio\tforma\tid\tcontexto\tcodigo\n")
    for i, (d, f, k, ctx) in enumerate(smp):
        fh.write(f"{i}\t{d}\t{f}\t{k}\t{ctx.replace(chr(9),' ')}\t{PREV.get((k, f, ctx.replace(chr(9),' ')), '')}\n")
# (b) fuera del subcorpus: formas marcadas a <=15 palabras de un referente en intervenciones no incluidas
MK = re.compile(r"\b(avalanchas?|oleadas?|invasi(?:ón|ones)|invad\w+|invasor\w*|asaltos?|asalt(?:ar|an|aron|ando|aba|aban|en)|ataques?|manadas?|hordas?|aluvi(?:ón|ones)|riadas?)\b", re.I)
hits = []; nint = 0
for y in sorted(os.listdir(PM)):
    if not y.isdigit(): continue
    for mf in glob.glob(os.path.join(PM, y, "*-meta.tsv")):
        role = {r["ID"]: r["Speaker_role"] for r in csv.DictReader(open(mf, encoding="utf-8"), delimiter="\t")}
        for line in open(mf.replace("-meta.tsv", ".txt"), encoding="utf-8"):
            k, _, t = line.rstrip("\n").partition("\t")
            if k in iv or role.get(k) == "Presidencia" or role.get(k) == "Chair": continue
            nint += 1
            toks = None
            for m in MK.finditer(t):
                win = t[max(0, m.start()-120):m.end()+120]
                if REF.search(win) and not re.search(r"Ucrania|rusa|Irak|Kuwait", win):
                    hits.append((y, m.group(0), k, t[max(0, m.start()-200):m.end()+200]))
pr(f"\n== Exhaustividad (b): intervenciones fuera del subcorpus examinadas: {nint}; formas marcadas junto a un referente: {len(hits)}")
pr("  por año:", sorted(C(h[0] for h in hits).items()))
smp = rnd.sample(hits, min(60, len(hits)))
PREV = codigos_previos("muestra_exhaustividad_b.tsv")
with open(f"{OUT}/muestra_exhaustividad_b.tsv", "w", encoding="utf-8") as fh:
    fh.write("n\taño\tforma\tid\tcontexto\tcodigo\n")
    for i, (y, f, k, ctx) in enumerate(smp):
        fh.write(f"{i}\t{y}\t{f}\t{k}\t{ctx.replace(chr(9),' ')}\t{PREV.get((k, f, ctx.replace(chr(9),' ')), '')}\n")
with open(f"{OUT}/fuera_subcorpus_todos.tsv", "w", encoding="utf-8") as fh:
    for y, f, k, ctx in hits: fh.write(f"{y}\t{f}\t{k}\t{ctx.replace(chr(9),' ')}\n")
LOG.close()
print(open(f"{OUT}/resultados_complementarios.txt", encoding="utf-8").read())
