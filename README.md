# Metáforas de la migración en el Congreso de los Diputados (2015-2023): dispersión por oradores y grupos, función de las menciones y fiabilidad

**Continuación del conjunto de datos** [Metáforas de la migración en el Congreso de los Diputados (2015-2023)](https://doi.org/10.5281/zenodo.25397967), versión 1.0.0.

- **Autoría:** Blanca Hernández Pardo (Universidad Pontificia Comillas), ORCID [0000-0001-9005-7577](https://orcid.org/0000-0001-9005-7577)
- **Licencia:** CC BY 4.0 (véase [`LICENSE`](LICENSE))
- **Versión:** 1.0.0
- **DOI:** [10.5281/zenodo.25641468](https://doi.org/10.5281/zenodo.25641468)

## 1. Relación con el primer repositorio

El primero contiene la extracción del corpus, el detector, la codificación, la doble codificación ciega y la revisión completa, con resultados para el conjunto de la Cámara. Este parte de esa codificación, sin modificarla, y añade:

- el desglose por grupo parlamentario y la dispersión por oradores y sesiones;
- los contrastes entre periodos y las pruebas de sensibilidad;
- la función de las 95 menciones;
- la estimación de la exhaustividad del detector;
- el *test-retest* intracodificadora.

Los ficheros de `analisis/datos/`, el inventario léxico y `doble_codificacion_muestra.xlsx` son copias de la versión 1.0.0 del primer repositorio, incluidas para que los análisis puedan ejecutarse sin descargarlo. Si se corrige algún dato común, se corrige en los dos.

Los estratos que en los ficheros se llaman «convencional» y «marcada» son la **metáfora de gestión** y la **metáfora de amenaza**.

## 2. Contenido

| Fichero (en `analisis/`) | Qué es |
|---|---|
| `01_cruce_metadatos.py` | Cruza candidatos e intervenciones con el grupo, la condición de Gobierno u oposición y el orador seudonimizado |
| `02_contrastes_dispersion.py` | G², razón de tasas, Holm, *bootstrap* por sesiones, dispersión, grupos, sensibilidad, Canarias y kappa por categoría |
| `03_complementarios.py` | Léxico del ataque, repertorio canario y muestras de exhaustividad |
| `04_sensibilidad_grupos.py` | Otras sensibilidades, hospitalidad por grupo, función de las menciones y *bootstrap* por oradores |
| `05_test_retest.py` | Acuerdo del *test-retest* |
| `resultados/` | Salidas de los pasos 1 a 4 y códigos de las menciones y de las muestras |
| `test_retest/` | Hoja codificada, clave y resultado |
| `datos/` | Datos heredados del primer repositorio |

## 3. Cómo reproducir el análisis

Requisitos: Python 3 con `numpy`, `scipy` y `openpyxl`, y el paquete de texto `ParlaMint-ES.txt` de [ParlaMint 5.0](http://hdl.handle.net/11356/2004) descomprimido en `~/parlamint` (pasos 1, 3 y 4). Desde la raíz del repositorio, ejecute los pasos en orden:

```
python3 analisis/01_cruce_metadatos.py
python3 analisis/02_contrastes_dispersion.py
python3 analisis/03_complementarios.py
python3 analisis/04_sensibilidad_grupos.py
python3 analisis/05_test_retest.py
```

El paso 3 vuelve a generar las muestras de exhaustividad con la misma semilla y conserva los códigos ya asignados.

## 4. Codificación

Los criterios están en [`docs/Libro_de_codigos.md`](docs/Libro_de_codigos.md).

- **Candidatos:** la primera pasada se hizo con asistencia de un modelo de lenguaje (Claude, de Anthropic); la investigadora codificó a ciegas el 20 % y revisó después todos los casos.
- **Función de las menciones y muestras de exhaustividad:** primera pasada asistida por el mismo modelo (2-12-2026) y revisión de todos los casos por la investigadora.
- ***Test-retest*:** la investigadora volvió a codificar a ciegas 80 casos de las fronteras más difíciles, veinte días después de la última revisión (del 2 al 22 de diciembre de 2026). Acuerdo con la codificación definitiva: 97,5 % en U/M/L (n = 40; kappa = 0,96), 93,3 % en la función de la mención (n = 15; kappa = 0,90) y 96,0 % en la categoría de control (n = 25; kappa = 0,94).

## 5. Alcance y cautelas

- La definición del subcorpus incluye los referentes *extranjero* e *irregular*. Sin las 114 intervenciones que entran solo por ellos, las razones de tasas apenas cambian (amenaza, 5,8; gestión, 0,53; hospitalidad, 0,22), aunque la de las menciones deja de ser significativa (p = 0,052).
- No se incluye el nombre de ningún orador. El seudónimo sirve para medir la dispersión, pero no garantiza el anonimato: las intervenciones son públicas y conservan su identificador de ParlaMint-ES.

## 6. Referencia del corpus

Erjavec, T. *et al.* (2025). *Multilingual comparable corpora of parliamentary debates ParlaMint 5.0* [Conjunto de datos]. CLARIN.SI. http://hdl.handle.net/11356/2004
