"""Behavior checks against the actual reference collection, without model inference."""
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from http.server import ThreadingHTTPServer

import app
import librarydb
from testpaths import COLLECTION as ROOT, FIXTURE as DB

class LibraryTests(unittest.TestCase):
    def test_page_alignment_and_manual_inventory(self):
        s=librarydb.stats(DB)
        self.assertEqual((s['manuals'],s['reading_guides'],s['pdf_pages']),(70,5,3334))
        self.assertEqual(s['pages_with_text']+s['pages_without_searchable_text'],3334)

    def test_specific_reference_retrieval(self):
        hits=librarydb.search(DB,'crystal radio')
        manual=next(h for h in hits if h['path']=='16-radio-building/arrl-k6gbm-crystal-radio.pdf')
        self.assertGreaterEqual(manual['page'],1)
        self.assertIn('?page=',manual['url'])
        self.assertIn('#page=',manual['pdf_url'])
        self.assertIn('crystal',manual['body'].lower())

    def test_topic_filter_and_unknown_topic(self):
        hits=librarydb.search(DB,'saving tomato seeds','13-gardening')
        self.assertTrue(hits)
        self.assertTrue(all(h['topic']=='13-gardening' for h in hits))
        self.assertEqual(librarydb.search(DB,'seeds',"' OR 1=1 --"),[])

    def test_no_sources_and_query_punctuation(self):
        self.assertEqual(librarydb.evidence(DB,'quasar teleportation'),[])
        self.assertEqual(librarydb.search(DB,'?!\"()'),[])
        librarydb.search(DB,"seed'; DROP TABLE documents; --")
        self.assertEqual(len(librarydb.catalog(DB)),75)

    def test_reading_guide_is_not_given_a_pdf_page(self):
        hits=librarydb.search(DB,'back bearing arithmetic typos')
        guide=next(h for h in hits if h['path']=='start-here.html')
        self.assertIsNone(guide['page'])
        self.assertNotIn('#page=',guide['url'])

    def test_storage_question_retrieves_actual_storage_instructions(self):
        hits=librarydb.evidence(DB,'How should seeds be stored?')
        self.assertTrue(any(h['path'].endswith('nmsu-vegetable-seed-saving.pdf') and h['page']==5 for h in hits))
        self.assertTrue(any('SEED STORAGE' in h['quote'] for h in hits))

class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        handler,cls.engine=app.application(ROOT,DB,Path(cls.temp.name),Path(cls.temp.name))
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),handler)
        cls.base='http://127.0.0.1:'+str(cls.server.server_port)
        threading.Thread(target=cls.server.serve_forever,daemon=True).start()
    @classmethod
    def tearDownClass(cls):
        cls.engine.stop();cls.server.shutdown();cls.server.server_close();cls.temp.cleanup()
    def test_original_pdf_byte_range(self):
        doc=librarydb.search(DB,'crystal radio')[0]
        pdf=next(d for d in librarydb.catalog(DB) if d['path'].endswith('arrl-k6gbm-crystal-radio.pdf'))
        with urlopen(Request(self.base+pdf['pdf_url'],headers={'Range':'bytes=0-7'})) as r:
            self.assertEqual(r.status,206);self.assertTrue(r.read().startswith(b'%PDF-'))
    def test_reader_page_metadata_and_vendor_boundary(self):
        doc=next(d for d in librarydb.catalog(DB) if d['path'].endswith('nmsu-vegetable-seed-saving.pdf'))
        with urlopen(self.base+doc['url']+'?page=5') as r:self.assertIn(b'Original document reader',r.read())
        with urlopen(self.base+'/api/document/'+str(doc['id'])) as r:self.assertEqual(json.load(r)['pages'],8)
        with self.assertRaises(HTTPError) as e:urlopen(self.base+'/vendor/pdfjs/..%2f..%2fapp.py')
        self.assertEqual(e.exception.code,404);e.exception.close()
    def test_document_path_traversal_rejected(self):
        with self.assertRaises(HTTPError) as e:urlopen(self.base+'/files/..%2f..%2fetc%2fpasswd')
        self.assertEqual(e.exception.code,404)
        e.exception.close()
    def test_reading_guide_navigation_and_personal_template(self):
        with urlopen(self.base+'/files/index.html') as r:
            self.assertEqual(r.url,self.base+'/')
            self.assertIn(b'Field Library',r.read())
        with urlopen(self.base+'/files/personal-reference/project-log.txt') as r:
            self.assertEqual(r.status,200)
            self.assertIn('utf-8',r.headers['Content-Type'])
    def test_remote_host_and_cross_origin_rejected(self):
        with self.assertRaises(HTTPError) as e:urlopen(Request(self.base+'/api/stats',headers={'Host':'untrusted.example'}))
        self.assertEqual(e.exception.code,403)
        e.exception.close()
        request=Request(self.base+'/api/ask',data=b'{}',headers={'Origin':'https://untrusted.example','Content-Type':'application/json'})
        with self.assertRaises(HTTPError) as e:urlopen(request)
        self.assertEqual(e.exception.code,403)
        e.exception.close()
    def test_missing_evidence_never_loads_ai(self):
        request=Request(self.base+'/api/ask',data=json.dumps({'question':'quasar teleportation'}).encode(),headers={'Content-Type':'application/json'})
        with urlopen(request) as r:data=json.load(r)
        self.assertEqual(data['status'],'no_sources');self.assertFalse(self.engine.state()['running'])

    def test_role_model_registry_and_labels(self):
        with urlopen(self.base+'/api/stats') as r:engine=json.load(r)['engine']
        self.assertEqual(set(engine['model_labels']),{'router','agent','reasoning','moe'})
        self.assertEqual(engine['available_models'],[])
        with urlopen(self.base+'/api/assistant/state') as r:state=json.load(r)
        self.assertEqual(state['model_labels'],engine['model_labels'])
        self.assertEqual(state['available_models'],[])

    def test_assistant_rejects_invalid_requests_without_loading_ai(self):
        for payload in [{'question':[]},{'question':'x'*601},{'question':'status','model':'arbitrary-file'}]:
            req=Request(self.base+'/api/assistant',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
            with self.assertRaises(HTTPError) as e:urlopen(req)
            self.assertEqual(e.exception.code,400);e.exception.close()
        self.assertFalse(self.engine.state()['running'])

if __name__=='__main__':unittest.main()
