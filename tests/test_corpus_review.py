"""Revisión opcional del corpus: términos de exclusión, artículos clave (DOI) y grupos temáticos."""
import pandas as pd
import pytest

from bibliotopic import io as bio
from bibliotopic import pipeline


def _df():
    return pd.DataFrame({
        "TI": ["Heavy metal fans and identity", "Cadmium accumulation in soils", "Metal music lyrics",
               "Soil-borne heavy metals", "Fertilizer trials"],
        "AB": ["band music", "heavy metal soil uptake", "song", "lead contamination", "yield"],
        "DE": ["", "", "", "", ""], "ID": ["", "", "", "", ""],
        "PY": [2010, 2011, 2012, 2013, 2014], "DT": ["Article"] * 5, "LA": ["English"] * 5,
        "DI": ["10.1/a", "10.1/b", "10.1/c", "", "10.1/e"]})


def test_term_pattern_truncation_and_phrases():
    d = _df()
    assert list(bio.match_terms(d, ["soil*"])) == [False, True, False, True, False]
    assert list(bio.match_terms(d, ["cadmium", "lead contamination"])) == [False, True, False, True, False]
    assert list(bio.match_terms(d, ["metal"])) == [True, True, True, False, False]  # «metals» no: palabra completa
    assert not bio.match_terms(d, []).any()


def test_apply_filters_excludes_off_topic_and_reports_step():
    dfb, dfm, steps = bio.apply_filters(_df(), doc_types=["Article"], languages=["English"],
                                        exclude_terms=["cadmium", "soil*"])
    assert len(dfb) == 3
    assert ("Off-topic (exclusion terms)", 2, "excluded") in steps


def test_doi_list_normalises():
    assert bio.doi_list("https://doi.org/10.1/A\ndoi: 10.2/b.\nnot-a-doi\n10.1/a") == ["10.1/a", "10.2/b"]


@pytest.fixture(scope="module")
def loaded(corpus_files):
    S = pipeline.Session()
    assert S.load(corpus_files)["ok"]
    return S


def test_key_dois_status(loaded):
    S = loaded
    real = [d for d in S.merged["DI"].dropna() if d][:3]
    ymax = int(S.merged.loc[S.merged["DI"] == real[2], "PY"].iloc[0]) - 1
    cfg = pipeline.resolve_config({"config_version": 2, "year_max": ymax})
    kc = S.check_key_dois(real + ["10.9999/missing"], cfg)
    tab = kc["table"].set_index("DOI")
    assert tab.loc["10.9999/missing", "Status"] == "Not retrieved"
    assert tab.loc[real[2], "Status"] == "Excluded" and "outside the analysis period" in tab.loc[real[2], "Reason"]
    assert kc["n"] == 4 and kc["retrieved"] == 3


def test_topic_groups_and_preview(loaded):
    g = loaded.topic_groups(["coffee"], k=3)
    assert len(g["groups"]) == 3 and sum(x["size"] for x in g["groups"]) == g["n"]
    pv = loaded.exclusion_preview(["fungicide"])
    assert 0 < pv["n"] < pv["of"]
