# Prototype layout

This repo holds rapid prototypes. Each prototype is one component, named by a kebab-case id. ADR-0006 records the decision.

## Folders

| What | Path |
|------|------|
| Code, tests, and `component.yml` | `src/{id}/` |
| Docs, guides, and diagrams | `docs/{id}/` |
| Data contract | `docs/{id}/data-contract.md` |
| Migration proposals | `docs/{id}/migrations/` |
| ADRs | `docs/adr/`, numbered across the whole repo |

## Rules

- A migration proposal goes to `docs/{id}/migrations/proposed-{desc}.md`. This replaces the default path `src/{component-id}/docs/migrations/` in CLAUDE.md Hard Limit 3. The approval rules stay the same.
- Each prototype lists `src/{id}/` and `docs/{id}/` in the `## Component Paths` of its design.
- `product.yml` lists each prototype's `component.yml` under `components`.
- One prototype never writes data that another prototype owns.
- Archived plans in `plan/_archive/` mix all prototypes. The human accepts that.
