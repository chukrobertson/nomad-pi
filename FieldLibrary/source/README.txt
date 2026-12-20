Phone retirement — December 11, 2026
The phone library/Sixx stack, models, School and maps have been retired. The
current source and historical installation details below remain for reference.
Verified phone content and saved assistant state are now on this PC under
../archives/phone-library-20261211/phone-files. Open its knowledgebase/
survival-reference/start-here.html directly. See the archive README and
../logs/phone-cleanup-20261211/ for verification and final phone status.

Field Library

The installed library contains 127 documents, 11,403 PDF pages and 27,573 passages.
It runs on the OnePlus at http://127.0.0.1:8090/ through the Field Library launcher.
See ../BUILDOUT.txt for operation, recovery and the full offline system inventory.

Deck Assistant is available from its own launcher and the library link. It adds
local-model tools for phone/Pi status, USB/radio inventory, source search and
arithmetic. See DECK-TOOLS.txt for operation and the restricted Pi connection.

Current source and data
 app.py, librarydb.py: local web server, source-page links and hybrid retrieval.
 build_index.py: page-aligned PDF/text indexing with atomic database replacement.
 semantic.py: pinned MiniLM ARM64 ONNX encoder and incremental vector indexing.
 import_documents.py, phone-import.py: local PDF/text import and touch file picker.
 index.sqlite, index.embeddings.npz/json: current expanded retrieval index.
 collection/: source documents, page-aligned text and publisher provenance.
 embedding-model/: pinned model files, model card and checksum provenance.
 deployment/: current phone application deployment bundle.
 fixtures/original.sqlite: the original 75-document index used for regressions.

The embedding worker exits after each search. The local Qwen server loads on demand
for source-grounded explanations and stops after three idle minutes. A manual Stop
AI control is also provided. Questions and answers are not saved as chat history.

The phone reuses its tested speech ONNX environment and Debian's native tokenizer.
The installed user service sets FIELD_EMBED_PYTHON to embedding-python. On Ubuntu,
semantic.py can use the current Python environment with numpy, onnxruntime and
tokenizers installed. Text/PDF imports require poppler-utils.

The app binds only to loopback and rejects unexpected Host/Origin values and path
traversal. It serves only permitted library file types. Medical/technical source
pages, publication dates, quantities and diagrams should be checked directly.

Validation: python3 -m unittest discover -s library -p 'test_*.py'
HTTP behavior tests require permission to bind a temporary loopback socket.
The regression fixture uses the unchanged original collection at
/attic/SharedArchive/Projects/Fauxnix/survival-reference.
