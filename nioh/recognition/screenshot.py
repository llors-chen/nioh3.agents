"""Read only uploaded bytes. Do not accept local paths or remote URLs."""

import io
import re
from threading import Lock

from PIL import Image, ImageOps, UnidentifiedImageError

LOCK = Lock()
ENGINE = None
MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 16_000_000


def decode(payload):
    if not 0 < len(payload) <= MAX_BYTES:
        raise ValueError("截图大小不符")
    try:
        with Image.open(io.BytesIO(payload), formats=["PNG", "JPEG", "WEBP"]) as image:
            if image.width * image.height > MAX_PIXELS or min(image.size) < 20 or image.is_animated:
                raise ValueError("图片尺寸不支持")
            image = ImageOps.exif_transpose(image).convert("RGB")
            image.thumbnail((2200, 1800))
            if image.width < 700 and image.height < 900:
                image = image.resize((image.width * 2, image.height * 2), Image.Resampling.LANCZOS)
            return image
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError, SyntaxError) as e:
        raise ValueError("无效截图") from e


def merge_lines(boxes):
    lines = []
    for box, text, confidence in boxes or []:
        x = min(p[0] for p in box)
        ys = [p[1] for p in box]
        y = (max(ys) + min(ys)) / 2
        h = max(ys) - min(ys)
        lines.append((y, x, h, text, float(confidence)))
    result = [list(row) for row in sorted(lines)]
    output = []
    for row in result:
        y, x, h, text, score = row
        # Merge a separated numeric or grade suffix only on the same baseline.
        if re.fullmatch(r"[\s+−\-％%.\dA-E＋]+", text):
            other = max(
                (
                    r
                    for r in result
                    if r[1] < x
                    and abs(y - r[0]) < min(h, r[2]) * 0.55
                    and re.search(r"[\u3400-\u9fff]", r[3])
                ),
                key=lambda r: r[1],
                default=None,
            )
            if other:
                other[3] += text
                other[4] = min(other[4], score)
                continue
        output.append(row)
    return [{"text": r[3][:128], "confidence": round(r[4] * 100)} for r in output[:60]]


def recognize(payload):
    global ENGINE
    with LOCK:
        image = decode(payload)
        if ENGINE is None:
            from rapidocr_onnxruntime import RapidOCR

            ENGINE = RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)
        boxes, _ = ENGINE(image, use_cls=False)
        return merge_lines(boxes)
