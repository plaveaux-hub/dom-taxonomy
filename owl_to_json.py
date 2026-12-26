#!/usr/bin/env python3
"""
owl_to_json.py
==============
Generates the data files of the DOM Taxonomy Browser (index.html) from the DOM ontology.

Usage
-----
  python owl_to_json.py [owl_file] [output_dir]

  owl_file    RDF/XML ontology (default: the dom-v*.owl file next to this script)
  output_dir  Folder containing index.html (default: the folder of this script)

What it does
------------
  1. Parses the ontology with rdflib
  2. Extracts the L1 macro-processes, L2 capabilities and L3 sub-capabilities  -> taxonomy.json
  3. Extracts the 15 sections of every capability                              -> sections.json
  4. Writes both, and the ontology version, into index.html

Requirement: pip install rdflib
"""

import glob
import json
import os
import re
import sys

try:
    from rdflib import Graph, Namespace, OWL, RDF, RDFS, SKOS
except ImportError:
    print("ERROR: rdflib not installed. Run:  pip install rdflib")
    sys.exit(1)

DOM = Namespace("http://strategic-advisory.com/ontology/dom/2.0#")
MACRO_ORDER = {"L0.GOVERN": 1, "L0.MANAGE": 2, "L0.BUILD": 3, "L0.RUN": 4}


# ── RDF helpers ─────────────────────────────────────────────────────────────

def get_label(g, subj, lang="en"):
    for o in g.objects(subj, RDFS.label):
        if hasattr(o, "language") and o.language == lang:
            return str(o)
    for o in g.objects(subj, RDFS.label):
        return str(o)
    return str(subj).split("#")[-1]


def get_def(g, subj, lang="en"):
    for o in g.objects(subj, SKOS.definition):
        if hasattr(o, "language") and o.language == lang:
            return str(o)
    for o in g.objects(subj, SKOS.definition):
        return str(o)
    return None


def get_prop(g, subj, prop):
    v = g.value(subj, prop)
    return str(v) if v else None


# ── OWL → taxonomy dict ──────────────────────────────────────────────────────

def owl_to_taxonomy(g):
    nodes = {}

    # L1 — MacroProcess (the identifiers keep the L0. prefix)
    for s in g.subjects(RDF.type, DOM.MacroProcess):
        cap_id = get_prop(g, s, DOM.capabilityId)
        if not cap_id:
            continue
        nodes[cap_id] = {
            "id": cap_id, "level": "L1",
            "label": get_label(g, s), "definition": get_def(g, s),
            "parent": None, "children": []
        }

    # L2 — Capabilities
    l2_list = []
    for s in g.subjects(RDF.type, DOM.L2Capability):
        cap_id = get_prop(g, s, DOM.capabilityId)
        if not cap_id:
            continue
        parent_uri = g.value(s, DOM.belongsToMacroProcess)
        parent_id  = get_prop(g, parent_uri, DOM.capabilityId) if parent_uri else None
        l2_list.append({
            "id": cap_id, "level": "L2",
            "label": get_label(g, s), "definition": get_def(g, s),
            "parent": parent_id, "children": []
        })
    for n in sorted(l2_list, key=lambda x: (MACRO_ORDER.get(x["parent"], 99), x["id"])):
        nodes[n["id"]] = n

    # L3 — SubCapabilities
    l3_list = []
    for s in g.subjects(RDF.type, DOM.L3SubCapability):
        cap_id = get_prop(g, s, DOM.capabilityId)
        if not cap_id:
            continue
        parent_uri = g.value(s, DOM.belongsToL2)
        parent_id  = get_prop(g, parent_uri, DOM.capabilityId) if parent_uri else None
        l3_list.append({
            "id": cap_id, "level": "L3",
            "label": get_label(g, s), "definition": get_def(g, s),
            "parent": parent_id, "children": []
        })
    for n in sorted(l3_list, key=lambda x: x["id"]):
        nodes[n["id"]] = n

    # Wire children
    for nid, node in nodes.items():
        if node["parent"] and node["parent"] in nodes:
            nodes[node["parent"]]["children"].append(nid)

    return nodes


def owl_to_sections(g):
    """Return {capability id: {section number: [texts]}}, items in the order of the ontology."""
    result = {}
    for cls in (DOM.MacroProcess, DOM.L2Capability, DOM.L3SubCapability):
        for s in g.subjects(RDF.type, cls):
            sections = {}
            spec = g.value(s, DOM.hasSpecification)
            for content in g.objects(spec, DOM.hasSectionContent):
                number = int(g.value(g.value(content, DOM.forSection), DOM.sectionNumber))
                text = g.value(content, DOM.textContent)
                if text is not None:
                    sections[number] = [str(text)]
                    continue
                items = sorted(g.objects(content, DOM.hasItem), key=lambda i: int(g.value(i, DOM.itemOrder)))
                sections[number] = [item_text(g, i) for i in items]
            result[get_prop(g, s, DOM.capabilityId)] = {str(n): sections[n] for n in sorted(sections)}
    return dict(sorted(result.items()))


def item_text(g, item):
    text = str(g.value(item, DOM.itemText))
    text = re.sub(r"^IN-SCOPE:", "In scope:", text)
    text = re.sub(r"^OUT-OF-SCOPE:", "Out of scope:", text)
    target = get_prop(g, item, DOM.kpiTarget)
    return f"{text} (target: {target})" if target and target not in text else text


def get_version(g):
    """Version of the ontology: the highest plain x.y.z versionInfo (the modules carry suffixed ones)."""
    versions = [str(o) for o in g.objects(None, OWL.versionInfo) if re.fullmatch(r"\d+\.\d+\.\d+", str(o))]
    return max(versions, key=lambda v: [int(x) for x in v.split(".")])


def build_matrix_data(taxonomy):
    """Build the ordered macro→L2→L3 structure used by the Matrix view."""
    macros = {k: v for k, v in taxonomy.items() if v["level"] == "L1"}
    result = []
    for macro_id in sorted(macros, key=lambda x: MACRO_ORDER.get(x, 99)):
        macro = macros[macro_id]
        l2s = sorted(
            [taxonomy[c] for c in macro["children"] if taxonomy.get(c, {}).get("level") == "L2"],
            key=lambda x: x["id"]
        )
        for l2 in l2s:
            l2["l3s"] = sorted(
                [taxonomy[c] for c in l2["children"] if taxonomy.get(c, {}).get("level") == "L3"],
                key=lambda x: x["id"]
            )
        macro_entry = {
            "id": macro["id"],
            "label": macro["label"],
            "definition": macro["definition"],
            "l2s": [{"id": l2["id"], "label": l2["label"], "definition": l2["definition"],
                     "l3s": [{"id": l3["id"], "label": l3["label"], "definition": l3["definition"]}
                              for l3 in l2["l3s"]]}
                    for l2 in l2s]
        }
        result.append(macro_entry)
    return result


# ── Re-inject data into index.html ───────────────────────────────────────────

def inject_into_html(html_path, taxonomy, matrix_data, sections, version):
    with open(html_path, encoding="utf-8") as f:
        html = f.read()

    replacements = {
        "DOM_VERSION": json.dumps(version),
        "MATRIX_DATA": json.dumps(matrix_data, separators=(",", ":"), ensure_ascii=False),
        "TAXONOMY":    json.dumps(taxonomy,     separators=(",", ":"), ensure_ascii=False),
        "SECTIONS":    json.dumps(sections,     separators=(",", ":"), ensure_ascii=False),
    }

    # Use line-based replacement to avoid regex stopping at first semicolon inside JSON.
    lines = html.split("\n")
    for var, new_value in replacements.items():
        replaced = False
        for i, line in enumerate(lines):
            if re.match(rf"\s*const {re.escape(var)}\s*=", line):
                indent = re.match(r"(\s*)", line).group(1)
                lines[i] = f"{indent}const {var} = {new_value};"
                replaced = True
                print(f"  \u2713 {var} injected ({len(new_value):,} chars)")
                break
        if not replaced:
            sys.exit(f"ERROR: 'const {var} = …' not found in index.html")

    with open(html_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    if len(sys.argv) > 1:
        owl_path = sys.argv[1]
    else:
        found = glob.glob(os.path.join(here, "dom-v*.owl"))
        if len(found) != 1:
            sys.exit(f"ERROR: expected one dom-v*.owl next to this script, found {len(found)}.\n{__doc__}")
        owl_path = found[0]
    out_dir = sys.argv[2] if len(sys.argv) > 2 else here

    print(f"  Parsing {owl_path}")
    g = Graph()
    g.parse(owl_path, format="xml")
    version = get_version(g)
    taxonomy = owl_to_taxonomy(g)
    sections = owl_to_sections(g)
    if set(taxonomy) != set(sections):
        sys.exit(f"ERROR: capabilities without content: {sorted(set(taxonomy) ^ set(sections))}")

    for name, data in (("taxonomy.json", taxonomy), ("sections.json", sections)):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"  \u2713 {name} ({len(data)} entries)")
    inject_into_html(os.path.join(out_dir, "index.html"), taxonomy, build_matrix_data(taxonomy), sections, version)
    print(f"Done: DOM ontology v{version}. Reload the browser to see the changes.")


if __name__ == "__main__":
    main()
