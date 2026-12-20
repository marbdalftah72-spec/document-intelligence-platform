# Architecture

## Overview

The platform is a layered, dependency-free Python package. Every layer is
usable on its own; the pipeline and API compose them.

```
            CLI (cli.py)            HTTP (WSGI in api.py)
                  \                      /
                   DocumentIntelligenceAPI (api.py)
                  /        |          \
          Pipeline    SearchIndex    Workflow / Tasks
              |
  ingest -> preprocess -> classify -> extract -> entities -> summarize
              |                                            |
          validation / quality                        compliance
              |
        JsonRepository (atomic JSON persistence)
              |
        analytics + reporting (Markdown / CSV / JSON / HTML)
```

## Layers

1. **Foundation** — `errors` (typed exceptions), `config`
   (`PlatformConfig`, validated), `models` (dataclasses: `Document`,
   `WorkflowTask`, `Entity`, `Classification`, `SearchHit`), `utils`
   (tokenization, hashing, similarity, chunking).
2. **Understanding** — `ingestion`, `preprocessing`, `classification`,
   `extraction`, `entities`, `summarization`. All deterministic and
   transparent: keyword scoring, regex extraction, heuristic NER,
   extractive summarization. Confidence scores travel with results.
3. **Services** — `search` (inverted index + TF-IDF-style ranking),
   `workflow` (state machine + tasks + SLAs), `compliance` (detection,
   redaction, retention), `analytics` (corpus stats, duplicates),
   `reporting`, `templates`.
4. **Composition** — `pipeline.Pipeline` runs the understanding chain and
   records structure/quality/compliance metadata; `api` owns the in-memory
   store, index and tasks, optionally backed by `persistence.JsonRepository`.

## Document lifecycle

`ingested -> processing -> processed -> in_review -> approved/rejected -> archived`
(with `failed` and re-review edges; see `workflow.TRANSITIONS`). Invalid
transitions raise `WorkflowError` — state can never silently corrupt.

## Persistence

`JsonRepository` stores `{"documents": [...], "tasks": [...]}` and writes
atomically (temp file in the same directory + `os.replace`), so a crash
mid-write cannot truncate the store. On startup the API reloads documents,
rebuilds the search index, and restores tasks.

## Extending

- **New category**: add keywords to `classification.CATEGORY_KEYWORDS` and
  the name to `models.CATEGORIES`.
- **New extractor**: add a function in `extraction` and a key in
  `extract_fields`.
- **ML models**: replace `classify_text` / `extract_entities` internals;
  callers only depend on `Classification` / `Entity` shapes.
- **Real database**: implement the `JsonRepository` method surface
  (`save_document`, `load_documents`, `get_document`, `delete_document`,
  `save_task`, `load_tasks`) against your store and pass it to the API.
