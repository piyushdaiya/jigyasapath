"""Administrator CLI and private pilot server. No default user or password."""
import argparse
import json
import os
from pathlib import Path
import sqlite3

import review

from .server import PilotServer
from .store import initialize, Store, Rejected


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state',type=Path,required=True,help='private external state directory (not repository)')
    actions=parser.add_subparsers(dest='action',required=True)
    actions.add_parser('init')
    invite=actions.add_parser('invite')
    invite.add_argument('--alias',required=True)
    invite.add_argument('--role',choices=('student','teacher'),required=True)
    invite.add_argument('--language',choices=('both','mr','hi'),required=True)
    for name in ('reset','revoke'):
        sub=actions.add_parser(name)
        sub.add_argument('--alias',required=True)
    actions.add_parser('status')
    actions.add_parser('serve')
    # Pick a fresh kernel-assigned loopback port; no CLI host option.
    args=parser.parse_args()
    os.umask(0o077)
    source=review.verify_source()
    if args.action=='init':
        initialize(args.state,source)
        print('PASS_PILOT_PRIVATE_STATE_INITIALIZED')
        return
    store=Store(args.state,source)
    if args.action=='invite':
        raw=store.invite(args.alias,args.role,args.language)
        print('PRIVATE ONE-TIME INVITATION (expires in 24h; do not paste in chat or logs):')
        print(raw)
    elif args.action=='reset':
        raw=store.reset(args.alias)
        print('PRIVATE REPLACEMENT INVITATION (expires in 24h; old sessions revoked):')
        print(raw)
    elif args.action=='revoke':
        store.revoke(args.alias)
        print('PASS_PILOT_ACCOUNT_REVOKED')
    elif args.action=='status':
        print(json.dumps(store.summary(),ensure_ascii=False,indent=2))
    else:
        with PilotServer(review.REPO/'.jp-evidence/stem/private-dist',args.state) as server:
            print(f'JP_PROTECTED_PILOT_URL=http://127.0.0.1:{server.server_port}/',flush=True)
            print('Loopback synthetic POC only. Do not expose via tunnel or proxy. Ctrl+C stops the preview.',flush=True)
            try:server.serve_forever()
            except KeyboardInterrupt:print('JP_PROTECTED_PILOT_STOPPED')


if __name__=='__main__':
    try:main()
    except (ValueError,Rejected,OSError,sqlite3.Error):
        print('HOLD_PILOT_OPERATION_REFUSED (check state path, assignment, source binding or existing account)')
        raise SystemExit(1) from None
