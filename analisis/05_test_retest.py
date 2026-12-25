"""Calcula el acuerdo del test-retest intracodificadora.

Compara los códigos de la hoja test_retest/test_retest_codificacion.xlsx (segunda codificación)
con la clave guardada en test_retest/clave.xlsx (codificación definitiva del artículo).
Uso (desde la raíz del repositorio):  python3 analisis/05_test_retest.py
Requiere openpyxl. Escribe el resultado en test_retest/kappa_test_retest.txt.
"""
import os, random, collections, openpyxl

AQUI = os.path.dirname(os.path.abspath(__file__))
HOJA = os.path.join(AQUI, "test_retest", "test_retest_codificacion.xlsx")
CLAVE = os.path.join(AQUI, "test_retest", "clave.xlsx")
SALIDA = os.path.join(AQUI, "test_retest", "kappa_test_retest.txt")
CATS = {"1_Metaforas": ["U", "M", "L"], "2_Funcion_mencion": ["R", "C", "D"], "3_Acogida": ["H", "R", "I", "V", "L"]}


def kappa(pares, cats):
    n = len(pares)
    po = sum(a == b for a, b in pares) / n
    pe = sum((sum(a == c for a, _ in pares) / n) * (sum(b == c for _, b in pares) / n) for c in cats)
    return ((po - pe) / (1 - pe) if pe < 1 else 1.0), po


def ic_bootstrap(pares, cats, rep=2000, semilla=2027):
    rnd = random.Random(semilla); ks = []
    for _ in range(rep):
        s = [rnd.choice(pares) for _ in pares]
        try:
            ks.append(kappa(s, cats)[0])
        except ZeroDivisionError:
            pass
    ks.sort()
    return ks[int(0.025 * len(ks))], ks[int(0.975 * len(ks)) - 1]


def valoracion(k):
    if k >= 0.80: return "acuerdo alto (fiabilidad buena)"
    if k >= 0.67: return "acuerdo aceptable para conclusiones provisionales"
    return "acuerdo bajo: conviene revisar el criterio de esta frontera"


hoja = openpyxl.load_workbook(HOJA, read_only=True)
clave = openpyxl.load_workbook(CLAVE, read_only=True)
out = ["Test-retest intracodificadora: resultado", ""]
todos = []
for bloque, cats in CATS.items():
    mis = {r[0]: (str(r[3]).strip().upper() if r[3] else "") for r in list(hoja[bloque].iter_rows(values_only=True))[1:] if r[0]}
    ref = {}
    for r in list(clave[bloque].iter_rows(values_only=True))[1:]:
        if r[0]:
            ref[r[0]] = (r[4] if bloque == "2_Funcion_mencion" else r[3], r[6])
    vacios = [t for t, c in mis.items() if c not in cats]
    pares = [(ref[t][0], mis[t]) for t in mis if mis[t] in cats]
    out.append(f"== {bloque}: {len(pares)} casos codificados" + (f"; sin código válido: {', '.join(vacios)}" if vacios else ""))
    if len(pares) < 5:
        out.append("   (demasiado pocos casos para calcular el acuerdo)"); continue
    k, po = kappa(pares, cats); lo, hi = ic_bootstrap(pares, cats)
    out.append(f"   acuerdo observado = {po:.1%}; kappa de Cohen = {k:.2f} (IC 95 % = {lo:.2f}-{hi:.2f}) -> {valoracion(k)}")
    out.append("   matriz (filas = codificación del artículo; columnas = test-retest):")
    out.append("        " + "  ".join(f"{c:>3}" for c in cats))
    for a in cats:
        out.append(f"   {a:>3}  " + "  ".join(f"{sum(1 for x, y in pares if x == a and y == b):>3}" for b in cats))
    if bloque == "1_Metaforas":
        sub = [(ref[t][0], mis[t]) for t in mis if mis[t] in cats and ref[t][1] == "ataque"]
        if len(sub) >= 5:
            ks, ps = kappa(sub, cats)
            out.append(f"   subconjunto léxico del ataque (n = {len(sub)}): acuerdo = {ps:.1%}; kappa = {ks:.2f}")
    dif = [f"{t} ({ref[t][0]} -> {mis[t]})" for t in mis if mis[t] in cats and ref[t][0] != mis[t]]
    out.append("   discrepancias: " + (", ".join(dif) if dif else "ninguna"))
    out.append("")
open(SALIDA, "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
