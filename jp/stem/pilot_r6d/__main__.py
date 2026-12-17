"""Mac preview only; existing operator-owned synthetic R6 state; no deployment."""
import argparse
import getpass
import sys
from pathlib import Path
import review
from .gateway import Gateway, GatewayHold
from .server import GenerativeServer


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state',type=Path,required=True)
    parser.add_argument('--gateway-host',help='Existing separately admitted Tailnet gateway name')
    args=parser.parse_args()
    gateway=None
    if args.gateway_host:
        if not sys.stdin.isatty():
            raise GatewayHold("interactive_terminal_required")
        gateway=Gateway(args.gateway_host,getpass.getpass('Dedicated JigyasaPath gateway credential (hidden): '))
        gateway.admit()
    with GenerativeServer(review.REPO/'.jp-evidence/stem/private-dist',args.state,gateway) as server:
        print(f'JP_R6D_LOCAL_URL=http://127.0.0.1:{server.server_port}/',flush=True)
        print('SYNTHETIC ONLY; gateway admission '+('verified' if gateway else 'disabled'),flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        print('JP_R6D_AGGREGATE=',server.tutor.counts,flush=True)


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,GatewayHold):
        raise SystemExit('HOLD_R6D_LOCAL_OR_GATEWAY_ADMISSION') from None
