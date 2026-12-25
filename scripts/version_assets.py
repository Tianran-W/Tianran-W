"""Refresh GitHub's image proxy URL only when an SVG changes."""
from hashlib import sha256
from pathlib import Path
import re

readme = Path('README.md')
text = readme.read_text()
for name in ('github', 'waka', 'snake', 'snake-dark'):
    path = Path('assets', name + '.svg')
    version = sha256(path.read_bytes()).hexdigest()[:12]
    url = 'https://cdn.jsdelivr.net/gh/Tianran-W/Tianran-W@main/' + str(path)
    text = re.sub(re.escape(url) + r'(?:\?v=[a-f0-9]+)?', url + '?v=' + version, text)
readme.write_text(text)
