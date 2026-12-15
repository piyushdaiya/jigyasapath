"""Ensure LCOV covers every executable application source; no synthetic reports."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]

def check(root=ROOT):
    expected={p.relative_to(root).as_posix() for folder in ('apps/web/src','apps/worker','apps/web/public','web') for p in (root/folder).rglob('*') if p.is_file() and p.suffix in ('.ts','.tsx','.mjs','.js') and '.test.' not in p.name and not p.name.endswith('.d.ts')}
    report=root/'coverage-r3/lcov.info'
    seen=set()
    for record in report.read_text().split('end_of_record'):
        lines=record.strip().splitlines()
        names=[line[3:] for line in lines if line.startswith('SF:')]
        if not names:
            continue
        if len(names)!=1:raise ValueError('invalid LCOV record')
        path=Path(names[0]);path=path if path.is_absolute() else root/path
        relative=path.resolve().relative_to(root.resolve()).as_posix()
        if relative not in expected or relative in seen or not any(line.startswith('DA:') for line in lines):raise ValueError('missing or invalid source data: '+relative)
        seen.add(relative)
    if not expected or expected-seen:
        raise ValueError('Missing application coverage: '+', '.join(sorted(expected-seen)))
    summary=json.loads((root/'coverage-r3/coverage-summary.json').read_text())
    for metric in ('lines','branches','functions','statements'):
        value=summary['total'][metric]
        if not value['total'] or value['pct']<80:
            raise ValueError(f'coverage threshold failed: {metric} {value}')
    print('PASS_R3_APPLICATION_LCOV_INVENTORY',len(expected))

if __name__=='__main__':check()
