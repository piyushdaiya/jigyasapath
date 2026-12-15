"""Validate the required public documentation inventory."""
from pathlib import Path

REQUIRED = {
    'README.md': '# JigyasaPath | जिज्ञासापथ',
    'ROADMAP.md': '# Roadmap',
    'ARCHITECTURE.md': '# Architecture',
    'CONTRIBUTING.md': '# Contributing',
    'SECURITY.md': '# Security',
    'docs/QUALITY_GATES.md': '# Quality gates',
    'docs/DESIGN.md': '# Design baseline',
    'docs/REUSE.md': '# Vaachak Study reuse',
}


def validate(root: Path) -> None:
    for name, heading in REQUIRED.items():
        path = root / name
        if not path.is_file() or path.is_symlink():
            raise ValueError(f'Missing or unsafe documentation: {name}')
        lines = path.read_text(encoding='utf-8').splitlines()
        if not lines or lines[0] != heading:
            raise ValueError(f'Unexpected heading: {name}')
        if any(line.startswith(('<<<<<<< ', '>>>>>>> ')) for line in lines):
            raise ValueError(f'Unresolved conflict marker: {name}')


if __name__ == '__main__':
    validate(Path(__file__).resolve().parents[2])
    print('PASS_DOCUMENTATION_INVENTORY')
