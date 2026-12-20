#!/usr/bin/env python3
"""Import PDFs/text into a collection, then atomically rebuild its source index."""
import argparse
import datetime
import fcntl
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from build_index import build


def ingest(root, paths, topic='30-personal-imports', publisher='Personal import', source_url=''):
    root = root.resolve()
    manifest_path = root/'sources.json'
    manifest = json.loads(manifest_path.read_text())
    known = {d.get('sha256') for d in manifest['documents']}
    imported = []
    for source in paths:
        source = source.resolve(strict=True)
        if source.suffix.lower() not in ('.pdf', '.txt'): raise ValueError('Choose a PDF or UTF-8 text file: '+source.name)
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        if digest in known: continue
        slug = re.sub(r'[^a-z0-9]+', '-', source.stem.lower()).strip('-')[:90] or 'document'
        relative = Path(topic)/(slug+'-'+digest[:8]+source.suffix.lower())
        target = root/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        text_path = Path('text')/(topic+'-'+slug+'-'+digest[:8]+'.txt')
        (root/text_path).parent.mkdir(parents=True, exist_ok=True)
        if source.suffix.lower() == '.pdf':
            info = subprocess.run(['pdfinfo', str(source)], check=True, text=True, capture_output=True, timeout=60).stdout
            pages = int(next(line.split(':', 1)[1] for line in info.splitlines() if line.startswith('Pages:')))
            text = subprocess.run(['pdftotext', '-enc', 'UTF-8', str(source), '-'], check=True, text=True, capture_output=True, timeout=180).stdout
            split = text.split('\f')
            if not split[-1].strip(): split.pop()
            if len(split) != pages: raise ValueError('PDF page extraction failed: '+source.name)
        else:
            pages = 0
            text = source.read_text(encoding='utf-8')
        shutil.copy2(source, target)
        (root/text_path).write_text(text)
        record = {'path': str(relative), 'title': source.stem.replace('-', ' ').replace('_', ' ').title(),
                  'publisher': publisher, 'edition': 'Imported '+datetime.date.today().isoformat(),
                  'description': 'Locally imported reference document.', 'pages': pages,
                  'bytes': target.stat().st_size, 'sha256': digest, 'text_path': str(text_path),
                  'source_url': source_url, 'focus': ['longterm']}
        manifest['documents'].append(record)
        known.add(digest)
        imported.append(record)
    temporary = manifest_path.with_suffix('.json.pending')
    temporary.write_text(json.dumps(manifest, indent=2)+'\n')
    temporary.replace(manifest_path)
    return imported


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--collection', type=Path, required=True)
    p.add_argument('--database', type=Path, required=True)
    p.add_argument('--topic', default='30-personal-imports')
    p.add_argument('--publisher', default='Personal import')
    p.add_argument('--source-url', default='')
    p.add_argument('files', type=Path, nargs='+')
    args = p.parse_args()
    if not re.fullmatch(r'[a-z0-9-]{1,64}', args.topic): p.error('Topic must contain letters, digits, or hyphens.')
    with (args.collection/'.import.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        records = ingest(args.collection, args.files, args.topic, args.publisher, args.source_url)
        result = build(args.collection, args.database)
        print(json.dumps({'imported': len(records), 'index': result}))
