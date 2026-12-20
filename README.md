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
| `FieldLibrary/models/` | 508 MB | Portable copy of the Qwen3.5-0.8B agent GGUF (live four-model set is on the SSD) |
| `FieldLibrary/model-manifest.json` | 3 KB | Model sources, licenses, sizes and SHA-256 hashes |
| `Education/OfflineSchool/` | ~2.1 GB | Kolibri 0.19.5 portable exercise-only snapshot + import staging (full library is live on the SSD) |
| `Education/khan-academy-english-20261122/` | 15 GB | Full Khan Academy archive with videos; imported into the live SSD Kolibri on 2026-12-20 |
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
- `Education/OfflineSchool/` — Kolibri on-demand service, Zenity launcher,
  desktop entry, and docs; live `data/` is gitignored on the SSD.
- `card/NOMAD-README.txt` — card-facing overview.
- `FieldLibrary/source/testpaths.py` — locates card data for tests
  (`NOMAD_DATA`, `NOMAD_SOURCE`, `NOMAD_COLLECTION`, `NOMAD_FIXTURE`,
  `NOMAD_INDEX` override the defaults under `/srv/nomad/Nomad`).

## Current state (2026-12-20)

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
- **AI runtime and models:** `llama.cpp-tools 8681+dfsg-1` is installed
  (`llama-server`/`llama-cli`; the build supports `qwen35`, `granitemoe` and
  `granite_hybrid`). Four Apache-2.0 GGUFs, all ≤3B, are downloaded to
  `FieldLibrary/models/` (~2.66 GiB total) and SHA-256 verified against
  `FieldLibrary/model-manifest.json`:
  - `router` — Granite 4.0 H 350M, Q4_K_M, 222.7 MB, classification/command routing.
  - `agent` — Qwen3.5-0.8B, Q4_K_M, 532.5 MB, default assistant/agent model.
  - `reasoning` — Qwen3.5-2B, Q4_K_M, 1.28 GB, default library explanation model.
  - `moe` — Granite 3.1 1B-A400M, Q4_K_M, 821.8 MB, experimental small MoE
    (1.33B total / ~400M active). It replaces the 3B-A800M for comfortable
    RAM headroom on the 4 GB Pi; in direct smoke testing it loaded in ~15 s
    with a 999 MiB footprint and processed prompts at ~13.5 tok/s. It emitted
    tool-call text as plain content rather than parsed `tool_calls`, so it is
    not a default.
  The service starts one on-demand `llama-server` on `127.0.0.1:8091`
  (`--jinja`, 4 threads, 4096 context, reasoning off, offline, no web UI),
  serializes requests, and unloads after 180 idle seconds. Runtime log:
  `FieldLibrary/state/model-runtime.log`. End-to-end checks passed for the
  default agent (live `device_status` call and answer) and the reasoning model
  (grounded, cited seed-storage explanation); the 350M router was smoke-tested
  directly.
- **Sixx ported to the Pi:** `deck_tools.py` now runs read-only tools directly
  on the Pi (`device_status`, `network_inventory`, `library_search`,
  `calculate`); the phone-host/SSH transport and provider are gone. Prompts,
  personas, UI text and `DECK-TOOLS.txt` describe the camp Pi. The UI and API
  select the four roles by key, hide uninstalled models, and reject unknown
  names.
- **Memory headroom:** the Pi uses 1.8 GiB zram (lz4, priority 100) plus a
  4 GiB `/swapfile-fast` (priority 10), 5.8 GiB swap total. The 1B-A400M MoE
  now runs in about 1 GiB host memory without heavy swapping; the MoE remains
  an experimental second choice behind the Qwen3.5 defaults.
- **Still phone-oriented:** `phone-import.py` /
  `local.oneplus.library-import.desktop` and `offline-hotspot.service` still
  target the retired phone; the importer GUI also expects `zenity`/`kgx`,
  which are not installed.
- **Offline School expanded:** Kolibri 0.19.5 is installed system-wide from
  the cached
  `~/SharedArchive/Projects/OnePlus/archives/phone-library-20261211/phone-files/kolibri_0.19.5-0ubuntu1_all.deb`.
  The packaged boot-time `kolibri.service` is disabled and not running; no
  `kolibri` system user or `~/.kolibri` home remains. Live state is on the
  SSD at `Education/OfflineSchool/data/` (`KOLIBRI_HOME`). The full 15 GB Khan
  Academy (English) v14 archive was imported from the card on 2026-12-20:
  3,900 available videos, 1,620 exercises, 1,262 topics, and 39,999 available
  local files (10,785,182,700 bytes / 10.04 GiB). All available videos have an
  available MP4 and all available exercises an available Perseus file; topic
  thumbnails match the archive (1,247/1,262 topics, 943 distinct files, 15
  with none). The archive's 440 extra topic PNGs link only to unavailable
  topics. SQLite integrity is `ok`, the channel DB SHA-256 matches the archive,
  and account/progress state is unchanged. The on-demand user service
  `offline-school.service` runs `/usr/bin/kolibri start --foreground --port
  8082` on loopback only (`127.0.0.1:8082`, zipcontent `8083`), `Umask=0077`,
  `Nice=5`, started via the **Offline School** desktop launcher (Open school /
  Stop school). Cold start is about 40 s and Stop frees the ports cleanly.
  Local admin login help is in `Education/OfflineSchool/LOGIN.txt` (mode 0600,
  gitignored). The service is stopped on demand and not enabled at boot. The
  card keeps the exercise-only snapshot and import staging plus the full
  archive.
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
  environments on the SSD, not exFAT. `Education/OfflineSchool/data/` is live
  Kolibri state on the SSD and is gitignored; the card holds the exercise-only
  portable snapshot and the original `import/` staging copy, plus the full
  archive.
- Deck/Sixx tools are Pi-local now; remaining phone-era pieces are listed
  above and in `FieldLibrary/source/README.txt`. `DECK-TOOLS.txt` documents
  the current runtime and tool limits.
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
  state/         assistant-state.sqlite3 and model-runtime.log
  models/        four verified GGUF role models (~2.7 GiB, gitignored)
  model-manifest.json  model sources, licenses, sizes and SHA-256 hashes

Education/OfflineSchool/
  data/          live Kolibri home (db.sqlite3, content/, logs/; gitignored)
  offline-school.service   on-demand user unit source
  offline-school.py        Zenity Open/Stop launcher
  local.nomad.offline-school.desktop  desktop entry source
  LOGIN.txt      local admin login help (0600, gitignored)
  README.md      setup, layout and verification notes
```

Useful commands:

```bash
systemctl --user status offline-library.service
journalctl --user -u offline-library.service -n 50 --no-pager
curl -s http://127.0.0.1:8090/api/stats | python3 -m json.tool
tail -n 50 ~/SharedArchive/Projects/Nomad/FieldLibrary/state/model-runtime.log
systemctl --user start offline-school.service
systemctl --user stop offline-school.service
journalctl --user -u offline-school.service -n 30 --no-pager
```

When changing `offline-library.service`, `field-library.desktop`,
`offline-school.service`, or `local.nomad.offline-school.desktop`, copy the
updated file from its source directory into `~/.config/systemd/user/` or
`~/.local/share/applications/` and run `systemctl --user daemon-reload`
(restart the service after unit edits).

## Next steps

1. **Model evaluation:** record Pi 4 load and reply times for each role,
   especially the 2B reasoning and 1B-A400M MoE options, and tune defaults if
   needed. The live models stay on the SSD; the card holds one agent model
   copy.
2. **Offline School follow-up:** spot-check video playback and subtitles in
   the browser; optionally refresh the card's exercise-only portable snapshot
   from the full SSD library (the card has ~91 GB free), or leave the full
   archive as the portable source.
3. **Content polish:** index `Education/Linux-Administration` in Field Library,
   choose a map viewer or keep maps for phone use, and port the remaining
   phone-era importer and hotspot files.
