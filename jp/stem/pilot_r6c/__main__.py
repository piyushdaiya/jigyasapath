"""Operator commands for a separately authorized protected origin; no deployment."""
import argparse
from email.message import Message
from getpass import getpass, GetPassWarning
import os
import sqlite3
import sys
import warnings

from pilot_r5.store import need

import review
from .access import AccessConfig, KeyCache, verify
from .server import HostedServer
from .store import HostedStore, initialize

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', required=True)
    parser.add_argument('--issuer', required=True)
    parser.add_argument('--audience', required=True)
    parser.add_argument('action', choices=('init','bootstrap','serve'))
    parser.add_argument('--dist', default=str(review.REPO/'.jp-evidence/stem/private-dist'))
    args = parser.parse_args()
    os.umask(0o077)
    config = AccessConfig(args.issuer,args.audience)
    source = review.verify_source()
    if args.action=='init':
        initialize(args.state,source,config)
    elif args.action=='bootstrap':
        need(sys.stdin.isatty(),'interactive_terminal_required')
        headers = Message()
        with warnings.catch_warnings():
            warnings.simplefilter('error',GetPassWarning)
            headers['Cf-Access-Jwt-Assertion'] = getpass('Verified administrator Access assertion (not saved): ')
        admission = verify(headers,config,KeyCache(config))
        HostedStore(args.state,source,config).bootstrap(admission)
        print('PASS_OPERATOR_BOOTSTRAP')
    else:
        with HostedServer(args.dist,args.state,config) as server:
            print('Private Unix origin ready. No tunnel or DNS changes performed.',flush=True)
            server.serve_forever()

if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,sqlite3.Error,KeyboardInterrupt,GetPassWarning):
        raise SystemExit('R6C origin stopped or refused; inspect configuration locally.') from None
