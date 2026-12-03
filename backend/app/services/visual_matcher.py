from __future__ import annotations

import csv
import hashlib
import json
import logging
import threading
import time
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

from ..config import Settings
from .baseline import _contains, normalize_text

logger = logging.getLogger(__name__)

APP_DIR = Path(__file__).resolve().parent.parent
BRANDS_PATH = APP_DIR / "data" / "brands.json"
_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
_HEADER_FALLBACKS = (
    (0, 0, 320, 120),
    (0, 0, 480, 160),
    (320, 0, 640, 120),
)


def _to_rgb(image: Image.Image) -> Image.Image:
    if image.mode == "RGBA":
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.getchannel("A"))
        return background
    return image.convert("RGB")


def _square_pad(image: Image.Image) -> Image.Image:
    image = _to_rgb(image)
    side = max(image.width, image.height)
    canvas = Image.new("RGB", (side, side), (255, 255, 255))
    canvas.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
    return canvas


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _similarity_score(similarity: float, margin: float) -> float:
    """Map cosine similarity + best-vs-runner-up margin to 0..100.

    Calibrated on SigLIP 2 base: a real MoMo logo crop scores ~0.87 with a
    ~0.22 margin, while a header containing the logo scores ~0.78/0.17 and
    non-logo page regions stay below 0.62.
    """
    sim_component = _clamp((similarity - 0.62) / 0.26)
    margin_component = _clamp(margin / 0.10)
    return round(100 * sim_component * (0.55 + 0.45 * margin_component), 1)


class VisualMatcher:
    """Tier 2: crop logo/header candidates and match them to reference brands.

    Uses SigLIP 2 by default. The model is loaded lazily in a worker thread so
    the API can start (and Tier 1 can run) before the vision weights are ready.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model_id = settings.visual_model
        self._lock = threading.Lock()
        self._model = None
        self._processor = None
        self._torch = None
        self._brands: dict[str, dict] = {}
        self._ref_embeddings: np.ndarray | None = None
        self._ref_brand_ids: list[str] = []
        self._loaded = False
        self._error: str | None = None
        self._failed_at: float | None = None

    @property
    def ready(self) -> bool:
        return self._loaded

    @property
    def error(self) -> str | None:
        return self._error

    def can_retry(self) -> bool:
        return (
            not self._loaded
            and self._failed_at is not None
            and (time.monotonic() - self._failed_at) >= 300
        )

    def warmup(self) -> None:
        with self._lock:
            if self._loaded:
                return
            if self._failed_at is not None and (time.monotonic() - self._failed_at) < 300:
                return
            try:
                import torch
                from transformers import AutoModel, AutoProcessor

                torch.set_num_threads(max(1, self.settings.visual_torch_threads))
                self._torch = torch
                self._brands = self._load_brand_map()
                self._processor = AutoProcessor.from_pretrained(self.model_id)
                self._model = AutoModel.from_pretrained(self.model_id)
                self._model.eval()
                self._load_references()
                self._loaded = True
                self._error = None
                self._failed_at = None
                logger.info(
                    "Tier 2 visual model ready (model=%s, references=%d)",
                    self.model_id,
                    len(self._ref_brand_ids),
                )
            except Exception as exc:  # noqa: BLE001
                self._failed_at = time.monotonic()
                self._error = f"{type(exc).__name__}: {exc}"
                logger.exception("Tier 2 visual model failed to load")

    def _load_brand_map(self) -> dict[str, dict]:
        payload = json.loads(BRANDS_PATH.read_text(encoding="utf-8"))
        return {brand["id"]: brand for brand in payload.get("brands", [])}

    def _load_references(self) -> None:
        reference_dir = self.settings.visual_reference_dir
        if not reference_dir.is_dir():
            raise RuntimeError(f"reference brand directory not found: {reference_dir}")

        paths: list[Path] = []
        brand_ids: list[str] = []
        seen_hashes: set[str] = set()
        duplicate_count = 0
        for path in self._iter_reference_files(reference_dir):
            brand_id = path.stem.split("__", 1)[0]
            if brand_id not in self._brands:
                logger.warning("Ignoring unknown reference brand asset: %s", path.name)
                continue
            digest = _sha256_file(path)
            if digest in seen_hashes:
                duplicate_count += 1
                logger.info("Skipping duplicate reference asset: %s", path.name)
                continue
            seen_hashes.add(digest)
            paths.append(path)
            brand_ids.append(brand_id)

        if not paths:
            raise RuntimeError(f"no reference brand images found in {reference_dir}")

        if duplicate_count:
            logger.info(
                "Tier 2 reference dedupe: skipped %d byte-identical assets",
                duplicate_count,
            )
        self._log_license_summary(reference_dir, brand_ids)

        images = [_square_pad(Image.open(path)) for path in paths]
        self._ref_embeddings = self._embed(images)
        self._ref_brand_ids = brand_ids

    def _iter_reference_files(self, reference_dir: Path) -> list[Path]:
        """Return flat reference images plus an optional `local_logos/` staging dir.

        Keeping this non-recursive avoids accidentally loading `originals/`, variant
        scratch folders, or dataset screenshots as brand references.

        Variant files (`<brand>__<variant>.png`) are opt-in: the measured default
        kit is the 12 base logos. Extra variants lowered open-set coverage in the
        131-sample A/B, so they must be enabled explicitly.
        """
        include_variants = self.settings.visual_reference_include_variants
        paths: list[Path] = []
        skipped_variants = 0
        for folder in (reference_dir, reference_dir / "local_logos"):
            if not folder.is_dir():
                continue
            for path in sorted(folder.iterdir()):
                if not path.is_file() or path.suffix.lower() not in _IMAGE_EXTS:
                    continue
                if not include_variants and "__" in path.stem:
                    skipped_variants += 1
                    continue
                paths.append(path)
        if skipped_variants:
            logger.info(
                "Tier 2 reference variants disabled; skipped %d variant asset(s). "
                "Set BRANDSHIELD_REFERENCE_INCLUDE_VARIANTS=true to load them.",
                skipped_variants,
            )
        return paths

    @staticmethod
    def _log_license_summary(reference_dir: Path, brand_ids: list[str]) -> None:
        """Log the redistribution status recorded in `logo_manifest.csv`, if present."""
        manifest = next(
            (
                candidate
                for candidate in (
                    reference_dir / "logo_manifest.csv",
                    reference_dir.parent / "logo_manifest.csv",
                )
                if candidate.is_file()
            ),
            None,
        )
        if manifest is None:
            return
        try:
            with manifest.open(encoding="utf-8", newline="") as handle:
                rows = {row.get("brand_id", ""): row for row in csv.DictReader(handle)}
        except OSError:
            return
        restricted = {
            brand_id
            for brand_id in brand_ids
            if rows.get(brand_id, {}).get("redistribution_allowed", "false").strip().lower()
            != "true"
        }
        if restricted:
            logger.info(
                "Tier 2 references include %d rights-unverified brand(s); keep this "
                "directory private and do not commit or redistribute the image files",
                len(restricted),
            )

    def _embed(self, images: list[Image.Image]) -> np.ndarray:
        assert self._processor is not None
        assert self._model is not None
        assert self._torch is not None
        inputs = self._processor(images=images, return_tensors="pt")
        with self._torch.inference_mode():
            output = self._model.get_image_features(**inputs)
        features = output.pooler_output if hasattr(output, "pooler_output") else output
        features = self._torch.nn.functional.normalize(features, dim=-1)
        return features.cpu().numpy()

    def match(self, screenshot_png: bytes, dom: dict, host: str) -> dict:
        started = time.perf_counter()
        self.warmup()
        if not self._loaded or self._ref_embeddings is None:
            return self._unavailable("visual_model_unavailable", started)

        try:
            screenshot = Image.open(BytesIO(screenshot_png)).convert("RGB")
        except Exception as exc:  # noqa: BLE001
            return self._unavailable(f"invalid_screenshot: {exc}", started)

        candidates = self._extract_candidates(dom, screenshot.size)
        if not candidates:
            return {
                **self._base_payload(started),
                "reason": "no_logo_candidates",
                "candidates": [],
            }

        crops = [
            _square_pad(
                screenshot.crop(
                    (
                        item["px"][0],
                        item["px"][1],
                        item["px"][0] + item["px"][2],
                        item["px"][1] + item["px"][3],
                    )
                )
            )
            for item in candidates
        ]
        embeddings = self._embed(crops)
        similarities = embeddings @ self._ref_embeddings.T

        page_ctx = normalize_text(
            " ".join(
                [
                    str(host or ""),
                    str((dom or {}).get("title") or ""),
                    str((dom or {}).get("text_excerpt") or "")[:3000],
                ]
            )
        )
        mentioned_brands: set[str] = set()
        for bid, bdata in self._brands.items():
            tokens = [
                bid,
                str(bdata.get("display_name") or ""),
                *(str(k) for k in (bdata.get("keywords") or [])),
            ]
            if any(
                tok and len(norm := normalize_text(tok)) >= 3 and _contains(page_ctx, norm)
                for tok in tokens
            ):
                mentioned_brands.add(bid)

        scored: list[dict] = []
        for index, candidate in enumerate(candidates):
            row = similarities[index]
            order = np.argsort(row)[::-1]
            best_index = int(order[0])
            best_similarity = float(row[best_index])
            brand_id = self._ref_brand_ids[best_index]
            second_similarity = max(
                (float(row[int(i)]) for i in order if self._ref_brand_ids[int(i)] != brand_id),
                default=0.0,
            )
            margin = best_similarity - second_similarity
            brand = self._brands[brand_id]
            score = _similarity_score(best_similarity, margin)

            # Prevent small generic icons from falsely matching an unrelated bank
            # when the page explicitly references another known brand (e.g. MoMo).
            is_tiny_crop = candidate["px"][2] <= 56 and candidate["px"][3] <= 56
            if mentioned_brands and brand_id not in mentioned_brands:
                if best_similarity < 0.86 or margin < 0.08:
                    score = min(score, float(self.settings.visual_min_score) - 5.0)
            elif is_tiny_crop and best_similarity < 0.82 and margin < 0.06:
                score = min(score, float(self.settings.visual_min_score) - 5.0)

            scored.append(
                {
                    **candidate,
                    "brand_id": brand_id,
                    "display_name": brand["display_name"],
                    "official_domains": brand["official_domains"],
                    "similarity": round(best_similarity, 4),
                    "margin": round(margin, 4),
                    "score": score,
                }
            )

        scored.sort(key=lambda item: item["score"], reverse=True)
        best = scored[0]
        min_score = self.settings.visual_min_score
        brand_match = None
        logo_bbox = None
        logo_px = None
        tier_score = 0
        if best["score"] >= min_score:
            tier_score = int(round(best["score"]))
            brand_match = {
                "brand_id": best["brand_id"],
                "display_name": best["display_name"],
                "official_domains": best["official_domains"],
                "match_type": "visual_logo",
                "similarity": best["similarity"],
                "score": best["score"],
                "margin": best["margin"],
            }
            logo_bbox = best["bbox"]
            logo_px = best["px"]

        return {
            **self._base_payload(started),
            "score": tier_score,
            "brand_match": brand_match,
            "logo_bbox": logo_bbox,
            "logo_px": logo_px,
            "best_similarity": best["similarity"],
            "best_margin": best["margin"],
            "candidates": scored[:5],
        }

    def _base_payload(self, started: float) -> dict:
        return {
            "available": True,
            "model": self.model_id,
            "device": "cpu",
            "reference_brands": len(self._ref_brand_ids),
            "threshold": self.settings.visual_min_score,
            "score": 0,
            "brand_match": None,
            "logo_bbox": None,
            "logo_px": None,
            "candidates": [],
            "duration_ms": round((time.perf_counter() - started) * 1000, 1),
        }

    def _unavailable(self, reason: str, started: float) -> dict:
        return {
            "available": False,
            "model": self.model_id,
            "device": "cpu",
            "reference_brands": len(self._ref_brand_ids),
            "threshold": self.settings.visual_min_score,
            "score": 0,
            "brand_match": None,
            "logo_bbox": None,
            "logo_px": None,
            "candidates": [],
            "reason": reason,
            "error": self._error,
            "duration_ms": round((time.perf_counter() - started) * 1000, 1),
        }

    def _extract_candidates(self, dom: dict, size: tuple[int, int]) -> list[dict]:
        width, height = size
        found: list[dict] = []
        for image in dom.get("images", []):
            if image.get("in_viewport") is False:
                continue
            rect = self._image_rect(image, width, height)
            if rect is None:
                continue
            x, y, w, h = rect
            if not (16 <= w <= 500 and 16 <= h <= 300):
                continue
            if w / h > 8 or h / w > 4:
                continue
            is_hint = bool(image.get("is_logo_hint"))
            if not is_hint and y > height * 0.35:
                continue
            if is_hint and y > height * 0.75:
                continue
            found.append(
                {
                    "bbox": [round(x / width, 4), round(y / height, 4), round(w / width, 4), round(h / height, 4)],
                    "px": [x, y, w, h],
                    "source": "dom_logo_hint" if is_hint else "dom_image",
                    "alt": image.get("alt", ""),
                    "src": image.get("src", ""),
                }
            )

        found.sort(
            key=lambda item: (
                item["source"] != "dom_logo_hint",
                item["px"][1],
                -(item["px"][2] * item["px"][3]),
            )
        )

        limit = max(1, self.settings.visual_max_candidates)
        selected = found[: max(0, limit - 2)]
        for x, y, w, h in _HEADER_FALLBACKS:
            if len(selected) >= limit:
                break
            cx = max(0, min(x, width - 1))
            cy = max(0, min(y, height - 1))
            cw = min(w, width - cx)
            ch = min(h, height - cy)
            if cw <= 1 or ch <= 1:
                continue
            selected.append(
                {
                    "bbox": [round(cx / width, 4), round(cy / height, 4), round(cw / width, 4), round(ch / height, 4)],
                    "px": [cx, cy, cw, ch],
                    "source": "header_fallback",
                    "alt": "",
                    "src": "",
                }
            )

        deduped: list[dict] = []
        for item in selected:
            if any(self._iou(item["bbox"], other["bbox"]) > 0.85 for other in deduped):
                continue
            deduped.append(item)
        return deduped[:limit]

    @staticmethod
    def _image_rect(image: dict, width: int, height: int) -> tuple[int, int, int, int] | None:
        px = image.get("px")
        if isinstance(px, list) and len(px) == 4:
            try:
                x, y, w, h = (int(value) for value in px)
            except (TypeError, ValueError):
                return None
        else:
            bbox = image.get("bbox")
            if not isinstance(bbox, list) or len(bbox) != 4:
                return None
            try:
                bx, by, bw, bh = (float(value) for value in bbox)
            except (TypeError, ValueError):
                return None
            x, y, w, h = (
                int(round(bx * width)),
                int(round(by * height)),
                int(round(bw * width)),
                int(round(bh * height)),
            )

        x = max(0, min(x, width - 1))
        y = max(0, min(y, height - 1))
        w = max(1, min(w, width - x))
        h = max(1, min(h, height - y))
        return x, y, w, h

    @staticmethod
    def _iou(a: list[float], b: list[float]) -> float:
        ax, ay, aw, ah = a
        bx, by, bw, bh = b
        left = max(ax, bx)
        top = max(ay, by)
        right = min(ax + aw, bx + bw)
        bottom = min(ay + ah, by + bh)
        intersection = max(0.0, right - left) * max(0.0, bottom - top)
        union = aw * ah + bw * bh - intersection
        return intersection / union if union > 0 else 0.0
