"""Shared documents work; private assistant and write endpoints stay unreachable."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request,urlopen
import app
import hotspot_gateway
import librarydb
from testpaths import COLLECTION as ROOT, FIXTURE as DB


class HotspotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.db=DB
        handler,cls.engine=app.application(ROOT,cls.db,Path(cls.temp.name),Path(cls.temp.name))
        cls.upstream=ThreadingHTTPServer(('127.0.0.1',0),handler)
        threading.Thread(target=cls.upstream.serve_forever,daemon=True).start()
        public=hotspot_gateway.application(cls.upstream.server_port,address='127.0.0.1',network='127.0.0.0/8')
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),public)
        threading.Thread(target=cls.server.serve_forever,daemon=True).start()
        cls.base='http://127.0.0.1:'+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.upstream.shutdown();cls.upstream.server_close();cls.engine.stop();cls.temp.cleanup()
    def denied(self,path,status=404,**kwargs):
        with self.assertRaises(HTTPError) as error:urlopen(Request(self.base+path,**kwargs))
        self.assertEqual(error.exception.code,status);error.exception.close()
    def test_shared_search_and_portal_have_no_personal_assistant(self):
        with urlopen(self.base+'/') as response:
            page=response.read();self.assertIn(b'THE CAMP LIBRARY',page);self.assertNotIn(b'href="/assistant"',page)
        with urlopen(self.base+'/api/stats') as response:self.assertNotIn('engine',json.load(response))
        with urlopen(self.base+'/api/search?q=crystal%20radio') as response:self.assertTrue(json.load(response)['results'])
    def test_private_routes_and_all_writes_are_blocked(self):
        for path in ['/assistant','/assistant.js','/api/assistant/state','/api/assistant/events','/api/jobs/example']:
            self.denied(path)
        for path in ['/api/assistant','/api/ask','/api/stop','/api/assistant/note']:
            self.denied(path,403,data=b'{}',headers={'Content-Type':'application/json'})
    def test_original_reader_metadata_and_pdf_range_work(self):
        doc=next(d for d in librarydb.catalog(self.db) if d['path'].endswith('arrl-k6gbm-crystal-radio.pdf'))
        with urlopen(self.base+doc['url']) as response:self.assertIn(b'Original document reader',response.read())
        with urlopen(self.base+'/api/document/'+str(doc['id'])) as response:self.assertEqual(json.load(response)['id'],doc['id'])
        with urlopen(Request(self.base+doc['pdf_url'],headers={'Range':'bytes=0-7'})) as response:
            self.assertEqual(response.status,206);self.assertTrue(response.read().startswith(b'%PDF-'))
    def test_non_catalog_files_and_traversal_cannot_be_shared(self):
        for path in ['/files/personal-reference/project-log.txt','/files/..%2f..%2fetc/passwd','/vendor/pdfjs/..%2f..%2fapp.py','/%61ssistant']:
            self.denied(path)
    def test_untrusted_host_and_clients_outside_hotspot_are_rejected(self):
        self.denied('/api/documents',403,headers={'Host':'untrusted.example'})
        server=ThreadingHTTPServer(('127.0.0.1',0),hotspot_gateway.application(self.upstream.server_port,address='127.0.0.1'))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with self.assertRaises(HTTPError) as error:urlopen('http://127.0.0.1:'+str(server.server_port)+'/')
            self.assertEqual(error.exception.code,403);error.exception.close()
        finally:server.shutdown();server.server_close()


if __name__=='__main__':unittest.main()
