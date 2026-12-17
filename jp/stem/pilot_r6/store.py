"""Transactionally managed enrollment and language-specific accounts."""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time

from pilot_r5.store import (
    ALIAS, Store, SESSION_SECONDS, Rejected, alias_ok, checked_path, need,
    state_path, token_ok,
)

SCHEMA = """
CREATE TABLE meta (source_lock TEXT NOT NULL, version INTEGER NOT NULL, secret BLOB NOT NULL);
CREATE TABLE subject (id TEXT PRIMARY KEY, fixture TEXT UNIQUE NOT NULL);
CREATE TABLE account (
 alias TEXT PRIMARY KEY, subject TEXT UNIQUE NOT NULL REFERENCES subject(id),
 role TEXT NOT NULL CHECK(role IN ('student','teacher','admin')),
 language TEXT NOT NULL CHECK((role='student' AND language='both') OR
 (role='teacher' AND language IN ('mr','hi')) OR (role='admin' AND language='none')),
 status TEXT NOT NULL CHECK(status IN ('active','pending','declined','suspended','revoked')),
 entered INTEGER NOT NULL
);
CREATE UNIQUE INDEX designated ON account(language) WHERE role='teacher' AND status='active';
CREATE UNIQUE INDEX administrator ON account(role) WHERE role='admin';
CREATE TABLE admission (digest TEXT PRIMARY KEY, subject TEXT NOT NULL REFERENCES subject(id), expires INTEGER NOT NULL);
CREATE TABLE session (digest TEXT PRIMARY KEY, subject TEXT NOT NULL REFERENCES subject(id), expires INTEGER NOT NULL);
CREATE TABLE code (id TEXT PRIMARY KEY, digest TEXT UNIQUE NOT NULL, label TEXT NOT NULL,
 quota INTEGER NOT NULL CHECK(quota BETWEEN 1 AND 20), used INTEGER NOT NULL CHECK(used BETWEEN 0 AND quota),
 expires INTEGER NOT NULL, revoked INTEGER NOT NULL CHECK(revoked IN (0,1)));
CREATE TABLE assessment (
 alias TEXT PRIMARY KEY REFERENCES account(alias), revision INTEGER NOT NULL,
 draft TEXT, challenge_draft TEXT, frozen_base TEXT, challenge TEXT, final TEXT
);
CREATE TABLE audit (id INTEGER PRIMARY KEY, at INTEGER NOT NULL, event TEXT NOT NULL, actor TEXT NOT NULL, target TEXT NOT NULL);
"""
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,39}")
MAX_ACCOUNTS = 128
ADMISSION_SECONDS = 900


@dataclass(frozen=True)
class Principal:
    subject: str
    alias: str | None
    role: str | None
    language: str | None
    status: str | None

    @property
    def identity(self):
        return (self.alias, self.role, self.language) if self.status == 'active' else None


def initialize(state, source):
    state = state_path(state)
    state.mkdir(mode=0o700, exist_ok=False)
    path = state / 'pilot.sqlite3'
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    os.close(fd)
    with sqlite3.connect(path) as db:
        db.executescript(SCHEMA)
        db.execute('INSERT INTO meta VALUES (?,6,?)', (source, secrets.token_bytes(32)))
    checked_path(state)


class ManagedStore:
    """Separate database. R5 review scoring and revision transitions are reused."""
    def __init__(self, state, source, clock=time.time):
        self.state = state_path(state)
        self.source = source
        self.clock = clock
        with self.tx() as db:
            rows = db.execute('SELECT source_lock,version,secret FROM meta').fetchall()
            need(len(rows) == 1 and rows[0][:2] == (source, 6), 'state_candidate_mismatch')
            self.key = rows[0][2]

    tx = Store.tx
    now = Store.now
    _record = staticmethod(Store._record)
    teacher_record = Store.teacher_record
    change = Store.change

    def digest(self, purpose, raw):
        return hmac.new(self.key, (purpose + ':' + raw).encode('ascii'), hashlib.sha256).hexdigest()

    def audit(self, db, event, actor, target):
        db.execute('INSERT INTO audit(at,event,actor,target) VALUES (?,?,?,?)',
                   (self.now(), event, actor, target))

    def fixture_ticket(self, fixture, bootstrap=False):
        """Operator-only CLI; no browser route creates fixtures or grants admins."""
        need(alias_ok(fixture), 'fixture_invalid')
        raw = secrets.token_urlsafe(32)
        with self.tx() as db:
            row = db.execute('SELECT id FROM subject WHERE fixture=?', (fixture,)).fetchone()
            if row:
                need(not bootstrap, 'bootstrap_exists')
                subject = row[0]
            else:
                need(db.execute('SELECT count(*) FROM subject').fetchone()[0] < MAX_ACCOUNTS, 'account_limit')
                subject = secrets.token_hex(16)
                db.execute('INSERT INTO subject VALUES (?,?)', (subject, fixture))
            if bootstrap:
                db.execute('INSERT INTO account VALUES (?,?,?,?,?,?)',
                           ('pilot-admin', subject, 'admin', 'none', 'active', self.now()))
                self.audit(db, 'admin_bootstrap', 'operator', subject)
            db.execute('DELETE FROM admission WHERE subject=? OR expires<=?', (subject, self.now()))
            db.execute('INSERT INTO admission VALUES (?,?,?)',
                       (self.digest('admission', raw), subject, self.now()+ADMISSION_SECONDS))
        return raw

    def sign_in(self, raw, intended_role):
        need(token_ok(raw) and intended_role in ('student', 'teacher', 'admin'), 'admission_denied')
        session = secrets.token_urlsafe(32)
        with self.tx() as db:
            row = db.execute('SELECT subject FROM admission WHERE digest=? AND expires>?',
                             (self.digest('admission', raw), self.now())).fetchone()
            need(row is not None, 'admission_denied')
            subject = row[0]
            account = db.execute('SELECT role,status FROM account WHERE subject=?', (subject,)).fetchone()
            if account:
                need(account[0] == intended_role and account[1] != 'revoked', 'admission_denied')
            else:
                need(intended_role != 'admin', 'admission_denied')
            db.execute('DELETE FROM admission WHERE subject=?', (subject,))
            db.execute('DELETE FROM session WHERE subject=? OR expires<=?', (subject, self.now()))
            db.execute('INSERT INTO session VALUES (?,?,?)',
                       (self.digest('session', session), subject, self.now()+SESSION_SECONDS))
            self.audit(db, 'sign_in', subject, subject)
        return session

    def principal(self, raw):
        if not token_ok(raw):
            return None
        with self.tx() as db:
            row = db.execute('SELECT s.subject,a.alias,a.role,a.language,a.status FROM session s '
                             'LEFT JOIN account a ON a.subject=s.subject WHERE s.digest=? AND s.expires>?',
                             (self.digest('session', raw), self.now())).fetchone()
        return Principal(*row) if row else None

    def logout(self, raw):
        if token_ok(raw):
            with self.tx() as db:
                db.execute('DELETE FROM session WHERE digest=?', (self.digest('session', raw),))

    def actor(self, db, raw, role=None, unregistered=False):
        need(token_ok(raw), 'authentication_required')
        row = db.execute('SELECT s.subject,a.role,a.status FROM session s LEFT JOIN account a ON a.subject=s.subject '
                         'WHERE s.digest=? AND s.expires>?', (self.digest('session', raw), self.now())).fetchone()
        need(row is not None, 'authentication_required')
        if unregistered:
            need(row[1] is None, 'already_registered')
        else:
            need(row[1:] == (role, 'active'), 'role_denied')
        return row[0]

    def enroll(self, raw, alias, code):
        need(alias_ok(alias) and token_ok(code), 'enrollment_denied')
        with self.tx() as db:
            subject = self.actor(db, raw, unregistered=True)
            row = db.execute('SELECT id FROM code WHERE digest=? AND expires>? AND revoked=0 AND used<quota',
                             (self.digest('code', code), self.now())).fetchone()
            need(row is not None, 'enrollment_denied')
            db.execute('INSERT INTO account VALUES (?,?,?,?,?,?)',
                       (alias, subject, 'student', 'both', 'active', self.now()))
            db.execute('UPDATE code SET used=used+1 WHERE id=?', (row[0],))
            self.audit(db, 'student_enrolled', subject, subject)

    def apply(self, raw, alias, language, attested):
        need(alias_ok(alias) and language in ('mr','hi') and attested is True, 'application_denied')
        with self.tx() as db:
            subject = self.actor(db, raw, unregistered=True)
            db.execute('INSERT INTO account VALUES (?,?,?,?,?,?)',
                       (alias, subject, 'teacher', language, 'pending', self.now()))
            self.audit(db, 'teacher_applied', subject, subject)

    def new_code(self, raw, label, quota, days):
        need(isinstance(label,str) and LABEL.fullmatch(label) and type(quota) is int and quota in (1,5,10,20)
             and type(days) is int and days in (1,7), 'code_policy')
        code = secrets.token_urlsafe(32)
        with self.tx() as db:
            actor = self.actor(db, raw, 'admin')
            need(db.execute('SELECT count(*) FROM code').fetchone()[0] < 256, 'code_limit')
            code_id = secrets.token_hex(8)
            db.execute('INSERT INTO code VALUES (?,?,?,?,?,?,0)',
                       (code_id,self.digest('code',code),label,quota,0,self.now()+days*86400))
            self.audit(db,'code_created',actor,code_id)
        return code

    def revoke_code(self, raw, code_id):
        with self.tx() as db:
            actor = self.actor(db, raw, 'admin')
            need(db.execute('UPDATE code SET revoked=1 WHERE id=? AND revoked=0',(code_id,)).rowcount==1,'code_unavailable')
            self.audit(db,'code_revoked',actor,code_id)

    def decision(self, raw, alias, language, approve):
        need(alias_ok(alias) and language in ('mr','hi') and type(approve) is bool, 'decision_invalid')
        with self.tx() as db:
            actor = self.actor(db, raw, 'admin')
            row = db.execute('SELECT subject FROM account WHERE alias=? AND role=\'teacher\' AND status=\'pending\'', (alias,)).fetchone()
            need(row is not None, 'application_unavailable')
            if approve:
                db.execute("UPDATE account SET status='active',language=? WHERE alias=?", (language,alias))
                db.execute('INSERT INTO assessment(alias,revision) VALUES (?,0)', (alias,))
            else:
                db.execute("UPDATE account SET status='declined' WHERE alias=?", (alias,))
            self.audit(db,'teacher_approved' if approve else 'teacher_declined',actor,row[0])

    def lifecycle(self, raw, alias, action):
        transitions = {'suspend':('active','suspended'), 'restore':('suspended','active')}
        need(alias_ok(alias) and action in ('suspend','restore','revoke','reset'),'action_invalid')
        with self.tx() as db:
            actor = self.actor(db, raw, 'admin')
            row = db.execute("SELECT subject,status FROM account WHERE alias=? AND role IN ('student','teacher')",(alias,)).fetchone()
            need(row is not None and row[1] in ('active','suspended'),'account_unavailable')
            subject, status = row
            if action in transitions:
                old,new = transitions[action]
                need(status==old,'transition_denied')
                db.execute('UPDATE account SET status=? WHERE alias=?',(new,alias))
            elif action == 'revoke':
                db.execute("UPDATE account SET status='revoked' WHERE alias=?",(alias,))
            if action != 'restore':
                db.execute('DELETE FROM session WHERE subject=?',(subject,))
                db.execute('DELETE FROM admission WHERE subject=?',(subject,))
            self.audit(db,'account_'+action,actor,subject)

    def inventory(self, raw):
        with self.tx() as db:
            self.actor(db,raw,'admin')
            db.row_factory=sqlite3.Row
            accounts = [dict(r) for r in db.execute("SELECT alias,role,language,status,entered FROM account WHERE role!='admin' ORDER BY entered,alias")]
            codes = [dict(r) for r in db.execute('SELECT id,label,quota,used,expires,revoked FROM code ORDER BY expires,id')]
            events = [dict(r) for r in db.execute('SELECT event,at FROM audit ORDER BY id DESC LIMIT 8')]
        return {'accounts':accounts,'codes':codes,'events':events,'now':self.now()}

    @staticmethod
    def _assessment(db, alias, lang):
        row = db.execute("SELECT s.revision,s.draft,s.challenge_draft,s.frozen_base,s.challenge,s.final "
                         "FROM assessment s JOIN account a ON a.alias=s.alias "
                         "WHERE s.alias=? AND a.role='teacher' AND a.language=? AND a.status='active'",(alias,lang)).fetchone()
        need(row is not None,'role_denied')
        return row
