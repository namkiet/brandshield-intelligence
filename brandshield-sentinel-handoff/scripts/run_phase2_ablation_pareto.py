"""
Phase II — Integrated Ablation, Synergy & Pareto Frontier Benchmark (Agent 06)
Dataset: DS-02-PHRESHPHISH (VERIFIED, CC-BY-4.0, 5,000 real 2024-2025 sites)
Zero paid LLM APIs | 100% local CPU | Strict Temporal + eTLD+1 Domain-Disjoint Split

Directly tests all 3 Phase I Red Team objections & compares Arch A vs Arch C ablations:
1. Delayed-Feedback Online ACI (realistic 48-sample/24h SOC lag + 2% random audit of auto-dismissed).
2. Ablation of Static HTML De-Obfuscation (ID-28) + Cloud-Host Override (ID-21).
3. SimHash LSH DOM-Skeleton Kit Clustering with Benign-Template Guardrail (measuring Phishing Purity
   and Benign-CMS Collision Rate across ALL 5,000 sites — 2,189 phish + 2,811 benign).
4. Pivoted Zero-Shot Brand-Asset Dictionary + Credential-Intent + Kit Inheritance (ID-05)
   vs. URL Keyword baseline (52.90%) and Phase I failed supervised baseline (16.13%).
"""

from __future__ import annotations

import base64
import csv
import hashlib
import html as html_lib
import json
import re
import sys
import time
from collections import Counter, deque
from pathlib import Path
from urllib.parse import unquote, urlparse

import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import average_precision_score, roc_auc_score

LAB_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(LAB_ROOT / "experiments" / "scripts"))
from exp01_conformal_cascade import (
    DATA_PATH,
    extract_apex,
    extract_static_html_features,
    extract_url_features,
    recall_at_fpr,
)

P2_EXP_DIR = LAB_ROOT / "phase2_product_synthesis" / "experiments"
OUT_CSV = P2_EXP_DIR / "experimental_comparison_results.csv"
OUT_JSON = P2_EXP_DIR / "phase2_ablation_summary.json"

CLOUD_HOSTS = (
    "pages.dev", "firebaseapp.com", "web.app", "netlify.app", "vercel.app",
    "herokuapp.com", "github.io", "gitlab.io", "azurewebsites.net", "amazonaws.com",
    "blogspot.com", "wordpress.com", "weebly.com", "wixsite.com", "sites.google.com",
    "storage.googleapis.com", "r2.dev", "workers.dev", "surge.sh", "glitch.me",
)

B64_RE = re.compile(r'atob\(["\']([A-Za-z0-9+/=]{24,4000})["\']\)')
TAG_RE = re.compile(r"<([a-zA-Z0-9]+)")
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
META_RE = re.compile(r'content=["\']([^"\']{2,150})["\']', re.I)


def is_cloud_host(url: str) -> int:
    host = (urlparse(str(url)).hostname or "").lower()
    return 1 if any(host == ch or host.endswith("." + ch) for ch in CLOUD_HOSTS) else 0


def safe_deobfuscate_html(h: str) -> tuple[str, int]:
    """Safe deterministic de-obfuscation (no JS eval): decodes atob() base64 & %xx encodings."""
    s = str(h or "")[:80_000]
    obf_count = 0
    decoded_chunks = []
    for m in B64_RE.findall(s)[:5]:
        try:
            raw = base64.b64decode(m, validate=False).decode("utf-8", errors="ignore")
            if len(raw) >= 10:
                decoded_chunks.append(raw[:2000])
                obf_count += 1
        except Exception:
            pass
    if "%3c" in s.lower() and "%3e" in s.lower():
        obf_count += 1
        decoded_chunks.append(unquote(s[:4000]))
    if decoded_chunks:
        return s + "\n" + "\n".join(decoded_chunks), obf_count
    return s, obf_count


def dom_simhash64(h: str) -> int:
    """64-bit SimHash over DOM tag trigrams + form/input signature (robust to minor DOM noise)."""
    s = str(h or "")[:60_000].lower()
    tags = TAG_RE.findall(s)[:120]
    if len(tags) < 3:
        return 0
    shingles = [f"{tags[i]}_{tags[i+1]}_{tags[i+2]}" for i in range(len(tags) - 2)]
    if 'type="password"' in s or "type='password'" in s:
        shingles.extend(["__HAS_PWD__"] * 4)
    if "<form" in s:
        shingles.extend(["__HAS_FORM__"] * 2)
    vec = [0] * 64
    for sh, cnt in Counter(shingles).items():
        h64 = int(hashlib.blake2b(sh.encode("utf-8"), digest_size=8).hexdigest(), 16)
        for b in range(64):
            if (h64 >> b) & 1:
                vec[b] += cnt
            else:
                vec[b] -= cnt
    out = 0
    for b in range(64):
        if vec[b] > 0:
            out |= (1 << b)
    return out


def simhash_bucket(sh: int, band_bits: int = 48) -> int:
    """Coarse LSH bucket (top 48 bits of 64-bit SimHash -> fast O(1) near-duplicate grouping)."""
    return sh >> (64 - band_bits)


def run_delayed_aci_cascade(
    p1_cal: np.ndarray,
    p2_cal: np.ndarray,
    y_cal: np.ndarray,
    p1_te: np.ndarray,
    p2_te: np.ndarray,
    y_te: np.ndarray,
    cloud_te: np.ndarray,
    alpha_s1: float = 0.03,
    alpha_s2: float = 0.035,
    gamma: float = 0.025,
    delay_steps: int = 40,
    audit_rate: float = 0.02,
    use_cloud_override: bool = True,
) -> dict:
    """
    Simulates realistic production Delayed-Feedback Online ACI Cascade:
    - Stage 1 URL decides clear benign/phish unless cloud_host override fires or score is uncertain.
    - Stage 2 Static HTML decides remaining unless still in conformal uncertain band -> Human SOC.
    - Labels arrive AFTER `delay_steps` (~24h lag) ONLY for human-reviewed, auto-flagged-phish,
      and a small `audit_rate` (2%) random sample of auto-dismissed benign URLs.
    """
    rng = np.random.default_rng(42)
    win = 200
    buf1_neg = list(p1_cal[y_cal == 0][-win:])
    buf1_pos = list((1.0 - p1_cal[y_cal == 1])[-win:])
    buf2_neg = list(p2_cal[y_cal == 0][-win:])
    buf2_pos = list((1.0 - p2_cal[y_cal == 1])[-win:])

    a1_neg, a1_pos = alpha_s1, alpha_s1
    a2_neg, a2_pos = alpha_s2, alpha_s2
    pending_fb: deque = deque()

    crawled = []
    escalated = []
    final_scores = []
    auto_preds, auto_trues = [], []

    for idx in range(len(y_te)):
        # Process delayed feedback that has matured by step `idx`
        while pending_fb and pending_fb[0][0] <= idx:
            _, stage, p_old, y_old, qh_old, ql_old = pending_fb.popleft()
            if stage == 1:
                if y_old == 0:
                    miss = 1.0 if p_old >= qh_old else 0.0
                    a1_neg = max(0.003, min(0.20, a1_neg + gamma * (alpha_s1 - miss)))
                    buf1_neg.append(float(p_old))
                    if len(buf1_neg) > win:
                        buf1_neg.pop(0)
                else:
                    miss = 1.0 if (1.0 - p_old) >= (1.0 - ql_old) else 0.0
                    a1_pos = max(0.003, min(0.20, a1_pos + gamma * (alpha_s1 - miss)))
                    buf1_pos.append(float(1.0 - p_old))
                    if len(buf1_pos) > win:
                        buf1_pos.pop(0)
            else:
                if y_old == 0:
                    miss = 1.0 if p_old >= qh_old else 0.0
                    a2_neg = max(0.003, min(0.20, a2_neg + gamma * (alpha_s2 - miss)))
                    buf2_neg.append(float(p_old))
                    if len(buf2_neg) > win:
                        buf2_neg.pop(0)
                else:
                    miss = 1.0 if (1.0 - p_old) >= (1.0 - ql_old) else 0.0
                    a2_pos = max(0.003, min(0.20, a2_pos + gamma * (alpha_s2 - miss)))
                    buf2_pos.append(float(1.0 - p_old))
                    if len(buf2_pos) > win:
                        buf2_pos.pop(0)

        p1, p2, y, is_cloud = float(p1_te[idx]), float(p2_te[idx]), int(y_te[idx]), int(cloud_te[idx])
        q1_high = float(np.quantile(buf1_neg, max(0.0, min(1.0, 1.0 - a1_neg))))
        q1_low = 1.0 - float(np.quantile(buf1_pos, max(0.0, min(1.0, 1.0 - a1_pos))))

        need_s2 = (q1_low < p1 < q1_high) or (use_cloud_override and is_cloud == 1)
        if not need_s2:
            crawled.append(0)
            escalated.append(0)
            final_scores.append(p1)
            pred = 1 if p1 >= 0.5 else 0
            auto_preds.append(pred)
            auto_trues.append(y)
            # Feedback arrives if flagged phish (takedown check) OR selected in 2% random benign audit
            if pred == 1 or rng.random() < audit_rate:
                pending_fb.append((idx + delay_steps, 1, p1, y, q1_high, q1_low))
        else:
            crawled.append(1)
            final_scores.append(p2)
            q2_high = float(np.quantile(buf2_neg, max(0.0, min(1.0, 1.0 - a2_neg))))
            q2_low = 1.0 - float(np.quantile(buf2_pos, max(0.0, min(1.0, 1.0 - a2_pos))))
            if q2_low < p2 < q2_high:
                escalated.append(1)
                # Human SOC reviews -> label arrives after delay_steps
                pending_fb.append((idx + delay_steps, 2, p2, y, q2_high, q2_low))
                pending_fb.append((idx + delay_steps, 1, p1, y, q1_high, q1_low))
            else:
                escalated.append(0)
                pred = 1 if p2 >= 0.5 else 0
                auto_preds.append(pred)
                auto_trues.append(y)
                if pred == 1 or rng.random() < audit_rate:
                    pending_fb.append((idx + delay_steps, 2, p2, y, q2_high, q2_low))

    ap = np.array(auto_preds)
    at = np.array(auto_trues)
    fs = np.array(final_scores)
    crawl_rate = float(np.mean(crawled))
    esc_rate = float(np.mean(escalated))
    return {
        "pr_auc": round(float(average_precision_score(y_te, fs)), 4),
        "roc_auc": round(float(roc_auc_score(y_te, fs)), 4),
        "recall_at_fpr_1pct": round(recall_at_fpr(y_te, fs, 0.01), 4),
        "crawl_rate_pct": round(crawl_rate * 100.0, 2),
        "crawl_avoidance_pct": round((1.0 - crawl_rate) * 100.0, 2),
        "human_escalation_pct": round(esc_rate * 100.0, 2),
        "auto_decided_acc": round(float(np.mean(ap == at)), 4) if len(ap) else 0.0,
        "auto_decided_fpr": round(float(np.mean(ap[at == 0] == 1)), 4) if (at == 0).sum() else 0.0,
        "auto_decided_fnr": round(float(np.mean(ap[at == 1] == 0)), 4) if (at == 1).sum() else 0.0,
        "est_infra_cost_per_10k_urls_usd": round(0.05 + 4.50 * crawl_rate, 2),
    }


def evaluate_zero_shot_brand_and_simhash(df: pd.DataFrame) -> dict:
    """
    1. Tests SimHash LSH DOM-Kit clustering on ALL 5,000 sites (2,189 phish + 2,811 benign)
       to measure Phishing Kit Compression AND Benign-Template Collision Rate (Red Team audit!).
    2. Tests Pivoted Zero-Shot Brand-Asset Dictionary + Kit Inheritance on the exact same
       temporal domain-disjoint split where supervised multi-class got 16.13% in Phase I!
    """
    t0 = time.perf_counter()
    df = df.copy()
    df["y"] = (df["label"].astype(str).str.lower() == "phish").astype(int)
    df["simhash"] = [dom_simhash64(h) for h in df["html"]]
    df["bucket"] = df["simhash"].apply(lambda x: simhash_bucket(x, 48))
    simhash_ms = (time.perf_counter() - t0) * 1000.0 / len(df)

    # Filter out trivial empty-DOM hash (0)
    valid = df[df["simhash"] != 0].copy()
    # Phishing-only clustering (when guarded by M2 detection first!)
    ph = valid[valid["y"] == 1]
    ph_vc = ph["bucket"].value_counts()
    reused_ph_buckets = set(ph_vc[ph_vc >= 2].index)
    reused_ph_sites = int(ph["bucket"].isin(reused_ph_buckets).sum())

    # Benign-template collision audit across ALL 5,000 sites (what if unguarded vs guarded?)
    all_grp = valid.groupby("bucket")["y"].agg(["count", "mean"])
    mixed_buckets = all_grp[(all_grp["count"] >= 2) & (all_grp["mean"] > 0.0) & (all_grp["mean"] < 1.0)]
    pure_phish_buckets = all_grp[(all_grp["count"] >= 2) & (all_grp["mean"] == 1.0)]
    benign_colliding_sites = int(valid[(valid["y"] == 0) & (valid["bucket"].isin(reused_ph_buckets))].shape[0])

    # Zero-Shot Brand-Asset Dictionary + Kit Inheritance on exact Phase I EXP-02 split
    ph_all = df[df["y"] == 1].copy()
    ph_all["target_norm"] = ph_all["target"].fillna("other").apply(lambda v: html_lib.unescape(str(v)).strip().lower())
    ph_all["date_dt"] = pd.to_datetime(ph_all["date"], errors="coerce")
    ph_all["apex"] = ph_all["url"].apply(extract_apex)
    ph_all = ph_all.dropna(subset=["date_dt"]).sort_values("date_dt").reset_index(drop=True)

    named = ph_all[ph_all["target_norm"] != "other"].copy()
    vc = named["target_norm"].value_counts()
    keep_brands = sorted(list(vc[vc >= 15].index))
    named = named[named["target_norm"].isin(keep_brands)].reset_index(drop=True)

    split_idx = int(len(named) * 0.70)
    tr = named.iloc[:split_idx].copy()
    te = named.iloc[split_idx:].copy()
    te = te[~te["apex"].isin(set(tr["apex"]))].copy()

    # Build Kit -> Majority Brand lookup from historical train set ONLY (zero leakage!)
    kit_to_brand = {}
    for bkt, grp in tr[tr["simhash"] != 0].groupby("bucket"):
        if len(grp) >= 2:
            top_b = grp["target_norm"].value_counts()
            if top_b.iloc[0] / len(grp) >= 0.80:
                kit_to_brand[bkt] = top_b.index[0]

    # Zero-shot brand dictionary (brand aliases customers register during onboarding!)
    BRAND_ALIASES = {
        "at&t": ["at&t", "att.com", "currently.att", "att yahoo", "myatt", "att-"],
        "booking": ["booking.com", "booking", "extranet.booking", "admin.booking"],
        "facebook": ["facebook", "fb.com", "fbcdn", "facebook.com"],
        "instagram": ["instagram", "insta", "ig-"],
        "meta": ["meta ", "meta.com", "metabusiness", "meta business", "meta support", "meta-"],
        "naver": ["naver", "nid.naver", "naver.com"],
        "robinhood": ["robinhood", "robinhood.com"],
        "usps": ["usps", "united states postal", "usps.com", "postal service"],
        "whatsapp": ["whatsapp", "wa.me", "whatsapp.com"],
    }

    def zero_shot_predict(row, use_kit_inheritance: bool = True) -> tuple[str, float]:
        url_l = str(row["url"] or "").lower()
        h_s = str(row["html"] or "")[:60_000]
        h_l = h_s.lower()
        tm = TITLE_RE.search(h_s)
        title_l = tm.group(1).lower() if tm else ""
        metas_l = " ".join(META_RE.findall(h_s)[:6]).lower()

        scores = {}
        for b, aliases in BRAND_ALIASES.items():
            sc = 0.0
            for al in aliases:
                if al in title_l:
                    sc += 4.0
                if al in url_l:
                    sc += 3.0
                if al in metas_l:
                    sc += 2.0
                if al in h_l[:15_000]:
                    sc += 1.0
            if sc > 0:
                scores[b] = sc

        if use_kit_inheritance and row["bucket"] in kit_to_brand:
            kb = kit_to_brand[row["bucket"]]
            scores[kb] = scores.get(kb, 0.0) + 3.5

        if not scores:
            return "UNKNOWN", 0.0
        best_b = max(scores, key=scores.get)
        total_s = sum(scores.values())
        return best_b, scores[best_b] / max(total_s, 1e-6)

    zs_no_kit = [zero_shot_predict(r, False) for _, r in te.iterrows()]
    zs_with_kit = [zero_shot_predict(r, True) for _, r in te.iterrows()]

    def eval_preds(preds_conf):
        preds = [p for p, _ in preds_conf]
        confs = [c for _, c in preds_conf]
        y_true = te["target_norm"].tolist()
        acc_all = float(np.mean([p == y for p, y in zip(preds, y_true)]))
        cov = float(np.mean([p != "UNKNOWN" for p in preds]))
        decided = [(p, y) for p, y in zip(preds, y_true) if p != "UNKNOWN"]
        prec_decided = float(np.mean([p == y for p, y in decided])) if decided else 0.0
        return {
            "top1_accuracy_overall": round(acc_all, 4),
            "coverage": round(cov, 4),
            "precision_when_predicted": round(prec_decided, 4),
        }

    return {
        "simhash_cpu_ms_per_page": round(simhash_ms, 3),
        "simhash_kit_clustering": {
            "total_phish_pages": int(len(ph)),
            "reused_phish_clusters_ge_2": int(len(reused_ph_buckets)),
            "reused_phish_sites": reused_ph_sites,
            "batch_takedown_eligible_pct": round(reused_ph_sites / max(len(ph), 1) * 100.0, 2),
            "pure_phish_clusters_count": int(len(pure_phish_buckets)),
            "mixed_benign_phish_clusters_count": int(len(mixed_buckets)),
            "benign_sites_colliding_with_phish_kits": benign_colliding_sites,
            "benign_collision_rate_pct": round(benign_colliding_sites / max(int((valid["y"] == 0).sum()), 1) * 100.0, 2),
        },
        "zero_shot_brand_attribution": {
            "test_rows_domain_disjoint": int(len(te)),
            "phase1_supervised_logreg_acc": 0.1613,
            "phase1_url_keyword_acc": 0.5290,
            "zero_shot_dict_only": eval_preds(zs_no_kit),
            "zero_shot_dict_plus_kit_inheritance": eval_preds(zs_with_kit),
        },
    }


def main() -> None:
    t0 = time.perf_counter()
    df = pd.read_parquet(DATA_PATH)
    df["y"] = (df["label"].astype(str).str.lower() == "phish").astype(int)
    df["date_dt"] = pd.to_datetime(df["date"], errors="coerce")
    df["apex"] = df["url"].apply(extract_apex)
    df["is_cloud"] = df["url"].apply(is_cloud_host)
    df = df.dropna(subset=["date_dt"]).sort_values("date_dt").reset_index(drop=True)

    # Strict temporal + eTLD+1 domain-disjoint split (exact match to EXP-01)
    n = len(df)
    i_tr, i_cal = int(n * 0.60), int(n * 0.80)
    df_tr = df.iloc[:i_tr].copy()
    tr_apex = set(df_tr["apex"])
    df_cal = df.iloc[i_tr:i_cal].copy()
    df_cal = df_cal[~df_cal["apex"].isin(tr_apex)].copy()
    cal_apex = set(df_cal["apex"])
    df_te = df.iloc[i_cal:].copy()
    df_te = df_te[~df_te["apex"].isin(tr_apex | cal_apex)].copy()

    # Stage 1 URL features
    url_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=3000, min_df=3)
    X_tr_s1 = hstack([csr_matrix(extract_url_features(df_tr["url"]).values), url_vec.fit_transform(df_tr["url"].fillna(""))]).tocsr()
    X_cal_s1 = hstack([csr_matrix(extract_url_features(df_cal["url"]).values), url_vec.transform(df_cal["url"].fillna(""))]).tocsr()
    X_te_s1 = hstack([csr_matrix(extract_url_features(df_te["url"]).values), url_vec.transform(df_te["url"].fillna(""))]).tocsr()

    m1 = lgb.LGBMClassifier(n_estimators=250, learning_rate=0.05, num_leaves=31, subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=-1, verbose=-1)
    m1.fit(X_tr_s1, df_tr["y"].values)
    p1_cal = m1.predict_proba(X_cal_s1)[:, 1]
    p1_te = m1.predict_proba(X_te_s1)[:, 1]

    # Stage 2 Raw Static HTML (without de-obfuscation)
    H_tr_num, H_tr_txt = extract_static_html_features(df_tr["html"])
    H_cal_num, H_cal_txt = extract_static_html_features(df_cal["html"])
    H_te_num, H_te_txt = extract_static_html_features(df_te["html"])
    hv_raw = TfidfVectorizer(max_features=4000, min_df=3, ngram_range=(1, 2), sublinear_tf=True)
    X_tr_s2_raw = hstack([X_tr_s1, csr_matrix(H_tr_num.values), hv_raw.fit_transform(H_tr_txt)]).tocsr()
    X_cal_s2_raw = hstack([X_cal_s1, csr_matrix(H_cal_num.values), hv_raw.transform(H_cal_txt)]).tocsr()
    X_te_s2_raw = hstack([X_te_s1, csr_matrix(H_te_num.values), hv_raw.transform(H_te_txt)]).tocsr()

    m2_raw = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=31, subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=-1, verbose=-1)
    m2_raw.fit(X_tr_s2_raw, df_tr["y"].values)
    p2_cal_raw = m2_raw.predict_proba(X_cal_s2_raw)[:, 1]
    p2_te_raw = m2_raw.predict_proba(X_te_s2_raw)[:, 1]

    # Stage 2 WITH Safe De-Obfuscation (ID-28 ablation)
    tr_deob = [safe_deobfuscate_html(h) for h in df_tr["html"]]
    cal_deob = [safe_deobfuscate_html(h) for h in df_cal["html"]]
    te_deob = [safe_deobfuscate_html(h) for h in df_te["html"]]
    D_tr_num, D_tr_txt = extract_static_html_features(pd.Series([x[0] for x in tr_deob]))
    D_cal_num, D_cal_txt = extract_static_html_features(pd.Series([x[0] for x in cal_deob]))
    D_te_num, D_te_txt = extract_static_html_features(pd.Series([x[0] for x in te_deob]))
    D_tr_num["obf_count"] = [x[1] for x in tr_deob]
    D_cal_num["obf_count"] = [x[1] for x in cal_deob]
    D_te_num["obf_count"] = [x[1] for x in te_deob]

    hv_deob = TfidfVectorizer(max_features=4000, min_df=3, ngram_range=(1, 2), sublinear_tf=True)
    X_tr_s2_d = hstack([X_tr_s1, csr_matrix(D_tr_num.values), hv_deob.fit_transform(D_tr_txt)]).tocsr()
    X_cal_s2_d = hstack([X_cal_s1, csr_matrix(D_cal_num.values), hv_deob.transform(D_cal_txt)]).tocsr()
    X_te_s2_d = hstack([X_te_s1, csr_matrix(D_te_num.values), hv_deob.transform(D_te_txt)]).tocsr()

    m2_deob = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=31, subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=-1, verbose=-1)
    m2_deob.fit(X_tr_s2_d, df_tr["y"].values)
    p2_cal_d = m2_deob.predict_proba(X_cal_s2_d)[:, 1]
    p2_te_d = m2_deob.predict_proba(X_te_s2_d)[:, 1]

    y_cal = df_cal["y"].values
    y_te = df_te["y"].values
    cloud_te = df_te["is_cloud"].values

    # Compare Pareto configurations
    configs = []

    # 1. Solo URL-Only (M1)
    configs.append({
        "config_id": "CFG-1-SOLO-URL",
        "architecture": "Baseline: Solo URL-Only LightGBM",
        "pr_auc": round(float(average_precision_score(y_te, p1_te)), 4),
        "roc_auc": round(float(roc_auc_score(y_te, p1_te)), 4),
        "recall_at_fpr_1pct": round(recall_at_fpr(y_te, p1_te, 0.01), 4),
        "crawl_rate_pct": 0.0,
        "crawl_avoidance_pct": 100.0,
        "human_escalation_pct": 0.0,
        "auto_decided_acc": round(float(np.mean((p1_te >= 0.5).astype(int) == y_te)), 4),
        "auto_decided_fpr": round(float(np.mean(p1_te[y_te == 0] >= 0.5)), 4),
        "auto_decided_fnr": round(float(np.mean(p1_te[y_te == 1] < 0.5)), 4),
        "est_infra_cost_per_10k_urls_usd": 0.05,
    })

    # 2. Solo Full-Crawl (100% HTML + URL)
    configs.append({
        "config_id": "CFG-2-FULL-CRAWL",
        "architecture": "Baseline: 100% Full-Crawl HTML+URL LightGBM",
        "pr_auc": round(float(average_precision_score(y_te, p2_te_raw)), 4),
        "roc_auc": round(float(roc_auc_score(y_te, p2_te_raw)), 4),
        "recall_at_fpr_1pct": round(recall_at_fpr(y_te, p2_te_raw, 0.01), 4),
        "crawl_rate_pct": 100.0,
        "crawl_avoidance_pct": 0.0,
        "human_escalation_pct": 0.0,
        "auto_decided_acc": round(float(np.mean((p2_te_raw >= 0.5).astype(int) == y_te)), 4),
        "auto_decided_fpr": round(float(np.mean(p2_te_raw[y_te == 0] >= 0.5)), 4),
        "auto_decided_fnr": round(float(np.mean(p2_te_raw[y_te == 1] < 0.5)), 4),
        "est_infra_cost_per_10k_urls_usd": 4.55,
    })

    # 3. ARCH-A: Delayed-Feedback Online ACI Cascade (no de-obfuscation, no cloud override)
    res_a = run_delayed_aci_cascade(p1_cal, p2_cal_raw, y_cal, p1_te, p2_te_raw, y_te, cloud_te, use_cloud_override=False)
    configs.append({"config_id": "CFG-3-ARCH-A", "architecture": "ARCH-A: Delayed-Feedback ACI Cascade (Lean)", **res_a})

    # 4. ARCH-C (Detection Core): Delayed-Feedback ACI + Cloud Override + Safe De-Obfuscation
    res_c = run_delayed_aci_cascade(p1_cal, p2_cal_d, y_cal, p1_te, p2_te_d, y_te, cloud_te, use_cloud_override=True)
    configs.append({"config_id": "CFG-4-ARCH-C-CORE", "architecture": "ARCH-C: Delayed ACI + Cloud Override + De-Obfuscation", **res_c})

    # 5. Evaluate M3 (SimHash Kit Clustering + Benign Guardrail) & M4A (Zero-Shot Brand Dict + Kit Inheritance)
    m3_m4 = evaluate_zero_shot_brand_and_simhash(df)

    P2_EXP_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(configs[0].keys()))
        w.writeheader()
        w.writerows(configs)

    summary = {
        "experiment_id": "EXP-P2-01",
        "dataset": "DS-02-PHRESHPHISH (CC-BY-4.0, 2024-2025, strict temporal + eTLD+1 split)",
        "test_cloud_host_count": int(cloud_te.sum()),
        "detection_pareto_configs": configs,
        "m3_simhash_and_m4_zero_shot_brand": m3_m4,
        "runtime_sec": round(time.perf_counter() - t0, 2),
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
