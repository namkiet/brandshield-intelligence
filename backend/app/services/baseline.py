from __future__ import annotations

import json
import re
import time
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

import idna
from rapidfuzz.distance import Levenshtein

from .url_guard import parse_ip_literal

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "brands.json"

_MULTI_PART_SUFFIXES = {
    "com.vn",
    "net.vn",
    "org.vn",
    "edu.vn",
    "gov.vn",
    "co.uk",
    "org.uk",
    "com.au",
    "co.jp",
    "co.kr",
    "com.sg",
    "com.my",
    "co.th",
    "com.ph",
    "com.tw",
    "com.hk",
    "co.id",
    "com.cn",
}

_CONFUSABLES = str.maketrans(
    {
        # Cyrillic
        "а": "a",
        "в": "b",
        "с": "c",
        "е": "e",
        "н": "h",
        "к": "k",
        "м": "m",
        "о": "o",
        "р": "p",
        "т": "t",
        "х": "x",
        "у": "y",
        "і": "i",
        "ј": "j",
        "ѕ": "s",
        "ԁ": "d",
        "һ": "h",
        "ӏ": "l",
        "ԛ": "q",
        "ԝ": "w",
        # Greek
        "α": "a",
        "β": "b",
        "ε": "e",
        "ι": "i",
        "κ": "k",
        "ν": "v",
        "ο": "o",
        "ρ": "p",
        "τ": "t",
        "υ": "u",
        "χ": "x",
        "ω": "w",
        # Leetspeak
        "0": "o",
        "1": "l",
        "3": "e",
        "4": "a",
        "5": "s",
        "6": "b",
        "7": "t",
        "8": "b",
        "9": "g",
        "@": "a",
        "$": "s",
    }
)
_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_ALNUM_ONLY = re.compile(r"[^a-z0-9]")


def strip_accents(value: str) -> str:
    value = value.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", value)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def normalize_text(value: str) -> str:
    value = strip_accents(value or "").lower()
    return _NON_ALNUM.sub(" ", value).strip()


def normalize_token(value: str) -> str:
    return _ALNUM_ONLY.sub("", strip_accents(value or "").lower())


def skeleton(value: str) -> str:
    value = strip_accents(value or "").lower().translate(_CONFUSABLES)
    return _ALNUM_ONLY.sub("", value)


def similarity(left: str, right: str) -> float:
    if not left or not right:
        return 0.0
    distance = Levenshtein.distance(left, right)
    return max(0.0, 1.0 - distance / max(len(left), len(right)))


def has_mixed_scripts(value: str) -> bool:
    has_latin = any("a" <= ch.lower() <= "z" for ch in value)
    has_confusable_script = any(
        "\u0400" <= ch <= "\u04ff" or "\u0370" <= ch <= "\u03ff" for ch in value
    )
    return has_latin and has_confusable_script


def registrable_domain(host: str) -> str:
    labels = host.lower().rstrip(".").split(".")
    if len(labels) <= 2:
        return ".".join(labels)
    suffix = ".".join(labels[-2:])
    if suffix in _MULTI_PART_SUFFIXES:
        return ".".join(labels[-3:])
    return suffix


def _contains(text: str, term: str) -> bool:
    if not term:
        return False
    if len(term) <= 3:
        return re.search(
            rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])",
            text,
        ) is not None
    return term in text


def _signal(
    code: str,
    severity: str,
    points: int,
    title: str,
    detail: str = "",
) -> dict:
    return {
        "code": code,
        "severity": severity,
        "points": int(points),
        "title": title,
        "detail": detail,
    }


class Tier1Analyzer:
    def __init__(self, data_path: Path | None = None) -> None:
        self.data_path = data_path or DATA_PATH
        self.reload()

    def reload(self) -> None:
        data = json.loads(self.data_path.read_text(encoding="utf-8"))
        self.brands = data.get("brands", [])
        self.brand_keywords = [
            (keyword, normalize_text(keyword)) for keyword in data.get("brand_keywords", [])
        ]
        self.categories = {
            category: [(keyword, normalize_text(keyword)) for keyword in keywords]
            for category, keywords in data.get("keyword_categories", {}).items()
        }
        self.suspicious_tlds = {tld.lower() for tld in data.get("suspicious_tlds", [])}
        self.scoring = data.get("scoring", {})
        self.weights = data.get("weights", {})

    def _weight(self, key: str, default: int) -> int:
        try:
            return int(self.weights.get(key, default))
        except (TypeError, ValueError):
            return default

    def analyze(
        self,
        *,
        host: str,
        url: str,
        dom: dict,
        tls: dict | None = None,
        duration_ms: float | None = None,
    ) -> dict:
        started = time.perf_counter()
        host = (host or "").lower().rstrip(".")
        parts = urlsplit(url)
        https = parts.scheme == "https"
        path_norm = normalize_text(parts.path)

        title = str(dom.get("title") or "")
        text = str(dom.get("text_excerpt") or "")
        title_norm = normalize_text(title)
        text_norm = normalize_text(text)

        registrable = registrable_domain(host)
        labels = host.split(".") if host else []
        sld = registrable.split(".")[0] if registrable else ""
        tld = registrable.split(".")[-1] if registrable else ""

        decoded_labels: list[str] = []
        for label in labels:
            if label.startswith("xn--"):
                try:
                    decoded_labels.append(idna.decode(label))
                except (idna.IDNAError, UnicodeError):
                    continue

        host_features = {
            "registrable_domain": registrable,
            "sld": sld,
            "tld": tld,
            "hyphens": sld.count("-"),
            "digits": sum(ch.isdigit() for ch in sld),
            "labels": len(labels),
            "is_punycode": any(label.startswith("xn--") for label in labels),
            "has_mixed_scripts": any(has_mixed_scripts(label) for label in decoded_labels),
            "suspicious_tld": tld in self.suspicious_tlds,
            "decoded_labels": decoded_labels,
            "https": https,
            "host_length": len(host),
        }

        keyword_hits = self._keyword_hits(title_norm, text_norm, path_norm)
        signals: list[dict] = []
        brand_match: dict | None = None

        official_brand = self._official_brand(host)
        if official_brand is not None:
            signals.append(
                _signal(
                    "OFFICIAL_DOMAIN",
                    "info",
                    0,
                    "Tên miền chính chủ",
                    f"{host} khớp allowlist của {official_brand['display_name']}.",
                )
            )
            if not https:
                signals.append(
                    _signal(
                        "NO_HTTPS",
                        "medium",
                        self._weight("no_https", 10),
                        "Không dùng HTTPS",
                        "Trang chính chủ nhưng kết nối không được mã hoá.",
                    )
                )
            brand_match = {
                "brand_id": official_brand["id"],
                "display_name": official_brand["display_name"],
                "official_domains": official_brand["official_domains"],
                "match_type": "official",
                "similarity": 1.0,
            }
        else:
            if parse_ip_literal(host) is not None:
                signals.append(
                    _signal(
                        "IP_LITERAL_HOST",
                        "high",
                        self._weight("ip_literal", 30),
                        "Truy cập bằng địa chỉ IP",
                        f"Host là IP literal ({host}) thay vì tên miền thương hiệu.",
                    )
                )

            if host_features["is_punycode"]:
                signals.append(
                    _signal(
                        "PUNYCODE_HOST",
                        "high",
                        self._weight("punycode", 20),
                        "Tên miền Punycode",
                        "Host chứa nhãn xn--, thường dùng cho ký tự đồng hình.",
                    )
                )
            if host_features["has_mixed_scripts"]:
                signals.append(
                    _signal(
                        "MIXED_SCRIPT_HOST",
                        "high",
                        self._weight("mixed_script", 15),
                        "Tên miền trộn bảng chữ cái",
                        "Host trộn ký tự Latin với Cyrillic/Greek — dấu hiệu homograph.",
                    )
                )

            best = None
            for brand in self.brands:
                evaluation = self._evaluate_brand(
                    brand=brand,
                    host=host,
                    registrable=registrable,
                    sld=sld,
                    labels=labels,
                    decoded_labels=decoded_labels,
                    title_norm=title_norm,
                    text_norm=text_norm,
                    path_norm=path_norm,
                )
                if evaluation is None:
                    continue
                if best is None or evaluation["points"] > best["points"]:
                    best = evaluation

            if best is not None:
                signals.extend(best["signals"])
                brand_match = best["match"]

            if tld in self.suspicious_tlds:
                signals.append(
                    _signal(
                        "SUSPICIOUS_TLD",
                        "medium",
                        self._weight("suspicious_tld", 10),
                        "Đuôi tên miền rủi ro cao",
                        f".{tld} thường bị lạm dụng cho chiến dịch phishing.",
                    )
                )

            if not https:
                signals.append(
                    _signal(
                        "NO_HTTPS",
                        "medium",
                        self._weight("no_https", 10),
                        "Không dùng HTTPS",
                        "Trang không có kết nối mã hoá.",
                    )
                )

            if host_features["hyphens"] >= 2:
                signals.append(
                    _signal(
                        "MANY_HYPHENS",
                        "low",
                        self._weight("many_hyphens", 6),
                        "Tên miền nhiều dấu gạch nối",
                        "Mẫu tên miền thường thấy ở trang giả mạo thương hiệu.",
                    )
                )
            if host_features["digits"] >= 3:
                signals.append(
                    _signal(
                        "MANY_DIGITS",
                        "low",
                        self._weight("many_digits", 6),
                        "Tên miền nhiều chữ số",
                        "Tên miền chứa nhiều chữ số, thường là biến thể tự sinh.",
                    )
                )
            if host_features["labels"] > 4:
                signals.append(
                    _signal(
                        "MANY_SUBDOMAINS",
                        "low",
                        self._weight("many_labels", 4),
                        "Nhiều tầng tên miền",
                        "Host có hơn 4 nhãn — cấu trúc thường gặp khi mạo danh.",
                    )
                )
            if len(host) > 40:
                signals.append(
                    _signal(
                        "LONG_HOST",
                        "low",
                        self._weight("long_host", 4),
                        "Tên miền dài bất thường",
                        f"Host dài {len(host)} ký tự.",
                    )
                )

            text_signals = self._text_signals(keyword_hits, title_norm, text_norm, path_norm)
            text_cap = self._weight("text_cap", 20)
            path_cap = self._weight("path_cap", 12)
            # Apply configured caps for path & text-only signals
            capped_text: list[dict] = []
            text_used = 0
            for sig in text_signals:
                pts = int(sig.get("points", 0))
                if sig.get("code") == "BRAND_IN_PATH":
                    pts = min(pts, path_cap)
                if text_used + pts > text_cap:
                    pts = max(0, text_cap - text_used)
                text_used += pts
                if pts > 0:
                    capped_text.append({**sig, "points": pts})
            signals.extend(capped_text)

        score = min(self._weight("max_score", 100), sum(s["points"] for s in signals))
        allowlist_cap = self._weight("allowlist_cap", 10)
        if official_brand is not None:
            score = min(score, allowlist_cap)

        impostor_threshold = int(self.scoring.get("impostor_threshold", 50))
        abstain_threshold = int(self.scoring.get("abstain_threshold", 25))
        if official_brand is not None:
            label = "BENIGN"
        elif score >= impostor_threshold:
            label = "IMPOSTOR"
        elif score >= abstain_threshold:
            label = "ABSTAIN"
        else:
            label = "BENIGN"

        elapsed = duration_ms
        if elapsed is None:
            elapsed = (time.perf_counter() - started) * 1000

        return {
            "score": int(score),
            "label": label,
            "allowlisted": official_brand is not None,
            "registrable_domain": registrable or None,
            "brand_match": brand_match,
            "signals": signals,
            "keyword_hits": keyword_hits,
            "host_features": host_features,
            "duration_ms": round(elapsed, 2),
        }

    def _official_brand(self, host: str) -> dict | None:
        for brand in self.brands:
            for domain in brand.get("official_domains", []):
                official = domain.lower().rstrip(".")
                if host == official or host.endswith("." + official):
                    return brand
        return None

    def _evaluate_brand(
        self,
        *,
        brand: dict,
        host: str,
        registrable: str,
        sld: str,
        labels: list[str],
        decoded_labels: list[str],
        title_norm: str,
        text_norm: str,
        path_norm: str,
    ) -> dict | None:
        brand_key = normalize_token(brand["id"])
        brand_skeleton = skeleton(brand_key)
        raw_sld = normalize_token(sld)
        sk_sld = skeleton(sld)
        signals: list[dict] = []
        match_type: str | None = None
        match_similarity = 0.0

        homograph_hit = False
        for decoded in decoded_labels:
            decoded_skeleton = skeleton(decoded)
            if brand_skeleton and brand_skeleton in decoded_skeleton:
                homograph_hit = True
                break

        if homograph_hit:
            signals.append(
                _signal(
                    "HOMOGRAPH_BRAND",
                    "high",
                    self._weight("homograph", 40),
                    "Ký tự đồng hình mạo danh thương hiệu",
                    f"Tên miền Punycode giải mã thành ký tự gần giống '{brand_key}'.",
                )
            )
            match_type = "homograph"
            match_similarity = 1.0
        elif raw_sld == brand_key:
            signals.append(
                _signal(
                    "EXACT_BRAND_OTHER_TLD",
                    "high",
                    self._weight("exact_brand_other_tld", 50),
                    "Dùng đúng tên thương hiệu trên tên miền khác",
                    f"{registrable} không nằm trong allowlist của {brand['display_name']}.",
                )
            )
            match_type = "exact_brand_other_tld"
            match_similarity = 1.0
        elif brand_skeleton and sk_sld == brand_skeleton:
            signals.append(
                _signal(
                    "TYPOSQUAT_LEET",
                    "high",
                    self._weight("typosquat_high", 45),
                    "Biến thể typo/leetspeak của thương hiệu",
                    f"'{sld}' sau khi chuẩn hoá thành '{sk_sld}', trùng '{brand_key}'.",
                )
            )
            match_type = "typosquat"
            match_similarity = 1.0
        elif brand_skeleton and (
            (len(brand_skeleton) > 4 and brand_skeleton in sk_sld)
            or (
                len(brand_skeleton) <= 4
                and any(
                    skeleton(part) == brand_skeleton
                    for part in re.split(r"[-_0-9]+", sld.lower())
                    if part
                )
            )
        ):
            signals.append(
                _signal(
                    "BRAND_IN_DOMAIN",
                    "high",
                    self._weight("brand_in_domain", 35),
                    "Tên thương hiệu nằm trong tên miền lạ",
                    f"'{sld}' chứa '{brand_key}' nhưng {registrable} không chính chủ.",
                )
            )
            match_type = "brand_in_domain"
            match_similarity = 1.0
        else:
            registrable_labels = registrable.split(".") if registrable else []
            prefix_count = max(0, len(labels) - len(registrable_labels))
            prefix_labels = labels[:prefix_count] if prefix_count else []
            if any(
                brand_skeleton and brand_skeleton in skeleton(label)
                for label in prefix_labels
            ):
                signals.append(
                    _signal(
                        "BRAND_IN_SUBDOMAIN",
                        "high",
                        self._weight("brand_in_subdomain", 35),
                        "Thương hiệu bị đặt trong subdomain",
                        f"Host {host} dùng '{brand_key}' như subdomain của {registrable}.",
                    )
                )
                match_type = "brand_in_subdomain"
                match_similarity = 1.0
            else:
                match_similarity = similarity(sk_sld, brand_skeleton)
                if match_similarity >= 0.8:
                    signals.append(
                        _signal(
                            "TYPOSQUAT_HIGH",
                            "high",
                            self._weight("typosquat_high", 45),
                            "Tên miền gần giống thương hiệu",
                            f"'{sld}' giống '{brand_key}' {match_similarity:.0%}.",
                        )
                    )
                    match_type = "typosquat"
                elif match_similarity >= 0.65:
                    signals.append(
                        _signal(
                            "TYPOSQUAT_MEDIUM",
                            "medium",
                            self._weight("typosquat_medium", 20),
                            "Tên miền có nét giống thương hiệu",
                            f"'{sld}' giống '{brand_key}' {match_similarity:.0%}.",
                        )
                    )
                    match_type = "typosquat"

        brand_terms = [normalize_text(keyword) for keyword in brand.get("keywords", [])]
        if match_type is None:
            if any(_contains(title_norm, term) for term in brand_terms):
                match_type = "brand_in_title"
                match_similarity = 0.0
            elif any(_contains(text_norm, term) for term in brand_terms):
                match_type = "brand_in_text"
                match_similarity = 0.0

        if any(_contains(path_norm, term) for term in brand_terms):
            signals.append(
                _signal(
                    "BRAND_IN_PATH",
                    "low",
                    self._weight("brand_in_path", 4),
                    "Đường dẫn nhắc tới thương hiệu",
                    f"Path chứa từ khoá của {brand['display_name']}.",
                )
            )
            if match_type is None:
                match_type = "brand_in_path"

        if match_type is None:
            return None

        return {
            "points": sum(signal["points"] for signal in signals),
            "signals": signals,
            "match": {
                "brand_id": brand["id"],
                "display_name": brand["display_name"],
                "official_domains": brand.get("official_domains", []),
                "match_type": match_type,
                "similarity": round(match_similarity, 3),
            },
        }

    def _keyword_hits(
        self,
        title_norm: str,
        text_norm: str,
        path_norm: str,
    ) -> dict[str, list[str]]:
        combined = f"{title_norm} {text_norm} {path_norm}"
        hits: dict[str, list[str]] = {category: [] for category in self.categories}
        hits["brand"] = []

        for category, entries in self.categories.items():
            for display, term in entries:
                if _contains(combined, term) and display not in hits[category]:
                    hits[category].append(display)
                    if len(hits[category]) >= 10:
                        break

        for display, term in self.brand_keywords:
            if _contains(combined, term) and display not in hits["brand"]:
                hits["brand"].append(display)
                if len(hits["brand"]) >= 10:
                    break
        return hits

    def _text_signals(
        self,
        hits: dict[str, list[str]],
        title_norm: str,
        text_norm: str,
        path_norm: str,
    ) -> list[dict]:
        signals: list[dict] = []
        config = (
            ("credential", "CREDENTIAL_KEYWORDS", "high", "credential_keyword", 6, "Từ khoá thu thập thông tin đăng nhập"),
            ("urgency", "URGENCY_KEYWORDS", "medium", "urgency_keyword", 6, "Từ khoá hối thúc/khẩn cấp"),
            ("reward", "REWARD_KEYWORDS", "medium", "reward_keyword", 6, "Từ khoá quà tặng/trúng thưởng"),
            ("banking", "BANKING_KEYWORDS", "low", "banking_keyword", 4, "Từ khoá ngân hàng/tài chính"),
        )
        for category, code, severity, weight_key, default, title in config:
            values = hits.get(category) or []
            if values:
                signals.append(
                    _signal(
                        code,
                        severity,
                        self._weight(weight_key, default),
                        title,
                        ", ".join(values[:6]),
                    )
                )

        title_brand = [
            display
            for display, term in self.brand_keywords
            if _contains(title_norm, term)
        ]
        if title_brand:
            signals.append(
                _signal(
                    "BRAND_IN_TITLE",
                    "medium",
                    self._weight("title_brand", 8),
                    "Tiêu đề nhắc tới thương hiệu",
                    ", ".join(title_brand[:6]),
                )
            )

        text_brand = [
            display
            for display, term in self.brand_keywords
            if _contains(text_norm, term)
        ]
        if text_brand:
            signals.append(
                _signal(
                    "BRAND_CONTEXT",
                    "low",
                    self._weight("brand_context", 8),
                    "Nội dung nhắc tới thương hiệu",
                    ", ".join(text_brand[:6]),
                )
            )
        return signals
