# Project Nomad — working repository

Working copy for continuing the Nomad portable offline library on the Raspberry
Pi 4. Source code and documentation are versioned here; the bulk content (PDF
collection, search indexes, maps, Kolibri data, phone archive) stays on the
Nomad microSD card.

## Card and mount

- Card: microSD, exFAT, label `Nomad`, UUID `7B67-212C` (not the boot device)
- Mounted by `/etc/fstab` automount at `/srv/nomad`
- Space at 2026-12-19: 116.5 GB total, 26 GB used, 91 GB free
- Card-facing readme: `card/NOMAD-README.txt` (copy of `/srv/nomad/NOMAD-README.txt`)

Data on the card:

| Path under `/srv/nomad/Nomad/` | Size | Notes |
|---|---|---|
| `Guides/survival-reference/` | 1.4 GB | 70 PDFs (3,334 pages), 5 HTML guides, text; checksums verified |
| `FieldLibrary/source/` | 1.9 GB | App data: `collection/` (identical duplicate of Guides), `index.sqlite`, `index.embeddings.*`, `fixtures/` |
| `Education/OfflineSchool/` | ~2.1 GB | Kolibri 0.19.5 data + import copy for Khan Academy English (1,620 exercises) |
| `Education/khan-academy-english-20261122/` | 15 GB | Full Khan Academy archive with videos, for future Kolibri import |
| `Education/Linux-Administration/` | 2.1 MB | Linux/Pi course and official Pi 4 PDFs; checksums verified |
| `Maps/RegionalMaps/261105/` | 657 MB | 7 CoMaps `.mwm` maps; SHA-256 verified |
| `Backups/phone-library-20261211-curated.tar` | 4.9 GB | Curated phone archive (no models or venvs) |

`/srv/nomad/SharedInbox/` holds the Syncthing inbox PDFs (73 MB) and is
symlinked from `~/SharedInbox`.

## Repository layout

- `FieldLibrary/source/` — Field Library Python app, static UI, vendored
  PDF.js, and tests. Large data is intentionally excluded via `.gitignore`.
- `Education/Linux-Administration/` — editable copy of the Linux/Pi course.
- `card/NOMAD-README.txt` — card-facing overview.
- `FieldLibrary/source/testpaths.py` — locates card data for tests
  (`NOMAD_DATA`, `NOMAD_SOURCE`, `NOMAD_COLLECTION`, `NOMAD_FIXTURE`,
  `NOMAD_INDEX` override the defaults under `/srv/nomad/Nomad`).

Historical phone-era notes are kept in `FieldLibrary/source/README.txt` and
`FieldLibrary/source/DECK-TOOLS.txt`; they still reference `/home/mobian` and
the retired OnePlus. Service files, `embedding-python`, `phone-import.py`, and
assistant UI text are also still phone-oriented and need porting for the Pi.

## Current state (2026-12-19)

- Checksums verified for `Guides/survival-reference`, the Field Library
  collection, `Education/Linux-Administration`, and the map files.
- Field Library index: 127 documents, 11,403 PDF pages, 27,573 passages;
  `index.sqlite` matches the SHA-256 recorded in `index.embeddings.json`.
- **Semantic search is not working yet on the Pi.** `semantic.py` needs an
  ONNX encoder directory (`embedding-model/`) and `numpy`, `onnxruntime`, and
  `tokenizers`. The model directory was excluded from the card; a copy exists
  on the SSD at `~/SharedArchive/Projects/OnePlus/library/embedding-model`
  (23 MB). `embedding-python` still points to `/home/mobian/speech/venv`.
  Keyword (FTS5) search still works.
- **Tests:** 39 total; expected result is 38 pass and 1 fail
  (`test_paraphrase_finds_actual_nonrefrigerated_storage`, blocked on semantic
  search). The three former errors caused by the old `/attic/...` fixture path
  were fixed by `testpaths.py`.
- **AI explanations / Sixx:** `llama-server` is not installed and no Qwen GGUF
  model is present on the Pi or card (sizes/hashes are recorded in the phone
  archive `verification.json`; internet is reachable for re-download).
- **Offline School:** Kolibri 0.19.5 is not installed. The 98 MB `.deb` is on
  the SSD at
  `~/SharedArchive/Projects/OnePlus/archives/phone-library-20261211/phone-files/kolibri_0.19.5-0ubuntu1_all.deb`.
- **Maps:** files are verified, but no CoMaps/Organic Maps viewer is installed.
- **Cleanup done:** removed the stale phone `deployment/` bundle from the card
  (identical copy plus `embedding-model/` remains on the SSD at
  `~/SharedArchive/Projects/OnePlus/library/deployment/`), removed test
  `__pycache__`, and corrected the Nomad card UUID/mount details and SSD free
  space in `pi-maintenance.md`.

## Working conventions

- Edit code and docs in this SSD workspace (ext4); copy small changes to the
  card when deploying. Treat the exFAT card as a portable deployment/content
  volume, not the live edit target or state directory.
- Keep callable databases, assistant state, logs, imports, and virtual
  environments on the SSD, not exFAT.
- Run tests from the source directory (requires the card mounted at
  `/srv/nomad`):

  ```bash
  cd ~/SharedArchive/Projects/Nomad/FieldLibrary/source
  python3 -m unittest discover -p 'test_*.py'
  ```

- Verify card checksums (examples):

  ```bash
  cd /srv/nomad/Nomad/Guides/survival-reference && sha256sum -c SHA256SUMS.txt
  cd /srv/nomad/Nomad/Education/Linux-Administration && sha256sum -c SHA256SUMS.txt
  ```

## Next steps

1. **Field Library bring-up:** copy `embedding-model/` from the SSD workspace
   to the card app (or keep on SSD and point to it), create a Pi venv with
   `numpy`, `onnxruntime`, `tokenizers`, fix `embedding-python`, then confirm
   all 39 tests pass and add a Pi user service/launcher.
2. **AI stack:** install `llama.cpp`/`llama-server` (apt candidate 8681),
   obtain Qwen3 GGUF models (prefer 0.6B/1.7B on 4 GB RAM; 4B is tight), and
   adapt Sixx/Deck Assistant tools from phone-host/SSH-to-Pi to Pi-local.
3. **Offline School:** install Kolibri 0.19.5 from the cached `.deb`, set
   `KOLIBRI_HOME` on the SSD, wire an on-demand launcher; optionally import the
   full Khan archive with videos later.
4. **Content polish:** index `Education/Linux-Administration` in Field Library,
   choose a map viewer or keep maps for phone use, and finish path/UI porting.
