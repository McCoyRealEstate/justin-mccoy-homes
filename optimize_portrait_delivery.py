"""Generate a small display-only portrait, preserving the original and its metadata URLs."""
from pathlib import Path
import sys
from PIL import Image
from bs4 import BeautifulSoup

def optimize(root):
    root=Path(root)
    source=root/'assets/justin-mccoy-headshot.webp'
    target=root/'assets/justin-mccoy-headshot-320.webp'
    with Image.open(source) as original:
        image=original.copy()
        image.thumbnail((320,320),Image.Resampling.LANCZOS)
        image.save(target,'WEBP',quality=88,method=6)
        width,height=image.size
    if target.stat().st_size>=source.stat().st_size:
        target.unlink()
        print('Portrait already optimized; retaining original')
        return
    count=0
    for page in root.rglob('*.html'):
        if page.name=='inventory-source.html': continue
        html=page.read_text(encoding='utf-8')
        # Only change actual portrait tags, never structured data or social previews.
        import re
        def replace(match):
            nonlocal count
            tag=match.group(0)
            # Shared advisor portraits use explicit 108x108 display dimensions.
            # Keep full-size profile and metadata images intact.
            legacy=re.search(r'\bclass=["\'][^"\']*\badvisor-portrait\b',tag)
            small=re.search(r'\bwidth=["\']108["\']',tag) and re.search(r'\bheight=["\']108["\']',tag)
            if not (legacy or small):
                return tag
            if not re.search(r'\bsrc=["\']/assets/justin-mccoy-headshot\.webp["\']',tag):
                return tag
            count+=1
            tag=tag.replace('/assets/justin-mccoy-headshot.webp','/assets/justin-mccoy-headshot-320.webp')
            if not re.search(r'\bdecoding=',tag):
                tag=tag[:-1]+' decoding="async">'
            return tag
        updated=re.sub(r'<img\b[^>]*>',replace,html,flags=re.I)
        if updated!=html: page.write_text(updated,encoding='utf-8')
    print(f'Portrait delivery: {count} tags; {source.stat().st_size} -> {target.stat().st_size} bytes; {width}x{height}')
    assert count>0

if __name__=='__main__':
    optimize(sys.argv[1])
