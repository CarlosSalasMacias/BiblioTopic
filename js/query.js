// BiblioTopic — constructor de ecuaciones de búsqueda para Scopus y Web of Science (sin IA).
// Cada concepto es una lista de sinónimos que se unen con OR; los conceptos se unen con AND. Un concepto puede
// tener «palabras de contexto»: el término debe aparecer cerca de alguna de ellas (Scopus W/n, WoS NEAR/n), lo que
// separa significados de un término ambiguo (p. ej., «heavy metal» como género musical y como grupo de elementos).

export const PROXIMITY = 3;

// Limpia un término: quita comillas, paréntesis y llaves; las frases (con espacio o guion) van entre comillas.
export function term(t) {
  let s = String(t || "").replace(/[“”"{}()[\]]/g, " ").replace(/\s+/g, " ").trim();
  if (!s) return "";
  // operadores escritos como palabra dentro de un término se entrecomillan para que no se interpreten
  if (/[\s-]/.test(s) || /^(and|or|not|near|w)$/i.test(s)) s = `"${s}"`;
  return s;
}

export function splitTerms(text) {
  return String(text || "").split(/[,;\n]/).map(term).filter(Boolean);
}

function group(terms) {
  const u = [...new Set(terms)];
  return u.length === 1 ? u[0] : `( ${u.join(" OR ")} )`;
}

function block(c, near) {
  const t = splitTerms(c.terms);
  const ctx = splitTerms(c.context);
  if (!ctx.length) return t.length ? group(t) : "";
  // solo las palabras ambiguas deben aparecer cerca del contexto; el resto del concepto se busca sin restricción
  let amb = splitTerms(c.ambiguous);
  if (!amb.length) amb = t;
  const rest = t.filter((x) => !amb.includes(x));
  const near_ = `( ${group(amb)} ${near} ${group(ctx)} )`;
  return rest.length ? `( ${near_} OR ${rest.join(" OR ")} )` : near_;
}

// spec: { concepts: [{ terms: "a, b", ambiguous: "a", context: "c, d" }], yearFrom, yearTo, articlesOnly, englishOnly }
export function buildQueries(spec) {
  const cs = (spec.concepts || []);
  const sc = cs.map((c) => block(c, `W/${PROXIMITY}`)).filter(Boolean);
  const ws = cs.map((c) => block(c, `NEAR/${PROXIMITY}`)).filter(Boolean);
  if (!sc.length) return { scopus: "", wos: "", nConcepts: 0 };
  const y0 = Number(spec.yearFrom) || null, y1 = Number(spec.yearTo) || null;
  let scopus = `TITLE-ABS-KEY ( ${sc.join(" AND ")} )`;
  let wos = `TS=( ${ws.join(" AND ")} )`;
  if (y0) scopus += ` AND PUBYEAR > ${y0 - 1}`;
  if (y1) scopus += ` AND PUBYEAR < ${y1 + 1}`;
  if (y0 || y1) wos += ` AND PY=(${y0 || 1900}-${y1 || new Date().getFullYear() + 1})`;
  if (spec.articlesOnly) {
    scopus += " AND ( DOCTYPE ( ar ) OR DOCTYPE ( re ) )";
    wos += " AND DT=(Article OR Review)";
  }
  if (spec.englishOnly) {
    scopus += " AND LANGUAGE ( english )";
    wos += " AND LA=(English)";
  }
  return { scopus, wos, nConcepts: sc.length };
}
