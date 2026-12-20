"""Durable shared identity/context and truthful job completion events."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from assistant_state import AssistantState
import deck_agent
import deck_tools


class SharedStateTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.path=Path(self.folder.name)/'assistant.sqlite3'
        self.store=AssistantState(self.path)
    def tearDown(self):self.folder.cleanup()
    def turn(self,session,key,voice,text,status='done'):
        self.store.begin(session,key,'Remember the name of the camp.',voice,'balanced')
        self.store.finish({'id':key,'status':status,'text':text,'sources':[]})

    def test_context_and_explicit_notes_survive_restart_and_voice_switch(self):
        session=self.store.prepare(None,'patch');self.store.add_note('Camp name: Acorn.')
        self.turn(session,'turn-one','patch','Our camp is Acorn.')
        reopened=AssistantState(self.path)
        self.assertEqual(reopened.prepare(session,'bob'),session)
        self.assertIn('Acorn',reopened.context(session)[1]['content'])
        reopened.begin(session,'bob-reply','Name our camp.','bob','balanced')
        reopened.finish({'id':'bob-reply','status':'done','text':'Acorn is our camp.','sources':[]})
        self.assertEqual(reopened.prepare(session,'sixx'),session)
        self.assertTrue(any('Bob:' in message['content'] for message in reopened.context(session)))
        reopened.begin(session,'sixx-reply','Who named it?','sixx','balanced')
        reopened.finish({'id':'sixx-reply','status':'done','text':'Our human named it.','sources':[]})
        self.assertEqual(reopened.conversation(session)['turns'][-1]['voice'],'sixx')
        self.assertEqual(reopened.notes()[0]['text'],'Camp name: Acorn.')
        self.assertEqual(self.path.stat().st_mode&0o777,0o600)

    def test_cancel_and_error_never_emit_done_or_enter_answer_context(self):
        session=self.store.prepare(None,'bob')
        self.turn(session,'cancelled-job','bob','Should not be remembered','cancelled')
        self.turn(session,'failed-job','bob','Invented result','error')
        self.assertEqual(self.store.context(session),[])
        events=[event['kind'] for event in self.store.events()]
        self.assertNotIn('assistant_done',events)
        self.assertIn('assistant_cancelled',events);self.assertIn('assistant_error',events)

    def test_restart_marks_unfinished_job_interrupted(self):
        session=self.store.prepare(None,'patch')
        self.store.begin(session,'unfinished','A request','patch','balanced')
        reopened=AssistantState(self.path)
        self.assertEqual(reopened.conversation(session)['turns'][0]['status'],'interrupted')
        self.assertEqual(reopened.events()[-1]['kind'],'assistant_interrupted')
        self.assertEqual(reopened.context(session),[])

    def test_delete_is_blocked_during_work_and_removes_turns_after_completion(self):
        session=self.store.prepare(None,'patch')
        self.store.begin(session,'job','Question','patch','balanced')
        with self.assertRaises(RuntimeError):self.store.delete_conversation(session)
        self.store.finish({'id':'job','status':'done','text':'Answer','sources':[]})
        self.store.delete_conversation(session)
        self.assertEqual(self.store.sessions(),[])
        with self.assertRaises(ValueError):self.store.conversation(session)

    def test_note_deletion_and_limits_are_enforced(self):
        for i in range(8):self.store.add_note('Note '+str(i))
        with self.assertRaises(ValueError):self.store.add_note('Too many notes')
        self.store.delete_note(self.store.notes()[0]['id'])
        self.assertEqual(len(self.store.notes()),7)
        with self.assertRaises(ValueError):self.store.add_note('x'*201)

    def test_model_receives_shared_context_and_chosen_voice_with_real_tools(self):
        request_bodies=[]
        def respond(request,**kwargs):
            request_bodies.append(json.loads(request.data))
            return io.BytesIO(json.dumps({'choices':[{'message':{'content':'The camp is Acorn.'},'finish_reason':'stop'}]}).encode())
        session=self.store.prepare(None,'patch');self.turn(session,'one','patch','Our camp is Acorn.')
        self.store.add_note('Keep answers short.')
        job={'voice':'bob','_history':self.store.context(session),'_notes':[n['text'] for n in self.store.notes()]}
        with patch('deck_agent.urlopen',side_effect=respond):
            deck_agent.run('What is the camp called?',deck_tools.Toolset(None),job,lambda:False)
        body=request_bodies[0]
        self.assertIn('Speak as Bob',body['messages'][0]['content'])
        self.assertIn('embodied extensions',body['messages'][0]['content'])
        self.assertTrue(any('Acorn' in m['content'] for m in body['messages'][:-1]))
        self.assertTrue(any('Keep answers short' in m['content'] for m in body['messages']))
        self.assertEqual(body['tools'],deck_tools.TOOLS)


if __name__=='__main__':unittest.main()
