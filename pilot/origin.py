"""Loopback synthetic admission service; deliberately contains no gateway client."""
import argparse
import hashlib
import hmac
from html import escape
import json
import os
import re
import sqlite3
import stat
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from contextlib import closing

MAX_BODY = 8192
PATH = '/p21/tutor'
STATE_DIR = Path('/var/lib/jp-p21-origin')
KEY_FILE = Path('/etc/jp-p21-origin/origin.key')
PORT = 18767
HEX32 = re.compile(r'[a-f0-9]{32}\Z')
HEX64 = re.compile(r'[a-f0-9]{64}\Z')
FIELDS = {'v', 'mode', 'user', 'id', 'time', 'language', 'topic', 'question', 'max_tokens'}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result


def verify(raw, signature, key, now):
    if not 0 < len(raw) <= MAX_BODY or not isinstance(signature, str) or not HEX64.fullmatch(signature):
        return None
    expected = hmac.new(key.encode('ascii'), b'jp-p21\nPOST\n/p21/tutor\n' + raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        return None
    try:
        d = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
        if (not isinstance(d, dict) or set(d) != FIELDS or type(d['v']) is not int or d['v'] != 1
                or d['mode'] != 'synthetic-only' or not HEX64.fullmatch(d['user']) or not HEX32.fullmatch(d['id'])
                or type(d['time']) is not int or abs(now - d['time']) > 30
                or d['language'] not in ('mr', 'hi') or d['topic'] not in ('motion', 'linear')
                or not isinstance(d['question'], str) or not d['question'].strip() or len(d['question'].encode('utf-8')) > 4000
                or type(d['max_tokens']) is not int or d['max_tokens'] != 1024):
            return None
        return d
    except (ValueError, TypeError, UnicodeError, RecursionError):
        return None


class Ledger:
    def __init__(self, path):
        self.path = Path(path)
        with closing(self.connection()) as db:
            db.executescript('CREATE TABLE IF NOT EXISTS requests (user TEXT NOT NULL, id TEXT NOT NULL, ts INTEGER NOT NULL, PRIMARY KEY(user,id)); CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK(id=1), last INTEGER NOT NULL, busy TEXT); INSERT OR IGNORE INTO meta VALUES (1,0,NULL);')

    def connection(self):
        return sqlite3.connect(self.path, timeout=1)

    def admit(self, d, now):
        db = self.connection()
        try:
            db.execute('BEGIN IMMEDIATE')
            last, busy = db.execute('SELECT last,busy FROM meta WHERE id=1').fetchone()
            if busy is not None or now < last:
                return 503
            start = now // 86400 * 86400
            db.execute('DELETE FROM requests WHERE ts < ? AND ts <= ?', (start, now - 60))
            rows = db.execute('SELECT user,id,ts FROM requests').fetchall()
            user = d['user']
            if any(u == user and i == d['id'] for u, i, _ in rows):
                return 409
            today = [u for u, _, ts in rows if ts >= start]
            if (len(today) >= 100 or today.count(user) >= 30
                    or sum(u == user and ts > now - 60 for u, _, ts in rows) >= 3
                    or (user not in today and len(set(today)) >= 5)):
                return 429
            db.execute('INSERT INTO requests VALUES (?,?,?)', (user, d['id'], now))
            db.execute('UPDATE meta SET last=?,busy=? WHERE id=1', (now, d['id']))
            db.commit()
            return 200
        finally:
            db.close()

    def finish(self, request_id):
        with closing(self.connection()) as db, db:
            result = db.execute('UPDATE meta SET busy=NULL WHERE id=1 AND busy=?', (request_id,))
            if result.rowcount != 1:
                raise RuntimeError('ledger ownership')


def admit(raw, signature, key, ledger, now):
    d = verify(raw, signature, key, now)
    if d is None:
        return 403, {'error': 'request_not_admitted'}
    try:
        status = ledger.admit(d, now)
        if status != 200:
            return status, {'error': 'request_not_admitted'}
        answer = 'सुरक्षा तपासणी यशस्वी. प्रत्यक्ष AI जोडलेले नाही.' if d['language'] == 'mr' else 'सुरक्षा जाँच सफल। वास्तविक AI जुड़ा नहीं है।'
        ledger.finish(d['id'])
        return 200, {'mode': 'synthetic-only', 'id': d['id'], 'answer': answer}
    except (sqlite3.Error, RuntimeError, OSError):
        return 503, {'error': 'request_not_admitted'}


class Handler(BaseHTTPRequestHandler):
    timeout = 4

    def log_message(self, *_args):
        pass

    def handle_expect_100(self):
        self.reply(417, {'error': 'request_not_admitted'})
        return False

    def reply(self, status, body):
        # Only the fixed response schema may reach the wire. Escape the string
        # values as defense in depth; valid IDs and synthetic answers are unchanged.
        safe = {'mode': 'synthetic-only', 'id': escape(body['id']),
                'answer': escape(body['answer'])} if status == 200 else {'error': 'request_not_admitted'}
        raw = json.dumps(safe, ensure_ascii=True).encode('ascii')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; frame-ancestors 'none'")
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(raw)
        self.close_connection = True

    def do_POST(self):
        if (self.client_address[0] != '127.0.0.1' or self.path != PATH
                or self.headers.get_all('Host', []) != [self.server.expected_host]
                or self.headers.get_all('Content-Type', []) != ['application/json']
                or len(self.headers.get_all('X-JP-Signature', [])) != 1
                or self.headers.get_all('Transfer-Encoding', []) or self.headers.get_all('Content-Encoding', [])
                or self.headers.get_all('Origin', [])):
            return self.reply(403, {'error': 'request_not_admitted'})
        lengths = self.headers.get_all('Content-Length', [])
        if len(lengths) != 1 or not re.fullmatch(r'[0-9]{1,4}', lengths[0]) or not 0 < int(lengths[0]) <= MAX_BODY:
            return self.reply(400, {'error': 'request_not_admitted'})
        raw = self.rfile.read(int(lengths[0]))
        if len(raw) != int(lengths[0]):
            return self.reply(400, {'error': 'request_not_admitted'})
        status, result = admit(raw, self.headers['X-JP-Signature'], self.server.key, self.server.ledger, int(time.time()))
        return self.reply(status, result)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 2
    allow_reuse_address = False

    def __init__(self, port, key, ledger):
        if not HEX64.fullmatch(key):
            raise ValueError('key format')
        self.key, self.ledger = key, ledger
        self.expected_host = 'origin.jigyasapath.org'
        self.slots = threading.BoundedSemaphore(4)
        super().__init__(('127.0.0.1', port), Handler)

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            request.settimeout(4)
            super().process_request_thread(request, address)
        finally:
            self.slots.release()

    def handle_error(self, *_args):
        pass


def open_state(state, key_file):
    """Reject links, permissive modes and unexpected state files before opening."""
    for path, expected in ((state, 0o700), (key_file, 0o600)):
        info = path.lstat()
        if path.resolve(strict=True) != path.absolute() or info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != expected:
            raise ValueError('unsafe state or credential metadata')
    if not state.is_dir() or not key_file.is_file() or key_file.stat().st_nlink != 1 or key_file.stat().st_size > 65:
        raise ValueError('unsafe state or credential file')
    db = state / 'quota.sqlite'
    if db.exists() or db.is_symlink():
        info = db.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600:
            raise ValueError('unsafe ledger')
    key = key_file.read_text(encoding='ascii').strip()
    if not HEX64.fullmatch(key):
        raise ValueError('key format')
    return key, Ledger(db)


def main():
    p = argparse.ArgumentParser()
    # The service has no operator- or request-supplied filesystem or port arguments.
    p.parse_args()
    os.umask(0o077)
    if os.geteuid() == 0:
        raise SystemExit('refuse privileged process')
    key, ledger = open_state(STATE_DIR, KEY_FILE)
    with Server(PORT, key, ledger) as server:
        print('JP_P21_LOOPBACK_SYNTHETIC_READY', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
