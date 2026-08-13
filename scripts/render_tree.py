#!/usr/bin/env python3
"""
render_tree.py — visualise an OWL ontology's class hierarchy as an ASCII tree.

Why this exists: validate_owl.py checks micro rules (naming, cycles, disjoint
siblings, parent-child counts). It does NOT surface the macro structure — i.e.
"are most of my classes dumped directly under owl:Thing?" That shape only
becomes obvious when you draw the tree. Drawing it before delivery is the
single highest-leverage habit for catching modelling errors (see SKILL.md,
"Delivery checklist").

Usage:
    python3 render_tree.py path/to/ontology.owl [--root NAMESPACE]

Behaviour:
    * Pure stdlib (xml.etree). No rdflib / graphviz required.
    * Prints an indented tree under `owl:Thing`, using ├── / └── / │.
    * Classes declared in-file but never assigned a parent are placed as
      direct children of owl:Thing (matching OWL semantics — that IS where
      they live).
    * Prints a one-line summary: total classes, depth, flat-root count.
    * If flat-root count is ≥ 5, prints a hint to run validate_owl.py and
      read its WARNING 10 / ERROR. We don't fail the gate here — that's
      validate_owl.py's job — but we make it impossible to miss.

Exit codes:
    0 = tree printed (whether or not flat-root was detected)
    2 = could not parse the file
"""
from __future__ import annotations
import argparse
import sys
import xml.etree.ElementTree as ET

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
OWL = "http://www.w3.org/2002/07/owl#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
OWL_THING = OWL + "Thing"


def local_name(iri: str) -> str:
    for sep in ("#", "/"):
        if sep in iri:
            return iri.rsplit(sep, 1)[1]
    return iri


def collect(root):
    """Return (children_map, all_classes). children_map: parent_iri -> [child_iri]."""
    classes = set()
    child_to_parents = {}  # child_iri -> [parent_iri]
    for elem in root.iter():
        if elem.tag != f"{{{OWL}}}Class":
            continue
        about = elem.get(f"{{{RDF}}}about")
        if not about:
            continue
        classes.add(about)
        for child in elem:
            if child.tag != f"{{{RDFS}}}subClassOf":
                continue
            target = child.get(f"{{{RDF}}}resource")
            if target:
                child_to_parents.setdefault(about, []).append(target)
            # Note: bare <rdfs:subClassOf/> (no rdf:resource) is ignored — the
            # Baijiu example has one such empty element which means "undef".
            # We deliberately skip it rather than treat it as owl:Thing.
    children_map = {}
    for child, parents in child_to_parents.items():
        for parent in parents:
            children_map.setdefault(parent, []).append(child)
    return children_map, classes


def render_ascii(children_map, all_classes):
    """Render the class tree as an indented ASCII tree.

    Two parameters feed each recursive call:
      own_prefix  — characters to prepend to this node's own name line
                    (e.g. "│   ├── " for a non-last mid-level node).
      child_prefix — characters to prepend to a child's own name line
                    (vertical bars from ancestors that haven't closed).
    """
    lines = []
    _render(OWL_THING, children_map, all_classes, "", "", lines)
    return lines


def _render(node_iri, children_map, all_classes, own_prefix, child_prefix, lines):
    name = "owl:Thing" if node_iri == OWL_THING else local_name(node_iri)
    lines.append(own_prefix + name)
    kids = sorted(set(c for c in children_map.get(node_iri, [])
                      if c in all_classes))
    for i, kid in enumerate(kids):
        last = i == len(kids) - 1
        branch = "└── " if last else "├── "
        kid_own = child_prefix + branch
        # If we're last, our children's continuation is spaces (no vertical
        # bar); otherwise a vertical bar so siblings continue the line.
        kid_child = child_prefix + ("    " if last else "│   ")
        _render(kid, children_map, all_classes, kid_own, kid_child, lines)



def max_depth(children_map, node_iri, all_classes, current=0):
    kids = [k for k in children_map.get(node_iri, []) if k in all_classes]
    if not kids:
        return current
    return max(max_depth(children_map, k, all_classes, current + 1)
               for k in kids)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("owl_file")
    args = ap.parse_args()

    try:
        tree = ET.parse(args.owl_file)
    except ET.ParseError as e:
        print(f"[FAIL] XML parse error: {e}", file=sys.stderr)
        return 2
    root = tree.getroot()

    children_map, classes = collect(root)

    # Compute flat-root from the ORIGINAL children_map, BEFORE we augment
    # it with implicit owl:Thing children below. If we computed after, every
    # class we add as a "Thing child" would also be marked "declared as a
    # child" and the count would be wrong.
    declared_as_child = set()
    for kids in children_map.values():
        declared_as_child.update(kids)
    flat_root = sorted(
        c for c in classes if c != OWL_THING and c not in declared_as_child
    )

    # Augment children_map so flat-root classes appear under owl:Thing.
    # OWL makes them implicit subclasses of Thing; we make it explicit here
    # so the tree actually renders. (No file mutation — purely a view.)
    for cls in flat_root:
        children_map.setdefault(OWL_THING, []).append(cls)

    # Flat-root was computed above (before the children_map augmentation).
    tree_lines = render_ascii(children_map, classes)
    print("\n".join(tree_lines))
    print()
    print(f"[summary] {len(classes)} class(es) | "
          f"depth={max_depth(children_map, OWL_THING, classes)} | "
          f"flat-root (direct children of owl:Thing) = {len(flat_root)}")
    if len(flat_root) >= 5:
        print(f"[hint] {len(flat_root)} classes are direct children of owl:Thing. "
              "Run validate_owl.py — this is its WARNING 10 (≥5) or ERROR (≥8). "
              "Consider a middle-out strategy: introduce an intermediate layer "
              "(e.g. Entity / Event / Concept, or Product / Organization / Process).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
