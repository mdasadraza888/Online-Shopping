from PIL import Image, ImageOps
from io import BytesIO
from pathlib import Path

def create_thumbnail(image_bytes: bytes, thumbnail_path: Path) -> None:
    with Image.open(BytesIO(image_bytes)) as image:

        image = ImageOps.exif_transpose(image=image)

        image.thumbnail(
            (400, 400), 
            Image.Resampling.LANCZOS
        )

        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGB")

        if thumbnail_path.suffix.lower() in (".jpg", ".jpeg"):
            image = image.convert("RGB")

        image.save(
            thumbnail_path,
            quality=85,
            optimize=True
        )

