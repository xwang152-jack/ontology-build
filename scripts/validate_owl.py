#!/usr/bin/env python3
"""
validate_owl.py — pre-delivery validator for the ontology-build skill.

Checks performed:
  1. XML well-formedness
  2. owl:Ontology declaration present
  3. Every rdf:resource IRI used in the body either:
       - belongs to a known external namespace (rdf:, rdfs:, owl:, xsd:, skos:, etc.), OR
       - is declared as a class/property/individual in this file
  4. Self-cycle guard: no class is its own subclass
  5. (Optional, if rdflib installed) parses with rdflib for full semantic sanity

Usage:
  python3 validate_owl.py path/to/ontology.owl [--strict]

Exit codes:
  0 = clean
  1 = warnings only (--strict upgrades to error)
  2 = hard errors

No third-party dependency required for checks 1-4. rdflib used if available.
"""
from __future__ import annotations
import sys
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


def collect_resources(root):
    declared = set()
    used = set()
    subclass_pairs = []

    for elem in root.iter():
        about = elem.get(f"{{{RDF}}}about")
        if about:
            declared.add(about)

        for attr in [f"{{{RDF}}}resource"]:
            v = elem.get(attr)
            if v:
                used.add(v)

        if elem.tag == f"{{{OWL}}}Class":
            cls_iri = about
            if cls_iri is None:
                continue
            for child in elem:
                if child.tag == f"{{{RDFS}}}subClassOf":
                    target = child.get(f"{{{RDF}}}resource")
                    if target:
                        subclass_pairs.append((cls_iri, target))

    return declared, used, subclass_pairs


def is_external(iri: str) -> bool:
    return any(iri.startswith(ns) for ns in EXTERNAL_NS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("owl_file")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    errors = []
    warnings = []

    try:
        tree = ET.parse(args.owl_file)
    except ET.ParseError as e:
        print(f"[FAIL] XML parse error: {e}", file=sys.stderr)
        return 2
    root = tree.getroot()

    declared, used, subclass_pairs = collect_resources(root)

    ontology_el = root.find(f"{{{OWL}}}Ontology")
    if ontology_el is None:
        errors.append("missing <owl:Ontology> declaration at top level")
    else:
        # owl:versionIRI and owl:imports point at ontology-level IRIs that
        # are not expected to be declared inside this file.
        version_iris = {
            child.get(f"{{{RDF}}}resource")
            for child in ontology_el
            if child.tag == f"{{{OWL}}}versionIRI"
        }
        import_iris = {
            child.get(f"{{{RDF}}}resource")
            for child in ontology_el
            if child.tag == f"{{{OWL}}}imports"
        }
        used -= version_iris
        used -= import_iris

    undeclared = []
    for iri in used:
        if is_external(iri):
            continue
        if iri in declared:
            continue
        undeclared.append(iri)
    if undeclared:
        for u in sorted(undeclared)[:20]:
            errors.append(f"undeclared IRI referenced: {u}")
        if len(undeclared) > 20:
            errors.append(f"... and {len(undeclared) - 20} more undeclared IRIs")

    for (a, b) in subclass_pairs:
        if a == b:
            errors.append(f"self-cycle: {a} subClassOf {a}")
    pairset = set(subclass_pairs)
    for (a, b) in subclass_pairs:
        if (b, a) in pairset and a != b:
            errors.append(f"2-cycle detected: {a} subClassOf {b} and {b} subClassOf {a}")

    try:
        from rdflib import Graph  # type: ignore
        g = Graph()
        g.parse(args.owl_file, format="xml")
        print(f"[info] rdflib parsed OK: {len(g)} triples")
    except ImportError:
        warnings.append("rdflib not installed — skipping semantic validation. "
                        "Install with: pip install rdflib")
    except Exception as e:
        errors.append(f"rdflib parse failed: {e}")

    for w in warnings:
        print(f"[WARN] {w}")
    for e in errors:
        print(f"[ERR ] {e}", file=sys.stderr)

    if errors:
        return 2
    if warnings and args.strict:
        return 1
    print("[OK] ontology looks well-formed and self-consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
