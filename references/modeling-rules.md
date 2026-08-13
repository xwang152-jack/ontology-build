# Modeling Rules Checklist

Derived from rogerspy.github.io §4–§6 (Ontology 101 §4–§6). Apply during steps 4–6 and review before delivery.

Items marked **[auto]** are flagged by `scripts/validate_owl.py` (as a warning, or an error where noted) — the rest need your own eye.

## Class hierarchy

- [ ] **is-a transitivity holds for every `subClassOf`**. If `C ⊑ B` and `B ⊑ A`, every instance of C is also an instance of A.
- [ ] **No class cycles** **[auto, error]**. `A ⊑ B ⊑ A` ⇒ collapse A and B via `owl:equivalentClass`. The validator detects cycles of any length.
- [ ] **Every non-root class has ≥2 siblings** at the same abstraction level **[auto]**. One-child parents signal incompleteness or wrong modeling.
- [ ] **No parent has >12 direct children** **[auto]**. Introduce an intermediate level.
- [ ] **No "flat root"** **[auto, warn ≥5 / error ≥8]**. A class with no `rdfs:subClassOf` axiom is implicitly a subclass of `owl:Thing`. ≥5 classes directly under `owl:Thing` means the middle-out strategy skipped the "middle" step — design or insert a 2–4-bucket intermediate layer (e.g. `Entity / Event / Concept`, `Product / Organization / Process / Location`).
- [ ] **Naming form is consistent** — singular-only or plural-only throughout.
- [ ] **Synonyms are NOT separate classes** — use `owl:equivalentClass` or `skos:altLabel`.
- [ ] **Disjoint siblings declared** when no instance can belong to both **[auto]** (`owl:AllDisjointClasses` or pairwise `owl:disjointWith`).

## Class vs. property vs. instance

- [ ] A distinction is a **class divider** only if it changes which other slots apply. Otherwise it's a property value. (Color: usually property; in wine, class.)
- [ ] A concept is an **instance** (not a class) only if no further subdivision is needed for the competency questions. Knowledge systems have no "subinstance."
- [ ] **Don't subclass by external attribute values** — no `贵州酒`/`法国酒` when `hasRegion` already captures region.
- [ ] Numeric/location/color values default to property, not class.

## Properties

- [ ] Each property attached to the **most general class** that has it — subclasses inherit.
- [ ] Domain is the most general applicable class — never `owl:Thing` **[auto]**.
- [ ] Range is the most general applicable value — never over-generalize; never `owl:Thing` **[auto]**.
- [ ] Range lists *parent* class, not enumeration of all its subclasses.
- [ ] **§3.6 also covers class superclass** — a class with no `rdfs:subClassOf` axiom is implicitly `⊑ owl:Thing`. Don't dump siblings straight under the root; see "flat root" in the Class hierarchy section.
- [ ] Inverse pairs declared via `owl:inverseOf` when both directions exist (`producedBy` ↔ `produces`).
- [ ] Cardinality asserted on subclasses where applicable (`owl:minCardinality`, `owl:maxCardinality`, `owl:cardinality`).
- [ ] Enumeration ranges use `owl:oneOf` RDF lists or `owl:DataRange`.

## Naming

- [ ] Classes: `PascalCase` (`RedWine`, `ProductionFacility`) **[auto]**.
- [ ] Properties: `camelCase`, prefer `has-X` / `-of` suffix (`hasMaker`, `producedBy`) **[auto]**.
- [ ] No abbreviations (`Mgr` → `Manager`).
- [ ] No meta-words (`Class`, `Property`, `Slot`, `Type` in names) **[auto]**.
- [ ] Direct subclass names all share parent stem or all don't — not mixed.
- [ ] ASCII IRIs preferred; CJK only in `rdfs:label` annotations **[auto]**.
