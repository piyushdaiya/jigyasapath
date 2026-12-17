"""Local synthetic identity operator. Never expose the server through a proxy."""
import argparse
import os
from pathlib import Path
import sqlite3

import review
from pilot_r5.store import Rejected
from .server import ManagedServer
from .store import ManagedStore, initialize


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state',type=Path,required=True)
    sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('init')
    for action in ('bootstrap-admin','ticket'):
        s=sub.add_parser(action)
        s.add_argument('--fixture',required=True)
    sub.add_parser('serve')
    args=parser.parse_args()
    os.umask(0o077)
    source=review.verify_source()
    if args.action=='init':
        initialize(args.state,source)
        print('PASS_R6_ISOLATED_SYNTHETIC_STATE')
        return
    if args.action in ('bootstrap-admin','ticket'):
        store=ManagedStore(args.state,source)
        ticket=store.fixture_ticket(args.fixture,args.action=='bootstrap-admin')
        print('PRIVATE one-time synthetic identity ticket (15 minutes; do not paste in chat):')
        print(ticket)
        return
    with ManagedServer(review.REPO/'.jp-evidence/stem/private-dist',args.state) as server:
        print(f'JP_R6_LOCAL_URL=http://127.0.0.1:{server.server_port}/',flush=True)
        print('Loopback synthetic POC only. No proxy/tunnel. Ctrl+C stops.',flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print('JP_R6_PREVIEW_STOPPED')


if __name__=='__main__':
    try:
        main()
    except (ValueError,Rejected,OSError,sqlite3.Error):
        print('HOLD_R6_OPERATION_REFUSED')
        raise SystemExit(1) from None
