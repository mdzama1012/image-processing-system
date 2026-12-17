import os
import hashlib

from io import BytesIO
from urllib.parse import unquote_plus

import boto3
from PIL import Image, ImageOps

client = boto3.client("s3")
process_bucket = os.environ.get("DESTINATION_BUCKET")

THUMBNAIL_SIZES = (150, 300, 600)


def generate_webp(data: bytes) -> bytes:
    with Image.open(BytesIO(data)) as img:
        out = BytesIO()
        img.save(out, format="WEBP", quality=75, method=6)
        return out.getvalue()


def generate_avif(data: bytes) -> bytes:
    with Image.open(BytesIO(data)) as img:
        out = BytesIO()
        img.save(out, format="AVIF", quality=60, speed=4)
        return out.getvalue()


def strip_metadata(data: bytes) -> bytes:
    with Image.open(BytesIO(data)) as img:
        fmt = img.format or "JPEG"
        cleaned = ImageOps.exif_transpose(img)
        # Drop EXIF, ICC profile, XMP, comments, etc.
        cleaned.info = {}
        out = BytesIO()
        if fmt == "JPEG":
            cleaned.save(
                out,
                format=fmt,
                quality=80,
                optimize=True,
                progressive=True,
            )
        else:
            cleaned.save(out, format=fmt, optimize=True)
        return out.getvalue()


def validate_file(data: bytes) -> bool:
    is_jpeg = data[:3] == b"\xff\xd8\xff"
    is_png = data[:8] == b"\x89PNG\r\n\x1a\n"
    return is_jpeg or is_png


def process_raw_image(data: bytes):
    print("Processing Image")
    if not validate_file(data):
        raise ValueError("Invalid image format")

    base = strip_metadata(data)
    return base, generate_avif(base), generate_webp(base)


def generate_thumbnails(data: bytes):
    with Image.open(BytesIO(data)) as img:
        results = {}
        for size in THUMBNAIL_SIZES:
            thumb = ImageOps.fit(img, (size, size), method=Image.Resampling.LANCZOS)
            thumb.info = {}

            base_out = BytesIO()
            thumb.convert("RGB").save(
                base_out,
                format="JPEG",
                quality=80,
                optimize=True,
                progressive=True,
            )

            avif_out = BytesIO()
            thumb.save(avif_out, format="AVIF", quality=55, speed=4)

            webp_out = BytesIO()
            thumb.save(webp_out, format="WEBP", quality=70, method=6)

            results[size] = (
                base_out.getvalue(),
                avif_out.getvalue(),
                webp_out.getvalue(),
            )
        return results


def upload_variants(base: bytes, avif: bytes, webp: bytes, prefix: str) -> None:
    for suffix, body in (
        (f"{prefix}/image.jpg", base),
        (f"{prefix}/image.avif", avif),
        (f"{prefix}/image.webp", webp),
    ):
        client.put_object(Bucket=process_bucket, Key=suffix, Body=body)


def upload_thumbnails(thumbnails, prefix: str) -> None:
    for size, (base, avif, webp) in thumbnails.items():
        upload_variants(base, avif, webp, f"{prefix}/thumbnails/{size}")


def make_dir_name(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def process_record(record):
    bucket = record["s3"]["bucket"]["name"]
    key = unquote_plus(record["s3"]["object"]["key"])

    if bucket == process_bucket:
        return None

    data = client.get_object(Bucket=bucket, Key=key)["Body"].read()
    base, avif, webp = process_raw_image(data)

    dir_name = make_dir_name(base)

    upload_variants(base, avif, webp, dir_name)
    upload_thumbnails(generate_thumbnails(base), dir_name)

    return {"bucket": process_bucket, "dir": dir_name}


def lambda_handler(event, context):
    return {"processed_objects": [process_record(r) for r in event["Records"]]}
