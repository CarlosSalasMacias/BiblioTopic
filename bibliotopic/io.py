"""Lectura de exportaciones de Web of Science y Scopus, normalización y fusión."""
from __future__ import annotations

import csv
import html
import io
import re
import unicodedata

import pandas as pd

# Esquema común (etiquetas estilo WoS / bibliometrix)
FIELDS = ["AU", "AF", "TI", "SO", "PY", "AB", "DE", "ID", "C1", "RP", "TC",
          "DI", "DT", "LA", "CR", "WC", "UT", "DB"]

SCOPUS_MAP = {
    "Authors": "AU", "Author full names": "AF", "Title": "TI", "Source title": "SO",
    "Year": "PY", "Abstract": "AB", "Author Keywords": "DE", "Index Keywords": "ID",
    "Authors with affiliations": "C1", "Correspondence Address": "RP",
    "Cited by": "TC", "DOI": "DI", "Document Type": "DT",
    "Language of Original Document": "LA", "References": "CR", "EID": "UT",
}

DBS = ("WoS", "Scopus", "OpenAlex")  # orden de presentación de las bases
DB_LONG = {"WoS": "Web of Science Core Collection (WoS)", "Scopus": "Scopus", "OpenAlex": "OpenAlex"}

csv.field_size_limit(10**9)


# ---------------------------------------------------------------- lectura
def _decode(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


_OA_ID = re.compile(r"^(https?://openalex\.org/)?W\d{4,}$", re.I)


def _is_openalex_plain(text: str) -> bool:
    """Texto con etiquetas de WoS exportado por OpenAlex: la línea UT contiene el identificador de OpenAlex."""
    uts = re.findall(r"^UT (.+)$", text[:200000], re.M)
    return bool(uts) and sum(bool(_OA_ID.match(u.strip())) for u in uts) >= 0.5 * len(uts)


def _is_openalex_csv(first: str) -> bool:
    cols = {c.strip().strip('"').lower() for c in next(csv.reader([first]), [])}
    return bool(cols & _OA_CSV_MARKERS) or "display_name" in cols and "id" in cols


def detect_format(text: str) -> str:
    head = text.lstrip("﻿")[:3000]
    first = head.split("\n", 1)[0]
    if (head.startswith("FN ") or re.search(r"^PT [JBSP]\s*$", head, re.M)) and _is_openalex_plain(text.lstrip("﻿")):
        return "openalex_txt"
    if _is_openalex_csv(first):
        return "openalex_csv"
    if first.startswith("PT\t") or "\tAU\t" in first and "\tTI\t" in first:
        return "wos_tab"
    if head.startswith("FN ") or re.search(r"^PT [JBSP]\s*$", head, re.M):
        return "wos_plain"
    if "Source title" in first or ("Authors" in first and "Title" in first and "," in first):
        return "scopus_csv"
    raise ValueError("Formato no reconocido. Use WoS (Tab-delimited o Plain text), Scopus (CSV) u OpenAlex "
                     "(Text .txt o CSV).")


def _read_wos_tab(text: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(text.lstrip("﻿")), sep="\t", quoting=csv.QUOTE_NONE,
                     dtype=str, keep_default_na=False, index_col=False)
    df.columns = [c.strip() for c in df.columns]
    return df


def _read_wos_plain(text: str, list_tags=()) -> pd.DataFrame:
    """list_tags: etiquetas adicionales con un valor por línea (OpenAlex escribe así sus listas)."""
    multi_newline = {"AU", "AF", "C1", "CR", "C3", "RI", "OI", "BA", "BF", *list_tags}
    recs, rec, tag = [], {}, None
    for line in text.lstrip("﻿").splitlines():
        if line.startswith("ER"):
            if rec:
                recs.append(rec)
            rec, tag = {}, None
            continue
        if not line.strip() or line.startswith(("FN ", "VR ", "EF")):
            continue
        if line[:2].strip() and line[2:3] == " ":
            tag = line[:2]
            val = line[3:].strip()
            rec[tag] = val if tag not in rec else rec[tag] + "; " + val
        elif tag:
            sep = "; " if tag in multi_newline else " "
            rec[tag] = rec.get(tag, "") + sep + line.strip()
    return pd.DataFrame(recs).fillna("")


def _read_scopus_csv(text: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(text.lstrip("﻿")), dtype=str, keep_default_na=False)
    df.columns = [c.strip().lstrip("﻿") for c in df.columns]
    out = pd.DataFrame({v: df[k] if k in df.columns else "" for k, v in SCOPUS_MAP.items()})
    if not (out["C1"] != "").any() and "Affiliations" in df.columns:
        out["C1"] = df["Affiliations"]
    out["AB"] = out["AB"].replace({"[No abstract available]": ""})
    return out


# Columnas de la exportación CSV de OpenAlex (el usuario elige las columnas; se aceptan nombres alternativos)
OPENALEX_CSV = {
    "TI": ["title", "display_name"], "PY": ["publication_year", "year", "publication year"],
    "DI": ["doi"], "DT": ["type", "work type"], "LA": ["language"],
    "TC": ["cited_by_count", "citation count", "cited by count", "citations"],
    "UT": ["id", "openalex id", "work id", "openalex"],
    "AB": ["abstract", "abstract_inverted_index"],
    "AU": ["authorships.author.display_name", "author", "authors", "author_names"],
    "SO": ["primary_location.source.display_name", "source", "source title", "journal", "source_display_name"],
    "ID": ["keywords.display_name", "keywords"],
    "C1": ["authorships.raw_affiliation_strings", "raw affiliation strings", "affiliations",
           "authorships.institutions.display_name", "institutions"],
    "CTRY": ["authorships.countries", "countries", "country"],
    "CR": ["referenced_works", "referenced works", "references"],
}
# Columnas que solo aparecen en las exportaciones CSV de OpenAlex (la web usa nombres legibles: «Citation count»,
# «Open access»; la API, nombres técnicos: «publication_year», «cited_by_count»)
_OA_CSV_MARKERS = {"publication_year", "cited_by_count", "citation count", "open access", "openalex id"}


def _read_openalex_csv(text: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(text.lstrip("﻿")), dtype=str, keep_default_na=False)
    df.columns = [c.strip().lstrip("﻿") for c in df.columns]
    low = {c.lower(): c for c in df.columns}
    out = {}
    for tag, names in OPENALEX_CSV.items():
        col = next((low[n] for n in names if n in low), None)
        v = df[col] if col else pd.Series("", index=df.index)
        out[tag] = v.astype(str).str.replace(r"\s*\|\s*", "; ", regex=True)  # OpenAlex separa valores con «|»
    out = pd.DataFrame(out)
    if out["AB"].str.startswith("{").any():  # índice invertido -> texto
        out["AB"] = out["AB"].map(_abstract_from_index)
    return out


def _abstract_from_index(v: str) -> str:
    import json
    try:
        inv = json.loads(v) if str(v).startswith("{") else None
    except ValueError:
        return str(v)
    if not inv:
        return str(v or "")
    pos = sorted((p, w) for w, ps in inv.items() for p in ps)
    return " ".join(w for _, w in pos)


def _language_name(code: str) -> str:
    """Código ISO 639-1 de OpenAlex («en», «es») -> nombre en inglés, como en WoS y Scopus."""
    c = str(code or "").strip()
    if len(c) != 2:
        return c
    try:
        import pycountry
        lg = pycountry.languages.get(alpha_2=c.lower())
        return lg.name if lg else c
    except Exception:  # pycountry no disponible
        return {"en": "English", "es": "Spanish", "pt": "Portuguese", "fr": "French", "de": "German",
                "it": "Italian", "zh": "Chinese", "ja": "Japanese", "ru": "Russian"}.get(c.lower(), c)


def _openalex_fields(df: pd.DataFrame) -> pd.DataFrame:
    """Ajustes propios de OpenAlex antes de la normalización común:
    - no hay palabras clave de autor: las palabras clave asignadas por OpenAlex van a ID (palabras clave de
      indexación, como Keywords Plus e Index Keywords) y DE queda vacío;
    - las referencias citadas son identificadores de OpenAlex (W…): no se usan en cocitación ni acoplamiento,
      que trabajan con el texto de las referencias de WoS y Scopus;
    - idioma en código ISO de dos letras -> nombre;
    - países de las instituciones (si vienen aparte) se añaden a C1 para que se reconozcan."""
    d = df.copy()
    for c in ("DE", "ID", "CR", "LA", "UT", "C1"):
        if c not in d:
            d[c] = ""
    d = d.fillna("").astype(str)
    kw = (d["DE"] + "; " + d["ID"]).str.strip("; ")
    d["ID"] = kw.map(lambda s_: "; ".join(dict.fromkeys(k.strip() for k in s_.split(";") if k.strip())))
    d["DE"] = ""
    ids = d["CR"].map(lambda s_: [x.strip() for x in re.split(r"[;\n]", s_) if x.strip()])
    d["N_REFS_OA"] = ids.map(len)
    is_ids = ids.map(lambda xs: bool(xs) and sum(bool(_OA_ID.match(x)) for x in xs) >= 0.5 * len(xs))
    d.loc[is_ids, "CR"] = ""
    d["LA"] = d["LA"].map(lambda s_: "; ".join(_language_name(x) for x in split_languages(s_)))
    if "AF" not in d:
        d["AF"] = ""
    d["AF"] = d["AF"].where(d["AF"].str.strip() != "",
                            d["AU"].map(lambda s_: "; ".join(a.strip() for a in s_.split(";") if a.strip())))
    d["AU"] = d["AU"].map(lambda s_: "; ".join(_oa_author(a) for a in s_.split(";") if a.strip()))
    d["UT"] = d["UT"].str.replace(r"^https?://openalex\.org/", "", regex=True).str.strip()
    # Exportación Text (.txt) de la web: «[Autor] Institución, BR» y RP «…, DE». El código final de dos letras
    # se pasa a nombre de país; se quitan los autores sin afiliación («[Autor]» solo).
    def _addr(s_):
        out = []
        for a in s_.split(";"):
            a = a.strip()
            if not a or re.fullmatch(r"\[[^\]]*\]", a):
                continue
            out.append(re.sub(r",\s*([A-Z]{2})\s*$", lambda m: ", " + _country_name(m.group(1)), a))
        return "; ".join(out)
    d["C1"] = d["C1"].map(_addr)
    if "RP" in d:
        d["RP"] = d["RP"].map(_addr)
    if "CTRY" in d:
        extra = d["CTRY"].map(lambda s_: "; ".join(_country_name(x) for x in re.split(r"[;,]", s_) if x.strip()))
        d["C1"] = (d["C1"] + "; " + extra).str.strip("; ")
    return d


def _oa_author(name: str) -> str:
    """OpenAlex da el nombre en orden natural («Evert Thomas»): se pasa a «Thomas, E» (apellido = última palabra,
    salvo partículas como «de», «van»). Los nombres que ya vienen como «Apellido, Nombre» no se tocan."""
    n = name.strip()
    if not n or "," in n:
        return n
    w = n.split()
    if len(w) == 1:
        return n
    i = len(w) - 1
    while i > 1 and w[i - 1].lower() in {"de", "da", "do", "dos", "das", "del", "la", "van", "von", "der", "le", "di"}:
        i -= 1
    return " ".join(w[i:]) + ", " + "".join(x[0] for x in w[:i] if x[0].isalpha()).upper()


def _country_name(code: str) -> str:
    c = code.strip()
    if len(c) != 2:
        return c
    try:
        import pycountry
        k = pycountry.countries.get(alpha_2=c.upper())
        if not k:
            return c
        # sin comas («Bolivia, Plurinational State of»), que partirían la dirección
        n = getattr(k, "common_name", None) or k.name
        if "," in n:  # «Congo, The Democratic Republic of the» -> «Democratic Republic of the Congo»
            a, b = [x.strip() for x in n.split(",", 1)]
            n = re.sub(r"^the\s+", "", b + " " + a, flags=re.I)
        return n
    except Exception:
        return c


def read_file(name: str, raw: bytes) -> tuple[pd.DataFrame, str]:
    text = _decode(raw)
    fmt = detect_format(text)
    if fmt == "wos_tab":
        df = _read_wos_tab(text)
    elif fmt == "wos_plain":
        df = _read_wos_plain(text)
    elif fmt == "openalex_txt":
        df = _read_wos_plain(text, list_tags=("DE", "ID"))
    elif fmt == "openalex_csv":
        df = _read_openalex_csv(text)
    else:
        df = _read_scopus_csv(text)
    if fmt.startswith("openalex"):
        df = _openalex_fields(df)
    db = {"scopus_csv": "Scopus", "openalex_txt": "OpenAlex", "openalex_csv": "OpenAlex"}.get(fmt, "WoS")
    df = normalize(df, db)
    df["FILE"] = name
    return df, fmt


# ----------------------------------------------------------- normalización
_COPYRIGHT = re.compile(
    r"(©|\(c\)\s*\d{4}|copyright\s*(©|\(c\))?\s*(\d{4}|the\s+author)|\d{4}\s+(the\s+)?authors?\.?\s+published"
    r"|published by elsevier|all rights reserved|this is an open access article distributed under"
    r"|this article is protected by copyright).*$", re.I | re.S)
_TAG = re.compile(r"</?[A-Za-z][A-Za-z0-9:_-]*(\s[^<>]*)?/?>")


def strip_markup(s: str) -> str:
    """Quita etiquetas HTML/XML (<italic>, <sup>, <inf>, <sub>, <scp>...) y decodifica entidades (&amp;, &lt;...)."""
    s = str(s or "")
    if "<" in s or "&" in s:
        s = html.unescape(_TAG.sub("", html.unescape(s)))
    return re.sub(r"[ \t]+", " ", s).strip()


def clean_abstract(ab: str) -> str:
    ab = strip_markup(ab)
    if ab.lower().startswith("[no abstract"):
        return ""
    return _COPYRIGHT.sub("", ab).strip()


# ------------------------------------------------- tipos de documento e idiomas
DOC_TYPES = ["Article", "Review", "Conference paper", "Book chapter", "Book", "Other"]


def canonical_doctype(raw: str) -> str:
    """Vocabulario común para WoS y Scopus (sin distinguir mayúsculas; acepta etiquetas múltiples de WoS
    como «Article; Proceedings Paper» o «Article; Early Access»). Vacío = no disponible."""
    toks = [t.strip().lower().replace("-", " ") for t in re.split(r"[;,]", str(raw or "")) if t.strip()]
    if not toks:
        return ""
    if any(t in ("proceedings paper", "conference paper") for t in toks):
        return "Conference paper"
    if any(t in ("review", "systematic review") for t in toks):
        return "Review"
    if any(t in ("book chapter", "chapter") for t in toks):
        return "Book chapter"
    if "book" in toks:
        return "Book"
    if "article" in toks or toks == ["early access"]:
        return "Article"
    return "Other"  # preprint (OpenAlex), editorial material, letter, note, erratum, correction, meeting abstract, data paper...


def split_languages(raw: str) -> list[str]:
    """«English; Spanish» -> ['English', 'Spanish'] (Scopus da varios idiomas cuando hay resumen traducido)."""
    return [t.strip().title() for t in re.split(r"[;,]", str(raw or "")) if t.strip()]


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def norm_author(a: str) -> str:
    """'Dai, XY' / 'Dai X.Y.' / 'Dai, X.-Y.' -> 'DAI XY'."""
    a = _strip_accents(re.sub(r"\(\d+\)", "", a)).strip().strip(".")
    a = re.sub(r"[\u2010\u2011\u2012\u2013\u2014\u2212]", "-", a)  # guiones tipográficos -> «-»
    if not a:
        return ""
    if "," in a:
        sur, ini = a.split(",", 1)
    else:
        parts = a.rsplit(" ", 1)
        sur, ini = (parts[0], parts[1]) if len(parts) == 2 else (a, "")
    ini = re.sub(r"[^A-Za-z]", "", ini)
    if len(ini) > 3 and ini[1:].islower():  # nombre completo -> inicial
        ini = ini[0]
    return f"{sur.strip().upper()} {ini.upper()}".strip()


def norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _strip_accents(str(t)).lower())


def normalize(df: pd.DataFrame, db: str) -> pd.DataFrame:
    out = pd.DataFrame({f: df[f] if f in df.columns else "" for f in FIELDS})
    out = out.fillna("").astype(str)
    out["DB"] = db
    if db == "WoS" and "EA" in df.columns:  # early access sin PY
        ea_year = df["EA"].astype(str).str.extract(r"(\d{4})")[0].fillna("")
        out.loc[out["PY"].str.strip() == "", "PY"] = ea_year
    out["PY"] = pd.to_numeric(out["PY"].str.extract(r"(\d{4})")[0], errors="coerce").astype("Int64")
    out["TC"] = pd.to_numeric(out["TC"], errors="coerce")
    out["AB"] = out["AB"].map(clean_abstract)
    out["DI"] = out["DI"].str.strip().str.lower().str.replace(r"^https?://(dx\.)?doi\.org/", "", regex=True)
    out["DT_RAW"] = out["DT"].str.strip()
    out["DT"] = out["DT"].map(canonical_doctype)
    out["LA"] = out["LA"].map(lambda s_: "; ".join(split_languages(s_)))
    for f_ in ("TI", "SO"):
        out[f_] = out[f_].map(strip_markup)
    sep = ";"
    out["AU"] = out["AU"].map(lambda s: "; ".join(x for x in (norm_author(a) for a in s.split(sep)) if x))
    for f in ("DE", "ID"):
        out[f] = out[f].map(lambda s: "; ".join(k for k in (strip_markup(x).lower() for x in s.split(";")) if k))
    out["TI"] = out["TI"].str.strip()
    return out


# ----------------------------------------------------------------- fusión
def _completeness(row) -> int:
    return sum(bool(str(row[f]).strip()) and str(row[f]) not in ("nan", "<NA>") for f in FIELDS)


def _filled(v) -> bool:
    if v is None:
        return False
    try:
        if pd.isna(v):
            return False
    except (TypeError, ValueError):
        pass
    return str(v).strip() not in ("", "nan", "<NA>")


def _doi_key(d: str) -> str:
    """DOI comparable: sin ceros a la izquierda en los números (v014 = v14, n01 = n1)."""
    return re.sub(r"(?<!\d)0+(\d)", r"\1", str(d).strip().lower())


def _doi_compatible(a: set, b: set) -> bool:
    """Dos conjuntos de DOI son del mismo documento si algún par coincide o uno es prefijo truncado del otro."""
    return any(x == y or x.startswith(y) or y.startswith(x) for x in a for y in b)


def _dedup_groups(raw: pd.DataFrame) -> list[int]:
    """Grupos de duplicados por componentes conexos (unión-búsqueda): dos registros son el mismo documento si
    comparten DOI, o si tienen el mismo título normalizado (> 15 caracteres) y años iguales o contiguos (las
    bases pueden diferir en un año por la publicación anticipada) o algún año ausente. La unión es transitiva,
    de modo que los grupos no dependen del orden de los archivos."""
    n = len(raw)
    parent = list(range(n))
    dois = [{_doi_key(d)} if d else set() for d in raw["DI"]]  # DOI(s) de cada grupo

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b, check_doi=False):
        ra, rb = find(a), find(b)
        if ra == rb:
            return
        # por título solo se unen grupos cuyos DOI son compatibles: con DOI distintos son obras distintas
        # (volúmenes de una serie, versión de congreso y de revista...), salvo variantes del mismo DOI
        if check_doi and dois[ra] and dois[rb] and not _doi_compatible(dois[ra], dois[rb]):
            return
        lo, hi = min(ra, rb), max(ra, rb)
        parent[hi] = lo
        dois[lo] |= dois[hi]

    first_doi = {}
    for i, doi in enumerate(raw["DI"]):
        if doi:
            k = _doi_key(doi)
            if k in first_doi:
                union(first_doi[k], i)
            else:
                first_doi[k] = i
    by_title = {}
    for i, t in enumerate(raw["_tnorm"]):
        if len(t) > 15:
            by_title.setdefault(t, []).append(i)
    years = raw["PY"].tolist()
    for idx in by_title.values():
        if len(idx) < 2:
            continue
        known = sorted((i for i in idx if pd.notna(years[i])), key=lambda i: int(years[i]))
        unknown = [i for i in idx if pd.isna(years[i])]
        for a, b in zip(known, known[1:]):
            if int(years[b]) - int(years[a]) <= 1:
                union(a, b, check_doi=True)
        for u in unknown:  # sin año: se une al primero con el mismo título
            union(u, known[0] if known else idx[0], check_doi=True)
    return [find(i) for i in range(n)]


FILL_FIELDS = [f for f in FIELDS if f not in ("DB", "TC")]


def combine_openalex(frames: list[pd.DataFrame], fmts: list[str]) -> tuple[list[pd.DataFrame], int]:
    """La exportación Text (.txt) de la web de OpenAlex no trae resumen ni palabras clave y el CSV por defecto no
    trae DOI, tipo, idioma ni afiliaciones. Si se suben los dos archivos de la misma búsqueda, cada registro del
    .txt se completa con el del CSV (mismo título normalizado y año) antes de la fusión general, de modo que cuenta
    como un solo registro identificado. Los registros del CSV sin pareja se conservan. Devuelve los lotes y el
    número de registros completados."""
    txt = [f for f, k in zip(frames, fmts) if k == "openalex_txt"]
    csv_ = [f for f, k in zip(frames, fmts) if k == "openalex_csv"]
    if not txt or not csv_:
        return frames, 0
    rest = [f for f, k in zip(frames, fmts) if k not in ("openalex_txt", "openalex_csv")]
    t = pd.concat(txt, ignore_index=True)
    c = pd.concat(csv_, ignore_index=True)
    key = lambda d: d["TI"].map(norm_title) + "|" + d["PY"].astype(str)  # noqa: E731
    t["_k"], c["_k"] = key(t), key(c)
    c = c.drop_duplicates("_k")
    look = c.set_index("_k")
    n = 0
    for i, k in t["_k"].items():
        if k not in look.index:
            continue
        n += 1
        if "FILE" in t.columns and "FILE" in look.columns:
            t.at[i, "FILE"] = f"{t.at[i, 'FILE']} + {look.at[k, 'FILE']}"
        for col in FIELDS:
            if col in look.columns and col in t.columns and str(t.at[i, col]).strip() in ("", "nan", "None"):
                v = look.at[k, col]
                if str(v).strip() not in ("", "nan", "None"):
                    t.at[i, col] = v
    extra = c[~c["_k"].isin(set(t["_k"]))]
    out = pd.concat([t, extra], ignore_index=True).drop(columns="_k")
    return rest + [out], n


def _oa_candidates(full: str) -> list[str]:
    """Formas «APELLIDO(S) INICIALES» posibles de un nombre en orden natural, del apellido más largo al más corto
    (las partículas iniciales del apellido se descartan como en WoS: «de Souza Menezes» -> también «SOUZA MENEZES»)."""
    w = _strip_accents(full).replace(".", " ").split()
    out = []
    for i in range(1, len(w)):
        for ini in dict.fromkeys(("".join(x[0] for x in w[:i] if x[0].isalpha()),
                                  "".join(x[0] for x in w[:i] if x[0].isalpha() and x.lower() not in _PARTICLES))):
            sur = w[i:]
            out.append(norm_author(" ".join(sur) + ", " + ini))
            while len(sur) > 1 and sur[0].lower() in _PARTICLES:
                sur = sur[1:]
                out.append(norm_author(" ".join(sur) + ", " + ini))
    return out


_PARTICLES = {"de", "da", "do", "dos", "das", "del", "la", "van", "von", "der", "le", "di", "e", "y"}


def harmonize_openalex_authors(raw: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """OpenAlex da los nombres en orden natural y no marca dónde empieza el apellido. Para no partir los apellidos
    compuestos («Rojas Espinoza», «Gonçalves de Souza Menezes»), cada autor de OpenAlex se compara con las formas
    de autor de los registros de WoS y Scopus del mismo corpus: si una partición de su nombre completo (AF)
    coincide con un autor de esas bases, se usa esa forma. Si no, se mantiene «última palabra + iniciales».
    Devuelve el lote y el número de nombres cambiados."""
    oa = raw["DB"] == "OpenAlex"
    if not oa.any() or (~oa).sum() == 0 or "AF" not in raw:
        return raw, 0
    known = {a for s_ in raw.loc[~oa, "AU"] for a in str(s_).split("; ") if a}
    raw = raw.copy()
    n = 0
    for i in raw.index[oa]:
        au = [a for a in str(raw.at[i, "AU"]).split("; ") if a]
        af = [a.strip() for a in str(raw.at[i, "AF"]).split(";") if a.strip()]
        if len(au) != len(af):
            continue
        new = []
        for a, full in zip(au, af):
            if "," in full or a in known:
                new.append(a)
                continue
            hit = next((c for c in _oa_candidates(full) if c in known), None)
            n += hit is not None and hit != a
            new.append(hit or a)
        raw.at[i, "AU"] = "; ".join(new)
    return raw, n


def merge(frames: list[pd.DataFrame], return_links: bool = False):
    """Une los lotes y elimina duplicados conservando la información de todos los registros vinculados.

    - Agrupación: DOI o título normalizado + año (±1), con unión transitiva (_dedup_groups).
    - Registro base: el de WoS o Scopus más completo (OpenAlex solo si el documento no está en ellas; empates:
      más citas, base y UT, para que no dependa del orden).
    - Campos complementarios: cada campo vacío del registro base se completa con el primer registro del grupo
      que lo tenga; la procedencia se anota en FIELDS_FROM_OTHER (p. ej., «LA←WoS»).
    - Citas: el máximo del grupo. Conflictos (DOI, año o idioma distintos) en CONFLICTS.
    Con return_links=True devuelve además la tabla de registros originales vinculados a cada documento."""
    raw = pd.concat(frames, ignore_index=True)
    if "FILE" not in raw:
        raw["FILE"] = ""
    raw, n_names = harmonize_openalex_authors(raw)
    stats = {"records_by_db": raw["DB"].value_counts().to_dict(), "records_total": len(raw),
             "openalex_names_harmonized": n_names}
    raw["_tnorm"] = raw["TI"].map(norm_title)
    raw["_score"] = raw.apply(_completeness, axis=1)
    raw["_g"] = _dedup_groups(raw)
    raw["_tc"] = raw["TC"].fillna(-1)
    # base: primero los registros de bases curadas (WoS, Scopus); OpenAlex solo completa campos vacíos
    raw["_cur"] = (raw["DB"] == "OpenAlex").astype(int)
    raw = raw.sort_values(["_g", "_cur", "_score", "_tc", "DB", "UT"],
                          ascending=[True, True, False, False, True, True], kind="mergesort")
    raw["_rank"] = raw.groupby("_g").cumcount()
    merged = raw[raw["_rank"] == 0].set_index("_g").copy()
    size = raw.groupby("_g").size()
    merged["DB_SOURCES"] = raw.groupby("_g")["DB"].agg(lambda s_: "+".join(sorted(set(s_), reverse=True)))
    merged["TC"] = raw.groupby("_g")["TC"].max()  # por defecto el máximo entre bases (se documenta)
    for db_ in [d_ for d_ in DBS if d_ != "OpenAlex" or (raw["DB"] == d_).any()]:
        merged[f"TC_{db_}"] = raw[raw["DB"] == db_].groupby("_g")["TC"].max()
    merged["N_RECORDS"] = size
    merged["FIELDS_FROM_OTHER"] = ""
    merged["CONFLICTS"] = ""
    multi = raw[raw["_g"].isin(size[size > 1].index)]
    n_filled = 0
    for g, grp in multi.groupby("_g", sort=False):
        rows = grp.to_dict("records")
        base, others = rows[0], rows[1:]
        prov = []
        for f in FILL_FIELDS:
            if not _filled(base[f]):
                for r in others:
                    if _filled(r[f]):
                        merged.at[g, f] = r[f]
                        prov.append(f"{f}\u2190{r['DB']}")
                        break
        n_filled += len(prov)
        conf = []
        dois = {r["DI"] for r in rows if _filled(r["DI"])}
        if len(dois) > 1:
            conf.append("DOI: " + " | ".join(sorted(dois)))
        yrs = {int(r["PY"]) for r in rows if _filled(r["PY"])}
        if len(yrs) > 1:
            conf.append("Year: " + " | ".join(map(str, sorted(yrs))))
        las = {str(r["LA"]).strip() for r in rows if _filled(r["LA"])}
        if len(las) > 1:
            conf.append("Language: " + " | ".join(sorted(las)))
        merged.at[g, "FIELDS_FROM_OTHER"] = "; ".join(prov)
        merged.at[g, "CONFLICTS"] = "; ".join(conf)
    stats["duplicates_removed"] = len(raw) - len(merged)
    stats["unique"] = len(merged)
    stats["overlap"] = merged["DB_SOURCES"].value_counts().to_dict()
    stats["fields_completed_from_duplicates"] = int(n_filled)
    stats["groups_with_conflicts"] = int((merged["CONFLICTS"] != "").sum())
    merged = merged.reset_index(drop=False).rename(columns={"_g": "_group"})
    doc_id = {g: i for i, g in enumerate(merged["_group"])}
    links = None
    if return_links:
        links = raw.assign(DOC=raw["_g"].map(doc_id), KEPT_AS_BASE=raw["_rank"] == 0)[
            ["DOC", "KEPT_AS_BASE", "DB", "FILE", "UT", "DI", "PY", "TI", "LA", "DT", "TC"]]
        links = links[links["DOC"].map(merged["N_RECORDS"]) > 1].reset_index(drop=True)
    merged = merged.drop(columns=[c for c in merged.columns if c.startswith("_")]).reset_index(drop=True)
    return (merged, stats, links) if return_links else (merged, stats)


def field_availability(df: pd.DataFrame) -> dict:
    av = {}
    for f in ["AB", "C1", "RP", "DE", "ID", "TC", "DT", "LA", "CR", "DI"]:
        s = df[f]
        av[f] = float((s.notna() & (s.astype(str).str.strip() != "") & (s.astype(str) != "<NA>")
                       & (s.astype(str) != "nan")).mean())
    return av


UNKNOWN = ""  # valor de un campo sin dato (p. ej., exportaciones de Scopus sin columna de idioma)


def _known(s: pd.Series) -> pd.Series:
    t = s.fillna("").astype(str).str.strip()
    return (t != "") & (t != "nan") & (t != "<NA>")


def status_by_db(df: pd.DataFrame, field: str, eligible=None) -> pd.DataFrame:
    """Recuento por base de origen: valor elegible, no elegible y sin dato (desconocido)."""
    src = df["DB_SOURCES"] if "DB_SOURCES" in df else df["DB"]
    known = _known(df[field])
    elig = _eligible(df[field], field, eligible) if eligible else known
    out = pd.DataFrame({"Source": src, "Eligible": known & elig, "Not eligible": known & ~elig,
                        "Unknown": ~known})
    return out.groupby("Source")[["Eligible", "Not eligible", "Unknown"]].sum().astype(int).reset_index()


def _eligible(values: pd.Series, field: str, allowed) -> pd.Series:
    allowed = {str(a).strip().lower() for a in allowed}
    if field == "LA":  # basta con que uno de los idiomas del registro esté admitido
        return values.map(lambda v: any(x.lower() in allowed for x in split_languages(v)))
    return values.fillna("").astype(str).str.strip().str.lower().isin(allowed)


MIN_ABSTRACT_WORDS = 20


def suggest_start_year(year_counts, min_share=0.01, min_docs=2):
    """Año de inicio sugerido para el periodo de análisis: primer año a partir del cual la producción es continua
    (ningún año vacío) y cada año tiene al menos max(min_docs, min_share × máximo anual) registros. Evita que unas
    pocas publicaciones esporádicas antiguas (p. ej., una de 1947 y algunas sueltas hasta 1990) alarguen el eje
    temporal y las series de tendencias. El último año no se evalúa (suele estar incompleto). Es solo una
    sugerencia: la decisión es del usuario y queda registrada en la configuración y en el texto de Métodos."""
    yc = {int(y): int(n) for y, n in dict(year_counts).items() if n}
    if not yc:
        return None
    ys = list(range(min(yc), max(yc) + 1))
    thr = max(min_docs, min_share * max(yc.values()))
    start = ys[0]
    for y in ys[:-1]:
        if yc.get(y, 0) < thr:
            start = y + 1
    return min(start, ys[-1])


def term_pattern(terms):
    """Expresión regular para términos de exclusión: sin distinguir mayúsculas, palabra completa, `*` al final
    cubre variantes (soil* = soil, soils) y las frases admiten cualquier espacio entre palabras."""
    alts = []
    for t in terms or []:
        t = re.sub(r"[\"“”(){}\[\]]", " ", str(t)).strip().lower()
        if not t:
            continue
        trunc = t.endswith("*")
        t = t.rstrip("*").strip()
        if not t:
            continue
        body = r"\s+".join(re.escape(w).replace(r"\*", r"\w*") for w in t.split())
        alts.append(r"\b" + body + (r"\w*" if trunc else r"\b"))
    return re.compile("|".join(alts)) if alts else None


def _topic_text(d: pd.DataFrame) -> pd.Series:
    cols = [c for c in ("TI", "AB", "DE", "ID") if c in d]
    return d[cols].fillna("").astype(str).agg(" ".join, axis=1).str.lower()


def match_terms(d: pd.DataFrame, terms) -> pd.Series:
    """Registros cuyo título, resumen o palabras clave contienen alguno de los términos."""
    pat = term_pattern(terms)
    if pat is None:
        return pd.Series(False, index=d.index)
    return _topic_text(d).str.contains(pat)


def doi_list(text_or_list):
    """DOI normalizados a partir de texto libre (uno por línea, con o sin https://doi.org/ o «doi:»)."""
    items = text_or_list if isinstance(text_or_list, (list, tuple)) else re.split(r"[\s,;]+", str(text_or_list or ""))
    out = []
    for x in items:
        x = str(x).strip().lower()
        x = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", x).rstrip(".")
        if x.startswith("10.") and x not in out:
            out.append(x)
    return out


def apply_filters(df: pd.DataFrame, year_min=None, year_max=None, doc_types=None, languages=None,
                  keep_unknown_type=True, keep_unknown_language=True, keep_unknown_year=True,
                  exclude_terms=None):
    """Criterios de elegibilidad en dos niveles; ningún registro se descarta por un campo ausente.

    1) Corpus bibliométrico: registros que cumplen año, tipo de documento e idioma. Para cada criterio hay tres
       estados (cumple, no cumple, dato no disponible); los registros sin dato se conservan salvo que el usuario
       los excluya explícitamente (keep_unknown_* = False).
    2) Corpus de modelado de temas: además requiere resumen (≥ 20 palabras) y año de publicación. Los registros
       sin resumen siguen en los análisis bibliométricos.

    Devuelve (corpus bibliométrico, corpus de modelado, pasos). Cada paso es (motivo, n, tipo) con tipo
    «excluded» (excluido del corpus), «kept» (sin dato, conservado) o «modelling» (fuera solo del modelado)."""
    steps = []
    d = df.copy()
    py_known = d["PY"].notna()
    if year_min is not None or year_max is not None:
        lo = year_min if year_min is not None else int(d["PY"].min())
        hi = year_max if year_max is not None else int(d["PY"].max())
        out = py_known & ~d["PY"].between(lo, hi)
        steps.append((f"Outside {lo}-{hi}", int(out.sum()), "excluded"))
        d = d[~out]
    n_unk = int(d["PY"].isna().sum())
    if n_unk:
        steps.append(("Year not available", n_unk, "kept" if keep_unknown_year else "excluded"))
        if not keep_unknown_year:
            d = d[d["PY"].notna()]
    for field, allowed, keep_unknown, name in (("DT", doc_types, keep_unknown_type, "document type"),
                                               ("LA", languages, keep_unknown_language, "language")):
        if not allowed:
            continue
        known = _known(d[field])
        bad = known & ~_eligible(d[field], field, allowed)
        steps.append((f"Non-eligible {name}", int(bad.sum()), "excluded"))
        if (~known).any():
            steps.append((f"{name.capitalize()} not available", int((~known).sum()),
                          "kept" if keep_unknown else "excluded"))
        drop = bad if keep_unknown else (bad | ~known)
        d = d[~drop]
    if exclude_terms:  # registros de otro tema, identificados por términos que elige el usuario
        off = match_terms(d, exclude_terms)
        steps.append(("Off-topic (exclusion terms)", int(off.sum()), "excluded"))
        d = d[~off]
    dfb = d.reset_index(drop=True)
    words = dfb["AB"].fillna("").str.split().str.len().fillna(0)
    no_ab = words == 0
    short = (words > 0) & (words < MIN_ABSTRACT_WORDS)
    no_py = dfb["PY"].isna() & ~no_ab & ~short
    steps.append(("No abstract", int(no_ab.sum()), "modelling"))
    steps.append((f"Abstract shorter than {MIN_ABSTRACT_WORDS} words", int(short.sum()), "modelling"))
    if no_py.any():
        steps.append(("Year not available", int(no_py.sum()), "modelling"))
    dfm = dfb[~(no_ab | short | no_py)].reset_index(drop=True)
    return dfb, dfm, steps


# ------------------------------------------------------------ auditoría de campos
AUDIT_FIELDS = ["AB", "DE", "ID", "LA", "DT", "PY", "DI", "TC", "C1", "RP", "CR"]
CRITICAL_FIELDS = ["LA", "DT", "AB", "RP/C1", "DE"]
CRITICAL_MIN = 0.90
# OpenAlex no tiene palabras clave de autor y le faltan resúmenes por diseño (no por una exportación incompleta):
# esos campos se informan aparte y no bloquean el análisis
CRITICAL_BY_DB = {"OpenAlex": ["LA", "DT", "RP/C1"]}


def _availability(d: pd.DataFrame) -> dict:
    out = {f: float(_known(d[f].astype(str).where(d[f].notna(), "")).mean()) if f in d else 0.0
           for f in AUDIT_FIELDS}
    rp = _known(d["RP"].astype(str)) if "RP" in d else pd.Series(False, index=d.index)
    c1 = _known(d["C1"].astype(str)) if "C1" in d else pd.Series(False, index=d.index)
    out["RP/C1"] = float((rp | c1).mean()) if len(d) else 0.0
    return out


def field_audit(frames: list[pd.DataFrame]) -> dict:
    """Disponibilidad (%) de los campos por base y por archivo, y campos críticos por debajo del 90 %."""
    raw = pd.concat(frames, ignore_index=True)
    by_db = {db: _availability(g) for db, g in raw.groupby("DB")}
    by_file = {f"{fn} ({g['DB'].iloc[0]})": {**_availability(g), "_n": int(len(g))} for fn, g in raw.groupby("FILE")}
    low = [{"db": db, "field": f, "pct": round(100 * v[f], 1)} for db, v in by_db.items()
           for f in CRITICAL_BY_DB.get(db, CRITICAL_FIELDS) if v[f] < CRITICAL_MIN]
    pct = lambda d: {k: round(100 * v, 1) if not k.startswith("_") else v for k, v in d.items()}  # noqa: E731
    return {"by_db": {k: pct(v) for k, v in by_db.items()}, "by_file": {k: pct(v) for k, v in by_file.items()},
            "critical": CRITICAL_FIELDS, "critical_by_db": CRITICAL_BY_DB, "critical_min": int(100 * CRITICAL_MIN), "critical_low": low}


# ------------------------------------------------------ términos de la ecuación de búsqueda
_FIELD_TAG = re.compile(r"\b(TITLE-ABS-KEY|TITLE-ABS|TITLE|ABS|KEY|AUTHKEY|INDEXTERMS|ALL|TS|TI|AB|AK|KP|ALL)\s*=?\s*",
                        re.I)
_LIMITS = re.compile(r"\b(AND\s+(NOT\s+)?)?(LIMIT-TO|EXCLUDE|PUBYEAR|DOCTYPE|LANGUAGE|SUBJAREA|SRCTYPE|PUBSTAGE|"
                     r"OA|AFFILCOUNTRY|EXACTKEYWORD|PY|DT|LA|WC|SU|CU|OG|SO|DOP)\b\s*(=|>|<|>=|<=)?\s*"
                     r"(\((?:[^()]|\([^()]*\))*\)|\d{4}|\"[^\"]*\")", re.I)
_OPS = {"and", "or", "not", "near", "same", "pre", "w", "and not"}


def openalex_query(q: str) -> str:
    """Texto de búsqueda de OpenAlex a partir de lo que pegó el usuario: la consulta o el enlace de openalex.org
    (se toma el valor de search= o de *.search: dentro de filter=)."""
    from urllib.parse import parse_qs, unquote, urlparse
    q = (q or "").strip()
    if not re.match(r"^https?://", q):
        return q
    qs = parse_qs(urlparse(q).query)
    if qs.get("search"):
        return qs["search"][0]
    for f in qs.get("filter", []):
        m = re.search(r"(?:^|,)[\w.]*search[\w.]*:(.*?)(?=,[a-z_.]+:|$)", unquote(f))
        if m:
            return m.group(1)
    return ""


def extract_query_terms(*equations: str) -> list[str]:
    """Términos de las ecuaciones de búsqueda (Scopus/WoS) sin operadores, comodines, etiquetas de campo ni
    límites; se conservan las expresiones compuestas entre comillas. Se omiten los términos excluidos (NOT)."""
    terms = []
    for eq in equations:
        if not eq or not eq.strip():
            continue
        q = _LIMITS.sub(" ", eq)
        q = _FIELD_TAG.sub(" ", q)
        # quitar los grupos excluidos: NOT (…) o AND NOT (…), y NOT término
        while True:
            m = re.search(r"\bNOT\s*\(", q, re.I)
            if not m:
                break
            depth, i = 0, m.end() - 1
            while i < len(q):
                depth += q[i] == "("
                depth -= q[i] == ")"
                if depth == 0:
                    break
                i += 1
            q = q[:m.start()] + " " + q[i + 1:]
        q = re.sub(r"\bNOT\s+(\"[^\"]*\"|\S+)", " ", q, flags=re.I)
        for ph in re.findall(r"[\"{]([^\"}]+)[\"}]", q):
            t = re.sub(r"[*?$]", "", ph).strip().lower()
            if t:
                terms.append(re.sub(r"\s+", " ", t))
        q = re.sub(r"[\"{][^\"}]*[\"}]", " ", q)
        for tok in re.split(r"[\s()]+", q):
            t = re.sub(r"[*?$]", "", tok).strip().lower()
            t = re.sub(r"^(w|pre|near)/\d+$", "", t)
            if t and t not in _OPS and not re.fullmatch(r"[\d/=<>-]+", t) and len(t) > 1:
                terms.append(t)
    return list(dict.fromkeys(terms))
