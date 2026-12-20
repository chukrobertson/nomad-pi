import hashlib
import json
from pathlib import Path
import tempfile
import shutil
import unittest
from unittest.mock import patch
import librarydb
from import_documents import ingest
from testpaths import INDEX as DB
class BuildoutTests(unittest.TestCase):
 def test_unfinished_semantic_rebuild_falls_back_to_keyword_search(self):
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/'index.sqlite';shutil.copy2(DB,db)
   db.with_suffix('.embeddings.npz').write_bytes(b'incomplete')
   db.with_suffix('.embeddings.json').write_text('{unfinished')
   hits=librarydb.search(db,'crystal radio',limit=3)
   self.assertTrue(any(h['title']=='The K6GBM Crystal Radio' for h in hits))
 def test_paraphrase_finds_actual_nonrefrigerated_storage(self):
  hits=librarydb.search(DB,'How can I keep vegetables edible without electricity?',limit=3)
  self.assertTrue(any(h['title'].startswith('Home Vegetable Gardening') and h['page']==38 for h in hits))
 def test_fraction_question_finds_math_pages(self):
  hits=librarydb.search(DB,'How do I add fractions with different denominators?',limit=3)
  self.assertTrue(hits);self.assertTrue(all('algebra' in h['title'].lower() for h in hits))
  self.assertTrue(any('denominator' in h['body'].lower() for h in hits))
 def test_crystal_set_synonym_retains_original_radio(self):
  hits=librarydb.search(DB,'explain how a crystal set makes sound without a battery',limit=3)
  self.assertTrue(any(h['title']=='The K6GBM Crystal Radio' and h['page']==1 for h in hits))
 def test_semantic_topic_boundary(self):
  hits=librarydb.search(DB,'saving seeds for next year','13-gardening')
  self.assertTrue(hits);self.assertTrue(all(h['topic']=='13-gardening' for h in hits))
 def test_text_import_is_idempotent_and_keeps_provenance(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)/'collection';root.mkdir();(root/'sources.json').write_text(json.dumps({'documents':[]}))
   source=Path(d)/'Practical Notes.txt';source.write_text('An original local note with enough words to search.')
   added=ingest(root,[source],publisher='Notebook',source_url='local notebook')
   self.assertEqual(len(added),1);self.assertEqual(ingest(root,[source]),[])
   entry=json.loads((root/'sources.json').read_text())['documents'][0]
   self.assertEqual(entry['publisher'],'Notebook');self.assertEqual(entry['source_url'],'local notebook')
   self.assertEqual(hashlib.sha256((root/entry['path']).read_bytes()).hexdigest(),entry['sha256'])
if __name__=='__main__':unittest.main()
