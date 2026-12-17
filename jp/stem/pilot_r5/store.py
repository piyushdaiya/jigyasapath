"""Private SQLite identities and versioned educational review records."""
from contextlib import contextmanager
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import stat
import time

import review

ROLES = ('student', 'teacher')
LANGUAGES = ('mr', 'hi')
SESSION_SECONDS = 7200
INVITE_SECONDS = 86400
MAX_ACCOUNTS = 32
ALIAS = re.compile(r'[a-z][a-z0-9_-]{2,31}')
TOKEN = re.compile(r'[A-Za-z0-9_-]{43}')
SCHEMA = """
CREATE TABLE meta (source_lock TEXT NOT NULL);
CREATE TABLE account (
 alias TEXT PRIMARY KEY, role TEXT NOT NULL CHECK(role IN ('student','teacher')),
 language TEXT NOT NULL CHECK((role='student' AND language='both') OR (role='teacher' AND language IN ('mr','hi'))),
 active INTEGER NOT NULL CHECK(active IN (0,1)),
 invite_hash TEXT, invite_until INTEGER, salt BLOB, password_hash BLOB
);
CREATE UNIQUE INDEX teacher_language ON account(language) WHERE role='teacher' AND active=1;
CREATE TABLE session (
 token_hash TEXT PRIMARY KEY, alias TEXT NOT NULL REFERENCES account(alias),
 expires INTEGER NOT NULL
);
CREATE TABLE assessment (
 alias TEXT PRIMARY KEY REFERENCES account(alias), revision INTEGER NOT NULL,
 draft TEXT, challenge_draft TEXT, frozen_base TEXT, challenge TEXT, final TEXT
);
"""


class Rejected(ValueError):
    """Expected refusal; messages are fixed machine-readable codes."""


def need(ok, code):
    if not ok:
        raise Rejected(code)


def token_hash(value):
    return hashlib.sha256(value.encode('ascii')).hexdigest()


def password_bytes(value):
    return isinstance(value, str) and 12 <= len(value) <= 128 and all(ord(c)>=32 and not 0xD800<=ord(c)<=0xDFFF for c in value)


def password_hash(value, salt):
    # OWASP scrypt fallback: N=2**17, r=8, p=1; maxmem allows the KDF to complete.
    return hashlib.scrypt(value.encode('utf-8'),salt=salt,n=131072,r=8,p=1,maxmem=256*1024*1024,dklen=32)


def alias_ok(alias):
    return isinstance(alias,str) and ALIAS.fullmatch(alias) is not None


def token_ok(value):
    return isinstance(value,str) and TOKEN.fullmatch(value) is not None


def encode(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)


def decode(value):
    return json.loads(value) if value is not None else None


def state_path(state):
    state=Path(state).expanduser().absolute()
    need(state.resolve()==state and not state.is_relative_to(review.REPO),'state_must_be_external_private_directory')
    return state


def checked_path(state):
    state=state_path(state)
    directory=state.stat()
    need(stat.S_ISDIR(directory.st_mode) and directory.st_uid==os.getuid() and stat.S_IMODE(directory.st_mode)==0o700,'state_directory_permissions')
    path=state/'pilot.sqlite3'
    info=path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1 and stat.S_IMODE(info.st_mode)==0o600,'state_db_permissions')
    # SQLite creates its own rollback journal. Reject unexpected sidecar symlinks.
    for suffix in ('-journal','-wal','-shm'):
        need(not Path(str(path)+suffix).is_symlink(),'state_sidecar_symlink')
    return path


def initialize(state,source):
    state=state_path(state)
    state.mkdir(mode=0o700,exist_ok=False)
    path=state/'pilot.sqlite3'
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    os.close(fd)
    with sqlite3.connect(path) as db:
        db.executescript(SCHEMA)
        db.execute('INSERT INTO meta VALUES (?)',(source,))
    checked_path(state)


class Store:
    def __init__(self,state,source,clock=time.time):
        self.state=state_path(state)
        self.source=source
        self.clock=clock
        with self.tx() as db:
            need(db.execute('SELECT source_lock FROM meta').fetchall()==[(source,)] ,'state_candidate_mismatch')

    @contextmanager
    def tx(self):
        db=sqlite3.connect(checked_path(self.state),timeout=5,isolation_level=None)
        try:
            db.execute('PRAGMA foreign_keys=ON')
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def now(self):
        return int(self.clock())

    def invite(self,alias,role,language):
        need(alias_ok(alias) and (role,language) in [('student','both'),('teacher','mr'),('teacher','hi')],'account_assignment')
        raw=secrets.token_urlsafe(32)
        with self.tx() as db:
            need(db.execute('SELECT count(*) FROM account').fetchone()[0]<MAX_ACCOUNTS,'account_limit')
            try:
                db.execute('INSERT INTO account VALUES (?,?,?,1,?,?,NULL,NULL)',(alias,role,language,token_hash(raw),self.now()+INVITE_SECONDS))
                if role=='teacher':
                    db.execute('INSERT INTO assessment(alias,revision) VALUES (?,0)',(alias,))
            except sqlite3.IntegrityError:
                raise Rejected('alias_or_teacher_language_already_assigned') from None
        return raw

    def reset(self,alias):
        need(alias_ok(alias),'account_assignment')
        raw=secrets.token_urlsafe(32)
        with self.tx() as db:
            need(db.execute('UPDATE account SET salt=NULL,password_hash=NULL,invite_hash=?,invite_until=? WHERE alias=? AND active=1',(token_hash(raw),self.now()+INVITE_SECONDS,alias)).rowcount==1,'unknown_active_account')
            db.execute('DELETE FROM session WHERE alias=?',(alias,))
        return raw

    def revoke(self,alias):
        need(alias_ok(alias),'account_assignment')
        with self.tx() as db:
            need(db.execute('UPDATE account SET active=0,invite_hash=NULL,invite_until=NULL,salt=NULL,password_hash=NULL WHERE alias=? AND active=1',(alias,)).rowcount==1,'unknown_active_account')
            db.execute('DELETE FROM session WHERE alias=?',(alias,))

    def activate(self,role,alias,invite,password):
        need(role in ROLES and alias_ok(alias) and token_ok(invite) and password_bytes(password),'activation_failed')
        # Verify and consume the invitation atomically before giving access.
        with self.tx() as db:
            row=db.execute('SELECT invite_hash,invite_until FROM account WHERE alias=? AND role=? AND active=1',(alias,role)).fetchone()
            need(row is not None and row[0] is not None and row[1]>self.now() and hmac.compare_digest(row[0],token_hash(invite)),'activation_failed')
            salt=secrets.token_bytes(16)
            key=password_hash(password,salt)
            db.execute('UPDATE account SET salt=?,password_hash=?,invite_hash=NULL,invite_until=NULL WHERE alias=?',(salt,key,alias))
            db.execute('DELETE FROM session WHERE alias=?',(alias,))

    def login(self,role,alias,password):
        need(role in ROLES and alias_ok(alias) and password_bytes(password),'login_failed')
        with self.tx() as db:
            row=db.execute('SELECT salt,password_hash FROM account WHERE alias=? AND role=? AND active=1',(alias,role)).fetchone()
            # Unknown / unactivated accounts pay the same KDF cost.
            valid=row is not None and row[0] is not None and row[1] is not None
            calculated=password_hash(password,row[0] if valid else bytes(16))
            need(hmac.compare_digest(calculated,row[1] if valid else bytes(32)) and valid,'login_failed')
            raw=secrets.token_urlsafe(32)
            db.execute('DELETE FROM session WHERE expires<=? OR alias=?',(self.now(),alias))
            db.execute('INSERT INTO session VALUES (?,?,?)',(token_hash(raw),alias,self.now()+SESSION_SECONDS))
        return raw

    def session(self,raw):
        if not token_ok(raw):
            return None
        with self.tx() as db:
            row=db.execute('SELECT a.alias,a.role,a.language FROM session s JOIN account a ON a.alias=s.alias WHERE s.token_hash=? AND s.expires>? AND a.active=1 AND a.password_hash IS NOT NULL',(token_hash(raw),self.now())).fetchone()
        return tuple(row) if row else None

    def logout(self,raw):
        if token_ok(raw):
            with self.tx() as db:
                db.execute('DELETE FROM session WHERE token_hash=?',(token_hash(raw),))

    def teacher_record(self,identity):
        alias,role,lang=identity
        need(role=='teacher' and lang in LANGUAGES,'role_denied')
        with self.tx() as db:
            row=self._assessment(db,alias,lang)
        return self._record(row)

    @staticmethod
    def _assessment(db,alias,lang):
        row=db.execute('SELECT s.revision,s.draft,s.challenge_draft,s.frozen_base,s.challenge,s.final FROM assessment s JOIN account a ON a.alias=s.alias WHERE s.alias=? AND a.role=? AND a.language=? AND a.active=1 AND a.password_hash IS NOT NULL',(alias,'teacher',lang)).fetchone()
        need(row is not None,'role_denied')
        return row

    @staticmethod
    def _record(row):
        return dict(zip(('revision','draft','challenge_draft','frozen_base','challenge','final'),(row[0],*(decode(v) for v in row[1:]))))

    def change(self,identity,action,revision,data,challenge):
        alias,role,lang=identity
        need(role=='teacher' and lang in LANGUAGES,'role_denied')
        need(type(revision) is int and revision>=0,'revision_required')
        with self.tx() as db:
            record=self._record(self._assessment(db,alias,lang))
            need(revision==record['revision'],'stale_revision')
            need(record['final'] is None,'review_already_submitted')
            s=review.snapshot(lang,record['challenge'])
            need(isinstance(data,dict) and isinstance(data.get('reviewer'),dict) and data['reviewer'].get('alias')==alias,'review_identity_mismatch')
            score=review.score(s,data)
            if action=='save':
                if record['challenge'] is None:
                    validate_challenge_draft(lang,self.source,challenge)
                else:
                    need(challenge is None,'challenge_already_frozen')
                db.execute('UPDATE assessment SET revision=revision+1,draft=?,challenge_draft=? WHERE alias=?',(encode(data),encode(challenge) if challenge is not None else None,alias))
            elif action=='challenge':
                need(record['challenge'] is None,'challenge_already_frozen')
                need(score['missing']==0 and score['reviewer_attestations_present'],'base_review_incomplete')
                review.challenge_rows(lang,self.source,s['rows'],challenge)
                # Persist before computing or rendering ANY candidate challenge answers.
                db.execute('UPDATE assessment SET revision=revision+1,frozen_base=?,challenge=?,draft=NULL,challenge_draft=NULL WHERE alias=?',(encode(data),encode(challenge),alias))
            elif action=='submit':
                need(record['challenge'] is not None and challenge is None,'challenge_required')
                need(score['missing']==0 and score['reviewer_attestations_present'],'final_review_incomplete')
                db.execute('UPDATE assessment SET revision=revision+1,final=?,draft=NULL WHERE alias=?',(encode(data),alias))
            else:
                raise Rejected('action_denied')
        return {'revision':revision+1,'status':score['status']}

    def summary(self):
        with self.tx() as db:
            rows=db.execute('SELECT a.language,s.revision,s.draft,s.challenge_draft,s.frozen_base,s.challenge,s.final FROM assessment s JOIN account a ON a.alias=s.alias WHERE a.role=? AND a.active=1 ORDER BY a.language',('teacher',)).fetchall()
        result={l:{'status':'PENDING_TEACHER_ASSIGNMENT'} for l in LANGUAGES}
        for row in rows:
            lang=row[0];r=self._record(row[1:])
            if r['final'] is not None:
                result[lang]=review.score(review.snapshot(lang,r['challenge']),r['final'])
            elif r['draft'] is not None:
                result[lang]={'status':'PENDING_TEACHER_REVIEW','cases':len(review.snapshot(lang,r['challenge'])['rows']),'missing':review.score(review.snapshot(lang,r['challenge']),r['draft'])['missing']}
            else:
                result[lang]={'status':'PENDING_TEACHER_REVIEW','cases':116 if r['challenge'] is not None else 108}
        both=all(r['status']=='PASS_SUBMITTED_TEACHER_RUBRIC' for r in result.values())
        hold=any(r['status'].startswith('HOLD') for r in result.values())
        return {'source_lock':self.source,'mr':result['mr'],'hi':result['hi'],'rubric_status':'PASS_SELF_ATTESTED_RUBRIC' if both else 'HOLD_TEACHER_FINDINGS' if hold else 'PENDING_TEACHER_VALIDATION','formal_validation':'DEFERRED_POC','scope':'POC only; no teacher credential verification or Board certification.'}


def validate_challenge_draft(lang,source,data):
    expected=review.challenge_template(lang,source)
    need(isinstance(data,dict) and set(data)==set(expected) and all(data[k]==expected[k] for k in ('schema','language','candidate_manifest_sha256')) and data['attestation'] in ('',review.ATTESTATION),'challenge_draft_binding')
    need(isinstance(data['questions'],list) and len(data['questions'])==8,'challenge_draft_inventory')
    for row,shape in zip(data['questions'],expected['questions']):
        need(isinstance(row,dict) and set(row)==set(shape) and all(row[k]==shape[k] for k in ('language','topic','expected_route')) and review.safe(row['question'],1000,empty=True) and review.safe(row['reference'],2000,empty=True),'challenge_draft_shape')


def review_state(store,identity):
    alias,_,lang=identity
    record=store.teacher_record(identity)
    snapshot=review.snapshot(lang,record['challenge'])
    data=record['final'] or record['draft'] or review.template(snapshot)
    if record['final'] is None and record['draft'] is None and record['frozen_base'] is not None:
        base=record['frozen_base']
        data['reviewer']=base['reviewer']
        for key,rating in base['ratings'].items():
            need(data['ratings'][key]['answer_sha256']==rating['answer_sha256'],'frozen_base_changed')
            data['ratings'][key]=rating
    data['reviewer']['alias']=alias
    summary=review.score(snapshot,data)
    challenge=None if record['challenge'] is not None else record['challenge_draft'] or review.challenge_template(lang,store.source)
    return {'snapshot':snapshot,'review':data,'challenge':challenge,'pilot_revision':record['revision'],'pilot_submitted':record['final'] is not None,'pilot_status':summary['status']}
