#!/usr/bin/env python3
"""Local ONNX embeddings, run as a short-lived worker to release idle RAM."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys

os.environ.setdefault('OMP_NUM_THREADS', '2')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


class Encoder:
    def __init__(self, directory):
        self.tokenizer = Tokenizer.from_file(str(directory/'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding(length=None)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(directory/'model_qint8_arm64.onnx'),
                                            sess_options=options, providers=['CPUExecutionProvider'])

    def encode(self, texts):
        encoded = self.tokenizer.encode_batch(texts)
        inputs = {'input_ids': np.array([e.ids for e in encoded], dtype=np.int64),
                  'attention_mask': np.array([e.attention_mask for e in encoded], dtype=np.int64),
                  'token_type_ids': np.array([e.type_ids for e in encoded], dtype=np.int64)}
        output = self.session.run(None, inputs)[0]
        mask = inputs['attention_mask'][..., None]
        vectors = (output*mask).sum(axis=1)/np.maximum(mask.sum(axis=1), 1)
        return (vectors/np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-9)).astype('float32')


def build(database, model, destination, reuse_index=None, reuse_database=None):
    with sqlite3.connect(database) as c:
        rows = c.execute('SELECT p.id,d.title,p.body FROM passages p JOIN documents d ON d.id=p.document_id ORDER BY p.id').fetchall()
    texts = [title+'\n'+body for _,title,body in rows]
    fingerprints = [hashlib.sha256(text.encode()).hexdigest() for text in texts]
    reused = {}
    prior = reuse_index or destination
    if prior.is_file():
        with np.load(prior, allow_pickle=False) as old:
            if 'fingerprints' in old:
                reused = dict(zip(old['fingerprints'].tolist(), old['vectors']))
            elif reuse_database:
                with sqlite3.connect(reuse_database) as c:
                    old_rows = dict((pid,title+'\n'+body) for pid,title,body in c.execute(
                        'SELECT p.id,d.title,p.body FROM passages p JOIN documents d ON d.id=p.document_id'))
                reused = {hashlib.sha256(old_rows[int(pid)].encode()).hexdigest():vector
                          for pid,vector in zip(old['ids'],old['vectors'])}
    matrix = np.empty((len(rows),384),dtype='float32')
    missing = []
    for i,key in enumerate(fingerprints):
        if key in reused: matrix[i] = reused[key]
        else: missing.append(i)
    encoder = Encoder(model) if missing else None
    for start in range(0,len(missing),24):
        batch = missing[start:start+24]
        matrix[batch] = encoder.encode([texts[i] for i in batch])
        if start % 480 == 0: print(f'{start}/{len(missing)} new passages ({len(rows)-len(missing)} reused)',file=sys.stderr,flush=True)
    temporary = destination.with_suffix('.partial.npz')
    np.savez(temporary, ids=np.array([r[0] for r in rows], dtype=np.int64), vectors=matrix,
             fingerprints=np.array(fingerprints),
             database_sha256=hashlib.sha256(database.read_bytes()).hexdigest())
    os.chmod(temporary, 0o600)
    os.replace(temporary, destination)
    metadata = {'passages': len(rows), 'dimensions': matrix.shape[1], 'bytes': destination.stat().st_size,
                'database_sha256': hashlib.sha256(database.read_bytes()).hexdigest(),
                'model_revision': json.loads((model/'provenance.json').read_text())['revision']}
    destination.with_suffix('.json').write_text(json.dumps(metadata, indent=2)+'\n')
    return metadata


def search(database, model, index, question):
    with np.load(index, allow_pickle=False) as data:
        # The DB digest is checked by the parent once per file revision.
        vector = Encoder(model).encode([question])[0]
        scores = data['vectors'] @ vector
        selected = np.argsort(scores)[-60:][::-1]
        return [{'passage_id': int(data['ids'][i]), 'similarity': float(scores[i])}
                for i in selected if scores[i] >= 0.30]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['build', 'search'])
    parser.add_argument('--database', type=Path, required=True)
    parser.add_argument('--model', type=Path, default=Path(__file__).parent/'embedding-model')
    parser.add_argument('--index', type=Path, required=True)
    parser.add_argument('--reuse-index',type=Path)
    parser.add_argument('--reuse-database',type=Path)
    args = parser.parse_args()
    if args.mode == 'build': result = build(args.database, args.model, args.index,args.reuse_index,args.reuse_database)
    else: result = search(args.database, args.model, args.index, sys.stdin.read(3000))
    print(json.dumps(result))
