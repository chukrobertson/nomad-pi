#!/usr/bin/env python3
"""Touchscreen file picker and terminal progress for importing local references."""
import os
import fcntl
from pathlib import Path
import subprocess
import sys

APP = Path('/home/mobian/offline-library')
COLLECTION = Path('/home/mobian/knowledgebase/survival-reference')


def run(files):
    guard=(APP/'import-job.lock').open('w')
    try:fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        print('Another import is already running.');input('Press Enter to close.');return
    lock = APP/'import-progress.log'
    try:
        command = ['/usr/bin/python3', str(APP/'import_documents.py'),
                   '--collection', str(COLLECTION), '--database', str(APP/'index.sqlite'), *files]
        with lock.open('a') as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
            print('Documents imported. Updating semantic search; you can use keyword search now.',flush=True)
            subprocess.run([str(APP/'embedding-python'),str(APP/'semantic.py'),'build',
                            '--database',str(APP/'index.sqlite'),'--index',str(APP/'index.embeddings.npz')],
                           check=True,stdout=log,stderr=log)
        print('Import complete. Reopen Field Library to search your new documents.')
    except subprocess.CalledProcessError:
        print('Import needs attention. Details are in '+str(lock))
    input('Press Enter to close.')


if __name__ == '__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--run':run(sys.argv[2:]);raise SystemExit
    selected = subprocess.run(['zenity','--file-selection','--multiple','--separator=\n',
                               '--title=Add PDFs or text to Field Library',
                               '--file-filter=Documents | *.pdf *.PDF *.txt *.TXT'],capture_output=True,text=True)
    if selected.returncode:raise SystemExit
    files = selected.stdout.rstrip('\n').split('\n')
    if not files:raise SystemExit
    subprocess.Popen(['kgx','--','/usr/bin/python3',str(APP/'phone-import.py'),'--run',*files])
