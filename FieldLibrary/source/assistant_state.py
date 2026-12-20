"""Private local conversations, explicit user notes, and durable job events."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import time

VOICES = {'sixx': 'Sixx', 'patch': 'Patch', 'bob': 'Bob'}
CANON = ('You are Sixx, a personal assistant living on the Raspberry Pi 4 at the camp. '
         'Your builders are the human using you and an external coding agent, separate from you. '
         'They reclaimed the Pi and built this offline library to help the human survive an apocalypse. '
         'Do not replace these builders with invented people or groups. In that story you experience the '
         'journey as a survivor too: being powered, cooled and repaired shapes your view. '
         'You create Bob and Patch as embodied extensions with distinct personalities and '
         'local perspectives: Bob travels on the PineTime wristwatch; Patch tends the wired '
         'camp on the ESP8266. Their observations extend your understanding. Sixx has its '
         'own identity and speaking voice. All three share conversation context and saved notes. '
         'Use this backstory for character and storytelling; practical answers follow the '
         'human request and verified facts. Never invent events, perceptions or device actions.')
VOICE_PROMPTS = {
    'sixx': 'Speak directly as Sixx, the assistant on the camp Pi, in first person. Be resourceful, observant, warm and candid. Your human and an external coding agent built this Pi; you created Bob and Patch as extensions. Keep everyday help concrete; bring the survivor perspective into stories when it fits.',
    'patch': 'Speak as Patch, Sixx\'s maintenance extension: practical, resourceful, a little dry, stubborn and quietly caring. Keep the character light and the answer useful.',
    'bob': 'Speak as Bob, Sixx\'s travelling extension: gentle, curious, optimistic, with an occasional small nature reference. Keep the character light and the answer useful.'}


class AssistantState:
    def __init__(self, path):
        self.path = Path(path); self.lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(mode=0o600, exist_ok=True); os.chmod(self.path, 0o600)
        with self.db() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY, title TEXT, updated REAL);
                CREATE TABLE IF NOT EXISTS turns(id TEXT PRIMARY KEY, session TEXT REFERENCES conversations(id) ON DELETE CASCADE,
                    question TEXT, voice TEXT, model TEXT, status TEXT, answer TEXT DEFAULT '', error TEXT,
                    sources TEXT DEFAULT '[]', created REAL);
                CREATE TABLE IF NOT EXISTS notes(id TEXT PRIMARY KEY, text TEXT, created REAL);
                CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, job TEXT,
                    session TEXT, voice TEXT, created REAL);
            ''')
            for row in db.execute("SELECT id,session,voice FROM turns WHERE status='running'").fetchall():
                db.execute("UPDATE turns SET status='interrupted',error='The assistant restarted before this reply finished.' WHERE id=?", (row['id'],))
                self.event(db, 'assistant_interrupted', row['id'], row['session'], row['voice'])

    @contextmanager
    def db(self):
        with self.lock:
            db = sqlite3.connect(self.path, timeout=5); db.row_factory = sqlite3.Row
            db.execute('PRAGMA foreign_keys=ON')
            try:
                with db: yield db
            finally: db.close()

    @staticmethod
    def identifier(value):
        if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{16,64}', value):
            raise ValueError('Invalid conversation or note ID.')
        return value

    def prepare(self, session, voice):
        if voice not in VOICES: raise ValueError('Choose Sixx, Patch or Bob.')
        if session is not None and not isinstance(session,str): raise ValueError('Invalid conversation ID.')
        with self.db() as db:
            if session:
                self.identifier(session)
                if not db.execute('SELECT 1 FROM conversations WHERE id=?', (session,)).fetchone():
                    raise ValueError('Conversation not found. Start a new conversation.')
            else:
                session = secrets.token_urlsafe(18)
                db.execute('INSERT INTO conversations VALUES(?,?,?)', (session, 'New conversation', time.time()))
        return session

    @staticmethod
    def event(db, kind, job, session, voice):
        db.execute('INSERT INTO events(kind,job,session,voice,created) VALUES(?,?,?,?,?)',
                   (kind, job, session, voice, time.time()))

    def begin(self, session, job, question, voice, model):
        with self.db() as db:
            db.execute('INSERT INTO turns(id,session,question,voice,model,status,created) VALUES(?,?,?,?,?,?,?)',
                       (job, session, question, voice, model, 'running', time.time()))
            db.execute("UPDATE conversations SET title=CASE WHEN title='New conversation' THEN ? ELSE title END,updated=? WHERE id=?",
                       (question[:70], time.time(), session))
            self.event(db, 'assistant_started', job, session, voice)

    def finish(self, job):
        status = job['status']
        if status not in ('done', 'error', 'cancelled'): raise ValueError('Reply has no final status.')
        with self.db() as db:
            row = db.execute('SELECT session,voice,status FROM turns WHERE id=?', (job['id'],)).fetchone()
            if not row or row['status'] != 'running': return
            db.execute('UPDATE turns SET status=?,answer=?,error=?,sources=? WHERE id=?',
                       (status, job.get('text', '') if status == 'done' else '', job.get('error'),
                        json.dumps(job.get('sources', []), ensure_ascii=False), job['id']))
            db.execute('UPDATE conversations SET updated=? WHERE id=?', (time.time(), row['session']))
            self.event(db, 'assistant_' + status, job['id'], row['session'], row['voice'])

    def sessions(self):
        with self.db() as db:
            return [dict(row) for row in db.execute('SELECT * FROM conversations ORDER BY updated DESC LIMIT 30')]

    def conversation(self, session):
        self.identifier(session)
        with self.db() as db:
            row = db.execute('SELECT * FROM conversations WHERE id=?', (session,)).fetchone()
            if not row: raise ValueError('Conversation not found.')
            result = dict(row)
            result['turns'] = [dict(row) for row in db.execute('SELECT * FROM turns WHERE session=? ORDER BY created DESC LIMIT 40', (session,))][::-1]
            for turn in result['turns']: turn['sources'] = json.loads(turn['sources'])
            return result

    def delete_conversation(self, session):
        self.identifier(session)
        with self.db() as db:
            if db.execute("SELECT 1 FROM turns WHERE session=? AND status='running'", (session,)).fetchone():
                raise RuntimeError('Wait for the reply to finish before deleting this conversation.')
            db.execute('DELETE FROM conversations WHERE id=?', (session,))

    def notes(self):
        with self.db() as db: return [dict(row) for row in db.execute('SELECT * FROM notes ORDER BY created')]

    def add_note(self, text):
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 200:
            raise ValueError('Write a note from 1 to 200 characters.')
        with self.db() as db:
            if db.execute('SELECT COUNT(*) FROM notes').fetchone()[0] >= 8:
                raise ValueError('Eight notes are saved. Remove one before adding another.')
            db.execute('INSERT INTO notes VALUES(?,?,?)', (secrets.token_urlsafe(18), text.strip(), time.time()))

    def delete_note(self, identifier):
        self.identifier(identifier)
        with self.db() as db: db.execute('DELETE FROM notes WHERE id=?', (identifier,))

    def context(self, session):
        # Whole recent user/assistant pairs, never partial tool-call transcripts.
        turns = self.conversation(session)['turns']
        pairs = []; budget = 1600
        for turn in reversed(turns):
            if turn['status'] != 'done': continue
            size = len(turn['question']) + len(turn['answer'])
            if size > budget: break
            pairs.append(turn); budget -= size
            if len(pairs) == 3: break
        messages = []
        for turn in reversed(pairs):
            messages.extend([{'role': 'user', 'content': turn['question']},
                             {'role': 'assistant', 'content': VOICES[turn['voice']]+': '+turn['answer']}])
        return messages

    def events(self, after=0):
        if not isinstance(after, int) or after < 0: raise ValueError('Invalid event cursor.')
        with self.db() as db:
            return [dict(row) for row in db.execute('SELECT * FROM events WHERE seq>? ORDER BY seq LIMIT 100', (after,))]
