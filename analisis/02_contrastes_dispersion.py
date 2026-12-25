"""Paso 2. Contrastes entre periodos, dispersión, sensibilidad, pruebas, agenda, hospitalidad, fiabilidad."""
import csv, sys, os, math, random, collections, openpyxl
import numpy as np
from scipy import stats
import os
BASE_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA_V5 = os.path.join(BASE_REPO, "analisis", "resultados")
os.makedirs(SALIDA_V5, exist_ok=True)
OUT = SALIDA_V5; REPO = BASE_REPO
sub = list(csv.DictReader(open(f"{OUT}/subcorpus_meta.tsv", encoding="utf-8"), delimiter="\t"))
cand = list(csv.DictReader(open(f"{OUT}/candidatos_meta.tsv", encoding="utf-8"), delimiter="\t"))
for r in sub: r["palabras"] = int(r["palabras"]); r["n_ref"] = int(r["n_ref"]); r["ucrania"] = int(r["ucrania"])
P = lambda y: "A" if int(y) <= 2019 else "B"
for r in sub: r["per"] = P(r["anio"])
for c in cand: c["per"] = P(c["anio"])
W = collections.Counter();
for r in sub: W[r["per"]] += r["palabras"]
iv = {r["id"]: r for r in sub}
pr = lambda *a: print(*a, file=LOG)
LOG = open(f"{OUT}/resultados_contrastes.txt", "w", encoding="utf-8")

def rate(n, w): return 1e5 * n / w
def G2(a, b, wa, wb):
    e1 = wa * (a + b) / (wa + wb); e2 = wb * (a + b) / (wa + wb)
    g = 2 * sum(x * math.log(x / e) for x, e in ((a, e1), (b, e2)) if x > 0)
    return g, stats.chi2.sf(g, 1)
def RR(a, b, wa, wb):
    rr = (b / wb) / (a / wa); se = math.sqrt(1 / a + 1 / b)
    return rr, rr * math.exp(-1.96 * se), rr * math.exp(1.96 * se)

def sel(code=None, estrato=None, dominio=None, excl_lemmas=(), excl_sessions=(), excl_party=None, canarias=None, filt=None):
    out = []
    for c in cand:
        if code and c["codigo"] not in code: continue
        if estrato and c["estrato"] != estrato: continue
        if dominio and c["dominio"] not in dominio: continue
        if c["lema"] in excl_lemmas or c["session"] in excl_sessions: continue
        if excl_party and c["party"] == excl_party: continue
        if canarias is not None and c["canarias"] != canarias: continue
        if filt and not filt(iv[c["id"]]): continue
        out.append(c)
    return out
def words(per=None, excl_sessions=(), excl_party=None, canarias=None, filt=None):
    s = 0
    for r in sub:
        if per and r["per"] != per: continue
        if r["session"] in excl_sessions: continue
        if excl_party and r["party"] == excl_party: continue
        if canarias is not None and r["canarias"] != canarias: continue
        if filt and not filt(r): continue
        s += r["palabras"]
    return s

def contrast(label, cs, **wk):
    a = sum(1 for c in cs if c["per"] == "A"); b = sum(1 for c in cs if c["per"] == "B")
    wa = words("A", **wk); wb = words("B", **wk)
    g, p = G2(a, b, wa, wb); rr = RR(a, b, wa, wb) if a and b else (float("nan"),) * 3
    pr(f"{label:55s} A={a:4d} ({rate(a,wa):5.1f})  B={b:4d} ({rate(b,wb):5.1f})  RR={rr[0]:.2f} [{rr[1]:.2f}-{rr[2]:.2f}]  G2={g:6.1f} p={p:.2g}")
    return dict(label=label, a=a, b=b, ra=rate(a, wa), rb=rate(b, wb), rr=rr, g=g, p=p)

MARK = lambda **k: sel(code={"U"}, estrato="marcada", **k)
CONV = lambda **k: sel(code={"U"}, estrato="convencional", **k)
MENT = lambda **k: sel(code={"M"}, **k)
HOSP = lambda **k: sel(code={"H"}, **k)

pr("== 1. Comprobación de base")
pr("palabras", dict(W), "marcada", len(MARK()), "convencional", len(CONV()), "menciones", len(MENT()), "H", len(HOSP()))

pr("\n== 2. Contrastes entre periodos (2015-2019 = A; 2020-2023 = B), G2 log-likelihood, RR con IC 95 %")
tests = []
tests.append(contrast("Metáfora marcada", MARK()))
tests.append(contrast("Metáfora convencional", CONV()))
tests.append(contrast("Menciones (M)", MENT()))
tests.append(contrast("Hospitalidad asumida (H)", HOSP()))
ps = sorted(enumerate(t["p"] for t in tests), key=lambda x: x[1]); m = len(ps)
holm = {}
for k, (i, p) in enumerate(ps):
    holm[i] = min(1, max([(m - j) * ps[j][1] for j in range(k + 1)]))
pr("Holm:", {tests[i]["label"]: round(v, 4) for i, v in holm.items()})

pr("\n== 3. Bootstrap por sesiones (2000 réplicas) del cociente de tasas B/A")
sessA = sorted({r["session"] for r in sub if r["per"] == "A"}); sessB = sorted({r["session"] for r in sub if r["per"] == "B"})
def boot(cs, nrep=2000, seed=2027):
    rnd = random.Random(seed)
    cnt = collections.Counter(c["session"] for c in cs); ws = collections.Counter()
    for r in sub: ws[r["session"]] += r["palabras"]
    out = []
    for _ in range(nrep):
        sa = [rnd.choice(sessA) for _ in sessA]; sb = [rnd.choice(sessB) for _ in sessB]
        na = sum(cnt[s] for s in sa); nb = sum(cnt[s] for s in sb)
        wa = sum(ws[s] for s in sa); wb = sum(ws[s] for s in sb)
        if na == 0: continue
        out.append((nb / wb) / (na / wa))
    return np.percentile(out, [2.5, 50, 97.5])
for lab, cs in [("Marcada", MARK()), ("Convencional", CONV()), ("Menciones", MENT()), ("Hospitalidad H", HOSP())]:
    pr(f"{lab:15s} IC bootstrap del RR: {np.round(boot(cs), 2)}")

pr("\n== 4. Dispersión de la metáfora marcada (usos U) por periodo")
for per in "AB":
    cs = [c for c in MARK() if c["per"] == per]
    sp = collections.Counter(c["speaker"] for c in cs); se = collections.Counter(c["session"] for c in cs)
    top5 = sum(v for _, v in sp.most_common(5))
    pr(f"Periodo {per}: usos={len(cs)} oradores={len(sp)} sesiones={len(se)} top5 oradores={top5} ({100*top5/len(cs):.0f} %) top2 sesiones={sum(v for _,v in se.most_common(2))} máx/orador={sp.most_common(1)[0][1]}")
for lab, f in [("Convencional", CONV), ("Menciones", MENT)]:
    for per in "AB":
        cs = [c for c in f() if c["per"] == per]; sp = collections.Counter(c["speaker"] for c in cs)
        pr(f"  {lab} {per}: usos={len(cs)} oradores={len(sp)} top5={sum(v for _,v in sp.most_common(5))}")

pr("\n== 5. Por grupo parlamentario (usos marcados, menciones y palabras; tasa por 100 000)")
parties = collections.Counter(r["party"] for r in sub)
pw = collections.defaultdict(lambda: collections.Counter())
for r in sub: pw[r["party"]][r["per"]] += r["palabras"]
for lab, f in [("Marcada U", MARK), ("Menciones M", MENT), ("Convencional U", CONV), ("Hospitalidad H", HOSP)]:
    pr(f"-- {lab}")
    cnt = collections.defaultdict(collections.Counter)
    for c in f(): cnt[c["party"]][c["per"]] += 1
    tot = {per: sum(cnt[p][per] for p in cnt) for per in "AB"}
    for p, _ in parties.most_common():
        if sum(cnt[p].values()) == 0: continue
        pr(f"   {p:14s} A={cnt[p]['A']:3d} ({rate(cnt[p]['A'], pw[p]['A']) if pw[p]['A'] else 0:5.1f})  B={cnt[p]['B']:3d} ({rate(cnt[p]['B'], pw[p]['B']) if pw[p]['B'] else 0:5.1f})  cuota B={100*cnt[p]['B']/max(1,tot['B']):4.0f} %  palabras A/B={pw[p]['A']}/{pw[p]['B']}")
pr("-- Condición (Gobierno/coalición vs. oposición), metáfora marcada")
for st in ("Coalition", "Opposition"):
    for per in "AB":
        n = sum(1 for c in MARK() if c["status"] == st and c["per"] == per)
        w = words(per, filt=lambda r, st=st: r["status"] == st)
        pr(f"   {st:10s} {per} n={n} tasa={rate(n,w):.1f}")

pr("\n== 6. Sensibilidad de la metáfora marcada")
ATQ = ("ataque", "asalto", "asaltar")
top2 = [s for s, _ in collections.Counter(c["session"] for c in MARK() if c["anio"] == "2022").most_common(2)]
pr("dos sesiones de 2022 con más usos:", top2)
contrast("Marcada sin léxico ataque/asalto/asaltar", MARK(excl_lemmas=ATQ))
contrast("Marcada sin las dos sesiones de 2022", MARK(excl_sessions=top2), excl_sessions=top2)
for p in ("Vox", "PP", "PSOE", "UP", "Cs"):
    contrast(f"Marcada sin {p} (usos y palabras)", MARK(excl_party=p), excl_party=p)
contrast("Marcada sin Vox ni léxico ataque", MARK(excl_party="Vox", excl_lemmas=ATQ), excl_party="Vox")
contrast("Marcada solo intervenciones etiquetadas 'immig'", MARK(filt=lambda r: r["tema_cap"] == "immig"), filt=lambda r: r["tema_cap"] == "immig")
contrast("Marcada intervenciones no 'immig'", MARK(filt=lambda r: r["tema_cap"] != "immig"), filt=lambda r: r["tema_cap"] != "immig")
pr("Anual sin léxico de ataque:", {y: round(rate(sum(1 for c in MARK(excl_lemmas=ATQ) if c['anio']==y), sum(r['palabras'] for r in sub if r['anio']==y)),1) for y in sorted({r['anio'] for r in sub})})

pr("\n== 7. Canarias frente al resto")
for lab, f in [("Marcada", MARK), ("Convencional", CONV), ("Menciones", MENT), ("Hospitalidad H", HOSP)]:
    for per in (None, "A", "B"):
        a = sum(1 for c in f(canarias="no") if per is None or c["per"] == per)
        b = sum(1 for c in f(canarias="si") if per is None or c["per"] == per)
        wa = words(per, canarias="no"); wb = words(per, canarias="si")
        g, p = G2(a, b, wa, wb); rr = RR(a, b, wa, wb) if a and b else (float("nan"),)*3
        pr(f"  {lab:14s} {per or 'todo'}: resto={a} ({rate(a,wa):.1f}) Canarias={b} ({rate(b,wb):.1f}) RR={rr[0]:.2f} [{rr[1]:.2f}-{rr[2]:.2f}] G2={g:.1f} p={p:.2g}")
cs = MARK(canarias="si"); pr("  Marcada en Canarias por grupo:", collections.Counter(c["party"] for c in cs).most_common())
pr("  Oradores distintos (marcada, Canarias):", len({c["speaker"] for c in cs}))
pr("  invasión U en Canarias por grupo:", collections.Counter(c["party"] for c in cs if c["lema"] == "invasión").most_common())
can_parties = [p for p in parties if any(k in p for k in ("CC", "NC"))]
pr("  Grupos canarios en el subcorpus:", can_parties, {p: parties[p] for p in can_parties})

pr("\n== 8. Hospitalidad e institucional por año; sin Ucrania; por referente")
years = sorted({r["anio"] for r in sub})
for code in ("H", "I", "R", "V"):
    row = {y: (sum(1 for c in sel(code={code}) if c["anio"] == y)) for y in years}
    pr(f"  {code}: " + "  ".join(f"{y}:{row[y]}({rate(row[y], sum(r['palabras'] for r in sub if r['anio']==y)):.1f})" for y in years))
contrast("H sin intervenciones que mencionan Ucrania", HOSP(filt=lambda r: not r["ucrania"]), filt=lambda r: not r["ucrania"])
contrast("I (institucional)", sel(code={"I"}))
contrast("H + I (toda la acogida pertinente)", sel(code={"H", "I"}))
refA = sum(r["n_ref"] for r in sub if r["per"] == "A"); refB = sum(r["n_ref"] for r in sub if r["per"] == "B")
for lab, f in [("Marcada", MARK), ("Convencional", CONV), ("H", HOSP), ("Menciones", MENT)]:
    a = sum(1 for c in f() if c["per"] == "A"); b = sum(1 for c in f() if c["per"] == "B")
    pr(f"  {lab:12s} por 1000 referentes: A={1000*a/refA:.1f} B={1000*b/refB:.1f} (referentes A={refA}, B={refB})")

pr("\n== 9. Menciones por lema y periodo")
pr("  ", collections.Counter((c["lema"], c["per"]) for c in MENT()).most_common(15))

pr("\n== 10. Fiabilidad: matriz de confusión y kappa por categoría (muestra ciega)")
wb = openpyxl.load_workbook(f"{REPO}/analisis/doble_codificacion_muestra.xlsx", read_only=True)
rows = list(wb["Muestra_ciega"].iter_rows(values_only=True))[1:]
first = {c["cand_id"]: c["primera"] for c in cand}; final = {c["cand_id"]: c["codigo"] for c in cand}
pairs = [(first[r[0]], r[6]) for r in rows if r[0]]
def kappa(pairs, cats):
    n = len(pairs); po = sum(a == b for a, b in pairs) / n
    pe = sum((sum(a == k for a, _ in pairs) / n) * (sum(b == k for _, b in pairs) / n) for k in cats)
    return (po - pe) / (1 - pe), po
cats = ["U", "M", "L"]
k, po = kappa(pairs, cats); pr(f"  IA vs autora ciega: n={len(pairs)} po={po:.3f} kappa={k:.3f}")
pr("  matriz (filas=primera pasada, columnas=autora ciega):")
for a in cats: pr("   ", a, [sum(1 for x, y in pairs if x == a and y == b) for b in cats])
for kc in cats:
    bp = [(a == kc, b == kc) for a, b in pairs]; kk, _ = kappa(bp, [True, False]); pr(f"   kappa binaria {kc}: {kk:.3f}")
rnd = random.Random(1); ks = []
for _ in range(2000):
    s = [rnd.choice(pairs) for _ in pairs]
    try: ks.append(kappa(s, cats)[0])
    except ZeroDivisionError: pass
pr("   IC bootstrap kappa:", np.round(np.percentile(ks, [2.5, 97.5]), 3))
pairs2 = [(r[6], final[r[0]]) for r in rows if r[0]]
k2, po2 = kappa(pairs2, cats); pr(f"  Autora ciega vs código definitivo: po={po2:.3f} kappa={k2:.3f}")
siete = {c["cand_id"] for c in cand if c["dominio"] != "control"}  # solo los siete dominios: el código L también existe en la categoría de control
pairs3 = [(first[c], final[c]) for c in final if c in siete]
k3, po3 = kappa(pairs3, cats); pr(f"  Primera pasada vs definitivo (557): po={po3:.3f} kappa={k3:.3f}; cambios={sum(a!=b for a,b in pairs3)}")
pr("  composición de la muestra ciega por código definitivo:", collections.Counter(final[r[0]] for r in rows if r[0]))
LOG.close()
print(open(f"{OUT}/resultados_contrastes.txt", encoding="utf-8").read())
