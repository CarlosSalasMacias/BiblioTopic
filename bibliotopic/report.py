"""Borrador del manuscrito (Métodos y Resultados) en español; título, figuras y tablas en inglés."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd
from docx import Document

from . import io as bio
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

REFS = {
    "aria": "Aria, M., & Cuccurullo, C. (2017). bibliometrix: An R-tool for comprehensive science mapping analysis. Journal of Informetrics, 11(4), 959–975. https://doi.org/10.1016/j.joi.2017.08.007",
    "arun": "Arun, R., Suresh, V., Veni Madhavan, C. E., & Narasimha Murthy, M. N. (2010). On finding the natural number of topics with latent Dirichlet allocation: Some observations. In Advances in Knowledge Discovery and Data Mining (PAKDD 2010), LNCS 6118 (pp. 391–402). Springer.",
    "blei": "Blei, D. M., Ng, A. Y., & Jordan, M. I. (2003). Latent Dirichlet allocation. Journal of Machine Learning Research, 3, 993–1022.",
    "blondel": "Blondel, V. D., Guillaume, J.-L., Lambiotte, R., & Lefebvre, E. (2008). Fast unfolding of communities in large networks. Journal of Statistical Mechanics: Theory and Experiment, 2008(10), P10008.",
    "bouma": "Bouma, G. (2009). Normalized (pointwise) mutual information in collocation extraction. Proceedings of the Biennial GSCL Conference, 31–40.",
    "bradford": "Bradford, S. C. (1934). Sources of information on specific subjects. Engineering, 137, 85–86.",
    "campello": "Campello, R. J. G. B., Moulavi, D., & Sander, J. (2013). Density-based clustering based on hierarchical density estimates. In Advances in Knowledge Discovery and Data Mining (PAKDD 2013), LNCS 7819 (pp. 160–172). Springer.",
    "cao": "Cao, J., Xia, T., Li, J., Zhang, Y., & Tang, S. (2009). A density-based method for adaptive LDA model selection. Neurocomputing, 72(7–9), 1775–1781.",
    "deveaud": "Deveaud, R., SanJuan, E., & Bellot, P. (2014). Accurate and effective latent concept modeling for ad hoc information retrieval. Document Numérique, 17(1), 61–84.",
    "dieng": "Dieng, A. B., Ruiz, F. J. R., & Blei, D. M. (2020). Topic modeling in embedding spaces. Transactions of the Association for Computational Linguistics, 8, 439–453.",
    "gabriel": "Gabriel, K. R. (1971). The biplot graphic display of matrices with application to principal component analysis. Biometrika, 58(3), 453–467.",
    "galindo": "Galindo, M. P. (1986). Una alternativa de representación simultánea: HJ-Biplot. Qüestiió, 10(1), 13–23.",
    "griffiths": "Griffiths, T. L., & Steyvers, M. (2004). Finding scientific topics. Proceedings of the National Academy of Sciences, 101(suppl. 1), 5228–5235.",
    "grootendorst": "Grootendorst, M. (2022). BERTopic: Neural topic modeling with a class-based TF-IDF procedure. arXiv:2203.05794.",
    "hoffman": "Hoffman, M., Bach, F., & Blei, D. (2010). Online learning for latent Dirichlet allocation. Advances in Neural Information Processing Systems, 23, 856–864.",
    "hubert": "Hubert, L., & Arabie, P. (1985). Comparing partitions. Journal of Classification, 2(1), 193–218.",
    "kuhn": "Kuhn, H. W. (1955). The Hungarian method for the assignment problem. Naval Research Logistics Quarterly, 2(1–2), 83–97.",
    "lotka": "Lotka, A. J. (1926). The frequency distribution of scientific productivity. Journal of the Washington Academy of Sciences, 16(12), 317–323.",
    "mcinnes17": "McInnes, L., Healy, J., & Astels, S. (2017). hdbscan: Hierarchical density based clustering. Journal of Open Source Software, 2(11), 205.",
    "mcinnes18": "McInnes, L., Healy, J., & Melville, J. (2018). UMAP: Uniform manifold approximation and projection for dimension reduction. arXiv:1802.03426.",
    "mimno": "Mimno, D., Wallach, H. M., Talley, E., Leenders, M., & McCallum, A. (2011). Optimizing semantic coherence in topic models. Proceedings of EMNLP 2011, 262–272.",
    "bibliotopic": "Salas-Macías, C. A., & Montes-Escobar, K. (2026). BiblioTopic: Browser-based bibliometrics and comparative topic modelling (LDA and BERTopic) for Web of Science and Scopus corpora (Version {version}) [Computer software]. Zenodo. https://doi.org/[completar]",
    "montes23": "Montes-Escobar, K., De la Hoz-M, J., Barreiro-Linzán, M. D., Fonseca-Restrepo, C., Lapo-Palacios, M. Á., Verduga-Alcívar, D. A., & Salas-Macias, C. A. (2023). Trends in agroforestry research from 1993 to 2022: A topic model using latent Dirichlet allocation and HJ-Biplot. Mathematics, 11(10), 2250. https://doi.org/10.3390/math11102250",
    "abril24": "Abril-Espin, E., Montes-Escobar, K., de la Hoz-M, J., Garcés-Fiallos, F. R., & Salas-Macias, C. A. (2024). Exploring global trends in scientific research on Rubus glaucus Benth.: A comprehensive analysis integrating bibliometrics, LDA, and HJ-Biplot. Journal of Berry Research, 14(4), 287–300. https://doi.org/10.1177/18785093241284955",
    "salas26": "Salas-Macías, C. A., Montes-Escobar, K., Zamora-Ledezma, E., Fonseca-Restrepo, C., & de la Hoz-M, J. (2026). The knowledge architecture of carbon markets: A 30-year global view. Social Sciences & Humanities Open, 13, 102827.",
    "montes26": "Montes-Escobar, K., Jarre-Castro, E., de la Hoz-M, J., Salas-Macias, C. A., Macias-Barberán, J., Intriago-Flor, F., Fonseca-Restrepo, C., & Pérez-Parra, J. C. (2026). Microplastics bioaccumulation and trophic transfer research (2010–2025): A bibliometric analysis using LDA and HJ-Biplot. Microplastics, 5(4), 213. https://doi.org/10.3390/microplastics5040213",
    "priem": "Priem, J., Piwowar, H., & Orr, R. (2022). OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts. arXiv:2205.01833. https://doi.org/10.48550/arXiv.2205.01833",
    "page": "Page, M. J., McKenzie, J. E., Bossuyt, P. M., Boutron, I., Hoffmann, T. C., Mulrow, C. D., et al. (2021). The PRISMA 2020 statement: An updated guideline for reporting systematic reviews. BMJ, 372, n71. https://doi.org/10.1136/bmj.n71",
    "pedregosa": "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.",
    "reimers": "Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. Proceedings of EMNLP-IJCNLP 2019, 3982–3992.",
    "vaneck": "van Eck, N. J., & Waltman, L. (2009). How to normalize cooccurrence data? An analysis of some well-known similarity measures. Journal of the American Society for Information Science and Technology, 60(8), 1635–1651. https://doi.org/10.1002/asi.21075",
    "ward": "Ward, J. H. (1963). Hierarchical grouping to optimize an objective function. Journal of the American Statistical Association, 58(301), 236–244. https://doi.org/10.1080/01621459.1963.10500845",
    "rousseeuw": "Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, 20, 53–65. https://doi.org/10.1016/0377-0427(87)90125-7",
    "bh": "Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: A practical and powerful approach to multiple testing. Journal of the Royal Statistical Society: Series B (Methodological), 57(1), 289–300. https://doi.org/10.1111/j.2517-6161.1995.tb02031.x",
    "belford18": "Belford, M., Mac Namee, B., & Greene, D. (2018). Stability of topic modeling via matrix factorization. Expert Systems with Applications, 91, 159–169. https://doi.org/10.1016/j.eswa.2017.08.047",
    "hosseiny23": "Hosseiny Marani, A., & Baumer, E. P. S. (2023). A review of stability in topic modeling: Metrics for assessing and techniques for improving stability. ACM Computing Surveys. https://doi.org/10.1145/3623269",
    "glaser17": "Gläser, J., Glänzel, W., & Scharnhorst, A. (2017). Same data—different results? Towards a comparative approach to the identification of thematic structures in science. Scientometrics, 111(2), 981–998. https://doi.org/10.1007/s11192-017-2296-z",
    "velden17": "Velden, T., Boyack, K. W., Gläser, J., Koopman, R., Scharnhorst, A., & Wang, S. (2017). Comparison of topic extraction approaches and their results. Scientometrics, 111(2), 1169–1221. https://doi.org/10.1007/s11192-017-2306-1",
    "magsarjav25": "Magsarjav, S., Humphries, M., Tuke, S. J., & Mitchell, L. (2025). Quantifying consistency and accuracy of latent Dirichlet allocation. arXiv. https://doi.org/10.48550/arXiv.2511.12850",
    "spearman": "Spearman, C. (1904). The proof and measurement of association between two things. The American Journal of Psychology, 15(1), 72–101. https://doi.org/10.2307/1412159",
    "greene": "Greene, D., O'Callaghan, D., & Cunningham, P. (2014). How many topics? Stability analysis for topic models. In Machine Learning and Knowledge Discovery in Databases (ECML PKDD 2014) (pp. 498–513). Springer. https://doi.org/10.1007/978-3-662-44848-9_32",
    "mann45": "Mann, H. B. (1945). Nonparametric tests against trend. Econometrica, 13(3), 245–259. https://doi.org/10.2307/1907187",
    "shaowu89": "Shao, J., & Wu, C. F. J. (1989). A general theory for jackknife variance estimation. The Annals of Statistics, 17(3), 1176–1197. https://doi.org/10.1214/aos/1176347263",
    "hamed98": "Hamed, K. H., & Rao, A. R. (1998). A modified Mann-Kendall trend test for autocorrelated data. Journal of Hydrology, 204(1–4), 182–196. https://doi.org/10.1016/S0022-1694(97)00125-X",
    "sen68": "Sen, P. K. (1968). Estimates of the regression coefficient based on Kendall's tau. Journal of the American Statistical Association, 63(324), 1379–1389. https://doi.org/10.1080/01621459.1968.10480934",
    "cohen60": "Cohen, J. (1960). A coefficient of agreement for nominal scales. Educational and Psychological Measurement, 20(1), 37–46. https://doi.org/10.1177/001316446002000104",
    "fleiss": "Fleiss, J. L. (1971). Measuring nominal scale agreement among many raters. Psychological Bulletin, 76(5), 378–382. https://doi.org/10.1037/h0031619",
    "kessler": "Kessler, M. M. (1963). Bibliographic coupling between scientific papers. American Documentation, 14(1), 10–25. https://doi.org/10.1002/asi.5090140103",
    "efron87": "Efron, B. (1987). Better bootstrap confidence intervals. Journal of the American Statistical Association, 82(397), 171–185. https://doi.org/10.1080/01621459.1987.10478410",
    "efron": "Efron, B., & Tibshirani, R. J. (1993). An introduction to the bootstrap. Chapman & Hall/CRC.",
    "mann": "Mann, H. B., & Whitney, D. R. (1947). On a test of whether one of two random variables is stochastically larger than the other. The Annals of Mathematical Statistics, 18(1), 50–60.",
    "chang": "Chang, J., Boyd-Graber, J., Gerrish, S., Wang, C., & Blei, D. M. (2009). Reading tea leaves: How humans interpret topic models. Advances in Neural Information Processing Systems, 22, 288–296.",
    "hayes": "Hayes, A. F., & Krippendorff, K. (2007). Answering the call for a standard reliability measure for coding data. Communication Methods and Measures, 1(1), 77–89. https://doi.org/10.1080/19312450709336664",
    "callon": "Callon, M., Courtial, J. P., & Laville, F. (1991). Co-word analysis as a tool for describing the network of interactions between basic and technological research: The case of polymer chemistry. Scientometrics, 22(1), 155–205.",
    "cobo": "Cobo, M. J., López-Herrera, A. G., Herrera-Viedma, E., & Herrera, F. (2011). An approach for detecting, quantifying, and visualizing the evolution of a research field: A practical application to the Fuzzy Sets Theory field. Journal of Informetrics, 5(1), 146–166. https://doi.org/10.1016/j.joi.2010.10.002",
    "small": "Small, H. (1973). Co-citation in the scientific literature: A new measure of the relationship between two documents. Journal of the American Society for Information Science, 24(4), 265–269.",
    "montazeri": "Montazeri, A., Mohammadi, S., Hesari, P. M., Ghaemi, M., Riazi, H., & Sheikhi-Mobarakeh, Z. (2023). Preliminary guideline for reporting bibliometric reviews of the biomedical literature (BIBLIO): A minimum requirements. Systematic Reviews, 12, 239. https://doi.org/10.1186/s13643-023-02410-2",
    "strehl": "Strehl, A., & Ghosh, J. (2002). Cluster ensembles: A knowledge reuse framework for combining multiple partitions. Journal of Machine Learning Research, 3, 583–617.",
}


def fp(p):
    """«= 0.027» o «< 0.001»: mismo formato de p en el texto y en las tablas (stats.fmt_p)."""
    from .stats import fmt_p
    t = fmt_p(p)
    return t if t.startswith("<") or t == "n.a." else "= " + t


def f(x, d=2):
    """Número con punto decimal y separador de miles con espacio fino."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n.d."
    if isinstance(x, (int, np.integer)) or float(x).is_integer() and d == 0:
        return f"{int(x):,}".replace(",", " ")
    return f"{x:,.{d}f}".replace(",", " ")


def enum_es(items):
    items = [str(i) for i in items]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " y " + items[-1]


def overlap_sentence(ov: dict, by_db: dict) -> str:
    """Frase de solapamiento entre bases a partir de DB_SOURCES («WoS+Scopus», «Scopus+OpenAlex»...)."""
    dbs = [d for d in bio.DBS if d in by_db]
    if len(dbs) < 2 or not ov:
        return ""

    def n_(cond):
        return sum(v for k, v in ov.items() if cond(set(k.split("+"))))
    only = enum_es([f"{f(n_(lambda s_, d=d: s_ == {d}), 0)} solo en {d}" for d in dbs])
    def est(n):
        return f"{f(n, 0)} {'estaba indexado' if n == 1 else 'estaban indexados'}"
    if len(dbs) == 2:
        return (f"Del total de registros únicos, {est(n_(lambda s_: len(s_) == 2))} en ambas "
                f"bases, {only}, lo que justifica el uso combinado de ambas fuentes.")
    return (f"Del total de registros únicos, {est(n_(lambda s_: len(s_) == 3))} en las tres "
            f"bases, {f(n_(lambda s_: len(s_) == 2), 0)} en dos de ellas, {only}, lo que justifica el uso "
            "combinado de las fuentes.")


def pl(n, sing, plur):
    return f"{n} {sing if n == 1 else plur}"


def _short(label):
    return label.split(":", 1)[1].strip() if ":" in label else label


class Writer:
    def __init__(self, title):
        self.doc = Document()
        st = self.doc.styles["Normal"]
        st.font.name = "Times New Roman"
        st.font.size = Pt(12)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        st.font.color.rgb = RGBColor(0, 0, 0)
        # Títulos y subtítulos en negro y en la misma fuente (los estilos por defecto de Word son azules)
        sizes = {"Title": 15, "Heading 1": 14, "Heading 2": 12, "Heading 3": 12, "Heading 4": 12}
        for name, size in sizes.items():
            hs = self.doc.styles[name]
            hs.font.name = "Times New Roman"
            hs.font.size = Pt(size)
            hs.font.bold = True
            hs.font.italic = name in ("Heading 3", "Heading 4")
            hs.font.color.rgb = RGBColor(0, 0, 0)
            rpr = hs.element.get_or_add_rPr()
            fonts = rpr.find(qn("w:rFonts"))
            if fonts is None:
                fonts = OxmlElement("w:rFonts")
                rpr.append(fonts)
            for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                fonts.set(qn(a), "Times New Roman")
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                fonts.attrib.pop(qn(a), None)
            if name == "Title":
                pbdr = hs.element.get_or_add_pPr().find(qn("w:pBdr"))
                if pbdr is not None:
                    pbdr.getparent().remove(pbdr)
        for s in self.doc.sections:
            s.left_margin = s.right_margin = Cm(2.5)
        self.fig_n, self.tab_n = 0, 0
        self.fig_no, self.tab_no = {}, {}
        p = self.doc.add_paragraph()
        r = p.add_run(title)
        r.bold = True
        r.font.size = Pt(15)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def note(self, text):
        p = self.doc.add_paragraph()
        r = p.add_run(text)
        r.italic = True
        r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        return p

    def h(self, text, level=1):
        self.doc.add_heading(text, level=level)

    def p(self, *chunks):
        """chunks: str o ('texto', 'hl') para resaltar lo que los autores deben revisar."""
        par = self.doc.add_paragraph()
        par.paragraph_format.first_line_indent = Cm(0.75)
        par.paragraph_format.line_spacing = 1.5
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for c in chunks:
            if isinstance(c, tuple):
                r = par.add_run(c[0])
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            else:
                par.add_run(c)
        return par

    def reserve(self, figs, tabs):
        for k in figs:
            self.fig_n += 1
            self.fig_no[k] = self.fig_n
        for k in tabs:
            self.tab_n += 1
            self.tab_no[k] = self.tab_n

    def reserve_figs(self, keys, composites):
        """Numera figuras; las que forman parte de una compuesta comparten número con letra (3a, 3b)."""
        panel_of = {k: name for name, ks in composites.items() for k in ks}
        self.fig_entries, done = [], set()
        for k in keys:
            name = panel_of.get(k)
            if name:
                if name in done:
                    continue
                done.add(name)
                self.fig_n += 1
                for i, pk in enumerate(composites[name]):
                    self.fig_no[pk] = f"{self.fig_n}{chr(97 + i)}"
                self.fig_no[name] = str(self.fig_n)
                self.fig_entries.append(name)
            else:
                self.fig_n += 1
                self.fig_no[k] = str(self.fig_n)
                self.fig_entries.append(k)

    def F(self, k):
        return f"Figura {self.fig_no[k]}"

    def T(self, k):
        return f"Tabla {self.tab_no[k]}"

    def figure(self, key, path, caption, width=15.5):
        self.doc.add_picture(path, width=Cm(width))
        self.doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        p = self.doc.add_paragraph()
        r = p.add_run(f"Figure {self.fig_no[key]}. ")
        r.bold = True
        p.add_run(caption).font.size = Pt(10)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    def table(self, key, df: pd.DataFrame, caption, note=None, font=8.5):
        p = self.doc.add_paragraph()
        r = p.add_run(f"Table {self.tab_no[key]}. ")
        r.bold = True
        p.add_run(caption)
        t = self.doc.add_table(rows=1, cols=len(df.columns))
        t.style = "Table Grid"
        for i, c in enumerate(df.columns):
            cell = t.rows[0].cells[i]
            cell.text = str(c)
            for run in cell.paragraphs[0].runs:
                run.bold = True
                run.font.size = Pt(font)
        for row in df.itertuples(index=False):
            cells = t.add_row().cells
            for i, v in enumerate(row):
                if isinstance(v, float):
                    v = "" if np.isnan(v) else (f"{v:.3f}" if abs(v) < 10 else f"{v:.1f}")
                cells[i].text = str(v)
                for run in cells[i].paragraphs[0].runs:
                    run.font.size = Pt(font)
        if note:
            q = self.doc.add_paragraph()
            q.add_run(note).font.size = Pt(9)
        self.doc.add_paragraph()


def _cluster_text(hj, attr="col_clusters", idx=None):
    lab = getattr(hj, attr, None)
    if lab is None:
        return ""
    names = list(hj.cols.index if attr == "col_clusters" else hj.rows.index)
    groups = {}
    for n_, k in zip(names, lab):
        groups.setdefault(int(k), []).append(str(n_))
    return "; ".join(f"conglomerado {k + 1}: {', '.join(v)}" for k, v in sorted(groups.items()))


def _biplot_associations(hj, top=3):
    """Para cada fila (periodo/país), columnas (temas) más alineadas en el plano 1-2."""
    R = hj.rows.iloc[:, :2].values
    C = hj.cols.iloc[:, :2].values
    Rn = R / (np.linalg.norm(R, axis=1, keepdims=True) + 1e-12)
    Cn = C / (np.linalg.norm(C, axis=1, keepdims=True) + 1e-12)
    cos = Rn @ Cn.T
    return {hj.rows.index[i]: [hj.cols.index[j] for j in np.argsort(-cos[i])[:top]]
            for i in range(len(R))}


SECTIONS = {
    "methods": "Materiales y métodos",
    "results": "Resultados",
    "tables": "Tablas (en inglés)",
    "figures": "Figuras (en inglés)",
    "references": "Referencias de los métodos",
    "discussion": "Discusión (borrador con IA; requiere clave de API)",
    "checklist": "Lista de verificación de reporte y declaración de disponibilidad",
}

CITE_NAMES = {
    "aria": "Aria y Cuccurullo, 2017", "arun": "Arun et al., 2010", "blei": "Blei et al., 2003",
    "blondel": "Blondel et al., 2008", "bouma": "Bouma, 2009", "bradford": "Bradford, 1934",
    "campello": "Campello et al., 2013", "cao": "Cao et al., 2009", "deveaud": "Deveaud et al., 2014",
    "dieng": "Dieng et al., 2020", "gabriel": "Gabriel, 1971", "galindo": "Galindo, 1986",
    "griffiths": "Griffiths y Steyvers, 2004", "grootendorst": "Grootendorst, 2022",
    "hoffman": "Hoffman et al., 2010", "hubert": "Hubert y Arabie, 1985", "kuhn": "Kuhn, 1955",
    "lotka": "Lotka, 1926", "mcinnes18": "McInnes et al., 2018", "mimno": "Mimno et al., 2011",
    "bibliotopic": "Salas-Macías & Montes-Escobar, 2026", "montes23": "Montes-Escobar et al., 2023", "abril24": "Abril-Espin et al., 2024",
    "salas26": "Salas-Macías et al., 2026", "montes26": "Montes-Escobar et al., 2026",
    "page": "Page et al., 2021", "priem": "Priem et al., 2022", "pedregosa": "Pedregosa et al., 2011",
    "reimers": "Reimers y Gurevych, 2019", "strehl": "Strehl y Ghosh, 2002",
    "vaneck": "van Eck y Waltman, 2009", "ward": "Ward, 1963", "rousseeuw": "Rousseeuw, 1987",
    "efron": "Efron y Tibshirani, 1993", "greene": "Greene et al., 2014", "belford18": "Belford et al., 2018",
    "hosseiny23": "Hosseiny Marani y Baumer, 2023", "glaser17": "Gläser et al., 2017", "velden17": "Velden et al., 2017",
    "magsarjav25": "Magsarjav et al., 2025", "spearman": "Spearman, 1904", "mann45": "Mann, 1945",
    "sen68": "Sen, 1968", "hamed98": "Hamed y Rao, 1998", "shaowu89": "Shao y Wu, 1989", "fleiss": "Fleiss, 1971", "cohen60": "Cohen, 1960", "kessler": "Kessler, 1963", "efron87": "Efron, 1987", "bh": "Benjamini y Hochberg, 1995", "mann": "Mann y Whitney, 1947", "chang": "Chang et al., 2009",
    "hayes": "Hayes y Krippendorff, 2007", "callon": "Callon et al., 1991", "cobo": "Cobo et al., 2011",
    "small": "Small, 1973", "montazeri": "Montazeri et al., 2023",
}

FIG_CAPTIONS = {
    "prisma": "Flow diagram of record identification, deduplication and screening (adapted from PRISMA 2020).",
    "annual": "Annual scientific production.",
    "sources": "Most relevant sources by number of documents.",
    "authors": "Most productive authors.",
    "countries": "Most productive countries by corresponding author; SCP: single-country publications; MCP: multiple-country publications.",
    "collab_map": "Country collaboration map. Fill: number of documents (log scale); lines: strongest international co-authorship links.",
    "collab": "Country collaboration network. Node size: number of documents; edge width: number of co-authored documents; colours: Louvain communities; layout based on association strength.",
    "kw": "Keyword co-occurrence network. Node size: occurrences; edge width: co-occurrences; colours: Louvain communities; layout based on association strength.",
    "ksel": "Selection of the number of LDA topics (K) with four normalised metrics. Dashed line: selected K.",
    "lda_words": "Top terms of the LDA topics (word–topic probability).",
    "lda_time": "Mean prevalence of LDA topics by period.",
    "hj_lda": "HJ-Biplot of periods (squares, joined chronologically) and LDA topics (vectors). Colours and {shapes}: topic clusters (Ward linkage; number of clusters selected by silhouette among non-overlapping solutions).",
    "bert_words": "Top terms of the BERTopic topics (c-TF-IDF weight).",
    "bert_map": "Two-dimensional UMAP projection of document embeddings coloured by BERTopic topic; grey: outliers.",
    "bert_time": "Prevalence of BERTopic topics by period.",
    "hj_bert": "HJ-Biplot of periods (squares, joined chronologically) and BERTopic topics (vectors). Colours and {shapes}: topic clusters (Ward linkage; number of clusters selected by silhouette among non-overlapping solutions).",
    "sim": "Cosine similarity between LDA and BERTopic topics; white boxes mark the optimal one-to-one matching.",
    "cont": "Document-level agreement: proportion of documents of each LDA dominant topic assigned to each BERTopic topic.",
    "trends": "Trend in the annual prevalence of each topic: Sen slope with its 95% confidence interval (OLS slope if the linear test was chosen). Colours follow the trend classification ({trend_test}, with Benjamini-Hochberg q < 0.05): warm, increasing; cool, decreasing; grey, no statistically significant trend. The slope interval is not adjusted for autocorrelation or multiple testing, so it may exclude zero for a topic without a significant trend. Exploratory description of the retrieved corpus.",
    "hj_country": "HJ-Biplot of the most productive countries (points, coloured by country cluster) and LDA topics (vectors, coloured by topic cluster); {shapes} enclose the country clusters (Ward linkage; number of clusters selected by silhouette among non-overlapping solutions).",
    "strategic": "Strategic map of LDA topics: growth (Sen slope of annual prevalence, the same estimator used to classify trends) versus impact (citations per year); bubble size: prevalence.",
    "callon": "Thematic map of keyword clusters (Callon centrality and density, rank-scaled); bubble size: occurrences.",
    "sankey": "Thematic evolution of keyword clusters across periods; flow width proportional to the inclusion index.",
    "cocit": "Co-citation network of the most cited references. Node size: local citations; colours: Louvain communities.",
}
FIG_ORDER = list(FIG_CAPTIONS)

TAB_CAPTIONS = {
    "T1_main_information": ("Main information about the corpus.", None),
    "T2_top_sources": ("Most relevant sources.", None),
    "T4_countries": ("Most productive countries (corresponding author).",
                     "SCP: single-country publications; MCP: multiple-country publications."),
    "T6_LDA_topics": ("Topics identified by LDA.",
                      "Prevalence: mean document–topic probability. Stability: mean cosine similarity "
                      "with matched topics across random seeds."),
    "T7_BERTopic_topics": ("Topics identified by BERTopic.", "Prevalence computed after outlier reassignment."),
    "T8_model_metrics": ("Comparison of model quality metrics.", None),
    "T9_topic_alignment": ("Alignment between LDA and BERTopic topics (Hungarian matching).",
                           "TRI: Topic Robustness Index = cosine × √(stability_LDA × stability_BERTopic)."),
    "T8b_inference": ("Statistical comparison of LDA and BERTopic (95% confidence intervals).",
                      "Coherence: bootstrap over topics; agreement (ARI, NMI): delete-d jackknife over documents; stability: "
                      "t-based CI over topics; tests: two-sided Mann-Whitney U on per-topic values (r = |Z|/√N)."),
    "T10_most_cited": ("Most cited documents in the corpus.", None),
    "T11_thematic_map": ("Thematic clusters of author keywords (Callon centrality and density).", None),
    "T12_expert_validation": ("Expert validation of the topics (mean and 95% CI across topics).",
                              "Word-intrusion precision: proportion of raters identifying the intruder word."),
    "T13_cocited_references": ("Most cited references (local citations).", None),
    "T12b_TRI_vs_experts": ("Spearman correlation between topic robustness (TRI) and expert ratings across matched "
                            "LDA–BERTopic pairs.", "Expert ratings of a pair: mean of its two topics. Cosine and mean "
                            "stability (geometric mean of both topics' stability) shown for comparison. Brackets: 95% "
                            "percentile bootstrap CI over pairs; Δρ rows: paired bootstrap of the difference."),
}
TAB_ORDER = ["T1_main_information", "T2_top_sources", "T4_countries", "T10_most_cited", "T13_cocited_references",
             "T11_thematic_map", "T6_LDA_topics", "T7_BERTopic_topics", "T8_model_metrics", "T8b_inference",
             "T9_topic_alignment", "T12_expert_validation", "T12b_TRI_vs_experts"]



def _country_text(R):
    """País del autor de correspondencia: origen del dato y porcentaje sin país."""
    d = R.dfb if getattr(R, "dfb", None) is not None else R.df
    if not R.has_countries or "RP_COUNTRY_SOURCE" not in d:
        return ""
    src = d["RP_COUNTRY_SOURCE"].value_counts()
    n = len(d)
    fa = int(src.get("First author affiliation", 0))
    na = int(src.get("Not available", 0))
    return ("El país de cada documento se asignó según la dirección del autor de correspondencia"
            + (f" o, cuando esta no estaba disponible, según la afiliación del primer autor ({f(100 * fa / n, 1)} % de "
               "los documentos)" if fa else "")
            + f"; el {f(100 * na / n, 1)} % de los documentos no pudo asignarse a ningún país. ")


def _keyword_text(R, cfg):
    km = getattr(R, "keyword_map", None)
    syn = getattr(R, "synonyms_used", None) or {}
    if km is None:
        return ""
    return ("Las palabras clave se normalizaron automáticamente (minúsculas, singular, variantes con guion o espacio "
            "y ortografía británica/estadounidense unificadas)"
            + (f" y se unificaron {pl(len(syn), 'sinónimo definido', 'sinónimos definidos')} por los autores" if syn else "")
            + ("; la tabla de equivalencias se proporciona como material suplementario." if len(km) else "."))


def _sens_text(ts):
    """Frase sobre la sensibilidad de la clasificación de tendencias (años con más documentos y ponderación)."""
    if ts is None or not len(ts):
        return ""
    a, w = ts.attrs.get("changed_alt", 0), ts.attrs.get("changed_wls", 0)
    n = len(ts)
    return (f" En el análisis de sensibilidad, la clasificación cambió en {pl(a, 'tema', 'temas')} de {n} al "
            f"considerar solo los años con al menos {ts.attrs.get('min_docs_alt')} documentos "
            f"({ts.attrs.get('n_years_alt')} años) y en {pl(w, 'tema', 'temas')} con la regresión ponderada por "
            "documentos por año.")


def _trend_text(labels, tr):
    """Frase de resultados sobre tendencias: pendientes con IC 95 % y sin afirmar estabilidad."""
    if tr is None:
        return ""
    if tr["Trend"].eq("Not estimable").all():
        return ("las tendencias no pudieron estimarse, porque menos de tres años alcanzaron el número mínimo "
                "de documentos.")

    test = str(tr["Test"].iloc[0]) if "Test" in tr and len(tr) else "OLS"
    mk = test.startswith("Mann-Kendall") and "Sen slope" in tr
    sc, lc, hc = ("Sen slope", "Sen CI low", "Sen CI high") if mk else ("Slope", "CI low", "CI high")
    qc = ("MK q-value (Hamed-Rao, BH)" if "Hamed" in test else "MK q-value (BH)") if mk else "q-value (BH)"
    qc = qc if qc in tr else "q-value (BH)"

    def item(i):
        # la pendiente y la q son las de la prueba con la que se clasificó el tema (Sen con Mann-Kendall)
        r = tr.iloc[i]
        return (f"{labels[i]} (pendiente{' de Sen' if mk else ''} = {f(100 * r[sc], 3)} puntos porcentuales por año; "
                f"IC 95 %: {f(100 * r[lc], 3)} a {f(100 * r[hc], 3)}; q {fp(r[qc])})")
    hot = [i for i in range(len(labels)) if tr["Trend"].iloc[i] == "Hot"]
    cold = [i for i in range(len(labels)) if tr["Trend"].iloc[i] == "Cold"]
    ne = int(tr["Trend"].eq("Not estimable").sum())
    if not hot and not cold:
        txt = ("ningún tema mostró una tendencia creciente ni decreciente estadísticamente significativa tras "
               "corregir por pruebas múltiples, lo que no implica que su prevalencia haya sido estable")
    else:
        parts = []
        if hot:
            parts.append(f"{pl(len(hot), 'tema mostró', 'temas mostraron')} una tendencia creciente "
                         f"({enum_es([item(i) for i in hot])})")
        if cold:
            parts.append(f"{pl(len(cold), 'tema mostró', 'temas mostraron')} una tendencia decreciente "
                         f"({enum_es([item(i) for i in cold])})")
        txt = enum_es(parts) + " estadísticamente significativa tras corregir por pruebas múltiples"
        rest = len(labels) - len(hot) - len(cold) - ne
        if rest:
            txt += ("; en el tema restante" if rest == 1 else f"; en los {rest} temas restantes")
            txt += " no se detectó una tendencia significativa, lo que no implica que su prevalencia haya sido estable"
    if ne:
        txt += f"; {pl(ne, 'tema no pudo estimarse', 'temas no pudieron estimarse')}"
    return txt + ". Estas tendencias describen el corpus recuperado y tienen carácter exploratorio."

def build(R, path, meta, sections=None):
    """meta: topic_name, title, query, search_date, embedding_tool.  sections: subconjunto de SECTIONS.
    Las tablas y figuras se numeran por orden de primera cita en el texto (requisito de Elsevier y de la mayoría
    de las revistas): una primera pasada registra el orden de las citas y la segunda numera con él; los
    elementos no citados van al final en su orden por defecto."""
    import io as _io
    _, order = _build(R, _io.BytesIO(), meta, sections)
    return _build(R, path, meta, sections, order)[0]


def _build(R, path, meta, sections=None, order=None):
    sections = set(sections or SECTIONS)
    cfg, df, lda, bert, T, FIG, X = R.cfg, R.df, R.lda, R.bert, R.tables, R.figs, R.facts
    C, info, ap = X.get("C"), X["info"], X["ap"]
    ms = R.merge_stats
    stab_on = R.on("stability")
    topic = (meta.get("topic_name") or "").strip() or _topic_phrase(R, meta)
    models = " and ".join(m for m, r in (("LDA", lda), ("BERTopic", bert)) if r is not None)
    title = meta.get("title") or propose_titles(R, meta)[0]
    W = Writer(title)
    W.note("Borrador generado automáticamente a partir de los datos. Los textos resaltados en amarillo "
           "requieren revisión de los autores expertos en la temática (en particular, las etiquetas "
           "de los temas). Título, figuras y tablas en inglés; texto en español.")
    comps = X.get("composites", {}) if meta.get("composite", True) else {}
    tab_keys = [k for k in TAB_ORDER if k in T]
    fig_keys = [k for k in FIG_ORDER if k in FIG]
    if order:
        tab_keys = [k for k in order if k in tab_keys] + [k for k in tab_keys if k not in order]
        fig_keys = [k for k in order if k in fig_keys] + [k for k in fig_keys if k not in order]
    W.reserve([], tab_keys)
    W.reserve_figs(fig_keys, comps)
    used = set()
    cited = []

    def cite(*keys):
        used.update(keys)
        return "(" + "; ".join(CITE_NAMES[k] for k in keys) + ")"

    def ref(*keys):
        """'(Tabla 2; Figura 3)' solo con los elementos que existen."""
        parts = [W.T(k) if k in W.tab_no else W.F(k) for k in keys if k in W.tab_no or k in W.fig_no]
        cited.extend(k for k in keys if (k in W.tab_no or k in W.fig_no) and k not in cited)
        return f" ({'; '.join(parts)})" if parts else ""

    def tl_(labels):
        return "; ".join(f"{l.split(':')[0]}: {_short(l)}" for l in labels)

    def num():
        n = 0
        while True:
            n += 1
            yield n

    by_db = ms["records_by_db"]
    dbs_txt = enum_es([bio.DB_LONG.get(k, k) for k in bio.DBS if k in by_db])
    py = df["PY"].astype(int)
    n = len(df)
    trends_l, trends_b = X.get("trends_lda"), X.get("trends_bert")
    inc_w = cfg.get("trend_terms") == "increasing"
    em_txt = "crecientes o decrecientes" if inc_w else "emergentes o en declive"
    sub = float(cfg.get("stab_subsample") or 0)
    sub_txt = (f" y, en cada réplica, un submuestreo aleatorio sin reemplazo del {f(100 * sub, 0)} % de los documentos"
               if 0 < sub < 1 else "")

    # ================================================================ MÉTODOS
    if "methods" in sections:
        s = num()
        W.h("2. Materiales y métodos", 1)
        W.h(f"2.{next(s)}. Fuente de datos y estrategia de búsqueda", 2)
        date = cfg.get("search_date") or meta.get("search_date") or "[fecha de la búsqueda]"
        eqs = [(db, cfg.get(k_)) for code, db, k_ in (("Scopus", "Scopus", "search_scopus"),
                                                       ("WoS", "Web of Science", "search_wos"),
                                                       ("OpenAlex", "OpenAlex", "search_openalex"))
               if code in by_db]
        curated = [k for k in ("WoS", "Scopus") if k in by_db]
        if curated:
            src_txt = (f"La información se obtuvo de {enum_es([bio.DB_LONG[k] for k in curated])}, "
                       + ("bases de datos de referencia" if len(curated) > 1 else "base de datos de referencia")
                       + " para estudios bibliométricos por su cobertura multidisciplinar y la calidad de sus "
                       "metadatos"
                       + (f", y de OpenAlex {cite('priem')}, índice bibliográfico abierto que amplía la cobertura, en "
                          "especial de revistas regionales y de acceso abierto" if "OpenAlex" in by_db else "")
                       + ". ")
        else:
            src_txt = (f"La información se obtuvo de OpenAlex {cite('priem')}, índice bibliográfico abierto de "
                       "cobertura multidisciplinar que incluye revistas regionales y de acceso abierto. ")
        parts = [src_txt + "La búsqueda se realizó el ", (date, "hl"), " con las siguientes ecuaciones: "]
        for i_, (db, eq) in enumerate(eqs):
            parts += [f"{db}: ", (eq or f"[ecuación de búsqueda en {db}]", "hl" if not eq else None),
                      "; " if i_ < len(eqs) - 1 else ". "]
        if cfg.get("wos_indexes") and "WoS" in by_db:
            parts.append(f"En Web of Science se consultaron los índices {enum_es(cfg['wos_indexes'])} de la "
                         "Colección Principal. ")
        elif "WoS" in by_db:
            parts += [("[índices de WoS consultados: SCI-EXPANDED, SSCI…]", "hl"), ". "]
        parts.append("Los registros se exportaron con todos sus campos disponibles ("
                     + "; ".join(f"{k}: {f(v, 0)} registros" for k, v in by_db.items()) + ")"
                     + ("; la disponibilidad de cada campo por base se informa en el material suplementario"
                        if getattr(R, "audit", None) else "") + ".")
        W.p(*[x if not isinstance(x, tuple) or x[1] else x[0] for x in parts])

        W.h(f"2.{next(s)}. Depuración y fusión del corpus", 2)
        _xt = cfg.get("exclude_terms") or []
        es = {"Off-topic (exclusion terms)": "registros de otro tema identificados por términos de exclusión en el "
              "título, el resumen o las palabras clave (" + ", ".join(_xt) + ")",
              "Non-eligible document type": "registros de otros tipos de documento",
              "Non-eligible language": "registros en otros idiomas",
              "Document type not available": "registros sin tipo de documento informado",
              "Language not available": "registros sin idioma informado",
              "Year not available": "registros sin año de publicación"}
        steps3 = [st if len(st) == 3 else (st[0], st[1], "excluded") for st in R.excl_steps]
        excl_txt = enum_es([f"{es.get(name, 'registros fuera del periodo ' + name.split()[-1])} (n = {f(k, 0)})"
                            for name, k, kind in steps3 if k and kind == "excluded"])
        mod_txt = enum_es([f"{ {'No abstract': 'sin resumen', 'Year not available': 'sin año de publicación'}.get(name, 'con un resumen de menos de 20 palabras')} (n = {f(k, 0)})"
                           for name, k, kind in steps3 if k and kind == "modelling"])
        dfb_ = R.dfb if getattr(R, "dfb", None) is not None else df
        filt = []
        if cfg.get("year_min") or cfg.get("year_max"):
            yy = dfb_["PY"].dropna()
            lo_ = cfg.get("year_min") or (int(yy.min()) if len(yy) else None)
            hi_ = cfg.get("year_max") or (int(yy.max()) if len(yy) else None)
            if lo_ and hi_:
                filt.append(f"año de publicación entre {lo_} y {hi_}")
        if cfg.get("doc_types") and R.availability["DT"] > 0:
            filt.append("tipos de documento " + enum_es(cfg["doc_types"]))
        if cfg.get("languages") and R.availability["LA"] > 0:
            filt.append("idioma " + enum_es(cfg["languages"]))
        # registros sin dato de idioma / tipo: decisión explícita y recuento por base
        unk_txt = []
        for fld, nom, keep in (("LA", "idioma", cfg.get("keep_unknown_language", True)),
                               ("DT", "tipo de documento", cfg.get("keep_unknown_type", True))):
            stt = getattr(R, "field_status", {}).get(fld)
            sel = cfg.get("languages") if fld == "LA" else cfg.get("doc_types")
            if stt is None or not sel or not int(stt["Unknown"].sum()):
                continue
            por = enum_es([f"{r['Source']}: {f(r['Unknown'], 0)}" for _, r in stt.iterrows() if r["Unknown"]])
            unk_txt.append(f"{f(int(stt['Unknown'].sum()), 0)} registros no informaban el {nom} ({por}); "
                           + ("se conservaron, ya que la ausencia del dato no indica que no cumplan el criterio"
                              if keep else "se excluyeron por no poder verificarse el criterio"))
        W.p(((f"Los registros de {'las tres' if len(by_db) == 3 else 'ambas'} fuentes se normalizaron a un "
              "esquema común y se fusionaron. ")
             + ("Los registros de OpenAlex se usaron como base solo en los documentos ausentes de WoS y Scopus; en "
                "los demás grupos solo completaron campos vacíos. OpenAlex no registra palabras clave de autor, por lo que "
                "sus palabras clave, asignadas automáticamente, se trataron como palabras clave de indexación "
                "(equivalentes a Keywords Plus e Index Keywords); sus referencias citadas, registradas como "
                "identificadores, no se incluyeron en los análisis de cocitación ni de acoplamiento bibliográfico. "
                if "OpenAlex" in by_db and len(by_db) > 1 else "")
             if len(by_db) > 1 else "Los registros de los distintos lotes se normalizaron y se unificaron. ")
            + (f"Los registros de la exportación de texto de OpenAlex, que no incluye resúmenes ni palabras clave, "
               f"se completaron con los de la exportación CSV de la misma búsqueda ({f(ms['openalex_txt_csv_combined'], 0)} "
               "registros emparejados por título y año), de modo que cada documento de OpenAlex cuenta como un solo "
               "registro identificado. " if ms.get("openalex_txt_csv_combined") else "")
            + (f"Como OpenAlex da los nombres de autor en orden natural, sin marcar el apellido, "
               f"{f(ms['openalex_names_harmonized'], 0)} nombres de sus registros se igualaron a la forma de ese mismo "
               "autor en WoS o Scopus para conservar los apellidos compuestos; en los demás se tomó la última palabra "
               "como apellido. " if ms.get("openalex_names_harmonized") else "")
            + "Los duplicados se identificaron por coincidencia del DOI o del título normalizado (minúsculas, "
            "sin signos ni tildes) con el mismo año de publicación o uno contiguo, agrupando de forma transitiva "
            "los registros conectados por cualquiera de estas claves; no se unieron por título registros con DOI "
            "distintos. De cada grupo se tomó como base el registro con más campos completos, se completaron sus "
            "campos vacíos con los de los demás registros del grupo y se conservó el mayor número de citas"
            + (f" ({f(ms['fields_completed_from_duplicates'], 0)} campos se completaron de este modo)"
               if ms.get("fields_completed_from_duplicates") else "")
            + "; la procedencia de cada campo y los registros originales vinculados se proporcionan como "
            "material suplementario"
            + (f", y los {f(ms['groups_with_conflicts'], 0)} grupos con datos discrepantes (DOI, año o idioma) "
               "se marcaron para su revisión" if ms.get("groups_with_conflicts") else "")
            + f". Se eliminaron {f(ms['duplicates_removed'], 0)} duplicados, quedando {f(ms['unique'], 0)} "
            "registros únicos. "
            + ("Como criterios de elegibilidad se exigió " + enum_es(filt) + ". " if filt
               else "No se aplicaron criterios de tipo de documento ni de idioma. ")
            + (f"Se excluyeron {excl_txt}. " if excl_txt else "No se excluyó ningún registro por los criterios de elegibilidad. ")
            + ("Ningún registro se excluyó por la ausencia de un campo en la exportación"
               if all(cfg.get(k_, True) for k_ in ("keep_unknown_language", "keep_unknown_type", "keep_unknown_year"))
               else "Los registros sin dato en los campos usados como criterio se trataron como se indica a continuación")
            + (": " + "; ".join(unk_txt) + "; " if unk_txt else "; ")
            + ("Scopus indexa resúmenes en inglés de documentos publicados en otros idiomas; el criterio de idioma se "
               "aplicó al idioma del documento y se conservaron los registros con al menos uno de los idiomas "
               "admitidos; " if cfg.get("languages") and "Scopus" in by_db else "")
            + f"el corpus bibliométrico quedó integrado por {f(len(dfb_), 0)} documentos. Para el modelado de temas "
            "se requirió además un resumen de al menos 20 palabras y el año de publicación"
            + (f"; no cumplieron este requisito los registros {mod_txt}, que se mantuvieron en los análisis "
               "bibliométricos" if mod_txt else "")
            + f", por lo que el corpus de modelado quedó integrado por {f(n, 0)} documentos publicados entre "
            f"{py.min()} y {py.max()}. "
            + f"El proceso se resume en un diagrama de flujo adaptado de PRISMA 2020 {cite('page')}{ref('prisma')}."
            + (lambda kc: "" if not kc else
               f" Para valorar la exhaustividad de la búsqueda se usó un conjunto de {f(kc['n'], 0)} artículos de "
               f"referencia, definidos de antemano por los autores e identificados por su DOI: la búsqueda recuperó "
               f"{f(kc['retrieved'], 0)} de ellos y {f(kc['included'], 0)} "
               f"{'permaneció' if kc['included'] == 1 else 'permanecieron'} en el corpus analizado "
               "tras aplicar los criterios de elegibilidad (detalle en el material suplementario).")(
                getattr(R, "key_check", None)))

        if R.on("biblio") or R.has_countries or X.get("kw_field"):
            W.h(f"2.{next(s)}. Análisis bibliométrico", 2)
            extra = []
            if R.has_countries:
                extra.append("la producción por país del autor de correspondencia, distinguiendo publicaciones "
                             "de un solo país (SCP) y de colaboración internacional (MCP), el mapa mundial de "
                             "colaboración y la red de colaboración entre países")
            if X.get("kw_field"):
                extra.append("la red de co-ocurrencia de las palabras clave más frecuentes")
            if R.has_countries or X.get("kw_field"):
                extra[-1] += (". En las redes, los vínculos se normalizaron mediante la fuerza de asociación "
                              f"{cite('vaneck')}, la disposición se obtuvo con el algoritmo de Fruchterman-Reingold "
                              "y las comunidades se identificaron con el algoritmo de Louvain " + cite("blondel"))
            W.p("Se calcularon los indicadores descriptivos habituales del análisis de mapeo científico "
                f"{cite('aria')}: tasa de crecimiento anual compuesta, edad media de los documentos, autores, "
                "coautores por documento, fuentes más relevantes, zonas de Bradford " + cite("bradford")
                + " y distribución de la productividad de autores según la ley de Lotka " + cite("lotka")
                + (". Además, se analizaron " + enum_es(extra) if extra else "")
                + ". Los indicadores se implementaron en Python siguiendo las definiciones de bibliometrix"
                + (f". La tasa de crecimiento anual se calculó hasta el último año completo"
                   if cfg.get("exclude_incomplete_year", True) else "")
                + (("; para los documentos presentes en ambas bases se usó el mayor número de citas de las dos"
                    if len(by_db) == 2 else "; para los documentos presentes en más de una base se usó el mayor "
                    "número de citas entre ellas")
                   if cfg.get("citation_source", "max") == "max" and len(by_db) > 1 else
                   (f"; las citas se tomaron de {cfg.get('citation_source')}" if len(by_db) > 1 else ""))
                + ". " + _country_text(R)
                + _keyword_text(R, cfg))

        if lda is not None or bert is not None:
            W.h(f"2.{next(s)}. Preprocesamiento del texto", 2)
            W.p("Para el modelado de temas se concatenó el título y el resumen de cada documento. El texto se "
                "convirtió a minúsculas y se eliminaron números, signos de puntuación, las palabras vacías del "
                "inglés y un listado de términos académicos genéricos (p. ej., study, results, analysis)"
                + (f", así como los términos de la propia ecuación de búsqueda ({enum_es(cfg['query_terms'])}), que "
                   "por estar presentes en casi todos los documentos no aportan capacidad discriminante"
                   if cfg.get("query_terms") else "")
                + (f", y {pl(len(cfg['extra_stopwords']), 'palabra vacía adicional definida', 'palabras vacías adicionales definidas')} "
                   f"por los autores ({enum_es(cfg['extra_stopwords'])})" if cfg.get("extra_stopwords") else "")
                + ". "
                "Los términos se llevaron a su forma singular y se identificaron expresiones compuestas "
                "(bigramas) con información mutua puntual normalizada (NPMI) ≥ 0.35 y al menos 10 apariciones "
                f"{cite('bouma')}, lo que generó {f(len(R.corpus.phrases), 0)} términos compuestos. Se retuvieron "
                f"los términos presentes en al menos {cfg['min_df']} documentos y en no más del "
                f"{int(100 * cfg['max_df'])} % de ellos, con un vocabulario final de "
                f"{f(len(R.corpus.vocab), 0)} términos"
                + (". El mismo vocabulario se utilizó en ambos modelos para que la comparación fuera directa."
                   if lda is not None and bert is not None else ".")
                + (f" Los {pl(len(R.synonyms_used), 'sinónimo definido', 'sinónimos definidos')} por los autores "
                   "se aplicaron también al vocabulario de los modelos." if getattr(R, "synonyms_used", None) else ""))

        if lda is not None:
            W.h(f"2.{next(s)}. Modelado de temas con LDA", 2)
            ksel_txt = ""
            lp = getattr(lda, "params", None) or {"learning_method": "online", "max_iter": 20,
                                                  "doc_topic_prior": 1 / lda.k, "topic_word_prior": 1 / lda.k}
            if R.ksel is not None:
                ks = R.ksel["K"]
                fine = "Stage" in R.ksel and R.ksel["Stage"].eq("fine").any()
                n_seeds = int(R.ksel["Seeds"].max()) if "Seeds" in R.ksel else 1
                greene = "Stability (Greene 2014)" in R.ksel and R.ksel["Stability (Greene 2014)"].notna().any()
                ksel_txt = (f"El número de temas (K) se seleccionó en "
                            + (f"dos etapas: una búsqueda gruesa entre {cfg['k_min']} y {cfg['k_max']} (paso "
                               f"{cfg['k_step']}) y una búsqueda fina con paso 1 en ±{cfg['k_fine_window']} alrededor "
                               "del mejor K de la primera etapa" if fine else
                               f"una búsqueda entre {ks.min()} y {ks.max()} (paso {cfg['k_step']})")
                            + f" ({len(ks)} valores de K evaluados). Para cada K se ajustaron "
                            + (f"{n_seeds} modelos con semillas distintas y se promediaron " if n_seeds > 1 else
                               "un modelo y se calcularon ")
                            + f"{'cinco' if greene else 'cuatro'} métricas: CaoJuan2009 {cite('cao')} y Arun2010 "
                            f"{cite('arun')}, a minimizar, y Deveaud2014 {cite('deveaud')}, la coherencia NPMI de las "
                            f"diez palabras principales de cada tema {cite('bouma')}"
                            + (f" y la estabilidad entre semillas (acuerdo medio de las listas de términos "
                               f"principales de los temas emparejados) {cite('greene')}" if greene else "")
                            + ", a maximizar. Las métricas se normalizaron entre 0 y 1 sobre todos los K evaluados y "
                            f"se seleccionó el K con el mayor promedio (K = {lda.k}); todas las curvas se muestran en "
                            "el material suplementario. ")
            else:
                ksel_txt = f"El número de temas se fijó en K = {lda.k}. "
            n_it = getattr(lda, "n_iter", lp["max_iter"])
            conv_txt = (f"criterio de convergencia: cambio relativo de la perplejidad, evaluada cada "
                        f"{lp.get('evaluate_every') or 10} iteraciones, inferior al {100 * lp['relative_tol']:.2g} %"
                        if lp.get("relative_tol") else "sin criterio de convergencia")
            method_txt = (f"inferencia variacional por lotes (batch) con un máximo de {lp['max_iter']} iteraciones ("
                          f"{conv_txt}; el modelo final "
                          + (f"convergió en {n_it} iteraciones)" if n_it < lp["max_iter"] and lp.get("relative_tol")
                             else f"completó {n_it} iteraciones)")
                          if lp["learning_method"] == "batch" else
                          f"inferencia variacional en línea {cite('hoffman')} ({lp['max_iter']} iteraciones)")
            W.p(f"La asignación latente de Dirichlet (LDA) {cite('blei')} representa cada documento como una "
                "mezcla de temas y cada tema como una distribución de probabilidad sobre el vocabulario. El "
                f"modelo se estimó con scikit-learn {cite('pedregosa')} mediante {method_txt}, con priors de "
                f"Dirichlet α = {lp['doc_topic_prior']:.3g} (documento-tema) y η = {lp['topic_word_prior']:.3g} "
                f"(tema-palabra) y semilla {cfg['seed']}. " + ksel_txt
                + (f"Para evaluar la estabilidad, el modelo final se reestimó con {len(lda.stab_seeds) if getattr(lda, 'stab_seeds', None) else cfg['n_stab_lda']} "
                   f"semillas aleatorias distintas{sub_txt}; cada tema se emparejó con su homólogo mediante el algoritmo húngaro "
                   f"{cite('kuhn')} y se calculó la similitud coseno con su par en cada réplica; se informa la media "
                   "± desviación estándar por tema y global." if stab_on else ""))

        if bert is not None:
            W.h(f"2.{next(s)}. Modelado de temas con BERTopic", 2)
            lsa = "lsa" in R.emb_name.lower()
            emb_txt = ("una representación semántica latente (TF-IDF + SVD) [REEMPLAZAR si se usó un modelo de "
                       "lenguaje]" if lsa else
                       f"el modelo de lenguaje preentrenado {R.emb_name} {cite('reimers')}")
            us = R.umap_settings() if hasattr(R, "umap_settings") else {"metric": "euclidean", "n_neighbors": 15,
                                                                         "n_components": 5, "min_dist": 0.0}
            thr = getattr(bert, "outlier_threshold", 0.0)
            W.p(f"BERTopic {cite('grootendorst')} agrupa documentos semánticamente similares a partir de "
                f"representaciones vectoriales densas. Los títulos y resúmenes se codificaron con {emb_txt}; "
                f"la dimensionalidad se redujo a {us['n_components']} componentes con UMAP {cite('mcinnes18')} "
                f"({us['n_neighbors']} vecinos, distancia mínima {us['min_dist']}, métrica "
                f"{'coseno' if us['metric'] == 'cosine' else 'euclídea'}) y los documentos se agruparon con HDBSCAN "
                f"{cite('campello')} (tamaño mínimo de grupo = {bert.min_cluster_size}"
                + ((", calculado como máx(15; 0.5 % de N)" if R.corpus.n_docs >= 60
                   else ", calculado como máx(5; N/4) por tratarse de un corpus de menos de 60 documentos") if not cfg.get("min_cluster_size") else "")
                + f"; min_samples = {getattr(bert, 'min_samples', bert.min_cluster_size)}). Cada tema se describió mediante TF-IDF basado en clases "
                "(c-TF-IDF) con reducción de palabras frecuentes"
                + (", sobre el mismo vocabulario usado en LDA" if lda is not None else "") + ". "
                + (f"HDBSCAN identificó {bert.native_topics} grupos, que se fusionaron por similitud c-TF-IDF "
                   f"(agrupamiento jerárquico con enlace promedio) hasta K = {bert.k}"
                   + (" para comparar ambos modelos con igual granularidad" if lda is not None else "") + ". "
                   if bert.native_topics != bert.k else "")
                + f"HDBSCAN dejó sin asignar al {f(100 * bert.outlier_rate, 1)} % de los documentos (outliers), que se "
                + ("reasignaron al tema con mayor similitud c-TF-IDF" if not thr else
                   f"reasignaron al tema con mayor similitud c-TF-IDF cuando esta fue ≥ {thr}")
                + f" (outliers tras la reasignación: {f(100 * getattr(bert, 'outlier_rate_after', 0), 1)} %); para cada documento se conservaron la asignación original, la "
                "final, la similitud con el tema asignado y el motivo de la decisión, y se marcaron como de baja "
                "confianza las reasignaciones con una similitud inferior al percentil 25 de la de los documentos "
                "agrupados. La prevalencia y las tendencias se informan también solo con los documentos asignados "
                "por el agrupamiento, como análisis de sensibilidad."
                + (f" La estabilidad se evaluó con {bert.n_stab} semillas de UMAP distintas{sub_txt}, emparejando "
                   "los temas con el algoritmo húngaro. Como los embeddings y HDBSCAN son deterministas, en BERTopic "
                   "la variación entre réplicas procede de la proyección UMAP, mientras que en LDA procede de la "
                   "reestimación completa del modelo; ambas estabilidades miden, por tanto, la sensibilidad a los "
                   "componentes aleatorios de cada procedimiento" + (" y al submuestreo de documentos" if sub_txt else "")
                   + ", y no son una medida idéntica en los dos modelos." if bert.n_stab else "")
                + (f" Como análisis de sensibilidad, el agrupamiento se repitió sobre la misma proyección UMAP con "
                   f"tamaños mínimos de grupo de {enum_es([str(v) for v in X['mcs_sens']['min_cluster_size']])}, "
                   "y para cada valor se informan el número de grupos, la proporción de outliers, la coherencia, la "
                   "estabilidad y la concordancia con LDA." if X.get("mcs_sens") is not None else "")
                + f" El procedimiento se ejecutó en el navegador mediante {meta.get('embedding_tool', 'transformers.js y umap-js')}.")

        if (R.on("temporal") or R.on("hjbiplot")) and (lda is not None or bert is not None):
            W.h(f"2.{next(s)}. Dinámica temporal" + (" y HJ-Biplot" if R.on("hjbiplot") else ""), 2)
            txt = ""
            if R.on("temporal"):
                yr = X.get("trend_year_range")
                ex = X.get("trend_excluded_years") or []
                txt += (f"La evolución de cada tema se estimó mediante la regresión lineal de su prevalencia media "
                        f"anual sobre el año de publicación {cite('griffiths')}, con su intervalo de confianza del "
                        f"95 %, considerando los años con al menos {X.get('min_docs_year_used', cfg['min_docs_year'])} "
                        "documentos"
                        + (f" ({X.get('trend_years')} años, {yr[0]}–{yr[1]})" if yr else "")
                        + (f"; se excluyó {enum_es([str(y) for y in ex])} por tratarse del año en curso, con "
                           "registros incompletos" if ex else "")
                        + (f". Además, se aplicó la prueba no paramétrica de Mann-Kendall {cite('mann45')} con la "
                           f"pendiente de Sen {cite('sen68')} y su intervalo de confianza del 95 %"
                           if str(cfg.get("trend_test", "")).startswith("mann_kendall") else "")
                        + (f"; como las prevalencias anuales pueden estar autocorrelacionadas, la varianza del "
                           f"estadístico de Mann-Kendall se corrigió con el método de Hamed y Rao {cite('hamed98')}, "
                           "que usa las autocorrelaciones significativas de los rangos de la serie sin tendencia. "
                           "Las figuras de tendencias y el mapa estratégico muestran la pendiente de Sen, la misma "
                           "prueba con la que se clasifican los temas"
                           if cfg.get("trend_test") == "mann_kendall_hr" else
                           (". Las figuras de tendencias y el mapa estratégico muestran la pendiente de Sen"
                            if cfg.get("trend_test") == "mann_kendall" else ""))
                        + ". Los valores p de cada prueba se ajustaron por pruebas múltiples sobre todos los temas con "
                        f"el procedimiento de Benjamini-Hochberg {cite('bh')}; los temas con q < {cfg.get('alpha', 0.05)} "
                        + ({"mann_kendall": "en la prueba de Mann-Kendall",
                            "mann_kendall_hr": "en la prueba de Mann-Kendall corregida por autocorrelación"}.get(
                               cfg.get("trend_test"), "en la regresión"))
                        + f" se clasificaron como {em_txt} según el signo de la pendiente, y los demás "
                        "como sin tendencia significativa. "
                        "Cuando menos de tres años alcanzaron el mínimo de documentos, la tendencia se consideró no "
                        "estimable. "
                        + (f"Como análisis de sensibilidad, la clasificación se repitió considerando solo los años "
                           f"con al menos {X['trend_sens'][next(iter(X['trend_sens']))].attrs.get('min_docs_alt')} "
                           "documentos y mediante una regresión ponderada por el número de documentos de cada año, "
                           "en la que los años con pocos documentos, cuyas medias son menos precisas, pesan menos. "
                           if X.get("trend_sens") else ""))
            if R.on("hjbiplot"):
                pmode = {"quantile": "con un número similar de documentos", "custom": "definidos por los autores"}.get(
                    X.get("period_mode"), f"de {X.get('period_width')} años")
                p0, pl_ = X["periods"][0], X["periods"][-1]
                n0 = int(T["periods"]["Documents"].iloc[0]) if "periods" in T else None
                per_note = ""
                if "-" in p0:
                    a0, b0 = (int(v) for v in p0.split("-"))
                    if b0 - a0 + 1 > 2 * max(int(X.get("period_width") or 5), 1):
                        per_note += (f" El primer periodo ({p0}) agrupa {b0 - a0 + 1} años con pocas publicaciones"
                                     + (f" ({f(n0, 0)} documentos)" if n0 is not None else "") + ".")
                if X.get("trend_excluded_years") and str(X["trend_excluded_years"][0]) in pl_.split("-")[-1:]:
                    per_note += (f" El último periodo ({pl_}) incluye {X['trend_excluded_years'][0]}, año aún incompleto "
                                 "en la fecha de la búsqueda, por lo que su prevalencia debe interpretarse con cautela.")
                txt += (f"Para analizar conjuntamente temas y tiempo se agruparon los años en periodos {pmode} "
                        f"({enum_es(X['periods'])}).{per_note} Con estos periodos se construyó una matriz periodo × tema con la prevalencia "
                        f"media, a la que se aplicó un HJ-Biplot {cite('galindo', 'gabriel')}. Este método "
                        "representa filas y columnas en un mismo sistema de ejes con la máxima calidad de "
                        "representación; los ángulos agudos entre vectores de temas indican correlación "
                        "positiva, y la proximidad entre un periodo y la dirección de un tema indica una mayor "
                        "prevalencia de ese tema en dicho periodo. Para identificar grupos de temas con "
                        "comportamiento similar se aplicó un análisis de conglomerados jerárquico con el método "
                        f"de Ward {cite('ward')} sobre las coordenadas de los temas en el plano factorial; el "
                        f"número de conglomerados se eligió con el coeficiente de silueta {cite('rousseeuw')}, entre las "
                        "soluciones cuyos grupos no se superponen en el plano factorial; cada conglomerado se "
                        + ("delimitó con una elipse que contiene a todos sus elementos." if cfg.get("cluster_shape") == "ellipse"
                           else "delimitó con su envolvente convexa.")
                        + (" El mismo procedimiento se aplicó a una matriz país × tema con los países más "
                           "productivos." if "hj_country" in FIG else "")
                        + " Este enfoque se ha empleado previamente en estudios bibliométricos con LDA "
                        f"{cite('montes23', 'abril24', 'salas26', 'montes26')}.")
            W.p(txt)

        if C is not None:
            W.h(f"2.{next(s)}. Comparación entre LDA y BERTopic", 2)
            W.p("Ambos modelos se compararon en tres niveles. (i) Calidad intrínseca: coherencia NPMI y UMass "
                f"{cite('bouma', 'mimno')}, diversidad de temas (proporción de términos únicos entre las 25 "
                f"palabras principales de todos los temas) {cite('dieng')}"
                + (", estabilidad entre semillas" if stab_on else "") + " y proporción de outliers. "
                "(ii) Correspondencia entre temas: se calculó la similitud coseno entre la distribución "
                "palabra-tema de LDA y el vector c-TF-IDF de BERTopic y se obtuvo el emparejamiento óptimo uno a "
                f"uno con el algoritmo húngaro {cite('kuhn')}; también se informa el índice de Jaccard entre las "
                "diez palabras principales y, para cada tema, su mejor correspondencia en el otro modelo (muchos a "
                "uno), lo que permite identificar pares forzados por el emparejamiento uno a uno"
                + (f". Como línea base nula, la similitud de cada par se comparó con la distribución obtenida en "
                   f"{f(cfg.get('n_perm'), 0)} permutaciones de los pesos del vocabulario de los temas de BERTopic "
                   "(valor p por permutación y percentil 95 nulo). Como el algoritmo húngaro selecciona las parejas "
                   "más similares, se aplicó además una línea base más estricta: en cada permutación se repitió el "
                   "emparejamiento y cada par observado se comparó con la distribución de los cosenos emparejados "
                   f"bajo la nula; con {f(cfg.get('n_perm'), 0)} permutaciones, el menor valor p posible es "
                   f"1/({f(cfg.get('n_perm'), 0)} + 1), por lo que los valores mínimos se informan como "
                   f"p ≤ {f(1 / (int(cfg.get('n_perm')) + 1), 4)}" if cfg.get("n_perm") else "")
                + ". (iii) Coincidencia a nivel de documento: índice de Rand ajustado "
                f"(ARI) {cite('hubert')} e información mutua normalizada (NMI) {cite('strehl')} entre el tema "
                "dominante de LDA y el tema asignado por BERTopic, calculados por separado para todos los documentos "
                "(con los outliers de BERTopic reasignados) y solo para los documentos asignados originalmente por "
                "el agrupamiento. "
                + ("Con estos elementos se propone un Índice de Robustez Temática (TRI) para cada par "
                   "emparejado: TRI = cos(LDA, BERTopic) × √(estabilidad LDA × estabilidad BERTopic), con un "
                   "intervalo de confianza del 95 % obtenido remuestreando las réplicas de estabilidad de cada modelo. "
                   "Según nuestro conocimiento, no se ha propuesto antes un indicador que combine, para cada par de "
                   "temas, la similitud entre dos modelos de naturaleza distinta y la estabilidad de cada tema. "
                   "El índice reúne dos criterios ya empleados por separado: la estabilidad de los temas frente a la "
                   f"reinicialización aleatoria {cite('greene', 'belford18', 'hosseiny23')} y la comparación de las "
                   "soluciones de métodos distintos aplicados a los mismos datos, sin una verdad de referencia, "
                   f"habitual en cienciometría {cite('glaser17', 'velden17')}. Se combinan porque la repetibilidad "
                   f"por sí sola no garantiza que un tema sea válido {cite('magsarjav25')}: un tema robusto debe "
                   "reproducirse con distintas semillas y, además, aparecer en un modelo de naturaleza diferente "
                   "(probabilístico frente a basado en embeddings). La media geométrica de las dos estabilidades "
                   "penaliza el par cuando cualquiera de los dos temas es inestable. "
                   if stab_on else "")
                + f"Un par se consideró convergente cuando la similitud fue ≥ {cfg['tau_strong']}, parcial "
                f"cuando estuvo entre {cfg['tau_partial']} y {cfg['tau_strong']}, y divergente (sin correspondencia "
                "convincente, aunque el algoritmo húngaro siempre proponga una pareja) en otro caso. Estos umbrales "
                "son decisiones de este análisis y no criterios de validación universales; por ello se informa la "
                "clasificación resultante con τ fuerte entre 0.40 y 0.60 y τ parcial entre 0.20 y 0.40 como análisis "
                "de sensibilidad"
                + (", al igual que el TRI, que se propone como un indicador descriptivo; cuando no se dispuso de la "
                   "estabilidad de alguno de los temas, el TRI se informó como no disponible" if stab_on else "")
                + ". Para cada par se informan los términos compartidos y el documento más representativo de cada "
                "tema."
                + (" Finalmente, se evaluó la concordancia en la clasificación temporal ("
                   + ("creciente, sin tendencia significativa o decreciente" if inc_w else
                      "emergente, sin tendencia significativa o en declive")
                   + ") de los pares convergentes o parciales con tendencia estimable en ambos modelos, mediante el "
                   f"porcentaje de coincidencia, su desglose por clase y la kappa de Cohen {cite('cohen60')}."
                   if R.on("temporal") else ""))

        if "T8b_inference" in T:
            W.h(f"2.{next(s)}. Inferencia estadística", 2)
            bca = cfg.get("boot_method") == "bca"
            W.p("Para cuantificar la incertidumbre de la comparación se calcularon intervalos de confianza del "
                f"95 % mediante bootstrap {'BCa ' + cite('efron87') if bca else 'percentil ' + cite('efron')} con "
                f"{f(cfg['n_boot'], 0)} remuestreos. Para la coherencia NPMI media de cada modelo y su diferencia "
                "se remuestrearon los temas (cada tema es una observación, igual que en la prueba U de Mann-Whitney); "
                "no se remuestrearon documentos porque duplicar y omitir documentos altera las co-ocurrencias y sesga "
                "a la baja el NPMI de los términos poco frecuentes. Para los índices ARI y NMI tampoco se usó el "
                "bootstrap con reemplazo, porque las copias de un mismo documento coinciden en ambas particiones e "
                "inflan la concordancia; el intervalo se obtuvo con un jackknife delete-d "
                f"{cite('shaowu89')}: {f(cfg['n_boot'], 0)} submuestras sin reemplazo de la mitad de los documentos, "
                "error típico corregido por el tamaño de la submuestra e intervalo normal centrado en la estimación "
                "con todos los documentos"
                + (" (en BCa, la aceleración de la coherencia se estimó con un jackknife que omite un tema cada vez)"
                   if bca else "")
                + ". Las estimaciones puntuales se calcularon con todos los documentos y son las que se informan en "
                "todas las tablas y en el texto; el bootstrap solo aporta el intervalo. Para la "
                "estabilidad media se usaron intervalos basados en la distribución t sobre los temas. Las "
                "diferencias entre modelos en los valores por tema se contrastaron con la prueba U de "
                f"Mann-Whitney bilateral {cite('mann')}, informando el tamaño del efecto r = |Z|/√N."
                + (" Para el TRI medio de los pares emparejados se obtuvo también un intervalo bootstrap."
                   if X.get("tri_ci") else "")
                + " Estos intervalos están condicionados a los temas ya ajustados (las palabras de cada tema se "
                "mantienen fijas), por lo que no recogen la variación que produciría "
                "volver a entrenar los modelos"
                + ("; esa variación se aproximó con el análisis de estabilidad, que reajusta los modelos con "
                   "distintas semillas." if stab_on else "; esa variación no se evaluó en este análisis."))
        if "T10_most_cited" in T or "cocit" in FIG or R.on("citations"):
            W.h(f"2.{next(s)}. Análisis de citas", 2)
            W.p("Se identificaron los documentos más citados del corpus (citas totales y citas por año) y los más "
                "citados dentro de cada tema"
                + (". Además, a partir de las referencias citadas se construyó una red de co-citación "
                   f"{cite('small')} con las 40 referencias más citadas localmente; las referencias se "
                   "normalizaron como primer autor y año" if "cocit" in FIG else "")
                + (f", y una red de acoplamiento bibliográfico {cite('kessler')} entre los 40 documentos más citados "
                   "del corpus, ponderada por el número de referencias compartidas" if "T14_bibliographic_coupling" in T else "")
                + (". Las exportaciones no incluían las referencias citadas (campo CR), por lo que no fue posible el "
                   "análisis de co-citación ni el de acoplamiento bibliográfico." if not X.get("cr_available") else "."))
        if "callon" in FIG or "sankey" in FIG:
            W.h(f"2.{next(s)}. Mapa temático y evolución temática", 2)
            W.p("Las palabras clave de autor se agruparon mediante el algoritmo de Louvain sobre la red de "
                f"co-ocurrencia ponderada por el índice de equivalencia {cite('callon')}. Para cada grupo se "
                "calcularon la centralidad (intensidad de sus vínculos con otros grupos) y la densidad (intensidad "
                "de sus vínculos internos), y se representaron en un mapa temático de cuatro cuadrantes: temas "
                "motores, nicho, emergentes o en declive, y básicos."
                + (" La evolución temática se analizó dividiendo el periodo en subperiodos, agrupando las palabras "
                   "clave de cada uno y enlazando los grupos de subperiodos consecutivos mediante el índice de "
                   f"inclusión {cite('cobo')}, representado en un diagrama de Sankey." if "sankey" in FIG else ""))
        if R.validation is not None:
            V = R.validation
            W.h(f"2.{next(s)}. Validación de los temas por expertos", 2)
            W.p(f"La interpretabilidad de los temas se validó con {pl(V['n_raters'], 'evaluador experto', 'evaluadores expertos')} "
                "mediante una hoja de evaluación generada por la aplicación, en la que los temas de ambos modelos "
                "se presentaron en orden aleatorio y sin indicar el modelo de origen. Cada evaluador calificó la "
                "interpretabilidad y la coherencia de cada tema en una escala de 1 a 5 a partir de sus diez "
                "términos principales y tres documentos representativos, y realizó la prueba de la palabra "
                f"intrusa {cite('chang')}, en la que debía identificar el término ajeno entre cinco términos "
                "principales del tema y uno de otro tema. El acuerdo entre evaluadores se estimó con el alfa de "
                f"Krippendorff {cite('hayes')} (nivel de intervalo para las calificaciones y nominal para la "
                f"palabra intrusa) y con la kappa de Fleiss {cite('fleiss')} para la elección de la palabra intrusa; "
                "para cada tema se informa la precisión de la prueba de intrusión (proporción de evaluadores que "
                "identificaron el término ajeno)."
                + (" Como primera validación empírica del TRI, se calculó la correlación de Spearman "
                   f"{cite('spearman')} entre el TRI de cada par emparejado y la valoración media de los expertos de "
                   "los dos temas del par (interpretabilidad, coherencia y precisión de la palabra intrusa), y se "
                   "comparó con la que se obtiene usando solo el coseno o solo la estabilidad media. Cada correlación "
                   "se acompaña de un IC 95 % por bootstrap percentil sobre los pares, y las diferencias entre "
                   "correlaciones se estimaron con un bootstrap pareado (los mismos pares remuestreados para ambos "
                   "predictores), porque las correlaciones comparten datos y el TRI contiene la estabilidad."
                   if X.get("tri_experts") else ""))
        if R.ai.get("discussion") or R.ai.get("labels_used") or meta.get("ai_title"):
            W.h(f"2.{next(s)}. Uso de inteligencia artificial", 2)
            W.p("Se utilizó un modelo de lenguaje (", (meta.get("ai_model") or "Claude", "hl"), ", Anthropic) "
                "como asistente para "
                + enum_es([x for x, on in (("proponer nombres para los temas a partir de sus términos y "
                                            "documentos representativos", R.ai.get("labels_used")),
                                           ("redactar un primer borrador de la discusión", R.ai.get("discussion")),
                                           ("proponer el título del artículo", meta.get("ai_title")))
                           if on])
                + ". Todas las propuestas fueron revisadas, corregidas y aprobadas por los autores, que asumen "
                "la responsabilidad del contenido."
                + (" Las citas del borrador de la discusión se restringieron a documentos del propio corpus."
                   if R.ai.get("discussion") else ""))

        W.h(f"2.{next(s)}. Reproducibilidad", 2)
        v = R.versions
        from .pipeline import __version__ as _ver
        seeds = R.seed_registry() if hasattr(R, "seed_registry") else {"global": cfg["seed"]}
        W.p(f"Todos los análisis se realizaron con BiblioTopic {_ver} {cite('bibliotopic')} (perfil «"
            + {"publication": "Publicación", "quick": "Exploración rápida"}.get(cfg.get("profile"), str(cfg.get("profile")))
            + f"»), que ejecuta Python {v.get('python')} en el navegador (Pyodide) con pandas {v.get('pandas')}, "
            f"scikit-learn {v.get('scikit-learn')}, SciPy {v.get('scipy')}, networkx {v.get('networkx')} y matplotlib "
            f"{v.get('matplotlib')}. Se fijó la semilla aleatoria global {cfg['seed']}, de la que derivan las demás"
            + (f" ({len(seeds.get('k_selection', []))} semillas por K en la selección del número de temas, "
               f"{len(seeds.get('lda_stability', []))} réplicas de estabilidad de LDA y {len(seeds.get('umap_5d', [])) - 1 if seeds.get('umap_5d') else 0} "
               "de BERTopic)" if seeds.get("k_selection") or seeds.get("lda_stability") else "")
            + ". Se proporcionan como material suplementario la configuración efectiva (run_config.json: "
            "parámetros, semillas, archivos de entrada con su suma MD5 y número de registros, ecuaciones de búsqueda "
            "y disponibilidad de campos por base), el script de Python que reproduce el análisis, las tablas "
            "intermedias, la trazabilidad de la fusión de registros y la asignación de temas por documento. Con los "
            "mismos archivos de entrada y versiones de las librerías, el script reproduce la depuración, la "
            "bibliometría y LDA"
            + ("; en BERTopic, las implementaciones de los embeddings y de UMAP del script (sentence-transformers y "
               "umap-learn) difieren de las del navegador, por lo que la composición de los grupos puede variar "
               "ligeramente" if bert is not None else "")
            + ". El código de BiblioTopic está disponible en ",
            ("https://github.com/CarlosSalasMacias/BiblioTopic (DOI de Zenodo: [completar])", "hl"), ".")

    # ============================================================== RESULTADOS
    if "results" in sections:
        W.h("3. Resultados", 1)
        sec = num()
        W.h(f"3.{next(sec)}. Descripción general del corpus", 2)
        peak = ap.loc[ap["Articles"].idxmax()]
        dfb_r = R.dfb if getattr(R, "dfb", None) is not None else df
        nb = len(dfb_r)
        pyb = dfb_r["PY"].dropna().astype(int)
        recent = pyb[pyb >= pyb.max() - 9]
        W.p(f"El corpus bibliométrico incluyó {f(nb, 0)} documentos publicados en "
            f"{info['Sources (journals, books, etc.)']} fuentes por {f(info['Authors'], 0)} autores entre "
            f"{pyb.min()} y {pyb.max()}{ref('T1_main_information')}"
            + (f"; de ellos, {f(n, 0)} tenían resumen y formaron el corpus de modelado de temas" if nb != n else "")
            + ". La producción creció a una tasa anual "
            f"compuesta de {f(next(v for k, v in info.items() if k.startswith('Annual growth')))} % "
            f"({next(k for k in info if k.startswith('Annual growth')).split()[3]}), con {f(info['Co-authors per document'])} "
            f"coautores por documento y {f(info['Single-authored documents'], 0)} documentos de autoría única. "
            f"El año más productivo fue {int(peak['Year'])} ({f(peak['Articles'], 0)} documentos). La mitad del "
            f"corpus se publicó a partir de {int(np.median(pyb))} y el {f(100 * len(recent) / max(len(pyb), 1), 1)} % en los "
            f"últimos diez años ({pyb.max() - 9}-{pyb.max()}){ref('annual')}."
            + (f" El promedio de citas por documento fue de {f(info['Average citations per document'])}."
               if "Average citations per document" in info else ""))
        ov = ms.get("overlap", {})
        ov_txt = overlap_sentence(ov, ms.get("records_by_db", {}))
        if ov_txt:
            W.p(ov_txt)

        if "T2_top_sources" in T:
            W.h(f"3.{next(sec)}. Fuentes y autores", 2)
            src = T["T2_top_sources"]
            W.p(f"En el corpus bibliométrico (n = {f(nb, 0)}), las fuentes con más publicaciones fueron "
                + enum_es([f"{s_.title()} (n = {a})" for s_, a in src[["Source", "Articles"]].values[:3]])
                + f"{ref('T2_top_sources', 'sources')}. Según la ley de Bradford, {X['bradford_zone1']} de las "
                f"{f(X['n_sources'], 0)} fuentes ({f(100 * X['bradford_zone1'] / X['n_sources'], 1)} %) "
                "concentraron un tercio de la producción (zona núcleo). Los autores más productivos fueron "
                + enum_es([f"{a} ({k})" for a, k in T["T3_top_authors"][["Author", "Articles"]].values[:5]])
                + f"{ref('authors')}. En cuanto a la ley de Lotka, el "
                f"{f(100 * T['lotka']['Proportion of authors'].iloc[0], 1)} % de los autores publicó un solo "
                "documento.")

        if R.has_countries:
            W.h(f"3.{next(sec)}. Países y colaboración internacional", 2)
            cp = T["T4_countries"]
            top_mcp = cp.head(10).sort_values("MCP ratio", ascending=False)[["Country", "MCP ratio"]].values[:3]
            W.p("Los países con mayor producción, según el país del autor de correspondencia, fueron "
                + enum_es([f"{c} (n = {a})" for c, a in cp[["Country", "Articles"]].values[:5]])
                + f"{ref('T4_countries', 'countries', 'collab_map')}. El "
                f"{f(info.get('International co-authorship (%)', 0))} % de los documentos tuvo coautoría "
                "internacional. Entre los diez principales, la mayor proporción de colaboración internacional "
                "(MCP) correspondió a " + enum_es([f"{c} ({f(100 * r, 1)} %)" for c, r in top_mcp]) + ".")
            cl = X.get("collab_clusters", [])
            if "collab" in FIG and cl:
                W.p((f"La red de colaboración{ref('collab')} mostró {len(cl)} comunidades; las principales "
                     f"estuvieron encabezadas por {enum_es([', '.join(c[:4]) for c in cl[:3]])}.")
                    if len(cl) > 1 else
                    f"La red de colaboración{ref('collab')} formó una única comunidad articulada en torno a "
                    f"{', '.join(cl[0][:4])}.")
        elif R.on("countries"):
            W.note("[Países y colaboración: los archivos no contienen afiliaciones (campo C1). Exporte desde WoS "
                   "con 'Full Record and Cited References' y desde Scopus con 'Affiliations'.]")

        if "kw" in FIG:
            W.h(f"3.{next(sec)}. Palabras clave", 2)
            kf, kc = T["T5_keywords"], X["kw_clusters"]
            W.p("Las palabras clave más frecuentes fueron "
                + enum_es([f"{k} ({o})" for k, o in kf.values[:8]])
                + f". La red de co-ocurrencia{ref('kw')} se organizó en {len(kc)} "
                f"{'grupos' if len(kc) > 1 else 'grupo'}; los principales reunieron "
                + "; ".join(f"«{', '.join(c[:4])}»" for c in kc[:3]) + ".")

        last_p = X["periods"][-1]
        first_p = X["periods"][0]
        if lda is not None:
            W.h(f"3.{next(sec)}. Temas identificados con LDA", 2)
            order = np.argsort(-lda.prevalence)
            txt = f"Sobre el corpus de modelado (n = {f(n, 0)} documentos), "
            txt += (f"el criterio combinado de las métricas indicó K = {lda.k} como número óptimo de "
                    f"temas{ref('ksel')}; " if R.ksel is not None else f"con K = {lda.k} temas, ")
            txt += (f"la coherencia NPMI media fue {f(np.nanmean(lda.npmi), 3)} y la diversidad "
                    f"{f(lda.diversity, 3)}"
                    + (f"; la estabilidad media entre semillas fue {f(np.nanmean(lda.stab), 3)}" if stab_on else "")
                    + ". ")
            if R.ksel is not None and lda.k == R.ksel["K"].max():
                txt += ("La métrica combinada alcanzó su máximo en el límite superior del intervalo evaluado; "
                        "se recomienda ampliar el intervalo de K. ")
            txt += f"Los temas, sus términos principales y su prevalencia se presentan a continuación{ref('T6_LDA_topics', 'lda_words')}. "
            W.p(txt, ("[Revisar las etiquetas de los temas.]", "hl"))
            W.p("Los temas más prevalentes fueron " + "; ".join(
                f"{lda.labels[i]} ({f(100 * lda.prevalence[i], 1)} %), caracterizado por "
                f"{', '.join(lda.top10[i][:6])}" for i in order[:3])
                + ". Los menos prevalentes fueron "
                + enum_es([f"{lda.labels[i]} ({f(100 * lda.prevalence[i], 1)} %)" for i in order[-2:]]) + ".")
            if R.on("temporal") and trends_l is not None:
                W.p(f"Respecto a la dinámica temporal{ref('lda_time', 'trends')}, " + _trend_text(lda.labels, trends_l)
                    + _sens_text(X.get("trend_sens", {}).get("LDA")))
            if "hj_l" in X:
                hj = X["hj_l"]
                a = _biplot_associations(hj)
                W.p(f"El HJ-Biplot periodo × tema de LDA{ref('hj_lda')} explicó el "
                    f"{f(100 * (hj.inertia[0] + hj.inertia[1]), 1)} % de la inercia en los dos primeros ejes "
                    f"(eje 1: {f(100 * hj.inertia[0], 1)} %; eje 2: {f(100 * hj.inertia[1], 1)} %). El periodo "
                    f"más antiguo ({first_p}) se asoció con {enum_es(a[first_p])}, mientras que el más reciente "
                    f"({last_p}) se asoció con {enum_es(a[last_p])}."
                    + (f" El análisis de conglomerados identificó {hj.k_cols} grupos de temas (silueta = "
                       f"{f(hj.sil_cols, 2)}): {_cluster_text(hj)}." if getattr(hj, "col_clusters", None) is not None else ""))

        if bert is not None:
            W.h(f"3.{next(sec)}. Temas identificados con BERTopic", 2)
            ob = np.argsort(-bert.prevalence)
            W.p(f"Sobre el mismo corpus de modelado (n = {f(n, 0)}), HDBSCAN identificó "
                f"{pl(bert.native_topics, 'grupo semántico', 'grupos semánticos')}"
                + (f", que se redujeron a {bert.k} temas" if bert.native_topics != bert.k else "")
                + f"; el {f(100 * bert.outlier_rate, 1)} % de los documentos quedó inicialmente sin asignar "
                f"(outliers){ref('T7_BERTopic_topics', 'bert_words', 'bert_map')}. La coherencia NPMI media "
                f"fue {f(np.nanmean(bert.npmi), 3)} y la diversidad {f(bert.diversity, 3)}"
                + (f"; la estabilidad media fue {f(np.nanmean(bert.stab), 3)}" if bert.n_stab else "")
                + ". Los temas de mayor tamaño fueron " + "; ".join(
                    f"{bert.labels[i]} ({f(100 * bert.prevalence[i], 1)} %; {', '.join(bert.top10[i][:6])})"
                    for i in ob[:3]) + ".")
            lc_ = int(np.sum(getattr(bert, "low_confidence", [])))
            rs_ = int(np.sum(getattr(bert, "reassigned", [])))
            ms_ = X.get("mcs_sens")
            extra_b = ""
            if rs_:
                extra_b += (f"De los {f(rs_, 0)} outliers reasignados, {f(lc_, 0)} ({f(100 * lc_ / rs_, 1)} %) lo fueron "
                            "con baja confianza (similitud inferior al percentil 25 de la de los documentos agrupados). ")
            if ms_ is not None and len(ms_) > 1:
                sel_ = ms_.iloc[0]
                others = ms_.iloc[1:]
                extra_b += ("Al reducir el tamaño mínimo de grupo de HDBSCAN, la proporción de outliers pasó del "
                            f"{f(sel_['Outlier documents (%)'], 1)} % (tamaño {int(sel_['min_cluster_size'])}) al "
                            + enum_es([f"{f(r_['Outlier documents (%)'], 1)} % (tamaño {int(r_['min_cluster_size'])}; "
                                       f"{int(r_['Native clusters (HDBSCAN)'])} grupos nativos; NPMI = {f(r_['Mean NPMI'], 3)}"
                                       + (f"; estabilidad = {f(r_['Mean stability'], 3)}" if np.isfinite(r_['Mean stability']) else "")
                                       + (f"; NMI con LDA = {f(r_['NMI with LDA (clustered documents)'], 3)}"
                                          if "NMI with LDA (clustered documents)" in r_ else "") + ")"
                                       for _, r_ in others.iterrows()])
                            + ", frente a una coherencia NPMI de "
                            f"{f(sel_['Mean NPMI'], 3)} con el valor elegido (material suplementario). ")
            if extra_b:
                W.p(extra_b)
            txt = ""
            if R.on("temporal") and trends_b is not None:
                txt += (f"En el tiempo{ref('bert_time')}, " + _trend_text(bert.labels, trends_b)
                        + _sens_text(X.get("trend_sens", {}).get("BERTopic")) + " ")
                trc = X.get("trends_bert_clustered")
                if trc is not None:
                    same = float((trc["Trend"].values == trends_b["Trend"].values).mean())
                    txt += (f"Al repetir el análisis solo con los documentos asignados por el agrupamiento (sin "
                            f"reasignar los outliers; n = {f(int((bert.topics_raw >= 0).sum()), 0)}) y la misma prueba, la "
                            f"clasificación coincidió en el {f(100 * same, 0)} % de los temas. ")
            if "hj_b" in X:
                hjb = X["hj_b"]
                ab = _biplot_associations(hjb)
                txt += (f"El HJ-Biplot correspondiente{ref('hj_bert')} explicó el "
                        f"{f(100 * (hjb.inertia[0] + hjb.inertia[1]), 1)} % de la inercia; el periodo {last_p} "
                        f"se asoció con {enum_es(ab[last_p])}."
                        + (f" Los temas se organizaron en {hjb.k_cols} conglomerados (silueta = {f(hjb.sil_cols, 2)}): "
                           f"{_cluster_text(hjb)}." if getattr(hjb, "col_clusters", None) is not None else ""))
            if txt:
                W.p(txt)

        if C is not None:
            W.h(f"3.{next(sec)}. Comparación entre LDA y BERTopic", 2)
            mt = C["metrics"].set_index("Metric")
            ag = C["agreement"]
            m = C["matches"]
            rob, par, div = (m[m["Agreement"] == a] for a in ("Robust", "Partial", "Divergent"))

            def cmp(metric, name):
                a, b = mt.loc[metric, "LDA"], mt.loc[metric, "BERTopic"]
                who = "LDA" if a > b else "BERTopic"
                return f"{who} obtuvo mayor {name} ({f(a, 3)} en LDA frente a {f(b, 3)} en BERTopic)"
            parts = [cmp("Mean NPMI coherence", "coherencia NPMI"), cmp("Topic diversity (top-25)", "diversidad")]
            if stab_on:
                parts.append(cmp("Mean topic stability (cosine across seeds)", "estabilidad entre semillas"))
            W.p(f"La comparación de la calidad de ambos modelos{ref('T8_model_metrics')} mostró que "
                + enum_es(parts) + ".")

            def pairs(df_, k=4):
                return "; ".join(
                    f"{r['LDA topic']} – {r['BERTopic topic']} (coseno = {f(r['Cosine'], 2)}"
                    + (f"; TRI = {f(r['TRI'], 3)}" if stab_on else "")
                    + f"; términos compartidos: {r['Shared terms'] or '—'})"
                    for _, r in df_.sort_values("Cosine", ascending=False).head(k).iterrows())
            W.p(f"El emparejamiento óptimo entre temas{ref('sim', 'T9_topic_alignment')} identificó "
                f"{pl(len(rob), 'par convergente', 'pares convergentes')} (coseno ≥ {cfg['tau_strong']}), "
                f"{pl(len(par), 'parcial', 'parciales')} y {pl(len(div), 'divergente', 'divergentes')}. "
                + (f"Los pares convergentes fueron {pairs(rob)}. Estos temas, detectados de forma independiente "
                   "por un modelo probabilístico basado en frecuencias y por otro basado en semántica "
                   "contextual, constituyen el núcleo temático más sólido del campo. " if len(rob) else
                   f"Ningún par alcanzó el umbral de convergencia; los de mayor correspondencia fueron "
                   f"{pairs(par)}. " if len(par) else "")
                + ("Por el contrario, " + enum_es([f"{r['LDA topic'].split(':')[0]} y "
                                                   f"{r['BERTopic topic'].split(':')[0]}"
                                                   for _, r in div.head(3).iterrows()])
                   + " no encontraron un equivalente claro en el otro modelo, lo que sugiere temas sensibles al "
                   "método que deben interpretarse con cautela." if len(div) else ""))
            tag = ag.get("Trend agreement in matched topics", np.nan)
            W.p(f"A nivel de documento{ref('cont')}, la coincidencia entre la asignación de LDA y la de "
                f"BERTopic fue ARI = {f(ag['ARI (all documents)'], 3)} y NMI = {f(ag['NMI (all documents)'], 3)} "
                f"considerando todos los documentos con los outliers reasignados (n = {f(len(bert.topics), 0)}), y "
                f"ARI = {f(ag['ARI (non-outliers)'], 3)} y NMI = {f(ag['NMI (non-outliers)'], 3)} considerando solo "
                f"los documentos asignados originalmente por el agrupamiento (n = {f(int((bert.topics_raw >= 0).sum()), 0)})."
                + (f" En los {ag.get('Trend pairs evaluated (convergent or partial matches)', '')} pares "
                   "convergentes o parciales con tendencia estimable, ambos modelos coincidieron en la clasificación "
                   f"temporal en el {f(100 * tag, 1)} % de los casos ("
                   + "; ".join([f"{t_}: {int(ag.get(k_, 0))}" for k_, t_ in (
                       ("Increasing in both", "creciente en ambos" if inc_w else "emergente en ambos"),
                       ("No significant trend in both", "sin tendencia en ambos"),
                       ("Decreasing in both", "decreciente en ambos" if inc_w else "en declive en ambos"),
                       ("Discordant", "discordantes"))])
                   + ("; kappa de Cohen = " + f(ag.get("Cohen's kappa (trend classes)"), 2)
                      if np.isfinite(ag.get("Cohen's kappa (trend classes)", np.nan)) else "")
                   + ")." if R.on("temporal") and not np.isnan(tag) else ""))
            inf = X.get("inference")
            if inf:
                ch, d = inf["coh"], inf["coh"]["difference"]
                sig = "estadísticamente significativa" if d["p"] < 0.05 else "no significativa"
                txt = (f"Los intervalos de confianza{ref('T8b_inference')} confirmaron estas diferencias: la "
                       f"coherencia NPMI media fue {f(ch['LDA']['mean'], 3)} (IC 95 %: {f(ch['LDA']['lo'], 3)} a "
                       f"{f(ch['LDA']['hi'], 3)}) en LDA y {f(ch['BERTopic']['mean'], 3)} ({f(ch['BERTopic']['lo'], 3)} "
                       f"a {f(ch['BERTopic']['hi'], 3)}) en BERTopic; la diferencia ({f(d['mean'], 3)}; IC 95 %: "
                       f"{f(d['lo'], 3)} a {f(d['hi'], 3)}; p {fp(d['p'])}) fue {sig}. ")
                tc = inf["t_coh"]
                if not np.isnan(tc["p"]):
                    txt += (f"La comparación de la coherencia por tema con la prueba U de Mann-Whitney dio "
                            f"U = {f(tc['U'], 1)}, p {fp(tc['p'])} (r = {f(tc['r'], 3)}). ")
                ts = inf["t_stab"]
                if stab_on and not np.isnan(ts["p"]):
                    txt += (f"La estabilidad media fue {f(inf['stab_lda'][0], 3)} (IC 95 %: {f(inf['stab_lda'][1], 3)} "
                            f"a {f(inf['stab_lda'][2], 3)}) en LDA y {f(inf['stab_bert'][0], 3)} "
                            f"({f(inf['stab_bert'][1], 3)} a {f(inf['stab_bert'][2], 3)}) en BERTopic (U = "
                            f"{f(ts['U'], 1)}, p {fp(ts['p'])}). ")
                if X.get("tri_ci"):
                    m_, lo_, hi_ = X["tri_ci"]
                    txt += f"El TRI medio de los pares emparejados fue {f(m_, 3)} (IC 95 %: {f(lo_, 3)} a {f(hi_, 3)})."
                W.p(txt)
            extra = []
            bm = T.get("topic_best_matches")
            if bm is not None and len(bm):
                nm = int((bm["Hungarian = best"] == "No").sum())
                extra.append(f"en {pl(nm, 'tema', 'temas')} de {len(bm)} la pareja asignada por el emparejamiento uno a "
                             "uno no fue su mejor correspondencia en el otro modelo" if nm else
                             "la pareja de cada tema coincidió con su mejor correspondencia en el otro modelo")
            mt = C["matches"]
            if "Above chance" in mt and mt["Above chance"].isin(["Yes", "No"]).any():
                pr = mt[mt["Above chance"].isin(["Yes", "No"])]
                extra.append(f"{int((pr['Above chance'] == 'Yes').sum())} de {len(pr)} pares superaron la similitud "
                             f"esperada por azar (permutación, p < 0.05; percentil 95 nulo global = "
                             f"{f(C['null']['p95_global'], 3)})" if C.get("null") else "")
                if "Above re-matched null" in mt and mt["Above re-matched null"].isin(["Yes", "No"]).any() and C.get("null"):
                    rr = mt[mt["Above re-matched null"].isin(["Yes", "No"])]
                    extra.append(f"frente a la línea base re-emparejada, más estricta (percentil 95 de los cosenos "
                                 f"emparejados bajo la nula = {f(C['null'].get('p95_rematched', np.nan), 3)}), "
                                 f"{int((rr['Above re-matched null'] == 'Yes').sum())} de {len(rr)} pares la superaron")
            sens = T.get("tau_sensitivity")
            if sens is not None and len(sens):
                extra.append(f"al variar los umbrales, el número de pares convergentes osciló entre "
                             f"{int(sens['Convergent'].min())} y {int(sens['Convergent'].max())} y el de divergentes "
                             f"entre {int(sens['Divergent'].min())} y {int(sens['Divergent'].max())}")
            extra = [e for e in extra if e]
            if extra:
                W.p("Además, " + enum_es(extra) + f"{ref('topic_best_matches', 'tau_sensitivity')}.")

        if "hj_country" in FIG:
            hjc = X["hj_country"]
            ac = _biplot_associations(hjc, 2)
            W.h(f"3.{next(sec)}. Especialización temática de los países", 2)
            W.p(f"El HJ-Biplot país × tema{ref('hj_country')} explicó el "
                f"{f(100 * (hjc.inertia[0] + hjc.inertia[1]), 1)} % de la inercia. "
                + "; ".join(f"{c} se asoció con {enum_es(ac[c])}" for c in list(hjc.rows.index[:4])) + "."
                + (f" Los países se agruparon en {hjc.k_rows} conglomerados ({_cluster_text(hjc, 'row_clusters')})."
                   if getattr(hjc, "row_clusters", None) is not None else ""))
        if "strategic" in FIG:
            W.p(f"El mapa estratégico{ref('strategic')} cruza el crecimiento y el impacto (citas por año) de "
                "cada tema de LDA: los temas del cuadrante superior derecho combinan crecimiento e impacto "
                "elevados y representan frentes de investigación consolidados en expansión.")

        if "T10_most_cited" in T:
            W.h(f"3.{next(sec)}. Documentos más citados", 2)
            mc = T["T10_most_cited"]
            W.p(f"Los documentos más citados{ref('T10_most_cited')} fueron "
                + enum_es([f"{r['Document']}, «{r['Title']}» ({r['Citations']} citas)" for _, r in mc.head(3).iterrows()])
                + "."
                + (" Dentro de los temas de LDA, los trabajos más influyentes fueron: " + "; ".join(
                    f"{g}: {', '.join(d['Document'].head(2))}" for g, d in X["cited_lda"].groupby("Topic", sort=False))
                   + "." if X.get("cited_lda") is not None and len(X["cited_lda"]) else ""))
            if "cocit" in FIG:
                cc = X.get("cocit_clusters", [])
                W.p(f"La red de co-citación{ref('T13_cocited_references', 'cocit')} se organizó en "
                    f"{pl(len(cc), 'comunidad', 'comunidades')}, encabezadas por "
                    + enum_es([", ".join(c[:2]) for c in cc[:4]]) + ".")
        if "callon" in FIG or "sankey" in FIG:
            W.h(f"3.{next(sec)}. Mapa temático y evolución temática", 2)
            if "T11_thematic_map" in T:
                tm = T["T11_thematic_map"]
                byq = {q: tm[tm["Quadrant"] == q]["Label"].tolist() for q in tm["Quadrant"].unique()}
                names = {"Motor themes": "temas motores", "Niche themes": "temas nicho",
                         "Emerging or declining themes": "temas emergentes o en declive", "Basic themes": "temas básicos"}
                W.p(f"El mapa temático{ref('callon', 'T11_thematic_map')} identificó "
                    f"{pl(len(tm), 'grupo temático', 'grupos temáticos')}. "
                    + " ".join(f"Como {names[q]} se ubicaron «" + "»; «".join(v) + "»." for q, v in byq.items() if v)
                    + " ", ("[Interpretar el significado de cada cuadrante para el campo de estudio.]", "hl"))
            if "sankey" in FIG and X.get("evolution"):
                layers, links = X["evolution"]
                strong = sorted(links, key=lambda l: -l["inclusion"])[:3]
                W.p(f"La evolución temática{ref('sankey')} mostró la continuidad y transformación de los grupos de "
                    f"palabras clave entre {layers[0][0]['period']} y {layers[-1][0]['period']}. Los vínculos más fuertes "
                    "fueron " + enum_es([f"«{layers[l['t']][l['i']]['top']}» → «{layers[l['t'] + 1][l['j']]['top']}» "
                                         f"(inclusión = {f(l['inclusion'], 2)})" for l in strong]) + ".")
        if R.validation is not None and "T12_expert_validation" in T:
            V = R.validation
            W.h(f"3.{next(sec)}. Validación por expertos", 2)
            al = V["alpha"]
            tv = V["table"].set_index("Model")
            tv = tv[[m_ in ("LDA", "BERTopic") for m_ in tv.index]]  # sin la fila del alfa de Krippendorff
            txt = (f"Participaron {pl(V['n_raters'], 'evaluador', 'evaluadores')}{ref('T12_expert_validation')}. "
                   + "; ".join(f"{'E' if i == 0 else 'e'}n {m}, la interpretabilidad media fue {tv.loc[m, 'Interpretability (1-5)']}, la "
                               f"coherencia {tv.loc[m, 'Coherence (1-5)']} y la precisión en la prueba de la palabra "
                               f"intrusa {tv.loc[m, 'Word-intrusion precision']}" for i, m in enumerate(tv.index)) + ". ")
            if V["tests"]:
                t_ = V["tests"].get("interpretability", {})
                if t_ and not np.isnan(t_.get("p", np.nan)):
                    txt += (f"La diferencia en interpretabilidad entre modelos fue U = {f(t_['U'], 1)}, "
                            f"p {fp(t_['p'])}. ")
            txt += ("El acuerdo entre evaluadores (alfa de Krippendorff) fue "
                    + enum_es([f"{f(al[k], 2)} para {n}" for k, n in (("interpretability", "la interpretabilidad"),
                                                                       ("coherence", "la coherencia"),
                                                                       ("intrusion", "la palabra intrusa"))
                               if al.get(k) is not None and not np.isnan(al[k])]) + ".")
            fk = (V.get("fleiss_kappa") or {}).get("intrusion")
            if fk is not None and not np.isnan(fk):
                txt += f" La kappa de Fleiss para la elección de la palabra intrusa fue {f(fk, 3)}."
            for m_, nm_ in V.get("ceiling", []):
                txt += (f" En {m_}, la { {'Interpretability (1-5)': 'interpretabilidad', 'Coherence (1-5)': 'coherencia'}.get(nm_, 'precisión de la palabra intrusa') }"
                        " alcanzó el valor máximo en todos los temas (efecto techo), por lo que esta valoración no "
                        "discrimina entre los temas de ese modelo.")
            W.p(txt)
            te = X.get("tri_experts")
            if te:
                F_ = te["facts"]

                def _r(pred, c):
                    v = F_.get((pred, c))
                    if not v:
                        return "no estimable"
                    ci = (f", IC 95 %: {f(v['lo'], 3)} a {f(v['hi'], 3)}" if np.isfinite(v.get("lo", np.nan)) else "")
                    return f"ρ = {f(v['rho'], 3)} (p {fp(v['p'])}{ci})"

                def _d(other, c):
                    v = F_.get(("TRI-" + other, c))
                    if not v:
                        return None
                    sig = "distinta de cero" if (v["lo"] > 0 or v["hi"] < 0) else "no distinta de cero"
                    return (f"Δρ = {f(v['diff'], 3)} (IC 95 %: {f(v['lo'], 3)} a {f(v['hi'], 3)}; bootstrap p "
                            f"{fp(v['p'])}), {sig}")
                W.p(f"En los {te['n_pairs']} pares emparejados con valoración de los expertos{ref('T12b_TRI_vs_experts')}, "
                    f"la correlación del TRI con la interpretabilidad media fue {_r('TRI', 'interpretability')}, con la "
                    f"coherencia {_r('TRI', 'coherence')} y con la precisión de la palabra intrusa "
                    f"{_r('TRI', 'model_precision')}. Con el coseno solo, la correlación con la interpretabilidad fue "
                    f"{_r('Cosine', 'interpretability')}, y con la estabilidad del par sola (media geométrica de las "
                    "dos estabilidades, la misma que entra en el TRI), "
                    f"{_r('Mean stability', 'interpretability')}."
                    + (f" La diferencia entre el TRI y la estabilidad sola fue {_d('Mean stability', 'interpretability')}"
                       + (f", y entre el TRI y el coseno solo, {_d('Cosine', 'interpretability')}"
                          if _d('Cosine', 'interpretability') else "") + "."
                       if _d('Mean stability', 'interpretability') else "")
                    + (" La precisión de la palabra intrusa fue constante entre los pares, por lo que su correlación "
                       "no pudo estimarse." if "model_precision" in F_.get("ceiling", []) else "")
                    + " Con este número de pares, estas correlaciones son exploratorias.")

    # ============================================================== DISCUSIÓN (IA)
    corpus_refs = []
    if "discussion" in sections and R.ai.get("discussion"):
        import re as _re
        W.h("4. Discusión", 1)
        W.note("[Borrador generado con asistencia de IA a partir de los resultados. Debe ser revisado, "
               "contrastado con la literatura y reescrito por los autores. Solo cita documentos del corpus.]")
        refmap = {r["id"]: r for r in getattr(R, "ai_refs", [])}

        def sub(m):
            ids = [x.strip() for x in m.group(1).split(",")]
            parts = []
            for i in ids:
                if i in refmap:
                    if i not in corpus_refs:
                        corpus_refs.append(i)
                    parts.append(refmap[i]["cite"].replace(" (", ", ").rstrip(")"))
            return "(" + "; ".join(parts) + ")" if parts else ""
        for para in [x.strip() for x in R.ai["discussion"].split("\n") if x.strip()]:
            if para.startswith("#"):
                W.h(para.lstrip("# ").strip(), 2)
                continue
            txt = _re.sub(r"\[(R\d+(?:\s*,\s*R\d+)*)\]", sub, para)
            parts = _re.split(r"(\[cita externa\])", txt)
            W.p(*[(x, "hl") if x == "[cita externa]" else x for x in parts if x])

    # ============================================================== TABLAS / FIGURAS
    if "tables" in sections and W.tab_no:
        W.doc.add_page_break()
        W.h("Tables", 1)
        for k in W.tab_no:
            t = T[k]
            if k == "T9_topic_alignment":
                cols = ["LDA topic", "BERTopic topic", "Cosine", "Jaccard top-10", "TRI", "Agreement",
                        "Trend LDA", "Trend BERTopic"]
                t = t[[c for c in cols if c in t.columns]]
            if k == "T2_top_sources":
                t = t.head(10)
            W.table(k, t, *TAB_CAPTIONS[k])
    if "figures" in sections and W.fig_no:
        W.doc.add_page_break()
        W.h("Figures", 1)
        def cap_of(k):
            if k == "annual" and "MeanTCperYear" in ap:
                return "Annual scientific production and mean citations per year."
            cap = FIG_CAPTIONS.get(k, "")
            if k == "trends" and lda is not None and bert is not None:
                cap += " Left: LDA; right: BERTopic."
            shapes = "ellipses" if cfg.get("cluster_shape") == "ellipse" else "convex hulls"
            tt = {"mann_kendall_hr": "Mann-Kendall test corrected for autocorrelation, Hamed-Rao",
                  "mann_kendall": "classical Mann-Kendall test, without autocorrelation correction",
                  "ols": "t-test of the OLS slope"}.get(cfg.get("trend_test"), "Mann-Kendall test")
            return cap.replace("{shapes}", shapes).replace("{trend_test}", tt)
        for k in W.fig_entries:
            if k in comps:
                cap = " ".join(f"({chr(97 + i)}) {cap_of(pk)}" for i, pk in enumerate(comps[k]))
            else:
                cap = cap_of(k)
            W.figure(k, FIG[k], cap)
    if "checklist" in sections:
        used.add("montazeri")
    if "references" in sections and used:
        W.h("Referencias (métodos)", 1)
        for k in sorted(used, key=lambda x: REFS[x]):
            from .pipeline import __version__ as _bt_ver
            p = W.doc.add_paragraph(REFS[k].replace("{version}", _bt_ver))
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.75)
    if corpus_refs:
        from .citations import full_ref
        W.h("Referencias del corpus citadas en la discusión", 1)
        rows = {r["id"]: r for r in R.ai_refs}
        for rid in sorted(corpus_refs, key=lambda i: rows[i]["cite"]):
            p = W.doc.add_paragraph(full_ref(R.df.iloc[rows[rid]["row"]]))
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.75)
    if "checklist" in sections:
        _checklist(W, R, meta, FIG, T)
    W.doc.save(path)
    return path, cited


def _checklist(W, R, meta, FIG, T):
    """Lista de verificación basada en los requisitos mínimos de BIBLIO y PRISMA-S + declaración de datos."""
    W.doc.add_page_break()
    W.h("Material para el envío", 1)
    W.note("[Lista orientativa basada en BIBLIO (Montazeri et al., 2023) y PRISMA 2020. Verifique cada ítem "
           "con la versión oficial de la guía y con las instrucciones de la revista.]")
    q = bool(meta.get("query"))
    d = bool(meta.get("search_date"))
    items = [
        ("Title identifies the study as a bibliometric / topic-modelling analysis", "Title", True),
        ("Databases searched and rationale", "2.1", True),
        ("Full Boolean search strategy and searched fields", "2.1", q),
        ("Date of the search", "2.1", d),
        ("Export format and fields retrieved", "2.1", True),
        ("Deduplication procedure across databases", "2.2", True),
        ("Eligibility criteria (years, document types, languages)", "2.2", True),
        ("Flow diagram of records", "Figure 1", "prisma" in FIG),
        ("Software, versions and random seeds", "Reproducibility", True),
        ("Definition of bibliometric indicators", "2.3", R.on("biblio")),
        ("Text preprocessing", "Methods", R.lda is not None or R.bert is not None),
        ("Topic-model parameters and selection of the number of topics", "Methods", R.lda is not None),
        ("Validation of topics (coherence, stability, experts)", "Methods / Results",
         R.validation is not None or R.on("stability")),
        ("Uncertainty of comparisons (confidence intervals, tests)", "Results", "T8b_inference" in T),
        ("Use of AI tools disclosed", "Methods", bool(R.ai)),
        ("Limitations (database coverage, language, document types)", "Discussion", False),
        ("Data and code availability", "Statement below", True),
    ]
    import pandas as pd
    t = pd.DataFrame([{"Item": i, "Reported in": w, "Status": "Done" if ok else "To complete by authors"}
                      for i, w, ok in items])
    W.tab_n += 1
    W.tab_no["checklist"] = W.tab_n
    W.table("checklist", t, "Reporting checklist (adapted from BIBLIO and PRISMA 2020).")
    W.h("Declaración de disponibilidad de datos y código", 2)
    by_ = R.merge_stats["records_by_db"]
    lic = [d for d in bio.DBS if d in by_ and d != "OpenAlex"]
    txt = ""
    if lic:
        txt = (f"Los registros bibliográficos de {enum_es(lic)} están sujetos a las condiciones de licencia de "
               + ("dichas bases" if len(lic) > 1 else "dicha base") + ", por lo que no pueden redistribuirse"
               + ("; los de OpenAlex son de dominio público (CC0) y pueden compartirse íntegramente" if "OpenAlex" in by_
                  else "") + "; ")
    elif "OpenAlex" in by_:
        txt = ("Los registros bibliográficos se obtuvieron de OpenAlex, cuyos datos son de dominio público (CC0) y "
               "pueden compartirse íntegramente; ")
    W.p(txt + "la ecuación de búsqueda, los identificadores de los "
        "documentos (DOI/UT/EID/OpenAlex ID), la asignación de temas por documento, las tablas intermedias y el script de "
        "Python con la configuración completa del análisis se proporcionan como material suplementario. El código de "
        "BiblioTopic es de acceso abierto en https://github.com/CarlosSalasMacias/BiblioTopic y está archivado "
        "en Zenodo (", ("DOI: [completar]", "hl"), ").")


# ------------------------------------------------------------------ título
def _topic_phrase(R, meta):
    """Tema del estudio: el indicado por el usuario; si no, la frase de la ecuación de búsqueda o las
    palabras clave más frecuentes del corpus."""
    import re
    t = (meta.get("topic_name") or "").strip()
    if t:
        return t
    # términos de búsqueda SIN los excluidos con NOT (mismo criterio que extract_query_terms); se elige el que
    # aparece en más documentos del corpus. Antes se tomaba la primera frase entre comillas de la ecuación, que
    # podía ser un término excluido (p. ej., NOT "coffee shop*").
    from . import io as bio
    terms = [w for w in (R.cfg.get("query_terms") or []) if str(w).strip()]
    if not terms:
        terms = bio.extract_query_terms(R.cfg.get("search_scopus", ""), R.cfg.get("search_wos", ""))
    if terms:
        df = getattr(R, "df", None)
        if df is not None and len(df):
            txt = (df["TI"].fillna("") + " " + df["AB"].fillna("")).str.lower()
            counts = {t: int(txt.str.contains(r"\b" + re.escape(str(t).lower()), regex=True).sum()) for t in terms}
            return max(terms, key=lambda t: (counts[t], -terms.index(t)))
        return terms[0]
    kw = R.tables.get("T5_keywords")
    if kw is not None and len(kw):
        return " and ".join(str(k) for k in kw["Keyword"].values[:2])
    return "[topic]"


def _cap(s):
    return s[:1].upper() + s[1:] if s else s


def propose_titles(R, meta=None):
    """Títulos en inglés acordes con el tema del corpus y los análisis realizados (de más a menos sobrio)."""
    meta = meta or {}
    topic = _topic_phrase(R, meta)
    df, lda, bert, X = R.df, R.lda, R.bert, R.facts
    y0 = int(df["PY"].min())
    y1 = int(X.get("last_full_year") or df["PY"].max())
    span = f"{y0}–{y1}"
    years = y1 - y0 + 1
    both = lda is not None and bert is not None
    models = "LDA and BERTopic" if both else ("LDA" if lda is not None else "BERTopic" if bert is not None else "")
    extras = []
    if X.get("hj_l") is not None or X.get("hj_b") is not None:
        extras.append("HJ-Biplot")
    if "sankey" in R.figs or "callon" in R.figs:
        extras.append("thematic evolution")
    out = []
    short = len(topic.split()) <= 3 and not re.search(r"\b(in|of|for|on|and|with)\b", topic)
    lead = f"{_cap(topic)} research" if short else f"Research on {topic}"   # al inicio del título
    mid = f"{topic} research" if short else f"research on {topic}"          # dentro del título
    if both:
        out.append(f"{lead} ({span}): a bibliometric analysis and comparison of LDA and BERTopic topic models")
        out.append(f"Thematic structure and evolution of {mid}: evidence from LDA and BERTopic")
    elif models:
        out.append(f"{lead} ({span}): a bibliometric and {models} topic-modelling analysis")
        out.append(f"Thematic structure and evolution of {mid}: a {models} topic-modelling approach")
    else:
        out.append(f"{lead} ({span}): a bibliometric analysis")
        out.append(f"Mapping the intellectual and social structure of {mid}")
    # Con nombres de temas asignados por los autores: de qué tema a qué tema ha evolucionado el campo
    r = lda if lda is not None and getattr(lda, "custom_labels", False) else (
        bert if bert is not None and getattr(bert, "custom_labels", False) else None)
    tr = None if r is None else X.get("trends_lda" if r is lda else "trends_bert")
    if tr is not None and len(tr):
        names = [l.split(":", 1)[1].strip() if ":" in l else l for l in r.labels]
        sl = tr["Slope"].values
        hot = [i for i in range(len(names)) if tr["Trend"].iloc[i] == "Hot"]
        cold = [i for i in range(len(names)) if tr["Trend"].iloc[i] == "Cold"]
        if hot and cold:
            h, c = max(hot, key=lambda i: sl[i]), min(cold, key=lambda i: sl[i])
            out.append(f"From {names[c].lower()} to {names[h].lower()}: {years} years of {mid} "
                       f"mapped with bibliometrics and topic modelling")
        elif hot:
            h = max(hot, key=lambda i: sl[i])
            out.append(f"The rise of {names[h].lower()} in {mid}: a bibliometric and "
                       f"topic-modelling analysis ({span})")
    tl = ["bibliometrics"] + (["topic modelling"] if models else []) + extras[:1]
    tools = tl[0] if len(tl) == 1 else ", ".join(tl[:-1]) + " and " + tl[-1]
    out.append(f"Mapping {years} years of {mid} with {tools}")
    if X.get("hj_country") is not None:
        out.append(f"Who studies what in {topic}? Countries, collaboration and research topics ({span})")
    seen, res = set(), []
    for t in out:
        if t.lower() not in seen:
            seen.add(t.lower())
            res.append(t)
    return res
