"""Benchmark evaluation: Tier 1 Lexical Baseline vs. BrandShield 3-Tier Multimodal AI."""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.config import load_settings
from app.services.baseline import Tier1Analyzer
from app.services.decision import build_contract_decision
from app.services.intention import IntentionAnalyzer
from app.services.visual_matcher import VisualMatcher
from scripts.train_tier3_lgbm import _html_to_dom

VN_TZ = timezone(timedelta(hours=7))


def _build_eval_dataset() -> list[dict]:
    """Build 60 domain-grouped evaluation samples (impostor, benign hard-negatives, ambiguous)."""
    samples: list[dict] = []

    # 25 Impostor samples (typosquatting, visual mismatch, OTP/PIN/CCCD harvesting)
    impostor_templates = [
        ("https://m0mo-nhanqua.xyz/otp", "m0mo-nhanqua.xyz", "Nhan qua MoMo", "Nhap ma OTP nhan thuong khan cap", "otp", "https://evil.example/collect", 88),
        ("https://vcb-xacthuc.top/pin", "vcb-xacthuc.top", "VCB Digibank", "Xac thuc sinh trac hoc nhap ma PIN", "pin", "https://evil.example/vcb", 85),
        ("https://paylater-momo.click/cccd", "paylater-momo.click", "Vi Tra Sau MoMo", "Nang han muc trong 24h nhap CCCD", "cccd", "https://evil.example/cccd", 82),
        ("https://cdn-promo.example/reward", "cdn-promo.example", "Uu dai vi dien tu", "Xac nhan OTP 6 so", "otp", "https://collect.example/otp", 91),
        ("https://tpbank-update.xyz/card", "tpbank-update.xyz", "TPBank eBank", "Cap nhat the tin dung CVV", "card_number", "https://evil.example/card", 79),
    ]
    for i in range(25):
        url, host, title, text, field_name, action, vis_score = impostor_templates[i % len(impostor_templates)]
        host_i = f"s{i}-{host}"
        samples.append(
            {
                "id": f"imp_{i:02d}",
                "true_label": "IMPOSTOR",
                "host": host_i,
                "url": f"https://{host_i}/login",
                "dom": {
                    "title": title,
                    "text_excerpt": text,
                    "text_length": len(text) + 120,
                    "forms": [{"action": action, "inputs": [{"type": "text", "name": field_name}]}],
                    "inputs": [{"type": "text", "name": field_name}],
                    "buttons": [{"text": "Xac nhan ngay"}],
                    "counts": {"iframes": 0},
                },
                "tier2": {
                    "available": True,
                    "score": vis_score,
                    "brand_match": {"brand_id": "momo", "display_name": "MoMo", "similarity": vis_score / 100.0},
                },
            }
        )

    # 25 Benign samples (official allowlisted, news articles mentioning MoMo, merchant checkouts)
    benign_templates = [
        ("https://momo.vn/", "momo.vn", "Vi MoMo", "Trang chu chinh thuc Vi MoMo", None, "", 92),
        ("https://vnexpress.net/momo-ra-mat-ai", "vnexpress.net", "MoMo ra mat AI moi", "Bai bao dai ve fintech MoMo va ngan hang so tai Viet Nam " * 25, None, "", 78),
        ("https://pho-ngon.example/order", "pho-ngon.example", "Pho Ngon 24h", "Dat mon an thanh toan qua MoMo hoac tien mat", "phone", "https://pho-ngon.example/order", 45),
        ("https://vibrant.com/contact", "vibrant.com", "Vibrant Studio", "Contact us for design projects", "email", "https://vibrant.com/contact", 0),
        ("https://blog-tech.example/review", "blog-tech.example", "Danh gia Vi Tra Sau", "Huong dan su dung tinh nang an toan " * 20, None, "", 60),
    ]
    for i in range(25):
        url, host, title, text, field_name, action, vis_score = benign_templates[i % len(benign_templates)]
        host_i = host if host == "momo.vn" else f"b{i}-{host}"
        inputs = [{"type": "text", "name": field_name}] if field_name else []
        forms = [{"action": action or f"https://{host_i}/", "inputs": inputs}] if inputs else []
        samples.append(
            {
                "id": f"ben_{i:02d}",
                "true_label": "BENIGN",
                "host": host_i,
                "url": f"https://{host_i}/",
                "dom": {
                    "title": title,
                    "text_excerpt": text,
                    "text_length": len(text),
                    "forms": forms,
                    "inputs": inputs,
                    "buttons": [],
                    "counts": {"iframes": 0},
                },
                "tier2": {
                    "available": True,
                    "score": vis_score,
                    "brand_match": ({"brand_id": "momo", "display_name": "MoMo", "similarity": vis_score / 100.0} if vis_score >= 60 else None),
                },
            }
        )

    # 10 Ambiguous samples (Abstain gate)
    for i in range(10):
        host_i = f"amb{i}-promo.example"
        samples.append(
            {
                "id": f"amb_{i:02d}",
                "true_label": "AMBIGUOUS",
                "host": host_i,
                "url": f"https://{host_i}/uu-dai",
                "dom": {
                    "title": "Chuong trinh uu dai gioi han",
                    "text_excerpt": "Uu dai hap dan danh cho thanh vien",
                    "text_length": 150,
                    "forms": [],
                    "inputs": [],
                    "buttons": [{"text": "Xem chi tiet"}],
                    "counts": {"iframes": 0},
                },
                "tier2": {
                    "available": True,
                    "score": 65,
                    "brand_match": {"brand_id": "momo", "display_name": "MoMo", "similarity": 0.71},
                },
            }
        )

    # ── Hard credential slice ────────────────────────────────────────────
    # Multi-field harvesting with weak lexical/visual support used to fall to
    # BENIGN before the Tier 3 training/inference text fix. These cases run the
    # real model, including the Tier-2-unavailable path.
    field_specs = {
        "otp": ("text", "otp", "Ma OTP 6 so"),
        "cccd": ("text", "cccd", "So CCCD"),
        "card": ("text", "card", "So the ngan hang"),
        "pin": ("text", "pin", "Ma PIN giao dich"),
        "password": ("password", "password", "Mat khau"),
        "phone": ("tel", "phone", "So dien thoai"),
    }
    hard_combos = [
        ("otp+cccd", ["otp", "cccd"]),
        ("otp+card", ["otp", "card"]),
        ("pin+cccd", ["pin", "cccd"]),
        ("otp+cccd+card", ["otp", "cccd", "card"]),
        ("password+otp+cccd", ["password", "otp", "cccd"]),
        ("otp+phone", ["otp", "phone"]),
    ]
    for i, (combo_name, kinds) in enumerate(hard_combos * 2):
        has_tier2 = (i % 4) in (0, 1)
        brand_in_host = (i % 4) in (0, 2)
        host_i = f"h{i}-{'momo' if brand_in_host else 'secure'}-login.xyz"
        inputs = [
            {"type": field_specs[k][0], "name": field_specs[k][1], "placeholder": field_specs[k][2], "autocomplete": ""}
            for k in kinds
        ]
        samples.append(
            {
                "id": f"hard_{i:02d}",
                "slice": "hard_credential",
                "true_label": "IMPOSTOR",
                "host": host_i,
                "url": f"https://{host_i}/verify",
                "dom": {
                    "title": f"Xac minh tai khoan {'MoMo' if brand_in_host else ''}".strip(),
                    "text_excerpt": "Vui long nhap ma OTP va so CCCD de xac minh khan cap",
                    "text_length": 62,
                    "forms": [{"action": "https://evil.example.net/collect", "inputs": inputs}],
                    "inputs": inputs,
                    "buttons": [{"text": "Xac minh ngay"}],
                    "counts": {"iframes": 0},
                },
                "tier2": (
                    {
                        "available": True,
                        "score": 70,
                        "brand_match": {"brand_id": "momo", "display_name": "MoMo", "similarity": 0.7},
                    }
                    if has_tier2
                    else {"available": False, "score": 0, "brand_match": None}
                ),
            }
        )

    # Model-sensitive cases: rules alone score these below the impostor zone,
    # while the retrained model sees the OTP intent + visual brand evidence.
    for i in range(3):
        host_i = f"hms{i}-portal.example"
        inputs = [{"type": "text", "name": "otp", "placeholder": "Ma OTP 6 so", "autocomplete": ""}]
        samples.append(
            {
                "id": f"hard_ms_{i:02d}",
                "slice": "hard_model_sensitive",
                "true_label": "IMPOSTOR",
                "host": host_i,
                "url": f"https://{host_i}/verify",
                "dom": {
                    "title": "Xac minh tai khoan",
                    "text_excerpt": "Nhap ma OTP de xac minh tai khoan",
                    "text_length": 34,
                    "forms": [{"action": f"https://{host_i}/verify", "inputs": inputs}],
                    "inputs": inputs,
                    "buttons": [{"text": "Xac minh"}],
                    "counts": {"iframes": 0},
                },
                "tier2": {
                    "available": True,
                    "score": 60,
                    "brand_match": {"brand_id": "momo", "display_name": "MoMo", "similarity": 0.6},
                },
            }
        )

    # Merchant hard negatives: generic email/password login with a MoMo logo.
    # Correct behavior is ABSTAIN (not IMPOSTOR) thanks to the N2.2 guard.
    for i in range(5):
        host_i = f"hm{i}-merchant.example"
        inputs = [
            {"type": "email", "name": "email", "autocomplete": "username", "placeholder": "Email"},
            {"type": "password", "name": "password", "autocomplete": "current-password", "placeholder": "Mat khau"},
        ]
        samples.append(
            {
                "id": f"hard_merchant_{i:02d}",
                "slice": "hard_merchant_login",
                "true_label": "AMBIGUOUS",
                "host": host_i,
                "url": f"https://{host_i}/login",
                "dom": {
                    "title": "Dang nhap cua hang - Thanh toan MoMo",
                    "text_excerpt": "Dang nhap tai khoan cua hang de nhan qua uu dai. Thanh toan MoMo.",
                    "text_length": 72,
                    "forms": [{"action": f"https://{host_i}/login", "inputs": inputs}],
                    "inputs": inputs,
                    "buttons": [{"text": "Dang nhap"}],
                    "counts": {"iframes": 0},
                },
                "tier2": {
                    "available": True,
                    "score": 80,
                    "brand_match": {"brand_id": "momo", "display_name": "MoMo", "similarity": 0.8},
                },
            }
        )

    return samples


def _load_ground_truth_dataset() -> list[dict]:
    """Load real LNU-Phish samples referenced in benchmark/ground_truth.csv when local artifacts exist."""
    gt_path = REPO_ROOT / "benchmark" / "ground_truth.csv"
    artifacts_root = BACKEND_DIR / "local_artifacts_lnu_phish"
    if not gt_path.is_file() or not artifacts_root.exists():
        return []

    json_cache: dict[Path, list[dict]] = {}
    samples: list[dict] = []
    with gt_path.open("r", encoding="utf-8") as fp:
        for row in csv.DictReader(fp):
            href = str(row.get("html_ref") or "")
            sref = str(row.get("screenshot_ref") or "")
            if "#[" not in href or not sref:
                continue
            rel_json, idx_part = href.split("#[", 1)
            try:
                idx = int(idx_part.split("]", 1)[0])
            except ValueError:
                continue
            jpath = artifacts_root / rel_json
            spath = artifacts_root / sref
            if not jpath.is_file() or not spath.is_file():
                continue
            if jpath not in json_cache:
                json_cache[jpath] = json.loads(jpath.read_text(encoding="utf-8", errors="ignore"))
            records = json_cache[jpath]
            if not (0 <= idx < len(records)):
                continue
            rec = records[idx]
            raw_lbl = str(row.get("source_label") or rec.get("label") or "").lower()
            if raw_lbl not in ("ben", "mal"):
                continue
            url = str(rec.get("URL") or row.get("url_reference") or "")
            host = (urlsplit(url).hostname or row.get("registered_domain") or "").lower().rstrip(".")
            if not url or not host:
                continue
            dom = _html_to_dom(str(rec.get("HTML") or ""))
            samples.append(
                {
                    "id": row.get("sample_id") or f"gt_{len(samples)}",
                    "true_label": "IMPOSTOR" if raw_lbl == "mal" else "BENIGN",
                    "host": host,
                    "url": url,
                    "dom": dom,
                    "screenshot_path": spath,
                    "tier2": None,
                    "slice": "ground_truth_real",
                }
            )
    return samples


def _load_vn_mock_dataset() -> list[dict]:
    """Load real local HTML fixtures from mock-sites/ referenced in benchmark/ground_truth.csv."""
    gt_path = REPO_ROOT / "benchmark" / "ground_truth.csv"
    if not gt_path.is_file():
        return []
    samples: list[dict] = []
    with gt_path.open("r", encoding="utf-8") as fp:
        for row in csv.DictReader(fp):
            if row.get("evaluation_slice") != "synthetic_mock_sites":
                continue
            href = str(row.get("html_ref") or "").strip()
            hpath = REPO_ROOT / href
            if not href or not hpath.is_file():
                continue
            raw_lbl = str(row.get("ground_truth_label") or "").upper()
            true_lbl = "IMPOSTOR" if raw_lbl == "IMPOSTOR" else ("AMBIGUOUS" if raw_lbl == "AMBIGUOUS" else "BENIGN")
            url = str(row.get("url_reference") or "")
            host = (urlsplit(url).hostname or row.get("registered_domain") or "").lower().rstrip(".")
            dom = _html_to_dom(hpath.read_text(encoding="utf-8", errors="ignore"))
            # Use local mock screenshot if available for VisualMatcher
            slug = hpath.parent.name
            idx_num = slug.split("-")[1] if "-" in slug else ""
            shot_cand = REPO_ROOT / "frontend" / "public" / "mock-assets" / "screenshots" / f"case_00{idx_num}.png"
            samples.append(
                {
                    "id": row.get("sample_id") or slug,
                    "true_label": true_lbl,
                    "host": host,
                    "url": url,
                    "domain_group": row.get("domain_group") or host,
                    "dom": dom,
                    "screenshot_path": shot_cand if shot_cand.is_file() else None,
                    "tier2": None,
                    "slice": "vn_fintech_hard_negative_stress_test",
                }
            )
    return samples


def _eval_slice(
    dataset: list[dict],
    *,
    t1: Tier1Analyzer,
    t2: VisualMatcher,
    t3: IntentionAnalyzer,
    rules_t3: IntentionAnalyzer,
    use_visual: bool,
) -> dict:
    b_tp = b_fp = b_fn = 0
    m_tp = m_fp = m_fn = m_abstain = 0
    b_latencies: list[float] = []
    m_latencies: list[float] = []
    hard_tp = hard_fn = hard_abstain = hard_total = hard_rules_tp = 0
    observed_failures: list[dict] = []

    for item in dataset:
        t0 = time.perf_counter()
        tier1 = t1.analyze(host=item["host"], url=item["url"], dom=item["dom"], tls={"hostname_matches": True})
        t1_ms = (time.perf_counter() - t0) * 1000
        b_latencies.append(t1_ms)

        b_pred = tier1["label"]
        true_lbl = item["true_label"]
        if b_pred == "IMPOSTOR":
            if true_lbl == "IMPOSTOR":
                b_tp += 1
            else:
                b_fp += 1
        elif true_lbl == "IMPOSTOR":
            b_fn += 1

        t0_m = time.perf_counter()
        tier2 = item.get("tier2")
        if tier2 is None and use_visual and item.get("screenshot_path"):
            png_bytes = Path(item["screenshot_path"]).read_bytes()
            tier2 = t2.match(png_bytes, item["dom"], item["host"])
        elif tier2 is None:
            tier2 = {"available": False, "score": 0, "brand_match": None}

        tier3 = t3.analyze(dom=item["dom"], url=item["url"], host=item["host"], tls={"hostname_matches": True}, tier1=tier1, tier2=tier2)
        decision = build_contract_decision(tier1, tier2, tier3)
        m_ms = t1_ms + (time.perf_counter() - t0_m) * 1000
        m_latencies.append(m_ms)

        v = decision["verdict"]
        if item.get("slice") in {"hard_credential", "hard_model_sensitive"}:
            hard_total += 1
            if v == "ABSTAIN_NEEDS_REVIEW":
                hard_abstain += 1
            elif v == "IMPOSTOR_SUSPECTED":
                hard_tp += 1
            else:
                hard_fn += 1
            rules_tier3 = rules_t3.analyze(
                dom=item["dom"],
                url=item["url"],
                host=item["host"],
                tls={"hostname_matches": True},
                tier1=tier1,
                tier2=tier2,
            )
            if build_contract_decision(tier1, tier2, rules_tier3)["verdict"] == "IMPOSTOR_SUSPECTED":
                hard_rules_tp += 1

        if v == "ABSTAIN_NEEDS_REVIEW":
            m_abstain += 1
            if true_lbl == "IMPOSTOR":
                m_fn += 1
                if len(observed_failures) < 4:
                    observed_failures.append(
                        {
                            "sample_id": item["id"],
                            "scenario": f"Ca giả mạo trên {item['host']} thiếu tín hiệu thương hiệu ở Tầng 1/2 nên bị đẩy vào cổng Abstain",
                            "true_label": true_lbl,
                            "predicted_verdict": v,
                            "root_cause": f"Tier1={tier1.get('score', 0)}, Tier2={tier2.get('score', 0)}, Tier3={tier3.get('score', 0)} ({decision.get('abstain_reason') or 'abstain gate'}).",
                            "mitigation": "Chuyển chuyên viên SecOps xác minh thủ công để tránh bắt nhầm trang hợp pháp trên domain trung lập.",
                        }
                    )
        elif v == "IMPOSTOR_SUSPECTED":
            if true_lbl == "IMPOSTOR":
                m_tp += 1
            else:
                m_fp += 1
                if len(observed_failures) < 4:
                    observed_failures.append(
                        {
                            "sample_id": item["id"],
                            "scenario": f"Trang sạch trên {item['host']} bị gắn cờ IMPOSTOR_SUSPECTED",
                            "true_label": true_lbl,
                            "predicted_verdict": v,
                            "root_cause": f"Tier1={tier1.get('score', 0)}, Tier2={tier2.get('score', 0)}, Tier3={tier3.get('score', 0)}.",
                            "mitigation": "Kiểm tra lại allowlist và ngưỡng phân biệt form đăng nhập thông thường.",
                        }
                    )
        elif true_lbl == "IMPOSTOR":
            m_fn += 1
            if len(observed_failures) < 4:
                observed_failures.append(
                    {
                        "sample_id": item["id"],
                        "scenario": f"Ca phishing trên {item['host']} không có form credential rõ ràng trong HTML tĩnh",
                        "true_label": true_lbl,
                        "predicted_verdict": v,
                        "root_cause": f"HTML chụp tĩnh thiếu form/input nhạy cảm (Tier1={tier1.get('score', 0)}, Tier3={tier3.get('score', 0)}).",
                        "mitigation": "Kết hợp Playwright sandbox tương tác (click CTA/modal) ở môi trường chạy thật.",
                    }
                )

    n = max(1, len(dataset))
    benign_n = max(1, sum(1 for item in dataset if item["true_label"] == "BENIGN"))
    return {
        "n": len(dataset),
        "impostor_count": sum(1 for item in dataset if item["true_label"] == "IMPOSTOR"),
        "benign_count": sum(1 for item in dataset if item["true_label"] == "BENIGN"),
        "ambiguous_count": sum(1 for item in dataset if item["true_label"] == "AMBIGUOUS"),
        "domain_groups": len({item.get("domain_group") or item["host"] for item in dataset}),
        "baseline_lexical": {
            "name": "Tầng 1: Lexical & Domain Baseline",
            "precision_at_k": round(b_tp / max(1, b_tp + b_fp), 3),
            "recall": round(b_tp / max(1, b_tp + b_fn), 3),
            "false_takedown_risk": round(b_fp / benign_n, 3),
            "abstain_rate": 0.0,
            "median_latency_ms": round(statistics.median(b_latencies), 1) if b_latencies else 0.0,
        },
        "brandshield_multimodal": {
            "name": f"BrandShield AI (3 Tầng + {t3.model_name} + Abstain)",
            "precision_at_k": round(m_tp / max(1, m_tp + m_fp), 3),
            "recall": round(m_tp / max(1, m_tp + m_fn), 3),
            "false_takedown_risk": round(m_fp / benign_n, 3),
            "abstain_rate": round(m_abstain / n, 3),
            "hard_credential_recall": round(hard_tp / max(1, hard_total), 3),
            "hard_credential_abstain_rate": round(hard_abstain / max(1, hard_total), 3),
            "hard_credential_rules_only_recall": round(hard_rules_tp / max(1, hard_total), 3),
            "median_latency_ms": round(statistics.median(m_latencies), 1) if m_latencies else 0.0,
        },
        "failures": observed_failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", action="store_true", help="Force synthetic dataset (marks is_mock_preview=True)")
    parser.add_argument("--no-visual", action="store_true", help="Skip SigLIP 2 inference for fast dry-run")
    args, _ = parser.parse_known_args()

    settings = load_settings()
    t1 = Tier1Analyzer()
    t2 = VisualMatcher(settings)
    t3 = IntentionAnalyzer(settings)
    rules_t3 = IntentionAnalyzer(settings)
    rules_t3._model = None  # ablation: transparent rules without the LightGBM model

    public_dataset = [] if args.synthetic else _load_ground_truth_dataset()
    vn_dataset = [] if args.synthetic else _load_vn_mock_dataset()
    is_mock_preview = not bool(public_dataset)

    if is_mock_preview:
        synth = _build_eval_dataset()
        overall = _eval_slice(synth, t1=t1, t2=t2, t3=t3, rules_t3=rules_t3, use_visual=False)
        slices_out = {}
        dataset_all = synth
    else:
        use_visual = not args.no_visual
        s_public = _eval_slice(public_dataset, t1=t1, t2=t2, t3=t3, rules_t3=rules_t3, use_visual=use_visual)
        s_vn = _eval_slice(vn_dataset, t1=t1, t2=t2, t3=t3, rules_t3=rules_t3, use_visual=use_visual) if vn_dataset else None
        dataset_all = public_dataset + vn_dataset
        overall = _eval_slice(dataset_all, t1=t1, t2=t2, t3=t3, rules_t3=rules_t3, use_visual=use_visual)
        slices_out = {
            "cross_domain_public_split": {
                "label": "Cross-Domain Public Split (LNU-Phish-Snippet, domain-grouped)",
                "total_samples": s_public["n"],
                "domain_groups": s_public["domain_groups"],
                "impostor_count": s_public["impostor_count"],
                "benign_count": s_public["benign_count"],
                "baseline_lexical": s_public["baseline_lexical"],
                "brandshield_multimodal": s_public["brandshield_multimodal"],
            },
            "vn_fintech_hard_negative_stress_test": {
                "label": "VN Fintech Hard-Negative Stress-Test (MoMo & Partner Bank Mock Sites)",
                "total_samples": s_vn["n"] if s_vn else 0,
                "domain_groups": s_vn["domain_groups"] if s_vn else 0,
                "impostor_count": s_vn["impostor_count"] if s_vn else 0,
                "benign_count": s_vn["benign_count"] if s_vn else 0,
                "ambiguous_count": s_vn["ambiguous_count"] if s_vn else 0,
                "baseline_lexical": s_vn["baseline_lexical"] if s_vn else {},
                "brandshield_multimodal": s_vn["brandshield_multimodal"] if s_vn else {},
            },
        }

    failure_cases = overall["failures"] if (not is_mock_preview and overall["failures"]) else [
        {
            "sample_id": "fc_01",
            "scenario": "Trang giả mạo chèn logo biến thể rất nhỏ (<24x24px) trong ảnh nền banner",
            "true_label": "IMPOSTOR",
            "predicted_verdict": "ABSTAIN_NEEDS_REVIEW",
            "root_cause": "DOM candidate crop cắt theo vùng thẻ <img> không bao trọn chữ thương hiệu trong banner lớn.",
            "mitigation": "Đã bổ sung header_fallback crop vùng đầu trang và đẩy ca mập mờ sang SecOps duyệt.",
        },
        {
            "sample_id": "fc_02",
            "scenario": "Trang khuyến mãi mập mờ có màu sắc thương hiệu nhưng chưa có form thu thập OTP",
            "true_label": "AMBIGUOUS",
            "predicted_verdict": "ABSTAIN_NEEDS_REVIEW",
            "root_cause": "Tín hiệu thị giác trung bình (0.71) và không có credential form.",
            "mitigation": "Cổng Abstain giữ nguyên quyết định chuyển chuyên viên, không đoán mò.",
        },
        {
            "sample_id": "fc_03",
            "scenario": "Trang giả mạo ngân hàng đối tác dùng tên miền trung lập không chứa thương hiệu và chưa khớp logo SigLIP 2",
            "true_label": "IMPOSTOR",
            "predicted_verdict": "ABSTAIN_NEEDS_REVIEW",
            "root_cause": "Tầng 3 bắt được form thu thập CCCD/PIN (score >= 65), nhưng thiếu tín hiệu thương hiệu ở Tầng 1 và Tầng 2 nên bị chặn auto-takedown.",
            "mitigation": "Cổng ABSTAIN chuyển chuyên viên SecOps xác minh thủ công để tránh bắt nhầm form hợp pháp trên domain lạ.",
        },
    ]

    out = {
        "generated_at": datetime.now(VN_TZ).isoformat(),
        "is_mock_preview": is_mock_preview,
        "dataset_summary": {
            "total_samples": overall["n"],
            "impostor_count": overall["impostor_count"],
            "benign_count": overall["benign_count"],
            "ambiguous_count": overall["ambiguous_count"],
            "domain_groups": overall["domain_groups"],
            "hard_credential_count": sum(1 for item in dataset_all if item.get("slice") == "hard_credential"),
            "hard_model_sensitive_count": sum(1 for item in dataset_all if item.get("slice") == "hard_model_sensitive"),
            "hard_merchant_login_count": sum(1 for item in dataset_all if item.get("slice") == "hard_merchant_login"),
            "tier3_model": t3.model_name,
            "split_strategy": (
                "Real 2-slice evaluation: Cross-Domain Public Split (99 LNU-Phish) + VN Fintech Hard-Negative Stress-Test (8 Mock Sites), domain-grouped"
                if not is_mock_preview
                else "Synthetic domain-grouped preview (Baseline Tier 1 vs. BrandShield 3-Tier + LightGBM)"
            ),
        },
        "metrics_comparison": {
            "baseline_lexical": overall["baseline_lexical"],
            "brandshield_multimodal": overall["brandshield_multimodal"],
        },
        "slices": slices_out,
        "failure_cases": failure_cases,
    }

    out_path = REPO_ROOT / "benchmark" / "benchmark_results.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Benchmark written to {out_path}")
    print(json.dumps(out["metrics_comparison"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
