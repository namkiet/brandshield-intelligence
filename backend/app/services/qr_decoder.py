from __future__ import annotations

from io import BytesIO
from typing import Any

from PIL import Image


def _classify_qr_text(text: str) -> str:
    lower = text.strip().lower()
    if lower.startswith(("http://", "https://")):
        return "url"
    if text.strip().startswith("000201"):
        return "vietqr"
    return "text"


def decode_qr_codes(screenshot_png: bytes) -> list[dict[str, Any]]:
    """Decode QR codes from a 1280x720 PNG screenshot using zxing-cpp."""
    if not screenshot_png:
        return []
    try:
        import zxingcpp
    except ImportError:
        return []

    try:
        image = Image.open(BytesIO(screenshot_png)).convert("RGB")
        width, height = image.size
        if width <= 0 or height <= 0:
            return []
        results = zxingcpp.read_barcodes(image)
    except Exception:  # noqa: BLE001
        return []

    decoded: list[dict[str, Any]] = []
    seen_texts: set[str] = set()
    for item in results:
        text = str(getattr(item, "text", "") or "").strip()
        if not text or text in seen_texts:
            continue
        seen_texts.add(text)

        bbox = None
        pos = getattr(item, "position", None)
        if pos is not None:
            try:
                xs = [pos.top_left.x, pos.top_right.x, pos.bottom_left.x, pos.bottom_right.x]
                ys = [pos.top_left.y, pos.top_right.y, pos.bottom_left.y, pos.bottom_right.y]
                min_x = max(0.0, min(1.0, min(xs) / width))
                min_y = max(0.0, min(1.0, min(ys) / height))
                max_x = max(0.0, min(1.0, max(xs) / width))
                max_y = max(0.0, min(1.0, max(ys) / height))
                bbox = {
                    "x": round(min_x, 4),
                    "y": round(min_y, 4),
                    "w": round(max(0.0, max_x - min_x), 4),
                    "h": round(max(0.0, max_y - min_y), 4),
                    "label": "QR CODE",
                    "confidence": 0.99,
                }
            except Exception:  # noqa: BLE001
                bbox = None

        decoded.append(
            {
                "text": text[:1000],
                "type": _classify_qr_text(text),
                "bbox": bbox,
            }
        )
        if len(decoded) >= 5:
            break
    return decoded
