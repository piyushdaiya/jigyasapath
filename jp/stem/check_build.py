"""Private/public build isolation and local-server allowlist checks."""
import argparse
from pathlib import Path
from urllib.request import build_opener,ProxyHandler
from urllib.error import HTTPError
import threading
from tutor.server import Server, smoke

MARKERS=(b'/api/jp-poc/tutor',b'/api/jp-poc/examples',b'jp-r32-r2-language-review',b'jp-r32-r2-language-challenge',b'INDEPENDENT_TEACHER_AUTHORED_BEFORE_ANSWER_EXPOSURE',b'SYNTHETIC_UI_FIXTURE',b'TEACHER_REVIEW_PENDING')
FORBIDDEN=('review.html','review-data.json','review-template.json','teacher-challenge-template.json','source-lock.json','question-bank.json','reference-answers.json','novel-bank.json')

def check(public,private):
    for root,is_private in ((public,False),(private,True)):
        if not (root/'index.html').is_file():
            raise ValueError('build_missing')
        private_api=False
        for f in root.rglob('*'):
            if f.is_symlink():
                raise ValueError('build_symlink')
            if not f.is_file():continue
            if f.name.lower() in FORBIDDEN or f.name.startswith('teacher-'):
                raise ValueError('review_asset_leak')
            if f.suffix not in ('.js','.mjs','.html','.json','.css','.map','.webmanifest'):
                continue
            body=f.read_bytes()
            if any(marker in body for marker in MARKERS[2:]):
                raise ValueError('teacher_data_leak')
            if any(marker in body for marker in MARKERS[:2]):
                if not is_private:
                    raise ValueError('private_api_public_leak')
                private_api=True
        if is_private and not private_api:
            raise ValueError('private_student_entry_missing')
    with Server(private) as server:
        th=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.02});th.start()
        try:
            url=f'http://127.0.0.1:{server.server_port}'
            smoke(url)
            opener=build_opener(ProxyHandler({}))
            for path in ('/teacher/login','/teacher-mr.html','/teacher-hi.html','/review.html','/review-data.json','/api/teacher','/sw.js','/offline-manifest.js'):
                try:
                    with opener.open(url+path,timeout=5):pass
                except HTTPError as exc:
                    if exc.code==404:continue
                    raise
                raise ValueError('private_review_or_worker_route_served')
        finally:
            server.shutdown();th.join()
    print('PASS_R32_R2_PUBLIC_PRIVATE_BUILD_AND_ROUTE_ISOLATION')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('public',type=Path);p.add_argument('private',type=Path);a=p.parse_args();check(a.public,a.private)
