---
name: ontology-build
description: Build a domain ontology and emit a Protégé-compatible OWL file (RDF/XML serialisation) following the Noy & McGuinness "Ontology Development 101" seven-step methodology (as popularized in Chinese by rogerspy.github.io). Use when the user asks to construct a knowledge-graph ontology, design classes/properties/instances, model an OWL ontology, or produce a `.owl`/`.rdf` file that opens in Protégé. Covers the full pipeline: scope & competency questions → reuse scan → enumerate terms → class hierarchy → properties (object/data) → facets (cardinality, domain, range) → instances, plus the modeling rules (is-a transitivity, disjoint siblings, inverse properties, naming conventions) needed for a clean OWL artifact.
license: MIT
---

# Ontology Build

A disciplined, methodology-driven workflow for building OWL ontologies that load cleanly in Protégé. Grounded in *Ontology Development 101* (Noy & McGuinness), operationalized as seven concrete steps with a templated RDF/XML emitter.

## When to Use

Trigger this skill when the user:
- Asks to "build an ontology" for a domain (wine, food, medical, HR, finance, etc.)
- Wants a `.owl` / `.rdf` file for Protégé (or names a knowledge-graph schema file to open there)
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

**The "middle" layer matters most.** The single most common first-draft failure is dumping 6+ sibling concepts straight under `owl:Thing` because no intermediate grouping was planned. Before you write the hierarchy, ask: *"into which 2–4 broad buckets do these concepts fall?"* Common buckets: `Entity / Event / Concept`, `Product / Organization / Process / Location`, `PhysicalObject / InformationObject / Agent`. Even a one-level intermediate (e.g. `BeverageEcosystem` containing both `Beverage` and `Producer`) fixes a flat root and makes the ontology readable at a glance. `validate_owl.py` WARNING 10 / ERROR and `render_tree.py` exist to catch this — but designing it right the first time is cheaper than fixing it after.

**Hard rules (article §4):**
- **"is-a" must be transitive**: if `C ⊑ B` and `B ⊑ A`, then `C ⊑ A`. Every subclass must satisfy it.
- **No class cycles**: A ⊑ B and B ⊑ A means A ≡ B — collapse them.
- **Siblings at the same abstraction level** (except root). Avoid one-child parents and parents with >12 direct children — add/remove intermediate levels.
- **Avoid a "flat root"**: ≥5 classes directly under `owl:Thing` is a §3.6/§4.2 smell. Default to a 2–3 level hierarchy even for small domains.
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

**§3.6 in both directions.** "Avoid over-generalizing to `owl:Thing`" applies *both* to property domain/range AND to a class's own superclass. A class with no `rdfs:subClassOf` axiom is implicitly a subclass of `owl:Thing` — see step 4's "avoid a flat root".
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

## Output Format — RDF/XML for Protégé

Produce **one file** named `<Domain>.owl` (ASCII, e.g. `BaijiuOntology.owl`). Use RDF/XML serialisation (root element `<rdf:RDF>`) — it's the most widely round-tripped OWL syntax and loads natively in Protégé 5.x. The bundled template and example are RDF/XML; match their shape. (OWL/XML — root element `<Ontology>` — is a distinct syntax Protégé can also read, but the template does **not** use it; don't mix the two.)

**Mandatory header structure** (see `templates/ontology-template.owl`):

```xml
<?xml version="1.0"?>
<rdf:RDF xmlns="http://example.org/DOMAIN#"
     xml:base="http://example.org/DOMAIN"
     xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
     xmlns:owl="http://www.w3.org/2002/07/owl#"
     xmlns:xml="http://www.w3.org/XML/1998/namespace"
     xmlns:xsd="http://www.w3.org/2001/XMLSchema#"
     xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#"
     xmlns:skos="http://www.w3.org/2004/02/skos/core#">
    <owl:Ontology rdf:about="http://example.org/DOMAIN">
        <owl:versionIRI rdf:resource="http://example.org/DOMAIN/0.1.0"/>
    </owl:Ontology>
    <!-- 1. Annotation properties (rdfs:label, skos:*) -->
    <!-- 2. Classes with subclass/disjoint axioms -->
    <!-- 3. Object properties with domain/range/inverse -->
    <!-- 4. Datatype properties with domain/range -->
    <!-- 5. Individuals (optional) -->
</rdf:RDF>
```

Replace the bare token `DOMAIN` with your ontology's short name (e.g. `baijiu`). Keep placeholders as plain tokens — never wrap them in angle brackets like `<domain>`, since `<` inside an XML attribute value makes the file malformed and it will fail the validator.

### Validation gate before delivery

Before handing the file to the user, run **two** checks:

1. `scripts/validate_owl.py <file>.owl` — micro-rules gate (well-formedness, IRI/cycle/parent-child/disjoint/naming).
2. `scripts/render_tree.py <file>.owl` — macro-structure gate (eyeball the tree for a flat root, single-child parents, unexpected grouping). **Paste the rendered tree into the chat as part of your delivery message.**

`validate_owl.py` reports three tiers:

**Errors** (exit 2 — the file is broken, fix before delivery):
- XML not well-formed
- missing `owl:Ontology` declaration
- an `rdf:resource` IRI that is neither external nor declared in the file (catches IRI typos)
- a subclass cycle of any length (`A ⊑ B ⊑ … ⊑ A`)
- **≥8 classes directly ⊑ `owl:Thing`** — almost certainly a missing intermediate layer

**Warnings** (exit 0; `--strict` promotes the batch to exit 1 — modeling-rule smells worth a second look):
- a parent class with exactly one direct child (§4.2)
- a parent with more than 12 direct children (§4.2)
- `rdfs:domain` or `rdfs:range` set to `owl:Thing` (§3.6)
- a set of ≥2 siblings with no disjointness axiom between any pair (§4.8)
- naming drift — classes not PascalCase, properties not camelCase, non-ASCII in the IRI, or meta-words (§6)
- **≥5 (but <8) classes directly ⊑ `owl:Thing`** — flat root; consider an intermediate layer

These warnings are judgement calls: sometimes a lone child or a `owl:Thing` range is genuinely right. Read each one and either fix it or satisfy yourself it's intentional. Run with `--strict` when you want the gate to block on any unresolved warning.

If `rdflib` is installed the script also parses the graph and prints the triple count, surfacing serialisation errors the structural checks can miss; if it's absent the script says so and skips that step. For a pure XML well-formedness fallback you can also run `xmllint --noout <file>.owl`. Always report to the user which checks actually ran.

### Delivery checklist

- [ ] OWL file passes `scripts/validate_owl.py` (re-run after every change)
- [ ] **Run `scripts/render_tree.py` and paste the ASCII tree into the chat** — eyeball it for a flat root, single-child parents, or unexpected grouping. This is the macro-structure check; `validate_owl.py` is the micro-rules check. Both must pass before delivery.
- [ ] Opens in Protégé (instruct user: `File → Open` and select the `.owl`)
- [ ] IRI stable, no `example.org` placeholder if user gave a real namespace
- [ ] Each class traceable to ≥1 competency question (verify in your final summary)

---

## Anti-patterns to refuse (article §4 & §6)

When the user proposes these, push back and cite the rule. The **Caught** column shows which the validator flags automatically (✓ = `validate_owl.py` reports it, so you don't have to eyeball it — but you still decide whether the flag is a real problem):

| Anti-pattern | Rule | Caught |
|---|---|---|
| Single-child subclass | §4.2 — either add siblings or merge | ✓ warn |
| Parent with >12 children | §4.2 — introduce intermediate level | ✓ warn |
| **Flat root — ≥5 classes directly ⊑ `owl:Thing`** | §3.6 + §4.2 — middle-out needs an intermediate layer | ✓ warn (≥5) / ✓ **error** (≥8) |
| Sibling set with no disjointness axiom | §4.8 — declare `owl:AllDisjointClasses` if mutually exclusive | ✓ warn |
| Domain/Range set to `owl:Thing` | §3.6 — narrow it | ✓ warn |
| Property named `Class` or `Slot` | §6.4 — rename | ✓ warn |
| Class not PascalCase / property not camelCase | §6 — pick convention once | ✓ warn |
| Non-ASCII in the IRI (CJK belongs in `rdfs:label`) | §6 — ASCII IRI + label | ✓ warn |
| Undeclared IRI referenced (typo) | — | ✓ **error** |
| Subclass cycle of any length | §4.2 — collapse via `owl:equivalentClass` | ✓ **error** |
| `wine ⊑ wines` (singular/plural mixing) | §4.1 — pick one | eyeball |
| Class synonyms as separate classes | §4.1 — use `owl:equivalentClass` | eyeball |
| Range enumerating all subclasses instead of parent | §3.6 — replace with parent | eyeball |
| Abbreviations in names | §6.4 — expand | eyeball |

---

## References

- `references/competency-questions.md` — patterns & anti-patterns for writing good competency questions
- `references/owl-quick-reference.md` — copy-paste RDF/XML snippets for common OWL axioms
- `references/modeling-rules.md` — full checklist derived from article §4–§6
- `templates/ontology-template.owl` — full skeleton with comments
- `scripts/validate_owl.py` — pre-delivery validator (micro rules + flat-root check)
- `scripts/render_tree.py` — ASCII class-tree renderer; **run before delivery** so you eyeball the macro structure
- `examples/BaijiuOntology.owl` — end-to-end worked example (白酒 domain, validated)

## Bibliography

- Noy, N.F. & McGuinness, D.L. *Ontology Development 101: A Guide to Creating Your First Ontology*. Stanford. https://protege.stanford.edu/publications/ontology_development/ontology101.pdf
- Uschold, M. & Gruninger, M. (1996). *Ontologies: Principles, Methods and Applications*.
- Gruninger, M. & Fox, M.S. (1995). *Methodology for the Design and Evaluation of Ontologies* (competency questions).
- rogerspy. *知识图谱：知识建模（二）构建本体的方法论*. https://rogerspy.github.io/2021/08/23/kg-build-ontology-method/
