from pathlib import Path
from xml.etree import ElementTree as ET

for name in ('snake.svg', 'snake-dark.svg'):
    root = ET.parse(Path('dist') / name).getroot()
    if root.tag != '{http://www.w3.org/2000/svg}svg' or len(root) < 2:
        raise ValueError('Invalid snake SVG')
