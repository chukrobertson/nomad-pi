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
- `FieldLibrary/requirements.txt` — pinned semantic-search packages for the
  SSD virtualenv.
- `Education/Linux-Administration/` — editable copy of the Linux/Pi course.
- `card/NOMAD-README.txt` — card-facing overview.
- `FieldLibrary/source/testpaths.py` — locates card data for tests
  (`NOMAD_DATA`, `NOMAD_SOURCE`, `NOMAD_COLLECTION`, `NOMAD_FIXTURE`,
  `NOMAD_INDEX` override the defaults under `/srv/nomad/Nomad`).

## Current state (2026-12-19)

- Checksums verified for `Guides/survival-reference`, the Field Library
  collection, `Education/Linux-Administration`, and the map files.
- Field Library index: 127 documents, 11,403 PDF pages, 27,573 passages;
  `index.sqlite` matches the SHA-256 recorded in `index.embeddings.json`.
- **Field Library is running on the Pi** as the enabled user service
  `offline-library.service` (Linger=yes), serving
  `http://127.0.0.1:8090/` from the SSD workspace code with state in
  `FieldLibrary/state/`. Desktop launcher installed at
  `~/.local/share/applications/field-library.desktop`. `/api/stats` reports
  `Hybrid semantic and keyword search`.
- **Semantic search restored:** the MiniLM `embedding-model/` was copied to
  both the workspace and card source; an SSD venv at `FieldLibrary/venv` has
  `numpy 2.5.5`, `onnxruntime 1.32.0`, `tokenizers 0.23.3` (must stay <1.0;
  1.0 removed `enable_truncation`/`encode_batch`). `embedding-python` selects
  the venv, and `librarydb.py` defaults to that wrapper when
  `FIELD_EMBED_PYTHON` is unset.
- **Tests:** all **39 pass** with plain `python3 -m unittest discover -p
  'test_*.py'` (card mounted at `/srv/nomad`).
- **AI explanations / Sixx:** `llama-server` is not installed and no Qwen GGUF
  model is present on the Pi or card (sizes/hashes are recorded in the phone
  archive `verification.json`; internet is reachable for re-download). The
  service points `--models` at `FieldLibrary/models/` (currently empty) and
  state at `FieldLibrary/state/`.
- **Still phone-oriented:** `phone-import.py` /
  `local.oneplus.library-import.desktop`, `offline-hotspot.service`, Deck/Sixx
  tools and UI text, and `DECK-TOOLS.txt` need Pi porting. Importer GUI also
  expects `zenity`/`kgx`, which are not installed.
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
- Historical phone-era notes remain in `DECK-TOOLS.txt` and parts of the
  source/UI; check `FieldLibrary/source/README.txt` for what is still pending.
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

## Runtime layout (SSD)

```text
FieldLibrary/
  source/        live code + static UI + embedding-model/
  venv/          Python 3.14 venv (numpy, onnxruntime, tokenizers 0.23.x)
  requirements.txt
  state/         assistant-state.sqlite3 and future model-runtime.log
  models/        target for Qwen GGUF files (currently empty)
```

Useful commands:

```bash
systemctl --user status offline-library.service
journalctl --user -u offline-library.service -n 50 --no-pager
curl -s http://127.0.0.1:8090/api/stats | python3 -m json.tool
```

When changing `offline-library.service` or `field-library.desktop`, copy the
updated file from `FieldLibrary/source/` into `~/.config/systemd/user/` or
`~/.local/share/applications/` and run `systemctl --user daemon-reload`
(restart the service after unit edits).

## Next steps

1. **AI stack:** install `llama.cpp`/`llama-server` (apt candidate 8681),
   obtain Qwen3 GGUF models (prefer 0.6B/1.7B on 4 GB RAM; 4B is tight) into
   `FieldLibrary/models/`, and adapt Sixx/Deck Assistant tools from
   phone-host/SSH-to-Pi to Pi-local.
2. **Offline School:** install Kolibri 0.19.5 from the cached `.deb`, set
   `KOLIBRI_HOME` on the SSD, wire an on-demand launcher; optionally import the
   full Khan archive with videos later.
3. **Content polish:** index `Education/Linux-Administration` in Field Library,
   choose a map viewer or keep maps for phone use, port the importer and
   remaining phone-era service/desktop files, and update `DECK-TOOLS.txt`.
