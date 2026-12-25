"""Point image links at an immutable revision, not a cached branch alias."""
from pathlib import Path
import re
import subprocess

revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
readme = Path('README.md')
text = readme.read_text()
base = 'https://cdn.jsdelivr.net/gh/Tianran-W/Tianran-W@'
for name in ('github', 'waka', 'snake', 'snake-dark'):
    path = '/assets/' + name + '.svg'
    pattern = re.escape(base) + r'(?:main|[a-f0-9]{40})' + re.escape(path) + r'(?:\?v=[a-f0-9]+)?'
    text, count = re.subn(pattern, base + revision + path, text)
    if not count:
        raise ValueError('Missing README image: ' + name)
readme.write_text(text)
