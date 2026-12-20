#!/usr/bin/env python3
"""Index existing page-aligned text without changing the source documents."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import tempfile

def clean(text):
    text = re.sub(r'(\w)-\s*\n\s*(\w)',r'\1\2',text)
    return re.sub(r'\s+',' ',text).strip()

def chunks(text, maximum=1100, overlap=160):
    text = clean(text)
    start = 0
    while start < len(text):
        end = min(start+maximum,len(text))
        if end<len(text):
            stop = max(text.rfind('. ',start+maximum//2,end),text.rfind('; ',start+maximum//2,end))
            if stop>start: end=stop+1
            else:
                stop=text.rfind(' ',start+maximum//2,end)
                if stop>start:end=stop
        part=text[start:end].strip()
        if len(part)>=35:yield part
        if end>=len(text):break
        next_start=max(start+1,end-overlap)
        boundary=text.find(' ',next_start,end)
        start=boundary+1 if boundary>=0 else end

def build(root,destination,extract_pdf=False):
    root=root.resolve();destination=destination.resolve()
    manifest=json.loads((root/'sources.json').read_text())
    destination.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(prefix='index-',suffix='.sqlite',dir=destination.parent);os.close(fd)
    counts={'documents':0,'manuals':len(manifest['documents']),'reading_guides':0,'pdf_pages':0,'pages_with_text':0,'pages_without_searchable_text':0,'passages':0,
            'created_at':datetime.datetime.now().astimezone().isoformat(),'collection':'Survival Reference',
            'region':manifest.get('region',''),'retrieval':'SQLite FTS5 keyword search',
            'page_labels':'PDF page numbers, which may differ from printed page numbers',
            'source_manifest_sha256':hashlib.sha256((root/'sources.json').read_bytes()).hexdigest(),
            'text_extraction':'pdftotext reading order' if extract_pdf else 'existing page-aligned text'}
    try:
        c=sqlite3.connect(temp)
        c.executescript('''CREATE TABLE documents(id INTEGER PRIMARY KEY,title TEXT,publisher TEXT,edition TEXT,
            description TEXT,path TEXT UNIQUE,reading_path TEXT,text_path TEXT,topic TEXT,focus TEXT,
            pages INTEGER,sha256 TEXT,source_url TEXT);
            CREATE TABLE passages(id INTEGER PRIMARY KEY,document_id INTEGER,page INTEGER,body TEXT,
              FOREIGN KEY(document_id) REFERENCES documents(id));
            CREATE INDEX passage_document ON passages(document_id,page);
            CREATE VIRTUAL TABLE passages_fts USING fts5(title,body,tokenize='porter unicode61');
            CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);''')
        sources=list(manifest['documents'])
        for name in ['start-here','maker-workbench','maps-and-radio','backup-and-personal','preparedness-and-development']:
            html=root/(name+'.html');text=root/'text'/(name+'.txt')
            if html.is_file() and text.is_file():
                sources.append({'path':name+'.html','text_path':'text/'+name+'.txt','title':name.replace('-',' ').title(),
                    'publisher':'Local reading guide','edition':manifest.get('downloaded_on',''),
                    'description':clean(text.read_text())[:240],'pages':0,'focus':['emergency','longterm'],
                    'sha256':hashlib.sha256(html.read_bytes()).hexdigest()})
                counts['reading_guides']+=1
        for source in sources:
            for key in ('path','reading_path','text_path'):
                if key not in source:continue
                relative=Path(source[key]);assert not relative.is_absolute() and '..' not in relative.parts
                assert (root/relative).is_file()
            if extract_pdf and source['pages']:
                text=subprocess.run(['pdftotext','-enc','UTF-8',str(root/source['path']),'-'],
                    capture_output=True,text=True,check=True,timeout=60).stdout
            else:text=(root/source['text_path']).read_text()
            pages=text.split('\f')
            if not pages[-1].strip():pages.pop()
            guide=source['pages']==0
            assert guide or len(pages)==source['pages'],f"Page alignment mismatch: {source['path']}"
            values=(source['title'],source.get('publisher',''),source.get('edition',''),source.get('description',''),
                source['path'],source.get('reading_path',source['path']),source['text_path'],
                '00-reading-guides' if guide else source['path'].split('/')[0],json.dumps(source.get('focus',[])),source['pages'],source.get('sha256',''),
                source.get('source_url',''))
            cur=c.execute('INSERT INTO documents(title,publisher,edition,description,path,reading_path,text_path,topic,focus,pages,sha256,source_url) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',values)
            doc_id=cur.lastrowid;counts['documents']+=1;counts['pdf_pages']+=source['pages']
            for page_number,page in enumerate(pages,1):
                parts=list(chunks(page))
                if not guide:counts['pages_with_text' if parts else 'pages_without_searchable_text']+=1
                for part in parts:
                    pid=c.execute('INSERT INTO passages(document_id,page,body) VALUES (?,?,?)',(doc_id,None if guide else page_number,part)).lastrowid
                    c.execute('INSERT INTO passages_fts(rowid,title,body) VALUES (?,?,?)',(pid,source['title'],part))
                    counts['passages']+=1
        c.execute('INSERT INTO metadata VALUES (?,?)',('build',json.dumps(counts)))
        c.execute("INSERT INTO passages_fts(passages_fts) VALUES ('optimize')")
        c.commit()
        assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        c.close();os.chmod(temp,0o600)
        with open(temp,'rb') as f:os.fsync(f.fileno())
        os.replace(temp,destination)
        counts['database_bytes']=destination.stat().st_size
        counts['database_sha256']=hashlib.sha256(destination.read_bytes()).hexdigest()
        destination.with_suffix('.json').write_text(json.dumps(counts,indent=2)+'\n')
        return counts
    finally:
        if os.path.exists(temp):os.unlink(temp)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('collection',type=Path);p.add_argument('database',type=Path)
    p.add_argument('--extract-pdf',action='store_true',help='Re-extract PDF reading order using installed pdftotext')
    a=p.parse_args();print(json.dumps(build(a.collection,a.database,a.extract_pdf)))
