"""OpenAlex como tercera fuente: lectura (texto con etiquetas WoS y CSV), normalización y fusión.

Las muestras de tests/data/openalex_sample.* son 39 registros reales de OpenAlex (datos CC0) sobre cadmio en
cacao (2023), escritas con el formato descrito en la ayuda de OpenAlex para sus exportaciones."""
from pathlib import Path


from bibliotopic import io as bio
from bibliotopic.report import overlap_sentence

DATA = Path(__file__).parent / "data"


def load(name):
    return bio.read_file(name, (DATA / name).read_bytes())


def test_formats_detected_as_openalex():
    for name, fmt in (("openalex_sample.txt", "openalex_txt"), ("openalex_sample.csv", "openalex_csv")):
        df, f = load(name)
        assert f == fmt and len(df) == 39 and set(df["DB"]) == {"OpenAlex"}


def test_openalex_fields_normalized():
    df, _ = load("openalex_sample.txt")
    r = df[df["UT"] == "W4364374279"].iloc[0]
    assert r["DE"] == "" and r["ID"].startswith("cadmium; cocoa beans")  # palabras clave de OpenAlex -> ID
    assert r["CR"] == ""  # identificadores W… no se usan en cocitación
    assert r["AU"].startswith("THOMAS E; ATKINSON R")  # «Evert Thomas» -> apellido e inicial
    assert set(df["LA"]) <= {"English", "Spanish", "French"}  # códigos ISO -> nombres
    assert {"Article", "Review"} <= set(df["DT"])
    assert 0.5 < (df["AB"] != "").mean() < 1  # parte de los registros sin resumen


def test_wos_file_not_mistaken_for_openalex():
    txt = "FN Clarivate\nVR 1.0\nPT J\nAU Smith, J\nTI A title\nPY 2020\nUT WOS:000123456700001\nER\nEF\n"
    assert bio.detect_format(txt) == "wos_plain"


def test_curated_record_is_base_and_openalex_fills_gaps():
    oa, _ = load("openalex_sample.txt")
    one = oa[oa["UT"] == "W4364374279"].iloc[0]
    sc = oa.iloc[[0]].copy()
    sc[["DB", "UT", "AB", "DE", "TC"]] = ["Scopus", "2-s2.0-1", "", "cadmium; cacao", 50]
    sc["DI"] = one["DI"]
    m, st = bio.merge([sc, oa])
    r = m[m["DI"] == one["DI"]].iloc[0]
    assert r["DB"] == "Scopus" and r["DB_SOURCES"] == "Scopus+OpenAlex"
    assert r["DE"] == "cadmium; cacao" and r["AB"] == one["AB"]  # resumen completado desde OpenAlex
    assert r["TC"] == max(50, one["TC"]) and "TC_OpenAlex" in m
    assert st["overlap"]["OpenAlex"] == 38


def test_audit_does_not_block_on_structural_gaps():
    oa, _ = load("openalex_sample.txt")
    low = bio.field_audit([oa])["critical_low"]
    assert not any(x["field"] in ("DE", "AB") for x in low)


def test_overlap_sentence_three_sources():
    ov = {"WoS+Scopus+OpenAlex": 10, "Scopus+OpenAlex": 4, "WoS": 3, "Scopus": 5, "OpenAlex": 40}
    s = overlap_sentence(ov, {"WoS": 1, "Scopus": 1, "OpenAlex": 1})
    assert "10 estaban indexados en las tres bases" in s and "40 solo en OpenAlex" in s
    assert overlap_sentence({"WoS+Scopus": 2, "WoS": 1, "Scopus": 1}, {"WoS": 1, "Scopus": 1}).startswith(
        "Del total de registros únicos, 2 estaban indexados en ambas bases, 1 solo en WoS y 1 solo en Scopus")


def test_openalex_doctypes():
    assert bio.canonical_doctype("book-chapter") == "Book chapter"
    assert bio.canonical_doctype("preprint") == "Other"
    assert bio.canonical_doctype("article") == "Article"


def test_website_csv_default_columns():
    """Cabecera real de la exportación CSV de openalex.org con las columnas por defecto (diciembre de 2026)."""
    df, fmt = load("openalex_web_default.csv")
    assert fmt == "openalex_csv" and len(df) == 3 and set(df["DB"]) == {"OpenAlex"}
    assert df["TI"].str.len().gt(0).all() and df["PY"].notna().all() and df["TC"].notna().all()
    assert df["AU"].iloc[0].startswith("SZYJA M")
    low = {x["field"] for x in bio.field_audit([df])["critical_low"]}
    assert {"LA", "DT"} <= low  # sin idioma ni tipo: la auditoría pide exportar más columnas


def test_website_txt_real_export():
    """Exportación Text (.txt) real de openalex.org (diciembre de 2026): sin resumen, palabras clave ni
    referencias; afiliaciones «[Autor] Institución, BR» con el país en código de dos letras."""
    from bibliotopic import biblio as bb
    df, fmt = load("openalex_web.txt")
    assert fmt == "openalex_txt" and len(df) == 25
    assert (df["AB"] == "").all() and (df["DE"] == "").all()
    assert df["UT"].iloc[0] == "W2996456259" and df["LA"].iloc[0] == "English"
    assert df["C1"].iloc[0].endswith("University of Kaiserslautern, Germany")
    assert "[Juca Ulhôa Cintra Paes da Cunha]" not in df["C1"].iloc[6]  # autor sin afiliación
    d = bb.add_country_columns(df)
    assert d["RP_COUNTRY"].iloc[0] == "Germany" and (d["RP_COUNTRY"] == "Brazil").sum() >= 15


def test_txt_completed_with_csv_of_same_search():
    """El .txt (sin resumen) y el CSV (sin DOI ni idioma) de la misma búsqueda se combinan antes de la fusión:
    cada documento cuenta una sola vez y reúne los campos de ambos."""
    t, ft = load("openalex_web.txt")
    c, fc = load("openalex_web_default.csv")
    frames, n = bio.combine_openalex([t, c], [ft, fc])
    assert n == 3 and len(frames) == 1 and len(frames[0]) == 25
    m, st = bio.merge(frames)[:2]
    assert st["duplicates_removed"] == 0 and len(m) == 25
    r = m[m["UT"] == "W2996456259"].iloc[0]
    assert r["AB"].startswith("Biological soil crusts") and r["DI"] == "10.3389/fevo.2019.00482"


def test_compound_surnames_taken_from_curated_bases():
    """Un autor de OpenAlex («Artur Gonçalves de Souza Menezes») toma la forma que tiene en WoS o Scopus
    («GONCALVES DE SOUZA MENEZES A», «NIKO KAVOURAS EAQ»); guiones tipográficos -> «-»."""
    t, _ = load("openalex_web.txt")
    w = t.iloc[:1].copy()
    w["DB"], w["TI"], w["DI"], w["UT"] = "WoS", "Otro trabajo", "10.1/x", "WOS:1"
    w["AU"] = "GONCALVES DE SOUZA MENEZES A; NIKO KAVOURAS EAQ"
    m, st = bio.merge([t, w])[:2]
    assert st["openalex_names_harmonized"] >= 2
    assert "GONCALVES DE SOUZA MENEZES A" in m[m["UT"] == "W2996456259"].iloc[0]["AU"]
    assert m[m["UT"] == "W4406891498"].iloc[0]["AU"].startswith("NIKO KAVOURAS EAQ")
    assert "TUN-GARRIDO J" in m[m["UT"] == "W2996407785"].iloc[0]["AU"]


def test_country_codes_without_commas():
    from bibliotopic import biblio as bb
    for code, name in (("BO", "Bolivia"), ("VE", "Venezuela"), ("CD", "DR Congo"), ("EC", "Ecuador")):
        n = bio._country_name(code)
        assert "," not in n and bb.countries_in("[X] Univ, " + n) == [name]


def test_arun_when_vocabulary_smaller_than_k():
    """Corpus pequeño (p. ej., solo OpenAlex): con k mayor que el vocabulario, Arun2010 no debe fallar."""
    import numpy as np
    from bibliotopic.lda_model import arun
    r = np.random.default_rng(0)
    v = arun(r.dirichlet(np.ones(37), 40), r.dirichlet(np.ones(40), 98), r.integers(20, 200, 98).astype(float))
    assert np.isfinite(v)


def test_small_corpus_bertopic_rules():
    """Corpus pequeño: tamaño mínimo de grupo máx(5, N/4) por debajo de 60 documentos; sin temas, c-TF-IDF vacío
    en vez de un error de scipy."""
    import numpy as np
    import scipy.sparse as sp
    from bibliotopic.bert_model import auto_min_cluster_size, class_counts, ctfidf
    assert auto_min_cluster_size(24) == 6 and auto_min_cluster_size(1000) == 15 and auto_min_cluster_size(4000) == 20
    W, idf = ctfidf(class_counts(sp.csr_matrix(np.ones((4, 7))), np.full(4, -1), []))
    assert W.shape == (0, 7) and idf.shape == (7,)
