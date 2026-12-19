// node tests/js/test_query.mjs
import assert from "node:assert/strict";
import { buildQueries, term } from "../../js/query.js";

assert.equal(term('coffea arabica'), '"coffea arabica"');
assert.equal(term(' climat* '), 'climat*');
assert.equal(term('(soil)'), 'soil');
assert.equal(term('near'), '"near"');

let q = buildQueries({ concepts: [{ terms: 'coffee, "coffea arabica"' }, { terms: 'climate change, global warming' }],
  yearFrom: 1990, yearTo: 2026, articlesOnly: true, englishOnly: true });
assert.equal(q.scopus, 'TITLE-ABS-KEY ( ( coffee OR "coffea arabica" ) AND ( "climate change" OR "global warming" ) )'
  + ' AND PUBYEAR > 1989 AND PUBYEAR < 2027 AND ( DOCTYPE ( ar ) OR DOCTYPE ( re ) ) AND LANGUAGE ( english )');
assert.equal(q.wos, 'TS=( ( coffee OR "coffea arabica" ) AND ( "climate change" OR "global warming" ) )'
  + ' AND PY=(1990-2026) AND DT=(Article OR Review) AND LA=(English)');

q = buildQueries({ concepts: [{ terms: 'heavy metal', context: 'music*, band*, fan*' }, { terms: '' }] });
assert.equal(q.scopus, 'TITLE-ABS-KEY ( ( "heavy metal" W/3 ( music* OR band* OR fan* ) ) )');
assert.equal(q.wos, 'TS=( ( "heavy metal" NEAR/3 ( music* OR band* OR fan* ) ) )');
assert.equal(q.nConcepts, 1);

q = buildQueries({ concepts: [{ terms: 'heavy metal, metal music, metalhead*', ambiguous: 'heavy metal', context: 'music*, band*' }] });
assert.equal(q.scopus, 'TITLE-ABS-KEY ( ( ( "heavy metal" W/3 ( music* OR band* ) ) OR "metal music" OR metalhead* ) )');
assert.equal(q.wos, 'TS=( ( ( "heavy metal" NEAR/3 ( music* OR band* ) ) OR "metal music" OR metalhead* ) )');

assert.equal(q.openalex, '( ( "heavy metal" AND ( music OR band ) ) OR "metal music" OR metalhead )');

q = buildQueries({ concepts: [{ terms: 'cadmium, "heavy metal"' }, { terms: 'cacao, cocoa' }], yearFrom: 2020, yearTo: 2023,
  articlesOnly: true, englishOnly: true });
assert.equal(q.openalex.split("   [")[0], '( cadmium OR "heavy metal" ) AND ( cacao OR cocoa )');
assert.equal(q.openalexUrl, 'https://openalex.org/works?filter=title_and_abstract.search:'
  + '(%20cadmium%20OR%20%22heavy%20metal%22%20)%20AND%20(%20cacao%20OR%20cocoa%20),publication_year:2020-2023,'
  + 'type:article|review,language:en');

assert.equal(buildQueries({ concepts: [{ terms: ' , ' }] }).nConcepts, 0);
console.log("query.js: ok");
