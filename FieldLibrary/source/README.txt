Field Library — Nomad Raspberry Pi deployment (2026-12-20)

Status
127 documents, 11,403 PDF pages and 27,573 passages are indexed. Keyword
(SQLite FTS5) and local MiniLM semantic search work together as hybrid
retrieval. llama.cpp and four verified <=3B GGUF role models are installed, so
evidence-grounded AI explanations, Sixx and Deck Assistant run locally on the
Pi.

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
                 (assistant-state.sqlite3 and model-runtime.log)
 Model files  : ~/SharedArchive/Projects/Nomad/FieldLibrary/models
                (router, agent, reasoning and MoE GGUFs on the SSD;
                 sources, licenses, sizes and SHA-256 in ../model-manifest.json)
 Card copy    : /srv/nomad/Nomad/FieldLibrary/models (agent model only)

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

AI runtime and models
 llama.cpp-tools 8681+dfsg-1 provides llama-server and llama-cli. The user
 service starts one on-demand llama-server on 127.0.0.1:8091 with --jinja,
 4 CPU threads, a 4096-token context, reasoning off, offline mode, no web UI
 and a single slot. Requests are serialized. The process unloads after 180
 idle seconds or when Cancel / Unload AI is used; the runtime log is
 FieldLibrary/state/model-runtime.log.

 All four GGUFs are Apache-2.0 Q4_K_M and each was SHA-256 verified against
 the manifest:
   router     granite-4.0-h-350m-Q4_K_M.gguf              350M, classification/routing
   agent      Qwen3.5-0.8B-Q4_K_M.gguf                    0.8B, default assistant/agent
   reasoning  Qwen3.5-2B-Q4_K_M.gguf                      2B, default library explanation
   moe        granite-3.1-1b-a400m-instruct-Q4_K_M.gguf   1B-A400M MoE, experimental
 The MoE is Granite 3.1 1B-A400M (1.33B total parameters, ~400M active) and
 replaces the 3B-A800M for comfortable RAM headroom on the 4 GB Pi. In the
 direct smoke test it loaded in 15 s with a 999 MiB host footprint, ran plain
 generation at ~2 tok/s, and processed prompts at ~13.5 tok/s. It emitted
 <tool_call> JSON as plain message content instead of a parsed tool_calls
 object, so keep it experimental and use the Qwen defaults for tool work.
 The API and UI select roles by key (router, agent, reasoning, moe); only
 installed files are offered. The model-runtime log is append-only and stays
 in the SSD state directory.

Verified operation on the Pi (2026-12-20)
 The default 0.8B agent completed a tool-calling request end to end: it called
 device_status and answered with live RAM (1,695 MiB available) and storage
 (50.4 GiB free on /, 90.9 GiB on /srv/nomad). The 2B reasoning model
 returned a source-grounded, citation-checked seed-storage explanation.
 The 350M router also loaded and emitted a parsed calculate tool call in
 direct llama-server testing. Timing under normal desktop load:
 router load ~42s/plain 4.2s; 0.8B agent load ~50s and about 225s for a full
 tool round trip; 2B reasoning about 4 minutes end to end including load.
 These are usable for on-demand offline answers, not interactive chat speed.

Sixx and Pi-local tools
 deck_tools.py runs read-only tools directly on the Pi: device_status (RAM,
 swap, filesystems, temperatures, uptime, load), network_inventory (interfaces
 and wireless flags, USB accessories and root buses), library_search and
 calculate. The phone-host/SSH-to-Pi transport and provider were retired.
 Conversations, notes (up to eight, 200 characters) and the job/event ledger
 stay in assistant-state.sqlite3 with mode 0600. Sixx, Patch and Bob share
 context; the prompts and UI place Sixx on this Pi. DECK-TOOLS.txt documents
 the current tool surface and limits.

Source overview
 app.py               local HTTP server, PDF page reader, assistant job API
 deck_tools.py        read-only Pi status/inventory, calculator and tool registry
 deck_agent.py        bounded model/tool-call loop and source citations
 assistant_state.py   private conversations, notes and job event ledger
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
 ../model-manifest.json  model sources, licenses, sizes and SHA-256 hashes

Remaining phone-oriented pieces
 phone-import.py and local.oneplus.library-import.desktop still use /home/mobian
 paths and expect zenity/kgx (not installed on the Pi). offline-hotspot.service
 targets the phone's hotspot AP. Deck/Sixx tools, prompts, UI text and
 DECK-TOOLS.txt are ported to Pi-local operation; models and state live on the
 SSD and the service supplies --models and --state-dir explicitly.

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
