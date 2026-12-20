# CLI Reference

Run as `PYTHONPATH=src python3 -m document_intelligence [--db PATH] COMMAND ...`
or install the package and use the `document-intelligence` entry point.
`--db` points at a JSON repository; without it, commands are stateless
(except `demo`, which builds an in-memory corpus).

| Command | Description |
|---|---|
| `demo` | Process the built-in demo corpus, print a report + sample search |
| `ingest FILE [--title T] [--tags a,b]` | Ingest a `.txt/.md/.json/.csv/.log` file, print its report (persists with `--db`) |
| `analyze TEXT [--title T]` | Full pipeline on raw text |
| `classify TEXT` | Category, confidence and per-category scores as JSON |
| `extract TEXT` | Extracted fields as JSON |
| `summarize TEXT [--sentences N]` | Extractive summary + keywords |
| `search QUERY [--category C]` | Ranked search over stored documents |
| `list` | Stored documents as JSON (no full text) |
| `stats` | Corpus statistics as JSON |
| `report` | Markdown corpus report |
| `export-csv` | CSV export to stdout |
| `show ID` | Markdown report for one stored document |
| `templates` | Built-in templates and their placeholders |
| `serve [--host H] [--port P]` | Serve the HTTP API via stdlib `wsgiref` |

Exit code is `0` on success and `1` with `error: ...` on stderr for
validation, workflow or file errors.
