#!/usr/bin/env python3
"""
validate_owl.py — pre-delivery validator for the ontology-build skill.

Two tiers of findings:

  ERRORS (exit 2) — the file is broken and won't behave in Protégé/a reasoner:
    1. XML not well-formed
    2. missing <owl:Ontology> declaration
    3. an rdf:resource IRI that is neither external nor declared in this file
       (catches typos in class/property IRIs)
    4. a subclass cycle of any length (A ⊑ B ⊑ … ⊑ A)

  WARNINGS (exit 0, or exit 1 under --strict) — the file loads, but it breaks
  a modeling rule from Ontology 101 §4–§6. These are judgement calls, so they
  warn rather than fail — but --strict turns the whole batch into a gate:
    5. a parent class with exactly one direct child (§4.2)
    6. a parent class with more than 12 direct children (§4.2)
    7. rdfs:domain or rdfs:range pointing at owl:Thing (§3.6 — narrow it)
    8. ≥2 disjoint-eligible siblings with no disjointness axiom between any of
       them (§4.8 — declare owl:AllDisjointClasses if no instance can be both)
    9. naming convention drift: classes should be PascalCase, properties
       camelCase; non-ASCII belongs in rdfs:label, not the IRI (§6)
   10. FLAT ROOT — too many classes declared as direct children of owl:Thing
       (§3.6 + §4.2 — middle-out strategy needs an intermediate level).
       ≥5 direct children of owl:Thing is a WARNING; ≥8 is an ERROR
       (i.e. almost certainly a missing intermediate layer; --strict is
       implied). The check counts every owl:Class whose subClassOf doesn't
       point at another declared class — OWL gives those an implicit
       superClassOf owl:Thing.

  If rdflib is installed, the file is also parsed as a graph and the triple
  count is reported, surfacing serialisation errors the checks above can miss.
  If rdflib is absent the script says so and skips that step.

Usage:
  python3 validate_owl.py path/to/ontology.owl [--strict]

Exit codes:
  0 = clean, or warnings only (without --strict)
  1 = warnings only, under --strict
  2 = hard errors (incl. flat-root ≥8 → ERROR)

No third-party dependency required for checks 1–10. rdflib used if available.
"""
from __future__ import annotations
import sys
import re
import argparse
import xml.etree.ElementTree as ET

EXTERNAL_NS = (
    "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "http://www.w3.org/2000/01/rdf-schema#",
    "http://www.w3.org/2002/07/owl#",
    "http://www.w3.org/2001/XMLSchema#",
    "http://www.w3.org/XML/1998/namespace",
    "http://www.w3.org/2004/02/skos/core#",
    "http://purl.org/dc/elements/1.1/",
    "http://purl.org/dc/terms/",
)

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
OWL = "http://www.w3.org/2002/07/owl#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
OWL_THING = OWL + "Thing"


def local_name(iri: str) -> str:
    """Return the fragment after the last # or / — the human-facing term."""
    for sep in ("#", "/"):
        if sep in iri:
            return iri.rsplit(sep, 1)[1]
    return iri


def is_external(iri: str) -> bool:
    return any(iri.startswith(ns) for ns in EXTERNAL_NS)


def collect(root):
    """Single pass over the tree gathering everything the checks need."""
    declared = set()
    used = set()
    classes = set()
    object_props = set()
    data_props = set()
    subclass_pairs = []          # (child_iri, parent_iri)
    prop_domains = {}            # prop_iri -> [domain_iri, ...]
    prop_ranges = {}             # prop_iri -> [range_iri, ...]
    disjoint_pairs = set()       # frozenset({a, b}) for every declared disjoint pair

    for elem in root.iter():
        about = elem.get(f"{{{RDF}}}about")
        if about:
            declared.add(about)

        res = elem.get(f"{{{RDF}}}resource")
        if res:
            used.add(res)

        tag = elem.tag

        if tag == f"{{{OWL}}}Class" and about:
            classes.add(about)
            for child in elem:
                if child.tag == f"{{{RDFS}}}subClassOf":
                    target = child.get(f"{{{RDF}}}resource")
                    if target:
                        subclass_pairs.append((about, target))
                elif child.tag == f"{{{OWL}}}disjointWith":
                    other = child.get(f"{{{RDF}}}resource")
                    if other:
                        disjoint_pairs.add(frozenset({about, other}))

        elif tag == f"{{{OWL}}}ObjectProperty" and about:
            object_props.add(about)
            _read_domain_range(elem, about, prop_domains, prop_ranges)

        elif tag == f"{{{OWL}}}DatatypeProperty" and about:
            data_props.add(about)
            _read_domain_range(elem, about, prop_domains, prop_ranges)

        elif tag == f"{{{OWL}}}AllDisjointClasses":
            members = []
            for child in elem:
                if child.tag == f"{{{OWL}}}members":
                    for m in child:
                        mi = m.get(f"{{{RDF}}}about")
                        if mi:
                            members.append(mi)
            for i in range(len(members)):
                for j in range(i + 1, len(members)):
                    disjoint_pairs.add(frozenset({members[i], members[j]}))

    return {
        "declared": declared,
        "used": used,
        "classes": classes,
        "object_props": object_props,
        "data_props": data_props,
        "subclass_pairs": subclass_pairs,
        "prop_domains": prop_domains,
        "prop_ranges": prop_ranges,
        "disjoint_pairs": disjoint_pairs,
    }


def _read_domain_range(elem, iri, prop_domains, prop_ranges):
    for child in elem:
        if child.tag == f"{{{RDFS}}}domain":
            r = child.get(f"{{{RDF}}}resource")
            if r:
                prop_domains.setdefault(iri, []).append(r)
        elif child.tag == f"{{{RDFS}}}range":
            r = child.get(f"{{{RDF}}}resource")
            if r:
                prop_ranges.setdefault(iri, []).append(r)


def find_cycles(subclass_pairs):
    """Detect subclass cycles of any length via DFS. Returns list of cycle paths."""
    graph = {}
    for child, parent in subclass_pairs:
        graph.setdefault(child, []).append(parent)

    WHITE, GRAY, BLACK = 0, 1, 2
    color = {}
    cycles = []

    def dfs(node, stack):
        color[node] = GRAY
        stack.append(node)
        for nxt in graph.get(node, []):
            if color.get(nxt, WHITE) == GRAY:
                # found a back-edge — extract the cycle segment
                idx = stack.index(nxt)
                cycles.append(stack[idx:] + [nxt])
            elif color.get(nxt, WHITE) == WHITE:
                dfs(nxt, stack)
        stack.pop()
        color[node] = BLACK

    for node in list(graph.keys()):
        if color.get(node, WHITE) == WHITE:
            dfs(node, [])
    return cycles


def check_naming(data, warnings):
    pascal = re.compile(r"^[A-Z][A-Za-z0-9]*$")
    camel = re.compile(r"^[a-z][A-Za-z0-9]*$")
    ascii_only = re.compile(r"^[\x00-\x7f]+$")
    meta_words = {"Class", "Property", "Slot", "Type", "class", "property"}

    for cls in sorted(data["classes"]):
        name = local_name(cls)
        if not ascii_only.match(name):
            warnings.append(f"§6 naming: class IRI contains non-ASCII '{name}' "
                            f"— prefer an ASCII IRI and put CJK in rdfs:label")
        elif not pascal.match(name):
            warnings.append(f"§6 naming: class '{name}' is not PascalCase")
        if name in meta_words:
            warnings.append(f"§6 naming: class '{name}' is a meta-word — rename")

    for prop in sorted(data["object_props"] | data["data_props"]):
        name = local_name(prop)
        if not ascii_only.match(name):
            warnings.append(f"§6 naming: property IRI contains non-ASCII '{name}' "
                            f"— prefer an ASCII IRI and put CJK in rdfs:label")
        elif not camel.match(name):
            warnings.append(f"§6 naming: property '{name}' is not camelCase")
        if name in meta_words:
            warnings.append(f"§6 naming: property '{name}' is a meta-word — rename")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("owl_file")
    ap.add_argument("--strict", action="store_true",
                    help="treat modeling-rule warnings as a failure (exit 1)")
    args = ap.parse_args()

    errors = []
    warnings = []

    try:
        tree = ET.parse(args.owl_file)
    except ET.ParseError as e:
        print(f"[FAIL] XML parse error: {e}", file=sys.stderr)
        return 2
    root = tree.getroot()

    data = collect(root)
    declared = data["declared"]
    used = data["used"]

    # --- ERROR 2: owl:Ontology present, and exclude version/import IRIs from
    #             the "must be declared" set (they legitimately point outward).
    ontology_el = root.find(f"{{{OWL}}}Ontology")
    if ontology_el is None:
        errors.append("missing <owl:Ontology> declaration at top level")
    else:
        for tagname in ("versionIRI", "imports"):
            for child in ontology_el:
                if child.tag == f"{{{OWL}}}{tagname}":
                    r = child.get(f"{{{RDF}}}resource")
                    if r:
                        used.discard(r)

    # --- ERROR 3: undeclared IRI references
    undeclared = sorted(
        iri for iri in used
        if not is_external(iri) and iri not in declared
    )
    for u in undeclared[:20]:
        errors.append(f"undeclared IRI referenced: {u}")
    if len(undeclared) > 20:
        errors.append(f"... and {len(undeclared) - 20} more undeclared IRIs")

    # --- ERROR 4: subclass cycles of any length
    for cycle in find_cycles(data["subclass_pairs"]):
        pretty = " ⊑ ".join(local_name(c) for c in cycle)
        errors.append(f"subclass cycle: {pretty}")

    # --- WARNING 5 & 6: child-count per parent (only parents declared in-file)
    children = {}
    for child, parent in data["subclass_pairs"]:
        if parent in data["classes"]:
            children.setdefault(parent, []).append(child)
    for parent, kids in sorted(children.items()):
        n = len(set(kids))
        if n == 1:
            warnings.append(f"§4.2 hierarchy: '{local_name(parent)}' has a single "
                            f"child '{local_name(kids[0])}' — add siblings or merge")
        elif n > 12:
            warnings.append(f"§4.2 hierarchy: '{local_name(parent)}' has {n} direct "
                            f"children (>12) — introduce an intermediate level")

    # --- WARNING 10 / ERROR: FLAT ROOT — too many classes ⊑ owl:Thing.
    # In OWL a class with no subClassOf axiom is implicitly a subclass of
    # owl:Thing. So "directly under root" = "in data['classes'] but missing
    # from any subclass_pairs as the child side" (and not owl:Thing itself).
    # The child side is the first element of each (child, parent) pair.
    declared_as_child = {child for child, _ in data["subclass_pairs"]}
    flat_root = sorted(
        cls for cls in data["classes"]
        if cls != OWL_THING and cls not in declared_as_child
    )
    n_flat = len(flat_root)
    if n_flat >= 5:
        names = ", ".join(local_name(c) for c in flat_root[:8])
        suffix = "" if n_flat <= 8 else f" (first 8 of {n_flat})"
        msg = (f"§3.6/§4.2 flat root: {n_flat} classes are direct children of "
               f"owl:Thing — introduce an intermediate layer "
               f"(middle-out strategy). Direct children: {names}{suffix}")
        if n_flat >= 8:
            errors.append(msg + " [≥8 → ERROR]")
        else:
            warnings.append(msg + " [≥5 → WARN]")

    # --- WARNING 7: domain/range = owl:Thing
    for prop, doms in sorted(data["prop_domains"].items()):
        if OWL_THING in doms:
            warnings.append(f"§3.6 facet: property '{local_name(prop)}' has "
                            f"rdfs:domain owl:Thing — narrow it to a real class")
    for prop, rngs in sorted(data["prop_ranges"].items()):
        if OWL_THING in rngs:
            warnings.append(f"§3.6 facet: property '{local_name(prop)}' has "
                            f"rdfs:range owl:Thing — narrow it to a real class")

    # --- WARNING 8: sibling sets with no disjointness axiom between any pair
    for parent, kids in sorted(children.items()):
        sibs = sorted(set(kids))
        if len(sibs) < 2:
            continue
        covered = any(
            frozenset({sibs[i], sibs[j]}) in data["disjoint_pairs"]
            for i in range(len(sibs)) for j in range(i + 1, len(sibs))
        )
        if not covered:
            names = ", ".join(local_name(s) for s in sibs)
            warnings.append(f"§4.8 disjointness: siblings under "
                            f"'{local_name(parent)}' ({names}) have no disjointness "
                            f"axiom — declare owl:AllDisjointClasses if no instance "
                            f"can belong to more than one")

    # --- WARNING 9: naming conventions
    check_naming(data, warnings)

    # --- Optional rdflib semantic parse
    try:
        from rdflib import Graph  # type: ignore
        g = Graph()
        g.parse(args.owl_file, format="xml")
        print(f"[info] rdflib parsed OK: {len(g)} triples")
    except ImportError:
        warnings.append("rdflib not installed — skipping semantic parse. "
                        "Install with: pip install rdflib")
    except Exception as e:
        errors.append(f"rdflib parse failed: {e}")

    for w in warnings:
        print(f"[WARN] {w}")
    for e in errors:
        print(f"[ERR ] {e}", file=sys.stderr)

    if errors:
        print(f"[FAIL] {len(errors)} error(s), {len(warnings)} warning(s).",
              file=sys.stderr)
        return 2
    if warnings:
        if args.strict:
            print(f"[FAIL] {len(warnings)} warning(s) under --strict.")
            return 1
        print(f"[OK] well-formed and self-consistent; "
              f"{len(warnings)} modeling warning(s) to review.")
        return 0
    print("[OK] ontology looks well-formed and self-consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
