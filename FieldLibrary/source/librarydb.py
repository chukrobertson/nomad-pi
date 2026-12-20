"""Small, local-only full-text retrieval with original PDF page references."""
import json
import hashlib
import logging
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import threading
from urllib.parse import quote

STOP = set('a an and are as at be been by can could describe did do does explain for from give guide have how i in into is it its me my of on or our please say says should some tell than that the their them there these they this those to use using want was we what when where which why will with work works would you your about'.split())
EXPANSIONS={word:['storage','store','stored','storing'] for word in ('storage','store','stored','storing')}
SEMANTIC_LOCK = threading.Lock()
SEMANTIC_CACHE = {}

def semantic_ready(db):
    db = Path(db).resolve()
    index = db.with_suffix('.embeddings.npz')
    metadata = index.with_suffix('.json')
    if not index.is_file() or not metadata.is_file(): return False
    try:
        signature = (str(db), db.stat().st_mtime_ns, index.stat().st_mtime_ns, metadata.stat().st_mtime_ns)
        with SEMANTIC_LOCK:
            if signature not in SEMANTIC_CACHE:
                expected = json.loads(metadata.read_text())['database_sha256']
                SEMANTIC_CACHE.clear()
                SEMANTIC_CACHE[signature] = hashlib.sha256(db.read_bytes()).hexdigest() == expected
            return SEMANTIC_CACHE[signature]
    except (OSError, ValueError, KeyError):
        logging.warning('Semantic index is not ready; using keyword search')
        return False

def embedding_python():
    configured = os.environ.get('FIELD_EMBED_PYTHON')
    if configured: return configured
    wrapper = Path(__file__).with_name('embedding-python')
    if wrapper.is_file() and os.access(wrapper, os.X_OK): return str(wrapper)
    return sys.executable

def semantic_hits(db, query):
    db = Path(db).resolve()
    index = db.with_suffix('.embeddings.npz')
    if not semantic_ready(db): return []
    with SEMANTIC_LOCK:
        command = [embedding_python(),
                   str(Path(__file__).with_name('semantic.py')), 'search',
                   '--database', str(db), '--index', str(index)]
        try:
            result = subprocess.run(command, input=query, text=True, capture_output=True, check=True,
                                    timeout=35, env={**os.environ, 'TOKENIZERS_PARALLELISM':'false'})
            return json.loads(result.stdout)
        except (OSError, ValueError, subprocess.SubprocessError):
            logging.exception('Semantic retrieval unavailable; using keyword search')
            return []

def connect(path):
    c = sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True)
    c.row_factory = sqlite3.Row
    return c

def tokens(query):
    return list(dict.fromkeys(w for w in re.findall(r'[\w]+', query.lower(), re.UNICODE)
                             if len(w) > 1 and w not in STOP))[:16]

def file_url(path, page=None):
    return '/files/'+quote(path, safe='/')+(f'#page={page}' if page else '')

def document(row):
    d = dict(row)
    d['pdf_url'] = file_url(d['reading_path'])
    d['url'] = '/read/'+str(d['id']) if d['pages'] else d['pdf_url']
    d['focus'] = json.loads(d['focus'])
    return d

def stats(db):
    with connect(db) as c:
        result = json.loads(c.execute("SELECT value FROM metadata WHERE key='build'").fetchone()[0])
        result['database_bytes'] = Path(db).stat().st_size
        result['retrieval'] = 'Hybrid semantic and keyword search' if semantic_ready(db) else 'SQLite FTS5 keyword search'
        result['topics'] = [dict(r) for r in c.execute('SELECT topic, count(*) AS documents FROM documents GROUP BY topic ORDER BY topic')]
        return result

def catalog(db, topic=''):
    with connect(db) as c:
        rows = c.execute('SELECT * FROM documents WHERE (? = \'\' OR topic = ?) ORDER BY topic,title', (topic,topic)).fetchall()
        return [document(r) for r in rows]

def search(db, query, topic='', limit=12):
    query = re.sub(r'\bcrystal set\b','crystal radio',query,flags=re.IGNORECASE)
    terms = tokens(query)
    if not terms: return []
    quoted=['('+' OR '.join('"'+word+'"' for word in EXPANSIONS.get(t,[t]))+')' for t in terms]
    with connect(db) as c:
        sql='''SELECT p.id AS passage_id,p.page,p.body,d.*,
            snippet(passages_fts,1,'','','…',64) AS excerpt,
            bm25(passages_fts, 0.4, 1.0) AS rank
            FROM passages_fts JOIN passages p ON p.id=passages_fts.rowid
            JOIN documents d ON d.id=p.document_id
            WHERE passages_fts MATCH ? AND (?='' OR d.topic=?)
            ORDER BY rank LIMIT 100'''
        rows=c.execute(sql,(' AND '.join(quoted),topic,topic)).fetchall()
        complete_match = bool(rows)
        if not rows:rows=c.execute(sql,(' OR '.join(quoted),topic,topic)).fetchall()
        semantic = semantic_hits(db, query)
        if semantic:
            # A broad OR match is weak evidence. Keep the strongest semantic
            # matches visible instead of letting generic shared words dominate.
            weight = 1.0 if complete_match else 0.25
            scores = {r['passage_id']: weight/(10+i) for i,r in enumerate(rows)}
            by_id = {r['passage_id']: dict(r) for r in rows}
            for i, hit in enumerate(semantic):
                pid = hit['passage_id']
                if pid not in by_id and hit['similarity'] < 0.42: continue
                row = c.execute('''SELECT p.id AS passage_id,p.page,p.body,d.* FROM passages p
                    JOIN documents d ON d.id=p.document_id WHERE p.id=? AND (?='' OR d.topic=?)''',
                    (pid,topic,topic)).fetchone()
                if row is None: continue
                candidate = dict(row)
                candidate['excerpt'] = excerpt(candidate['body'], terms, 430)
                candidate['similarity'] = hit['similarity']
                candidate['rank'] = scores.get(pid,0) + 1/(10+i)
                by_id[pid] = candidate
                scores[pid] = candidate['rank']
            rows = [by_id[pid] for pid in sorted(scores,key=lambda pid:scores[pid],reverse=True)]
    result = []; per_doc = {}; seen_pages = set()
    for row in rows:
        d = document(row)
        # Two distinct pages per document leave room for other useful sources.
        key = (d['id'],d['page'])
        if key in seen_pages or per_doc.get(d['id'],0) >= 2: continue
        seen_pages.add(key); per_doc[d['id']] = per_doc.get(d['id'],0)+1
        d['pdf_url'] = file_url(d['reading_path'],d['page'])
        d['url'] = '/read/'+str(d['id'])+'?page='+str(d['page']) if d['page'] else d['pdf_url']
        d['page_label'] = f"PDF page {d['page']}" if d['page'] else 'Reading guide'
        result.append(d)
        if len(result) >= limit: break
    return result

def excerpt(body, terms, maximum):
    if len(body) <= maximum: return body
    lower = body.lower()
    positions = [m.start() for word in terms for m in re.finditer(re.escape(word),lower)]
    center = max(positions, key=lambda x: sum(abs(x-y)<maximum//2 for y in positions)) if positions else 0
    begin = max(0,center-maximum//3)
    if begin:
        boundary = body.find(' ',begin,min(begin+60,len(body)))
        if boundary >= 0: begin = boundary+1
    end = min(len(body),begin+maximum)
    if end<len(body):
        boundary = body.rfind(' ',begin,end)
        if boundary>begin: end=boundary
    return ('…' if begin else '')+body[begin:end]+('…' if end<len(body) else '')

def evidence(db, query, topic=''):
    selected = search(db,query,topic,limit=3)
    for i,item in enumerate(selected,1):
        item['citation'] = i
        item['quote'] = item['excerpt']
    return selected
