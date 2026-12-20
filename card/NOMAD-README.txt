NOMAD PORTABLE OFFLINE LIBRARY
Card label: Nomad (exFAT data partition; Pi boots from its USB SSD)

Start browsing:
  Nomad/Guides/survival-reference/start-here.html

Contents:
  Nomad/Guides/survival-reference/  Portable HTML guide and source PDFs/text
  Nomad/FieldLibrary/source/        Field Library app source, indexes, collection, and embedding model
  Nomad/FieldLibrary/requirements.txt  Semantic search Python dependencies (Pi venv installs from this)
  Nomad/FieldLibrary/models/        Portable copy of the Qwen3.5-0.8B agent GGUF
  Nomad/FieldLibrary/model-manifest.json  Model sources, licenses, sizes and SHA-256 hashes
  Nomad/Education/OfflineSchool/    Saved Kolibri content and import data
  Nomad/Education/Linux-Administration/ Offline Linux course, Pi maintenance notes, and official Pi 4 hardware PDFs
  Nomad/Education/khan-academy-english-20261122/  Course archive for future Kolibri import
  Nomad/Maps/RegionalMaps/          Saved regional map files
  Nomad/Backups/                    Curated phone archive; LLM model weights and old virtual environments omitted

The full original phone archive remains in the PC archive. Keep it until this
portable copy has been reviewed.

On the Pi, the Field Library code is kept in
~/SharedArchive/Projects/Nomad and served at http://127.0.0.1:8090/ by the
offline-library user service; writable state and the Python venv live on the
SSD, not on this exFAT card. Four role models (router, agent, reasoning, MoE)
live on the SSD at FieldLibrary/models/; this card keeps the agent model copy.
The automated test suite passes all 39 tests with this card mounted.
