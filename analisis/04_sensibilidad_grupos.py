"""Paso 4. Sensibilidades, hospitalidad por grupo, función de las menciones y remuestreo por oradores.
Uso: python3 analisis/04_sensibilidad_grupos.py (tras los pasos 1-3; requiere ParlaMint-ES.txt en ~/parlamint).
"""
import csv, sys, math, random, collections, re, os
import numpy as np
from scipy import stats
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "analisis", "resultados")
sub = list(csv.DictReader(open(f"{OUT}/subcorpus_meta.tsv", encoding="utf-8"), delimiter="\t"))
cand = list(csv.DictReader(open(f"{OUT}/candidatos_meta.tsv", encoding="utf-8"), delimiter="\t"))
for r in sub: r["palabras"] = int(r["palabras"]); r["per"] = "A" if int(r["anio"]) <= 2019 else "B"
for c in cand: c["per"] = "A" if int(c["anio"]) <= 2019 else "B"
iv = {r["id"]: r for r in sub}
LOG = open(f"{OUT}/resultados_sensibilidad.txt", "w", encoding="utf-8"); pr = lambda *a: print(*a, file=LOG)
def G2(a, b, wa, wb):
    e1 = wa*(a+b)/(wa+wb); e2 = wb*(a+b)/(wa+wb)
    g = 2*sum(x*math.log(x/e) for x, e in ((a, e1), (b, e2)) if x > 0); return g, stats.chi2.sf(g, 1)
def RR(a, b, wa, wb):
    if not a or not b: return (float("nan"),)*3
    rr = (b/wb)/(a/wa); se = math.sqrt(1/a+1/b); return rr, rr*math.exp(-1.96*se), rr*math.exp(1.96*se)
def W(f=lambda r: True, per=None): return sum(r["palabras"] for r in sub if f(r) and (per is None or r["per"] == per))
def contrast(lab, cs, f=lambda r: True, grp=("A", "B"), key="per"):
    a = sum(1 for c in cs if c[key] == grp[0] and f(iv[c["id"]])); b = sum(1 for c in cs if c[key] == grp[1] and f(iv[c["id"]]))
    if key == "per": wa, wb = W(f, "A"), W(f, "B")
    else: wa = W(lambda r: f(r) and r[key] == grp[0]); wb = W(lambda r: f(r) and r[key] == grp[1])
    g, p = G2(a, b, wa, wb); rr = RR(a, b, wa, wb)
    pr(f"{lab:60s} {grp[0]}={a} ({1e5*a/wa:.1f}) {grp[1]}={b} ({1e5*b/wb:.1f}) RT={rr[0]:.2f} [{rr[1]:.2f}-{rr[2]:.2f}] G2={g:.1f} p={p:.3g}")
U = lambda e: [c for c in cand if c["codigo"] == "U" and c["estrato"] == e]
AM, GE = U("marcada"), U("convencional")
H = [c for c in cand if c["codigo"] == "H"]; I = [c for c in cand if c["codigo"] == "I"]
pr("== Sensibilidad: presión en amenaza")
pres = [c for c in GE if c["lema"] == "presión"]
contrast("Amenaza + presión", AM + pres)
contrast("Gestión sin presión", [c for c in GE if c["lema"] != "presión"])
pr("== Gestión sin mercancía vs amenaza (todo el periodo)")
gm = [c for c in GE if c["dominio"] != "mercancia"]
pr(" gestión sin mercancía", len(gm), round(1e5*len(gm)/W(), 1), "amenaza", len(AM), round(1e5*len(AM)/W(), 1), "cociente", round(len(gm)/len(AM), 2))
contrast("Gestión sin mercancía", gm)
pr("== Formas marginales en amenaza:", collections.Counter(c["lema"] for c in AM if c["lema"] in ("mano de obra barata", "goteo", "contingente")))
pr("== Canarias sin Vox (amenaza)")
nv = [c for c in AM if c["party"] != "Vox"]
for per in (None, "A", "B"):
    f = (lambda r, per=per: r["party"] != "Vox" and (per is None or r["per"] == per))
    contrast(f"Canarias vs resto sin Vox, periodo={per or 'todo'}", [c for c in nv if per is None or c["per"] == per], f, ("no", "si"), "canarias")
pr("== Hospitalidad Canarias por periodo")
for per in ("A", "B"):
    contrast(f"H Canarias vs resto {per}", [c for c in H if c["per"] == per], lambda r, per=per: r["per"] == per, ("no", "si"), "canarias")
pr("== Hospitalidad por condición Gobierno/oposición")
for st in ("Coalition", "Opposition"):
    contrast(f"H {st}", [c for c in H if c["status"] == st], lambda r, st=st: r["status"] == st)
pr("== Hospitalidad sin intervenciones sobre reubicación/reasentamiento/cuotas")
PM = os.path.expanduser("~/parlamint/ParlaMint-ES.txt"); text = {}
for s in sorted({r["session"] for r in sub}):
    for line in open(os.path.join(PM, s.split("_")[1][:4], s + ".txt"), encoding="utf-8"):
        k, _, t = line.rstrip("\n").partition("\t")
        if k in iv: text[k] = t
REU = re.compile(r"reubica|reasenta|\bcuotas?\b|\bcupos?\b", re.I)
nore = lambda r: not REU.search(text.get(r["id"], ""))
pr(" intervenciones con reubicación:", sum(1 for r in sub if not nore(r)), "palabras", W(lambda r: not nore(r)))
contrast("H sin reubicación", H, nore)
contrast("H sin reubicación ni Ucrania", H, lambda r: nore(r) and "Ucrania" not in text.get(r["id"], ""))
pr("== Hospitalidad por grupo (todos con palabras en ambos periodos)")
pw = collections.defaultdict(collections.Counter); ph = collections.defaultdict(collections.Counter)
for r in sub: pw[r["party"]][r["per"]] += r["palabras"]
for c in H: ph[c["party"]][c["per"]] += 1
for p in sorted(pw, key=lambda p: -sum(pw[p].values())):
    if pw[p]["A"] > 5000 and pw[p]["B"] > 5000:
        pr(f"  {p:12s} A={ph[p]['A']:3d} ({1e5*ph[p]['A']/pw[p]['A']:6.1f}) B={ph[p]['B']:3d} ({1e5*ph[p]['B']/pw[p]['B']:6.1f}) palabras={pw[p]['A']}/{pw[p]['B']}")
pr("== Menciones 2020-2023 por grupo y función")
fun = {}
FUN = {r["cand_id"]: r["funcion"] for r in csv.DictReader(open(f"{OUT}/funciones_mencion.tsv", encoding="utf-8"), delimiter="\t")}
M = [c for c in cand if c["codigo"] == "M"]
for c in M: c["fun"] = FUN[c["cand_id"]]
pr("  orden comprobado:", M[0]["cand_id"], M[94]["cand_id"])
pr("  B por grupo:", collections.Counter(c["party"] for c in M if c["per"] == "B").most_common())
pr("  B rechazo por grupo:", collections.Counter(c["party"] for c in M if c["per"] == "B" and c["fun"] == "R").most_common())
pr("  funciones por periodo:", collections.Counter((c["per"], c["fun"]) for c in M))
pr("  amenaza B no Vox por grupo:", collections.Counter(c["party"] for c in AM if c["per"] == "B" and c["party"] != "Vox").most_common())
pr("  amenaza B no Vox léxico ataque:", sum(1 for c in AM if c["per"] == "B" and c["party"] != "Vox" and c["lema"] in ("ataque", "asalto", "asaltar")))
pr("== Bootstrap por oradores (RT amenaza)")
rnd = random.Random(2027)
spk = sorted({r["speaker"] for r in sub}); cnt = collections.Counter((c["speaker"], c["per"]) for c in AM)
ws = collections.Counter((r["speaker"], r["per"]) for r in sub for _ in [0]);
ws = collections.Counter()
for r in sub: ws[(r["speaker"], r["per"])] += r["palabras"]
out = []
for _ in range(2000):
    s = [rnd.choice(spk) for _ in spk]
    na = sum(cnt[(x, "A")] for x in s); nb = sum(cnt[(x, "B")] for x in s); wa = sum(ws[(x, "A")] for x in s); wb = sum(ws[(x, "B")] for x in s)
    if na and wa and wb: out.append((nb/wb)/(na/wa))
pr("  IC:", np.round(np.percentile(out, [2.5, 50, 97.5]), 2))
pr("== Cambios de código: primera pasada vs definitivo")
ch = [(c["cand_id"], c["primera"], c["codigo"]) for c in cand if c["dominio"] != "control" and c["primera"] != c["codigo"]]
# Solo los siete dominios: el código L también existe en la categoría de control, cuya revisión se documenta aparte.
doc = {l.split("\t")[0] for l in open(f"{REPO}/analisis/datos/cambios_revision.tsv", encoding="utf-8")}
pr("  diferencias:", len(ch), "documentadas en cambios_revision.tsv:", len(doc) - 1, "no documentadas:", [x for x in ch if x[0] not in doc])
pr("== Absolutos por año (amenaza, gestión, H)")
for y in sorted({r["anio"] for r in sub}):
    pr(f"  {y}: amenaza={sum(1 for c in AM if c['anio']==y)} gestión={sum(1 for c in GE if c['anio']==y)} H={sum(1 for c in H if c['anio']==y)}")
pr("== Referentes: sin las intervenciones que solo entran en el subcorpus por extranjero/irregular")
EST = re.compile(r"\b(inmigra\w*|migra(?:nte|ntes|ción|ciones|torio|toria|torios|torias)|emigra\w*|refugiad\w*|asilo|solicitantes? de (?:asilo|protección)|pateras?|cayucos?|menores no acompañados|menas?)\b", re.I)
est = lambda r: r["tema_cap"] == "immig" or len(EST.findall(text.get(r["id"], ""))) >= 3
pr(" intervenciones que salen:", sum(1 for r in sub if not est(r)))
contrast("Amenaza, referentes estrictos", AM, est); contrast("Gestión, referentes estrictos", GE, est)
contrast("Menciones, referentes estrictos", M, est); contrast("H, referentes estrictos", H, est)
LOG.close(); print(open(f"{OUT}/resultados_sensibilidad.txt", encoding="utf-8").read())
