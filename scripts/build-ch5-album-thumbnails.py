"""학생 사진첩의 목록용 WebP를 만든다. 원본 사진은 비율과 해상도를 유지한다."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageOps


def main():
    root = Path(__file__).resolve().parents[1]
    backend = root / 'server'
    catalog = json.loads((backend / 'ch5_album.json').read_text(encoding='utf-8'))
    output = root / 'chapter05' / 'images' / 'album'
    output.mkdir(parents=True, exist_ok=True)
    for photos in catalog.values():
        for photo in photos:
            source = backend / photo['file']
            stem = hashlib.md5(source.read_bytes()).hexdigest()
            with Image.open(source) as im:
                preview = ImageOps.fit(ImageOps.exif_transpose(im), (360, 240), Image.Resampling.LANCZOS)
                preview.convert('RGB').save(output / (stem + '.webp'), quality=78, method=6)


if __name__ == '__main__':
    main()
