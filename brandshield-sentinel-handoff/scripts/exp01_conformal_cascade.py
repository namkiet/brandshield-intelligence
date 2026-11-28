"""
Experiment 01 (Agent 06 — Technology Feasibility Engineer)
Cost-Aware Two-Stage URL->HTML Cascade with Split Conformal Selective Deferral
Dataset: DS-02-PHRESHPHISH (VERIFIED, CC-BY-4.0, 2024-2025 real sites with raw HTML & timestamps)

Strict leakage prevention:
- Temporal split: Train (oldest 60%) -> Calibration (next 20%) -> Test (newest 20%)
- Apex-domain (eTLD+1 proxy) disjoint enforcement: any test/cal row whose host/apex domain
  appeared in Train is excluded from evaluation.
- Zero external network calls (offline static HTML parsing only; never executes scripts).
"""

from __future__ import annotations

import json
import math
import re
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import average_precision_score, roc_auc_score

LAB_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_PATH = LAB_ROOT / "research" / "datasets" / "samples" / "DS-02-PHRESHPHISH_sample.parquet"
OUT_JSON = LAB_ROOT / "experiments" / "exp01_conformal_cascade_results.json"

SUSPICIOUS_TOKENS = (
    "login", "signin", "verify", "secure", "account", "update", "confirm",
    "bank", "wallet", "auth", "webscr", "password", "billing", "support", "id",
)


def extract_apex(url: str) -> str:
    try:
        host = (urlparse(str(url)).hostname or "").lower().strip(".")
        parts = host.split(".")
        if len(parts) >= 2:
            return ".".join(parts[-2:])
        return host
    except Exception:
        return ""


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def extract_url_features(urls: pd.Series) -> pd.DataFrame:
    rows = []
    for u in urls.fillna("").astype(str):
        p = urlparse(u)
        host = (p.hostname or "").lower()
        path = p.path or ""
        query = p.query or ""
        u_low = u.lower()
        digits = sum(ch.isdigit() for ch in u)
        hyphens = host.count("-")
        dots = host.count(".")
        is_ip = 1 if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host) else 0
        sus_hits = sum(1 for tok in SUSPICIOUS_TOKENS if tok in u_low)
        rows.append({
            "url_len": len(u),
            "host_len": len(host),
            "path_len": len(path),
            "query_len": len(query),
            "is_https": 1 if p.scheme == "https" else 0,
            "is_ip": is_ip,
            "num_dots": dots,
            "num_hyphens": hyphens,
            "num_slashes": path.count("/"),
            "digit_ratio": digits / max(len(u), 1),
            "host_entropy": shannon_entropy(host),
            "path_entropy": shannon_entropy(path),
            "has_at": 1 if "@" in u else 0,
            "has_punycode": 1 if "xn--" in host else 0,
            "sus_token_hits": sus_hits,
            "tld_len": len(host.split(".")[-1]) if "." in host else 0,
        })
    return pd.DataFrame(rows)


TAG_RE = re.compile(r"<([a-zA-Z0-9]+)")
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)


def extract_static_html_features(htmls: pd.Series) -> tuple[pd.DataFrame, list[str]]:
    """Safe regex-based static HTML structural extraction (no JS execution, no DOM eval)."""
    rows = []
    texts = []
    for h in htmls.fillna("").astype(str):
        h_slice = h[:80_000]  # bounded safe slice
        h_low = h_slice.lower()
        title_m = TITLE_RE.search(h_slice)
        title = title_m.group(1).strip()[:200] if title_m else ""
        tags = TAG_RE.findall(h_low)
        tag_counts = Counter(tags)
        rows.append({
            "html_len": len(h),
            "num_tags": len(tags),
            "num_forms": tag_counts["form"],
            "num_inputs": tag_counts["input"],
            "num_scripts": tag_counts["script"],
            "num_iframes": tag_counts["iframe"],
            "num_links": tag_counts["a"],
            "num_imgs": tag_counts["img"],
            "has_password_input": 1 if ('type="password"' in h_low or "type='password'" in h_low) else 0,
            "has_hidden_input": 1 if ('type="hidden"' in h_low or "type='hidden'" in h_low) else 0,
            "has_title": 1 if len(title) > 0 else 0,
            "title_len": len(title),
            "has_external_action": 1 if ('action="http' in h_low or "action='http" in h_low) else 0,
            "has_base64_img": 1 if "data:image/" in h_low else 0,
            "has_meta_refresh": 1 if 'http-equiv="refresh"' in h_low else 0,
        })
        # Lightweight text proxy: title + first 40 tag names + stripped snippet
        clean_snip = re.sub(r"<[^>]+>", " ", h_slice[:8000])
        clean_snip = re.sub(r"\s+", " ", clean_snip)[:1000]
        texts.append(f"{title} {' '.join(tags[:40])} {clean_snip}")
    return pd.DataFrame(rows), texts


def recall_at_fpr(y_true: np.ndarray, y_score: np.ndarray, target_fpr: float = 0.01) -> float:
    neg_scores = y_score[y_true == 0]
    if len(neg_scores) == 0:
        return 0.0
    thresh = np.quantile(neg_scores, 1.0 - target_fpr)
    pos_scores = y_score[y_true == 1]
    return float(np.mean(pos_scores >= thresh))


def main() -> None:
    t0 = time.perf_counter()
    df = pd.read_parquet(DATA_PATH)
    df["y"] = (df["label"].astype(str).str.lower() == "phish").astype(int)
    df["date_dt"] = pd.to_datetime(df["date"], errors="coerce")
    df["apex"] = df["url"].apply(extract_apex)
    df = df.dropna(subset=["date_dt"]).sort_values("date_dt").reset_index(drop=True)

    # Strict temporal split: 60% train, 20% calibration, 20% test
    n = len(df)
    i_tr = int(n * 0.60)
    i_cal = int(n * 0.80)
    df_tr = df.iloc[:i_tr].copy()
    train_apex = set(df_tr["apex"])

    df_cal = df.iloc[i_tr:i_cal].copy()
    df_cal = df_cal[~df_cal["apex"].isin(train_apex)].copy()
    cal_apex = set(df_cal["apex"])

    df_te = df.iloc[i_cal:].copy()
    df_te = df_te[~df_te["apex"].isin(train_apex | cal_apex)].copy()

    # Stage 1 features (Zero-Crawl URL-only)
    t_s1_feat = time.perf_counter()
    X_tr_u_num = extract_url_features(df_tr["url"])
    X_cal_u_num = extract_url_features(df_cal["url"])
    X_te_u_num = extract_url_features(df_te["url"])

    url_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=3000, min_df=3)
    X_tr_u_txt = url_vec.fit_transform(df_tr["url"].fillna(""))
    X_cal_u_txt = url_vec.transform(df_cal["url"].fillna(""))
    X_te_u_txt = url_vec.transform(df_te["url"].fillna(""))

    X_tr_s1 = hstack([csr_matrix(X_tr_u_num.values), X_tr_u_txt]).tocsr()
    X_cal_s1 = hstack([csr_matrix(X_cal_u_num.values), X_cal_u_txt]).tocsr()
    X_te_s1 = hstack([csr_matrix(X_te_u_num.values), X_te_u_txt]).tocsr()
    s1_feat_ms = (time.perf_counter() - t_s1_feat) * 1000.0 / len(df)

    # Train Stage 1 LightGBM
    m1 = lgb.LGBMClassifier(
        n_estimators=250, learning_rate=0.05, num_leaves=31,
        subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=-1, verbose=-1
    )
    m1.fit(X_tr_s1, df_tr["y"].values)

    t_inf1 = time.perf_counter()
    p1_cal = m1.predict_proba(X_cal_s1)[:, 1]
    p1_te = m1.predict_proba(X_te_s1)[:, 1]
    inf1_ms_per_url = (time.perf_counter() - t_inf1) * 1000.0 / (len(df_cal) + len(df_te))

    # Stage 2 features (Static HTML + URL fusion)
    t_s2_feat = time.perf_counter()
    H_tr_num, H_tr_txt_raw = extract_static_html_features(df_tr["html"])
    H_cal_num, H_cal_txt_raw = extract_static_html_features(df_cal["html"])
    H_te_num, H_te_txt_raw = extract_static_html_features(df_te["html"])

    html_vec = TfidfVectorizer(max_features=4000, min_df=3, ngram_range=(1, 2), sublinear_tf=True)
    H_tr_txt = html_vec.fit_transform(H_tr_txt_raw)
    H_cal_txt = html_vec.transform(H_cal_txt_raw)
    H_te_txt = html_vec.transform(H_te_txt_raw)

    X_tr_s2 = hstack([X_tr_s1, csr_matrix(H_tr_num.values), H_tr_txt]).tocsr()
    X_cal_s2 = hstack([X_cal_s1, csr_matrix(H_cal_num.values), H_cal_txt]).tocsr()
    X_te_s2 = hstack([X_te_s1, csr_matrix(H_te_num.values), H_te_txt]).tocsr()
    s2_feat_ms = (time.perf_counter() - t_s2_feat) * 1000.0 / len(df)

    # Train Stage 2 LightGBM
    m2 = lgb.LGBMClassifier(
        n_estimators=300, learning_rate=0.05, num_leaves=31,
        subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=-1, verbose=-1
    )
    m2.fit(X_tr_s2, df_tr["y"].values)

    t_inf2 = time.perf_counter()
    p2_cal = m2.predict_proba(X_cal_s2)[:, 1]
    p2_te = m2.predict_proba(X_te_s2)[:, 1]
    inf2_ms_per_url = (time.perf_counter() - t_inf2) * 1000.0 / (len(df_cal) + len(df_te))

    y_cal = df_cal["y"].values
    y_te = df_te["y"].values

    # Split Conformal Calibration for Stage 1 Early-Exit (class-conditional Mondrian conformal)
    # Nonconformity score for benign (0): p1; for phish (1): 1 - p1
    alpha_s1 = 0.02  # allow at most ~2% error on early-exited samples
    q_benign = float(np.quantile(p1_cal[y_cal == 0], 1.0 - alpha_s1))  # if p1 >= q_benign -> confident phish
    q_phish = float(np.quantile(1.0 - p1_cal[y_cal == 1], 1.0 - alpha_s1))  # if (1-p1) >= q_phish -> confident benign
    t_low = 1.0 - q_phish
    t_high = q_benign

    # Cascade routing on test set
    need_stage2 = (p1_te > t_low) & (p1_te < t_high)
    p_cascade = np.where(need_stage2, p2_te, p1_te)

    # Stage 2 Conformal Selective Deferral to Human Analyst (target error <= 1% on auto-decided)
    alpha_s2 = 0.015
    q2_benign = float(np.quantile(p2_cal[y_cal == 0], 1.0 - alpha_s2))
    q2_phish = float(np.quantile(1.0 - p2_cal[y_cal == 1], 1.0 - alpha_s2))
    t2_low = 1.0 - q2_phish
    t2_high = q2_benign

    escalate_human = need_stage2 & (p2_te > t2_low) & (p2_te < t2_high)
    auto_mask = ~escalate_human
    auto_preds = (p_cascade[auto_mask] >= 0.5).astype(int)
    auto_acc = float(np.mean(auto_preds == y_te[auto_mask])) if auto_mask.sum() > 0 else 0.0
    auto_fpr = float(np.mean(auto_preds[y_te[auto_mask] == 0] == 1)) if (y_te[auto_mask] == 0).sum() > 0 else 0.0
    auto_fnr = float(np.mean(auto_preds[y_te[auto_mask] == 1] == 0)) if (y_te[auto_mask] == 1).sum() > 0 else 0.0

    # Cost model (conservative industry engineering estimate):
    # Stage 1 URL scoring = 1 unit (~$0.00001 CPU), Stage 2 headless crawl+HTML parse = 50 units (~$0.0005),
    # Human SOC triage = 500 units (~$0.005-$5 scaled; we report pure crawl-cost & combined compute savings separately)
    crawl_rate_cascade = float(np.mean(need_stage2))
    crawl_avoidance_pct = round((1.0 - crawl_rate_cascade) * 100.0, 2)
    escalation_rate_pct = round(float(np.mean(escalate_human)) * 100.0, 2)

    results = {
        "experiment_id": "EXP-01",
        "title": "Cost-Aware Two-Stage URL->HTML Cascade + Mondrian Split Conformal Deferral",
        "dataset": "DS-02-PHRESHPHISH (CC-BY-4.0, 2024-2025)",
        "split_protocol": {
            "type": "Strict Temporal + Apex-Domain Disjoint",
            "train_rows": int(len(df_tr)),
            "train_date_range": [str(df_tr["date"].min()), str(df_tr["date"].max())],
            "cal_rows_domain_disjoint": int(len(df_cal)),
            "test_rows_domain_disjoint": int(len(df_te)),
            "test_date_range": [str(df_te["date"].min()), str(df_te["date"].max())],
            "test_phish_rate": round(float(y_te.mean()), 4),
        },
        "baselines": {
            "B1_url_only_lgbm": {
                "pr_auc": round(float(average_precision_score(y_te, p1_te)), 4),
                "roc_auc": round(float(roc_auc_score(y_te, p1_te)), 4),
                "recall_at_fpr_1pct": round(recall_at_fpr(y_te, p1_te, 0.01), 4),
                "crawl_rate_pct": 0.0,
                "inference_ms_per_url": round(s1_feat_ms + inf1_ms_per_url, 3),
            },
            "B2_full_crawl_html_url_lgbm": {
                "pr_auc": round(float(average_precision_score(y_te, p2_te)), 4),
                "roc_auc": round(float(roc_auc_score(y_te, p2_te)), 4),
                "recall_at_fpr_1pct": round(recall_at_fpr(y_te, p2_te, 0.01), 4),
                "crawl_rate_pct": 100.0,
                "inference_ms_per_url": round(s1_feat_ms + s2_feat_ms + inf2_ms_per_url, 3),
            },
        },
        "proposed_conformal_cascade": {
            "stage1_conformal_thresholds": [round(t_low, 4), round(t_high, 4)],
            "stage2_deferral_thresholds": [round(t2_low, 4), round(t2_high, 4)],
            "pr_auc": round(float(average_precision_score(y_te, p_cascade)), 4),
            "roc_auc": round(float(roc_auc_score(y_te, p_cascade)), 4),
            "recall_at_fpr_1pct": round(recall_at_fpr(y_te, p_cascade, 0.01), 4),
            "crawl_rate_pct": round(crawl_rate_cascade * 100.0, 2),
            "crawl_avoidance_pct": crawl_avoidance_pct,
            "human_escalation_rate_pct": escalation_rate_pct,
            "auto_decided_accuracy": round(auto_acc, 4),
            "auto_decided_fpr": round(auto_fpr, 4),
            "auto_decided_fnr": round(auto_fnr, 4),
            "effective_compute_cost_vs_full_crawl_pct": round((1.0 + 50.0 * crawl_rate_cascade) / 51.0 * 100.0, 2),
        },
        "runtime_sec": round(time.perf_counter() - t0, 2),
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
