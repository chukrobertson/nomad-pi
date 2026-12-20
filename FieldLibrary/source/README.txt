Field Library — Nomad Raspberry Pi deployment (2026-12-19)

Status
127 documents, 11,403 PDF pages and 27,573 passages are indexed. Keyword
(SQLite FTS5) and local MiniLM semantic search both work on the Pi as hybrid
retrieval. Evidence-grounded AI explanations, Sixx and Deck Assistant are not
enabled yet: llama-server and the Qwen GGUF model files are not installed.

Running on the Pi
 User service : offline-library.service (enabled; starts at boot, Linger=yes)
 URL          : http://127.0.0.1:8090/ (loopback only)
 Launcher     : ~/.local/share/applications/field-library.desktop
 Status       : systemctl --user status offline-library.service
 Logs         : journalctl --user -u offline-library.service -n 100 --no-pager
 Live code    : ~/SharedArchive/Projects/Nomad/FieldLibrary/source (SSD, ext4)
 Card data    : /srv/nomad/Nomad/Guides/survival-reference
                /srv/nomad/Nomad/FieldLibrary/source/index.sqlite
                /srv/nomad/Nomad/FieldLibrary/source/index.embeddings.npz
 Writable state: ~/SharedArchive/Projects/Nomad/FieldLibrary/state
                 (assistant-state.sqlite3 and, later, model-runtime.log)
 Model files  : ~/SharedArchive/Projects/Nomad/FieldLibrary/models (empty)

The app binds only to loopback and rejects unexpected Host/Origin values and
path traversal. It serves only permitted library file types. Medical and
technical source pages, publication dates, quantities and diagrams should be
checked directly.

Semantic runtime
 The ONNX MiniLM encoder files are in embedding-model/ (restored to both the
 workspace source and the card source). The Python runtime is a private venv
 on the SSD at ~/SharedArchive/Projects/Nomad/FieldLibrary/venv with pinned
 packages from ../requirements.txt: numpy, onnxruntime and tokenizers 0.23.x.
 tokenizers 1.0 removed enable_truncation/encode_batch used by semantic.py;
 keep it below 1.0.

 embedding-python selects the venv interpreter (FIELD_EMBED_VENV overrides the
 venv path). librarydb.py uses FIELD_EMBED_PYTHON when set, otherwise the
 embedding-python wrapper beside the source, then the current interpreter. The
 worker exits after each search to release memory; model startup takes a few
 seconds on the Pi 4.

 Recreate the runtime:
   python3 -m venv ~/SharedArchive/Projects/Nomad/FieldLibrary/venv
   ~/SharedArchive/Projects/Nomad/FieldLibrary/venv/bin/python -m pip install \
     -r ~/SharedArchive/Projects/Nomad/FieldLibrary/requirements.txt

Source overview
 app.py               local HTTP server, PDF page reader, assistant job API
 librarydb.py         SQLite FTS5 + semantic hybrid retrieval
 semantic.py          pinned MiniLM ARM64 ONNX encoder, incremental vector index
 build_index.py       page-aligned PDF/text indexing with atomic replacement
 import_documents.py  local PDF/UTF-8 text ingestion (CLI)
 embedding-python     selects the Pi venv Python for the ONNX worker
 testpaths.py         locates card data for tests (NOMAD_* overrides)
 offline-library.service  Pi user unit (installed copy in ~/.config/systemd/user)
 field-library.desktop    Pi desktop launcher (installed copy in ~/.local/share/applications)
 index.sqlite, index.embeddings.npz/json  current hybrid retrieval index
 collection/          source documents, page-aligned text and provenance (card)
 embedding-model/     pinned encoder files, model card and provenance
 fixtures/original.sqlite  original 75-document index used for regressions
 vendor/pdfjs         vendored PDF reader assets
 static/              Field Library / Sixx web UI

Remaining phone-oriented pieces
 phone-import.py and local.oneplus.library-import.desktop still use /home/mobian
 paths and expect zenity/kgx (not installed on the Pi). offline-hotspot.service
 targets the phone's hotspot AP. Deck/Sixx tools and UI text still assume a
 phone host SSHing to the Pi, and the model defaults point at ~/llm-bench/models.
 These are pending porting; the service supplies --models and --state-dir
 explicitly.

Validation
 cd ~/SharedArchive/Projects/Nomad/FieldLibrary/source
 python3 -m unittest discover -p 'test_*.py'
 All 39 tests pass with the card mounted at /srv/nomad. Tests locate data
 through testpaths.py; override with NOMAD_DATA, NOMAD_SOURCE,
 NOMAD_COLLECTION, NOMAD_FIXTURE or NOMAD_INDEX. HTTP tests bind temporary
 loopback sockets.

History
 The Field Library was originally built for the retired OnePlus 6 (2026-11).
 The curated phone archive, including model hashes, is at
 ../archives/phone-library-20261211/ on the SSD and
 /srv/nomad/Nomad/Backups/phone-library-20261211-curated.tar on the card.
