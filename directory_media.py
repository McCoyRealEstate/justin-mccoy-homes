"""Serve the exact verified community monument as a cacheable directory image.
No remote fetches, no changes to inventory/hero media, and no replacement imagery.
"""
import base64
import hashlib
import io
from pathlib import Path

_TYPES = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/gif': 'gif'}

def directory_photo(root, source):
    if not isinstance(source, str) or not source.startswith('data:image/'):
        return source
    try:
        header, encoded = source.split(',', 1)
        mime = header.removeprefix('data:').removesuffix(';base64')
        if not header.endswith(';base64') or mime not in _TYPES:
            return source
        raw = base64.b64decode(encoded, validate=True)
        if not raw:
            return source
    except (ValueError, TypeError):
        return source
    ext = _TYPES[mime]
    # Pillow is available in production. Retain original bytes on unsupported,
    # animated, invalid or already smaller images; never substitute a photo.
    try:
        from PIL import Image, ImageOps
        with Image.open(io.BytesIO(raw)) as im:
            if getattr(im, 'n_frames', 1) == 1 and max(im.size) > 960:
                image = ImageOps.exif_transpose(im)
                image.thumbnail((960, 960), Image.Resampling.LANCZOS)
                if image.mode not in ('RGB', 'RGBA'):
                    image = image.convert('RGBA' if 'transparency' in image.info else 'RGB')
                out = io.BytesIO()
                image.save(out, 'WEBP', quality=85, method=4)
                candidate = out.getvalue()
                if len(candidate) < len(raw):
                    raw, ext = candidate, 'webp'
    except Exception:
        pass
    name = hashlib.sha256(raw).hexdigest() + '.' + ext
    path = Path(root) / 'assets' / 'directory-media' / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    return '/assets/directory-media/' + name
