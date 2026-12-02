# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A single-script tool that ingests erwin Data Modeler XML exports and creates the corresponding assets, attributes and relations in a Collibra instance via its REST API (`/rest/2.0/assets`, `/relations`, `/attributes`). There is no build, lint or test setup. `main.py` is an unused placeholder (`print("Hello, World!")`) and `starter_file.txt` is empty.

## Running

```
source .venv/bin/activate     # needs: requests, beautifulsoup4 (+ lxml for the "xml" parser), python-dotenv
python Erwin_to_Collibra_V9_OracleExport.py
```

The script does all its work at import/module level (no `main()`), and relies on the **current working directory**:
- `./input.json` must exist (not in the repo). It supplies Collibra URL/credentials, erwin file names, and the UUIDs for asset types, attribute types, relation types and domains (keys under `Collibra`, `Erwin files`, `Asset Types`, `Attribute types`, `Relations types`, `Domains`). A missing file is only printed, then the script crashes on `data['Collibra']`.
- `build_input_json.py` generates `input.json` by looking up those UUIDs by name through read-only Collibra GETs (credentials from `.env`). It refuses to overwrite an existing file without `--force`. The name tables at the top of the file are best-effort defaults to adjust per instance; unresolved names are written as `""` and listed, and the exit code is 1. `--find <asset|attribute|relation|domain> <text>` searches names to fill those tables.
- Every `./*.xml` in the cwd is processed as an erwin export. Running it creates real assets in Collibra; there is no dry-run or idempotency (re-runs create duplicates).

## Architecture

All logic is in `Erwin_to_Collibra_V9_OracleExport.py`:

1. **XML parsing** — uses real `bs4.BeautifulSoup(xml, "xml")`. Element values are still extracted with `str(el).split(">")[1].split("<")[0]` string-splitting.
2. **Auth** — OAuth2 client-credentials token fetched once at import (`get_access_token`), stored in a global `headers` used by all helpers. The `userid`/`password` parameters of `create_asset`/`add_relation`/`add_attribute` are vestigial and unused.
3. **`process_erwin_file`** — per XML file: creates a data model asset, then for each `Entity` creates a logical entity asset and a physical table asset, and for each `Attribute` a data attribute asset (logical domain) and a column asset (physical domain), linking model→entity, entity→attribute, column→table and attribute→column. Parent/child attribute links are collected in the module-global `source_target` and `asset_ids_to_uuids` (erwin attribute id → Collibra UUID) and created at the end as "data attribute targets data attribute" relations.

## Known quirks (check before relying on behavior)

- `id_attr_type_id` is initialized to `""` and never populated, so the "id" attribute calls (`add_attribute(..., id_attr_type_id, ...)`) post an empty type ID.
- The `continue` statements in the entity/attribute "optional field" blocks skip the rest of the loop body when a field (Definition, Null_Option, Comment, Type, Order, Physical_Order, Parent_Domain) is absent, so the description attribute is only written when all of them exist.
- `source_target` is global and not reset between files, and `data_model_name` is derived by splitting the file path on the first `/`.
- `create_asset` has a bare `except` and returns an unbound `asset_id` on failure.
- `COLLIBRA_BASE_URL`, `CLIENT_ID` and `CLIENT_SECRET` are read from the gitignored `.env` via `python-dotenv` at the top of the script; a missing key raises `KeyError` at startup.
- `data['Collibra']['url']` from `input.json` (used for asset/relation/attribute URLs) and `COLLIBRA_BASE_URL` from `.env` (used for token and `collibra_get`) are separate settings and can diverge.
