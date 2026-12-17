"""Private student preview, only on 127.0.0.1; teacher HTML remains offline."""
from pathlib import Path
import review
from tutor.server import Server

if __name__=='__main__':
    review.verify_source()
    dist=Path(review.REPO)/'.jp-evidence/stem/private-dist'
    with Server(dist) as server:
        print(f'JP_LOCAL_URL=http://127.0.0.1:{server.server_port}/#/ask',flush=True)
        print('Private student preview only; Ctrl+C stops it.',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:print('JP_PREVIEW_STOPPED',flush=True)
