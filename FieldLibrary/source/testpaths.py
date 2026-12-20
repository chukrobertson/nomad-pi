"""Locate Nomad card data for regression tests.

The source repository holds code only; documents, indexes, and fixtures stay
on the Nomad SD card (mounted at /srv/nomad on this Pi by default). Override
with NOMAD_DATA, NOMAD_SOURCE, NOMAD_COLLECTION, NOMAD_FIXTURE, or NOMAD_INDEX.
"""
import os
from pathlib import Path

DATA_ROOT = Path(os.environ.get('NOMAD_DATA', '/srv/nomad/Nomad'))
SOURCE = Path(os.environ.get('NOMAD_SOURCE', DATA_ROOT / 'FieldLibrary' / 'source'))
COLLECTION = Path(os.environ.get('NOMAD_COLLECTION', SOURCE / 'collection'))
FIXTURE = Path(os.environ.get('NOMAD_FIXTURE', SOURCE / 'fixtures' / 'original.sqlite'))
INDEX = Path(os.environ.get('NOMAD_INDEX', SOURCE / 'index.sqlite'))
