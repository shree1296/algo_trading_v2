# ROMALA AI — Registry Grammar v1

**Owner:** Governance (Architecture)
**Status:** ACTIVE
**Authority:** PHASE0_IMPLEMENTATION_SPEC.md §4.2

## Purpose

Defines the ONLY supported Markdown grammar for **rendered** registries under
`governance/registries/*.md`. The canonical machine-readable source is JSON under
`governance/machine/*.json`. Markdown is a deterministic rendering of a known
structure, never an arbitrary parse target.

## 1. Supported Constructs

The renderer/reader recognizes exactly three constructs. Everything else is ignored.

1. **Atx Headers** — `#`, `##`, `###` (e.g. `## Ownership`)
2. **Pipe Tables** — a header row, a separator row, and body rows:
   ```
   | Col A | Col B |
   |-------|-------|
   | a1    | b1    |
   ```
3. **Structured Sections** — fenced code blocks with a `key: value` grammar:
   ```
   ```yaml
   id: FIELD.BRAIN.SCORE
   owner: ENG.BRAIN.AI
   status: ACTIVE
   ```
   ```

## 2. Parser Rules

- A header line begins with `#` followed by a space.
- A table is recognized when a line matches `^\s*\|.*\|\s*$` and the next line is a
  separator row (`^\s*\|[\s:|-]+\|\s*$`).
- A structured section opens with a fenced block (```) whose first line is a language
  tag (`yaml`/`json`/`text`) and closes with the matching fence.
- Any markup outside these constructs is ignored (not parsed, not an error).

## 3. Determinism

- Rendering is order-preserving: registries render in the order entries appear in the
  machine JSON.
- No arbitrary Markdown interpretation. The parser is closed and deterministic.
- Machine JSON is the canonical source; Markdown is documentation only.

## 4. Non-Goals

- No support for arbitrary HTML, image embeds, or custom directives.
- No Markdown-as-source. Markdown is never parsed to reconstruct registry data.

## 5. Versioning

Grammar version is fixed at `v1`. Changes to the grammar require an ADR and a spec
revision. The renderer `markdown_renderer.py` and reader are version-locked to `v1`.
