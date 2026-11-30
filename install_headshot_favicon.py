from pathlib import Path
import re
import sys
import hashlib
from PIL import Image, ImageOps

def install(root):
    root = Path(root)
    source = root / 'assets/justin-mccoy-headshot.webp'
    version = hashlib.sha256(source.read_bytes()).hexdigest()[:12]
    with Image.open(source) as original:
        portrait = ImageOps.pad(original.convert('RGBA'), (192, 192), method=Image.Resampling.LANCZOS, color=(255,255,255,255))
        portrait.save(root/'favicon.png')
        portrait.save(root/'favicon.ico', sizes=[(16,16),(32,32),(48,48)])
        portrait.resize((180,180), Image.Resampling.LANCZOS).save(root/'apple-touch-icon.png')
    tags = f'<link rel="icon" type="image/png" sizes="192x192" href="/favicon.png?v={version}"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png?v={version}">'
    count = 0
    for page in root.rglob('*.html'):
        html = page.read_text(encoding='utf-8')
        if not re.search(r'</head\s*>',html,re.I):
            continue
        def remove_icon(match):
            tag = match.group()
            rel = re.search(r'\brel\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))',tag,re.I)
            if rel and set(next(x for x in rel.groups() if x is not None).lower().split()) & {'icon','apple-touch-icon','apple-touch-icon-precomposed','mask-icon'}:
                return ''
            return tag
        html = re.sub(r'<link\b[^>]*>',remove_icon,html,flags=re.I)
        html = re.sub(r'</head\s*>',lambda m:tags+m.group(),html,count=1,flags=re.I)
        page.write_text(html,encoding='utf-8')
        count += 1
    print('Headshot favicon installed on',count,'pages')
    return count

if __name__ == '__main__':
    install(sys.argv[1])
