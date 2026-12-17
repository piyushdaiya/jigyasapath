"""Separate, source/config-bound identity state; no synthetic-ticket fallback."""
import hashlib
import os
import secrets
import sqlite3
import time

from pilot_r5.store import checked_path, need, state_path, token_ok
from pilot_r6.store import ManagedStore, MAX_ACCOUNTS, SCHEMA

VERSION = 7
SESSION_TTL = 1800


def binding(config):
    return hashlib.sha256((config.issuer+'\0'+config.audience).encode('ascii')).hexdigest()


def initialize(state, source, config):
    state = state_path(state)
    state.mkdir(mode=0o700, exist_ok=False)
    path = state/'pilot.sqlite3'
    fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600)
    os.close(fd)
    with sqlite3.connect(path) as db:
        db.executescript(SCHEMA)
        db.execute('CREATE TABLE provider (binding TEXT NOT NULL)')
        db.execute('INSERT INTO provider VALUES (?)',(binding(config),))
        db.execute('INSERT INTO meta VALUES (?,?,?)',(source,VERSION,secrets.token_bytes(32)))
    checked_path(state)


class HostedStore(ManagedStore):
    def __init__(self, state, source, config, clock=time.time):
        self.state, self.source, self.config, self.clock = state_path(state), source, config, clock
        with self.tx() as db:
            row = db.execute('SELECT source_lock,version,secret FROM meta').fetchall()
            need(len(row)==1 and row[0][:2]==(source,VERSION), 'state_candidate_mismatch')
            need(db.execute('SELECT binding FROM provider').fetchall()==[(binding(config),)],
                 'provider_binding_mismatch')
            self.key = row[0][2]

    def fixture_ticket(self, *args, **kwargs):
        need(False, 'synthetic_identity_disabled')

    def sign_in(self, *args, **kwargs):
        need(False, 'synthetic_identity_disabled')

    def provider_key(self, admission):
        return self.digest('access-subject', self.config.issuer+'\0'+admission.subject)

    def _subject(self, db, admission):
        need(admission.expires>self.now(), 'access_denied')
        key = self.provider_key(admission)
        row = db.execute('SELECT id FROM subject WHERE fixture=?',(key,)).fetchone()
        if row:
            return row[0]
        need(db.execute('SELECT count(*) FROM subject').fetchone()[0]<MAX_ACCOUNTS,'account_limit')
        subject = secrets.token_hex(16)
        db.execute('INSERT INTO subject VALUES (?,?)',(subject,key))
        return subject

    def bootstrap(self, admission):
        with self.tx() as db:
            need(not db.execute("SELECT 1 FROM account WHERE role='admin'").fetchone(),
                 'bootstrap_exists')
            subject = self._subject(db,admission)
            need(not db.execute('SELECT 1 FROM account WHERE subject=?',(subject,)).fetchone(),
                 'account_exists')
            db.execute('INSERT INTO account VALUES (?,?,?,?,?,?)',
                       ('pilot-admin',subject,'admin','none','active',self.now()))
            self.audit(db,'admin_bootstrap','operator',subject)

    def start(self, admission):
        raw = secrets.token_urlsafe(32)
        with self.tx() as db:
            subject = self._subject(db, admission)
            account = db.execute('SELECT status FROM account WHERE subject=?',(subject,)).fetchone()
            need(not account or account[0]!='revoked','access_denied')
            db.execute('DELETE FROM session WHERE subject=? OR expires<=?',(subject,self.now()))
            expires = min(self.now()+SESSION_TTL,admission.expires)
            db.execute('INSERT INTO session VALUES (?,?,?)',(self.digest('session',raw),subject,expires))
            self.audit(db,'sign_in',subject,subject)
        return raw,max(0,expires-self.now())

    def bound_cookie(self, raw, admission):
        if not token_ok(raw) or admission.expires<=self.now():
            return None
        with self.tx() as db:
            row = db.execute('SELECT 1 FROM session s JOIN subject u ON u.id=s.subject '
                             'WHERE s.digest=? AND s.expires>? AND u.fixture=?',
                             (self.digest('session',raw),self.now(),self.provider_key(admission))).fetchone()
        return raw if row else None
