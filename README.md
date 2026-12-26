# DOM Taxonomy Browser

**Standalone browser for the Data Operating Model (DOM) — Anchor Data Capabilities.**  
Built with the STRADA design system. No framework, no backend, no build step.

![DOM v2.3.4](https://img.shields.io/badge/DOM-v2.3.4-4f8cff?style=flat-square) ![License: AGPL v3 or later](https://img.shields.io/badge/License-AGPL--3.0--or--later-success?style=flat-square) ![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue?style=flat-square)

The DOM ontology itself is in this repository: [`dom-v2_3_4.owl`](dom-v2_3_4.owl) (4 macro-processes, 14 capabilities, 84 sub-capabilities, 516 KPIs, 27 stakeholders, 341 relations between capabilities). To query it, see the guide [`dom-ontology-briefing-v2.3.4.pdf`](dom-ontology-briefing-v2.3.4.pdf): architecture, loading, and 22 SPARQL queries ready to copy.

---

## Features

- **Matrix view** — full L1 / L2 / L3 capability map (landing page)
- **Hierarchy view** — collapsible tree with full-text search
- **Detail modal** — 15-section DOM card per capability (Definition, Activities, Tools, KPIs…)
- **Print** — clean print stylesheet for both views and modal cards
- **Light / Dark theme** — toggle in the topnav
- **OWL-driven** — all content generated from the source ontology; update in Protégé and regenerate in one command

---

## Quick start — Windows

Double-click **`start.bat`** — it starts a local HTTP server and opens the browser automatically.

> You can also open `index.html` directly: all the data is embedded in the page.

## Quick start — macOS / Linux

```bash
cd dom-taxonomy/
python3 -m http.server 8080
# Open http://localhost:8080
```

---

## File structure

```
dom-taxonomy/
├── index.html          ← Single-file application (Matrix + Hierarchy views)
├── dom-v2_3_4.owl      ← DOM ontology (RDF/XML), source of all the content
├── dom-ontology-briefing-v2.3.4.pdf ← User briefing and SPARQL query guide
├── taxonomy.json       ← Node graph: L1 / L2 / L3 (generated from OWL)
├── sections.json       ← 15-section content per capability (generated from OWL)
├── owl_to_json.py      ← Regeneration script — run after editing in Protégé
├── start.bat           ← One-click launcher (Windows)
├── .gitignore
├── LICENSE             ← AGPL v3
├── NOTICE              ← Copyright and additional terms
└── README.md
```

---

## Updating after a Protégé edit

1. Open the OWL file in **Protégé**, make your changes, save as RDF/XML
2. Run:

```bash
python owl_to_json.py
```

This script:
- Parses the OWL with `rdflib`
- Writes `taxonomy.json` and `sections.json`
- Writes the data and the ontology version into `index.html`

3. Reload the browser — done.

### Install the only dependency

```bash
pip install rdflib
```

---

## DOM ontology structure

| Level | OWL class | Example |
|-------|-----------|---------|
| L1 | `MacroProcess` | GOVERN, MANAGE, BUILD, RUN |
| L2 | `L2Capability` | Data Governance & Oversight |
| L3 | `L3SubCapability` | ML/AI Model Governance |

Each node carries `rdfs:label`, `skos:definition`, `dom:capabilityId`, and parent links. The identifiers of the macro-processes keep their original form (`L0.GOVERN`, `L0.MANAGE`, `L0.BUILD`, `L0.RUN`).

The history of the ontology is in its `skos:changeNote` entries.

---

## Design

Built on the **STRADA** design system — Inter font, CSS custom properties, liquid-glass topnav, light/dark themes. Zero external JS framework or CSS library.

---

## License

Copyright © 2026 Pascal Laveaux. GNU Affero General Public License, version 3 or later (AGPL-3.0-or-later): see [LICENSE](LICENSE), and [NOTICE](NOTICE) for the additional terms on the DOM framework.

This version replaces version 2.1, which was published under the MIT License.
