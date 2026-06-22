---
name: ontology-build
description: Build a domain ontology and emit a Protégé-compatible OWL/XML file following the Noy & McGuinness "Ontology Development 101" seven-step methodology (as popularized in Chinese by rogerspy.github.io). Use when the user asks to construct a knowledge-graph ontology, design classes/properties/instances, model an OWL ontology, or produce a `.owl`/`.rdf` file that opens in Protégé. Covers the full pipeline: scope & competency questions → reuse scan → enumerate terms → class hierarchy → properties (object/data) → facets (cardinality, domain, range) → instances, plus the modeling rules (is-a transitivity, disjoint siblings, inverse properties, naming conventions) needed for a clean OWL artifact.
license: MIT
---

# Ontology Build

A disciplined, methodology-driven workflow for building OWL ontologies that load cleanly in Protégé. Grounded in *Ontology Development 101* (Noy & McGuinness), operationalized as seven concrete steps with a templated OWL/XML emitter.

## When to Use

Trigger this skill when the user:
- Asks to "build an ontology" for a domain (wine, food, medical, HR, finance, etc.)
- Wants a `.owl` / `.rdf` / `KnowledgeGraph.xlm` file for Protégé
- Mentions 本体构建, 知识图谱建模, OWL, class hierarchy, object/data property
- Needs to iterate an existing ontology following a principled method

## Core Principle

> **There is no single correct ontology.** The "best" ontology is one that satisfies the user's stated competency questions. Iteration is mandatory — first build a coarse, large-grained ontology, then refine. Never try to model everything.

## The Seven-Step Workflow

Each step below is a phase you must execute **in order** with the user. Do not skip ahead to writing OWL until steps 1–6 are settled; step 7 (instances) is optional and often deferred.

---

### Step 1 — Determine domain & scope (能力边界)

Ask the user, and record answers in the conversation as a fenced block:

1. What is the domain? (e.g. "酒类与食物" / "心血管疾病" / "电商商品")
2. What is the ontology *for*? (QA system, recommendation, NLP, search, compliance…)
3. What **competency questions** must it answer? (Gruninger & Fox 1995 — list 4–8 concrete questions)
4. Who will use it?

The competency questions are the contract. Every class and property added later must trace back to at least one question. If a candidate term doesn't help answer any question, **exclude it**.

**Example competency questions (wine domain):**
- When choosing a wine, what should I consider?
- Is Cabernet Sauvignon suitable for seafood?
- Which wine pairs best with grilled meat?
- What wine characteristics affect pairing?

---

### Step 2 — Reuse existing ontologies (复用)

Before inventing terms, search:
- **OpenKG** (http://openkg.cn/home) — largest Chinese open KG
- **Protege Ontology Library** (https://protegewiki.stanford.edu/wiki/Protege_Ontology_Library)
- **DAML** (http://www.daml.org/ontologies/)
- **Ontolingua** (http://www.ksl.stanford.edu/software/ontolingua/)
- **UNSPSC** / **RosettaNet** / **schema.org** / **DBpedia** / **Wikidata**

Use WebSearch when practical. Record which (if any) ontologies are imported; their namespaces must be declared in the OWL header. Default `owl:imports` is empty.

---

### Step 3 — Enumerate important terms (术语枚举)

Produce an **unstructured flat list** of nouns/verbs in the domain. Don't worry yet about class vs. property vs. instance — just brain-dump.

Prompt the user: *"When you talk about X, what do you discuss? What are its attributes? What relates to it?"*

Example (wine):
> grape, winery, region, color, body, flavor, sugar, alcohol, vintage, year, price, dish, ingredient, cuisine, pairing, maker, produces, made-from, located-in…

This list is the raw material for steps 4–6.

---

### Step 4 — Define classes & hierarchy (类层级)

Pick one of three strategies:

| Strategy | When to use |
|---|---|
| **Top-down** | Developer has systematic domain understanding; start from most general concept |
| **Bottom-up** | Start from concrete instances, cluster upward |
| **Middle-out** (recommended default) | Define salient mid-level classes first, generalize & specialize from there |

**Hard rules (article §4):**
- **"is-a" must be transitive**: if `C ⊑ B` and `B ⊑ A`, then `C ⊑ A`. Every subclass must satisfy it.
- **No class cycles**: A ⊑ B and B ⊑ A means A ≡ B — collapse them.
- **Siblings at the same abstraction level** (except root). Avoid one-child parents and parents with >12 direct children — add/remove intermediate levels.
- **Singular vs plural**: pick one convention, stay consistent. Don't make `wine` ⊑ `wines`.
- **Class ≠ its name**: synonyms (熵增定律 / 克劳修斯表述) are *the same class*; use `owl:equivalentClass` or `skos:altLabel`, never parallel classes.
- **Mark disjoint siblings** when no instance can belong to both (e.g. `RedWine` ⊓ `WhiteWine` = ⊥). Catches multi-inheritance modeling errors.

**Class vs. property decision (§4.5):** if the distinction between two values would change what other slots apply, make it a **class**. Otherwise make it a property value. Color is a property in most domains but a class-divider in wine.

**Class vs. instance decision (§4.6):** instances are the finest granularity your competency questions require. If you need to subdivide further, it's a class, not an instance. (Knowledge systems have no "subinstance.")

---

### Step 5 — Define properties (slots)

Attach properties to the **most general class** that has them; subclasses inherit. OWL splits properties into:

- **`owl:ObjectProperty`** — links entity to entity (`madeFromGrape`, `producedBy`, `hasRegion`)
- **`owl:DatatypeProperty`** — links entity to literal (`hasYear xsd:integer`, `hasColor xsd:string`, `hasAlcoholContent xsd:decimal`)
- **`owl:AnnotationProperty`** — metadata (`rdfs:label`, `rdfs:comment`, `skos:prefLabel`)

**Naming convention — pick once, apply everywhere:**
- Class names: `PascalCase` (e.g. `RedWine`)
- Property names: `camelCase`, conventionally `has-X` / `-of` suffix (e.g. `hasMaker`, `madeFromGrape`)
- No abbreviations, no `class`/`property`/`slot` words in names
- Use English where possible — many tools handle CJK poorly

---

### Step 6 — Define facets (刻面)

For every property specify:

- **Domain** (`rdfs:domain`) — the most general class the property applies to. Never over-generalize to `owl:Thing`.
- **Range** (`rdfs:range`) — most general allowed value. If a value set covers a class and all its subclasses, replace with the parent.
- **Cardinality** (`owl:minCardinality` / `owl:maxCardinality` / `owl:cardinality`) — e.g. wine has ≥1 grape.
- **Datatype** for data properties — `xsd:string`, `xsd:integer`, `xsd:decimal`, `xsd:boolean`, `xsd:dateTime`, or `owl oneOf {...}` for enumerations.

**Inverse properties (§5.1)** — declare with `owl:inverseOf`:
- `producedBy` (domain: Wine, range: Winery) `owl:inverseOf` `produces` (domain: Winery, range: Wine)
- Reasoner then auto-fills the inverse when one side is asserted.

**Default vs. fixed values (§5.2)** — OWL has no native "default"; use `owl:hasValue` on a subclass for a fixed value (e.g. `WhiteWine ⊑ hasColor value "无色透明"`) or `rdfs:comment` for a soft default.

---

### Step 7 — Instantiate (实例) — optional, often deferred

For each instance:
1. Pick its class
2. Create a named individual (`owl:NamedIndividual`)
3. Assert type (`rdf:type`)
4. Fill property values (`hasMaker`, `hasYear`, …)

Only build instances if the user's use case demands them (knowledge base population). Pure schema ontologies stop at step 6.

---

## Output Format — OWL/XML for Protégé

Produce **one file** named `<Domain>.owl` (ASCII, e.g. `WineOntology.owl`). Use OWL/XML serialisation — RDF/XML also works but OWL/XML is what Protégé writes natively and round-trips best.

**Mandatory header structure** (see `templates/ontology-template.owl`):

```xml
<?xml version="1.0"?>
<rdf:RDF xmlns="http://example.org/<domain>#"
     xml:base="http://example.org/<domain>"
     xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
     xmlns:owl="http://www.w3.org/2002/07/owl#"
     xmlns:xml="http://www.w3.org/XML/1998/namespace"
     xmlns:xsd="http://www.w3.org/2001/XMLSchema#"
     xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#"
     ontologyIRI="http://example.org/<domain>#">
    <owl:Ontology rdf:about="http://example.org/<domain>"/>
    <!-- 1. Declaration axioms first -->
    <!-- 2. Classes with subclass/disjoint axioms -->
    <!-- 3. Object properties with domain/range/inverse -->
    <!-- 4. Datatype properties with domain/range -->
    <!-- 5. Individuals (optional) -->
</rdf:RDF>
```

### Validation gate before delivery

Before handing the file to the user, run `scripts/validate_owl.py <file>.owl`. It checks:
- Well-formed XML
- `owl:Ontology` declaration exists
- Every `rdf:resource` used resolves to a declared entity (catches typos in IRIs)
- Disjoint-classes are declared as pairs (not missing)
- No class is its own subclass (cycle guard)

If `owlrl` or `rdflib` is installed, additionally run reasoning to confirm no inconsistency. If neither is installed, fall back to `xmllint --noout <file>.owl` for XML well-formedness and report the limitation honestly.

### Delivery checklist

- [ ] OWL file passes `scripts/validate_owl.py`
- [ ] Opens in Protégé (instruct user: `File → Open` and select the `.owl`)
- [ ] IRI stable, no `example.org` placeholder if user gave a real namespace
- [ ] Each class traceable to ≥1 competency question (verify in your final summary)

---

## Anti-patterns to refuse (article §4 & §6)

When the user proposes these, push back and cite the rule:

| Anti-pattern | Rule |
|---|---|
| Single-child subclass | §4.2 — either add siblings or merge |
| Parent with >12 children | §4.2 — introduce intermediate level |
| `wine ⊑ wines` (singular/plural mixing) | §4.1 — pick one |
| Class synonyms as separate classes | §4.1 — use `owl:equivalentClass` |
| Domain/Range set to `owl:Thing` | §3.6 — narrow it |
| Range enumerating all subclasses instead of parent | §3.6 — replace with parent |
| Property named `Class` or `Slot` | §6.4 — rename |
| Abbreviations in names | §6.4 — expand |
| Mixed PascalCase/camelCase | §6 — pick convention once |

---

## References

- `references/competency-questions.md` — patterns & anti-patterns for writing good competency questions
- `references/owl-quick-reference.md` — copy-paste OWL/XML snippets for common axioms
- `references/modeling-rules.md` — full checklist derived from article §4–§6
- `templates/ontology-template.owl` — full skeleton with comments
- `scripts/validate_owl.py` — pre-delivery validator
- `examples/WineOntology.owl` — running example from rogerspy's article

## Bibliography

- Noy, N.F. & McGuinness, D.L. *Ontology Development 101: A Guide to Creating Your First Ontology*. Stanford. https://protege.stanford.edu/publications/ontology_development/ontology101.pdf
- Uschold, M. & Gruninger, M. (1996). *Ontologies: Principles, Methods and Applications*.
- Gruninger, M. & Fox, M.S. (1995). *Methodology for the Design and Evaluation of Ontologies* (competency questions).
- rogerspy. *知识图谱：知识建模（二）构建本体的方法论*. https://rogerspy.github.io/2021/08/23/kg-build-ontology-method/
