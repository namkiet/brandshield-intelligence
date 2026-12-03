from __future__ import annotations

import io
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

from app.config import load_settings
from app.services.visual_matcher import VisualMatcher


def _png(color: tuple[int, int, int]) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), color).save(buffer, format="PNG")
    return buffer.getvalue()


def test_reference_dir_env_override(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("BRANDSHIELD_REFERENCE_DIR", str(tmp_path))
    monkeypatch.setenv("BRANDSHIELD_REFERENCE_INCLUDE_VARIANTS", "true")
    settings = load_settings()
    assert settings.visual_reference_dir == tmp_path.resolve()
    assert settings.visual_reference_include_variants is True


def test_reference_dir_empty_env_uses_default(monkeypatch) -> None:
    monkeypatch.setenv("BRANDSHIELD_REFERENCE_DIR", "")
    settings = load_settings()
    assert settings.visual_reference_dir.name == "reference_brands"
    assert settings.visual_reference_dir.parent.name == "data"


def _matcher(tmp_path: Path, *, include_variants: bool) -> VisualMatcher:
    matcher = VisualMatcher(
        replace(
            load_settings(),
            visual_reference_dir=tmp_path,
            visual_reference_include_variants=include_variants,
        )
    )
    matcher._brands = {
        "momo": {"display_name": "MoMo", "official_domains": ["momo.vn"]},
        "vib": {"display_name": "VIB", "official_domains": ["vib.com.vn"]},
    }
    matcher._embed = lambda images: np.ones((len(images), 2), dtype=np.float32)  # type: ignore[method-assign]
    return matcher


def test_reference_loader_uses_configured_dir_and_dedupes(tmp_path: Path) -> None:
    momo_png = _png((255, 0, 120))
    vib_png = _png((0, 80, 200))
    (tmp_path / "momo.png").write_bytes(momo_png)
    (tmp_path / "momo__tight.png").write_bytes(momo_png)  # byte-identical variant
    nested = tmp_path / "local_logos"
    nested.mkdir()
    (nested / "vib.png").write_bytes(vib_png)

    matcher = _matcher(tmp_path, include_variants=True)
    matcher._load_references()

    assert matcher._ref_brand_ids == ["momo", "vib"]
    assert matcher._ref_embeddings is not None
    assert matcher._ref_embeddings.shape == (2, 2)


def test_reference_loader_skips_variants_by_default(tmp_path: Path) -> None:
    (tmp_path / "momo.png").write_bytes(_png((255, 0, 120)))
    (tmp_path / "momo__tight.png").write_bytes(_png((255, 80, 120)))
    (tmp_path / "vib.png").write_bytes(_png((0, 80, 200)))

    matcher = _matcher(tmp_path, include_variants=False)
    matcher._load_references()

    assert matcher._ref_brand_ids == ["momo", "vib"]
    assert matcher._ref_embeddings is not None
    assert matcher._ref_embeddings.shape == (2, 2)
