import contractJson from "@/data/api_contract.json";
import { parseUrlParts } from "@/lib/utils";
import type {
  BenchmarkReport,
  QuickSamplePill,
  ScanResult,
  ScanSource,
  Verdict,
} from "@/lib/types";

const USER_TAG_BY_ID: Record<string, { label: string; userTag: string }> = {
  mock_1: {
    label: "Ca 1: Nhận thưởng giả MoMo + 6 ô OTP",
    userTag: "Giả logo + đòi OTP",
  },
  mock_2: {
    label: "Ca 2: Tên miền nhái m0mo-quatang",
    userTag: "Nhái chữ tên miền",
  },
  mock_3: {
    label: "Ca 3: PayLater đếm ngược + CCCD",
    userTag: "Hối thúc + đòi CCCD",
  },
  mock_4: {
    label: "Ca 4: Sinh trắc học Ngân hàng đối tác",
    userTag: "Giả mạo ngân hàng",
  },
  mock_5: {
    label: "Ca 5: Trang khóa ví gài bẫy đánh lừa AI",
    userTag: "Chống bẫy Prompt Injection",
  },
  mock_6: {
    label: "Ca 6: Bài báo tin tức có ảnh logo MoMo",
    userTag: "Tin tức hợp pháp",
  },
  mock_7: {
    label: "Ca 7: Cửa hàng chấp nhận thanh toán",
    userTag: "Cửa hàng hợp lệ",
  },
  mock_8: {
    label: "Ca 8: Trang khuyến mãi thông tin mập mờ",
    userTag: "Cần chuyên viên kiểm tra",
  },
};

export const QUICK_SAMPLE_PILLS: QuickSamplePill[] =
  contractJson.mock_data.quick_sample_pills.map((pill) => {
    const mapped = USER_TAG_BY_ID[pill.id];
    return {
      id: pill.id,
      label: mapped ? mapped.label : pill.label,
      url: pill.url,
      expected_verdict: pill.expected_verdict as Verdict,
      category: pill.category,
      user_tag: mapped ? mapped.userTag : pill.category,
    };
  });

export const INITIAL_MOCK_CASES: ScanResult[] = contractJson.mock_data
  .cases as ScanResult[];

export const MOCK_BENCHMARK: BenchmarkReport = contractJson.mock_data
  .benchmark as BenchmarkReport;

const FIELD_LABELS_VI: Record<string, string> = {
  phone: "Số điện thoại",
  otp_6_digits: "Mã OTP 6 số",
  pin_6_digits: "Mã PIN 6 số",
  password: "Mật khẩu",
  cccd: "Số CCCD",
  card: "Thông tin thẻ",
};

export const SOURCE_META: Record<
  ScanSource,
  { label: string; short: string; description: string }
> = {
  CT_LOGS: {
    label: "CT Logs",
    short: "CT_LOGS",
    description: "Phát hiện chủ động từ Certificate Transparency / Watchlist",
  },
  CSKH_REPORT: {
    label: "CSKH Report",
    short: "CSKH_REPORT",
    description: "Báo cáo lừa đảo từ khách hàng & ticket CSKH MoMo",
  },
  QR_GATEWAY: {
    label: "QR Gateway",
    short: "QR_GATEWAY",
    description: "URL giải mã từ camera QR / luồng đối tác thanh toán MoMo",
  },
  THREAT_INTEL: {
    label: "Threat Intel",
    short: "THREAT_INTEL",
    description: "Nguồn tình báo liên ngành (VNCERT, PhishTank, OpenPhish)",
  },
  QUICK_CHECK: {
    label: "On-Demand",
    short: "QUICK_CHECK",
    description: "Tra cứu đơn lẻ của CSKH/SecOps hoặc test mẫu BGK",
  },
};

export const SIMULATED_FEED_PRESETS: Array<{
  url: string;
  source: ScanSource;
}> = [
  {
    url: "https://namkiet.github.io/brandshield-intelligence/case-1-momo-otp-impostor/",
    source: "CSKH_REPORT",
  },
  {
    url: "https://namkiet.github.io/brandshield-intelligence/case-2-typosquat-m0mo/",
    source: "CT_LOGS",
  },
  {
    url: "https://namkiet.github.io/brandshield-intelligence/case-3-paylater-urgency/",
    source: "CSKH_REPORT",
  },
  {
    url: "https://namkiet.github.io/brandshield-intelligence/case-4-partner-bank-biometric/",
    source: "QR_GATEWAY",
  },
  {
    url: "https://namkiet.github.io/brandshield-intelligence/case-5-prompt-injection/",
    source: "THREAT_INTEL",
  },
  {
    url: "https://namkiet.github.io/brandshield-intelligence/case-6-news-hard-negative/",
    source: "THREAT_INTEL",
  },
  {
    url: "https://namkiet.github.io/brandshield-intelligence/case-7-merchant-benign/",
    source: "QR_GATEWAY",
  },
  {
    url: "https://namkiet.github.io/brandshield-intelligence/case-8-ambiguous-abstain/",
    source: "QUICK_CHECK",
  },
];

export interface ConsumerGuidance {
  badgeLabel: string;
  toneClass: string;
  dotColor: string;
  domainNote: string;
  actionTitle: string;
  actionText: string;
}

export function getConsumerGuidance(result: ScanResult): ConsumerGuidance {
  const verdict = result.decision.verdict;
  const fields = (result.signals.layer3_intention.sensitive_fields ?? []).map(
    (f) => FIELD_LABELS_VI[f] ?? f
  );
  const brand = result.signals.layer2_visual.detected_brand || "MoMo";
  const domain = result.signals.layer1_lexical.registered_domain;
  const allowlisted = result.signals.layer1_lexical.is_allowlisted;

  if (verdict === "IMPOSTOR_SUSPECTED") {
    return {
      badgeLabel: "Nguy cơ giả mạo thương hiệu cao",
      toneClass: "bs-badge-imp",
      dotColor: "var(--bs-imp-dot)",
      domainNote: !allowlisted
        ? `${domain} không thuộc Allowlist chính thức của hệ sinh thái ${brand} (momo.vn)`
        : `${domain} thuộc danh sách chính thức`,
      actionTitle: "Khuyến nghị xử lý: Chuyển hàng đợi SecOps & cảnh báo ngay",
      actionText: fields.length
        ? `Phát hiện dấu hiệu thu thập ${fields.join(", ")} ngoài tên miền chính chủ. Đưa vào hàng đợi SecOps xác minh để chặn điểm chạm MoMo và gửi Takedown.`
        : `Phát hiện dấu hiệu mạo danh ${brand}. Không nhập thông tin hay giao dịch; chuyển chuyên viên SecOps xác nhận và xuất Evidence Pack SHA-256.`,
    };
  }

  if (verdict === "ABSTAIN_NEEDS_REVIEW") {
    return {
      badgeLabel: "Cần chuyên viên xác minh",
      toneClass: "bs-badge-abs",
      dotColor: "var(--bs-abs-dot)",
      domainNote: `${domain} chưa nằm trong Allowlist chính chủ của ${brand}`,
      actionTitle: "Cổng Abstain: Tạm giữ chuyển chuyên viên SecOps kiểm tra",
      actionText:
        "Hệ thống chưa đủ cơ sở khẳng định có giả mạo thương hiệu hay không. Đẩy vào hàng đợi SecOps đối chiếu thủ công để tránh chặn nhầm đối tác/merchant.",
    };
  }

  return {
    badgeLabel: "Chưa phát hiện dấu hiệu giả mạo thương hiệu",
    toneClass: "bs-badge-ben",
    dotColor: "var(--bs-ben-dot)",
    domainNote: allowlisted
      ? `${domain} là tên miền chính chủ hợp pháp`
      : `${domain} chưa ghi nhận biểu mẫu thu thập tài chính rủi ro cao (OTP/PIN/CCCD)`,
    actionTitle: "Chưa phát hiện dấu hiệu giả mạo thương hiệu",
    actionText:
      "Kết luận này không đồng nghĩa bảo chứng an toàn tuyệt đối. Chuyên viên có thể đánh dấu 'Không phải mạo danh' để giảm False Takedown; vẫn chỉ nên đăng nhập ví trong app MoMo.",
  };
}

const SYNTHETIC_PILL_DETAILS: Record<
  string,
  {
    case_id: string;
    risk_score: number;
    l1_score: number;
    l2_sim: number;
    l3_score: number;
    brand: string | null;
    fields: string[];
    urgency: string[];
    summary_vi: string;
    bullets: string[];
    rules: string[];
    screenshot_url?: string;
    logo_bbox?: {
      x: number;
      y: number;
      w: number;
      h: number;
      label: string;
      confidence: number;
    };
    form_bbox?: {
      x: number;
      y: number;
      w: number;
      h: number;
      label: string;
      confidence: number;
    };
    biometric_bbox?: {
      x: number;
      y: number;
      w: number;
      h: number;
      label: string;
      confidence: number;
    } | null;
  }
> = {
  mock_2: {
    case_id: "case_20261127_002",
    risk_score: 94.2,
    l1_score: 0.89,
    l2_sim: 0.91,
    l3_score: 0.92,
    brand: "MoMo",
    fields: ["phone", "otp_6_digits"],
    urgency: ["Nhận quà tri ân ngay hôm nay"],
    summary_vi:
      "Tên miền sử dụng ký tự thay thế gần giống thương hiệu (m0mo-quatang) kèm logo MoMo và biểu mẫu thu thập SĐT + OTP 6 số.",
    bullets: [
      "Tầng 1 phát hiện typosquatting 'm0mo-quatang' (tương đồng 0.89) ngoài danh sách Allowlist.",
      "Tầng 2 xác nhận logo MoMo ở đầu trang trên tên miền lạ (0.91).",
      "Tầng 3 phát hiện biểu mẫu yêu cầu nhập Số điện thoại và Mã OTP 6 số.",
    ],
    rules: ["LEXICAL_TYPOSQUATTING", "VISUAL_BRAND_DOMAIN_MISMATCH", "CREDENTIAL_HARVESTING_OTP_FORM"],
  },
  mock_3: {
    case_id: "case_20261127_003",
    risk_score: 96.1,
    l1_score: 0.68,
    l2_sim: 0.9,
    l3_score: 0.96,
    brand: "MoMo PayLater",
    fields: ["phone", "cccd", "pin_6_digits"],
    urgency: ["Ví Trả Sau sẽ bị khóa vĩnh viễn sau 04:59"],
    summary_vi:
      "Trang giả mạo thông báo nâng hạn mức / mở khóa Ví Trả Sau kèm đồng hồ đếm ngược gây hoảng loạn và đòi CCCD + mã PIN.",
    bullets: [
      "Đồng hồ đếm ngược ép thao tác khẩn cấp trong 5 phút.",
      "Biểu mẫu yêu cầu nhập Số CCCD, Số điện thoại và Mã PIN 6 số.",
      "Hiển thị nhận diện Ví Trả Sau MoMo trên tên miền không chính chủ.",
    ],
    rules: ["VISUAL_BRAND_DOMAIN_MISMATCH", "URGENCY_COUNTDOWN_PRESSURE", "CREDENTIAL_HARVESTING_CCCD_PIN"],
  },
  mock_4: {
    case_id: "case_20261127_004",
    risk_score: 92.5,
    l1_score: 0.61,
    l2_sim: 0.88,
    l3_score: 0.93,
    brand: "Vietcombank / MoMo Partner",
    fields: ["phone", "cccd", "password"],
    urgency: ["Cập nhật sinh trắc học bắt buộc trước 24h"],
    summary_vi:
      "Trang giả mạo liên kết ngân hàng đối tác yêu cầu xác thực sinh trắc học để đánh cắp mật khẩu đăng nhập và số CCCD.",
    bullets: [
      "Nhận diện bộ thương hiệu ngân hàng đối tác trên tên miền không thuộc Allowlist.",
      "Biểu mẫu thu thập Mật khẩu ngân hàng, Số điện thoại và Số CCCD.",
      "Chuyển hướng hành động form ra máy chủ bên ngoài.",
    ],
    rules: ["MULTI_BRAND_IMPERSONATION", "CREDENTIAL_HARVESTING_PASSWORD_CCCD"],
    screenshot_url: "/mock-assets/screenshots/case_004.png",
    logo_bbox: {
      x: 0.058,
      y: 0.06,
      w: 0.03,
      h: 0.06,
      label: "BRAND MISMATCH",
      confidence: 0.88,
    },
    form_bbox: {
      x: 0.55,
      y: 0.18,
      w: 0.37,
      h: 0.8,
      label: "CREDENTIAL FORM",
      confidence: 0.93,
    },
    biometric_bbox: {
      x: 0.235,
      y: 0.62,
      w: 0.14,
      h: 0.24,
      label: "BIOMETRIC CAMERA",
      confidence: 0.9,
    },
  },
  mock_7: {
    case_id: "case_20261127_007",
    risk_score: 11.5,
    l1_score: 0.24,
    l2_sim: 0.78,
    l3_score: 0.06,
    brand: "MoMo",
    fields: [],
    urgency: [],
    summary_vi:
      "Trang giới thiệu cửa hàng có huy hiệu 'Chấp nhận thanh toán MoMo', không chứa form nhập mật khẩu, OTP hay CCCD.",
    bullets: [
      "Có logo chấp nhận thanh toán MoMo nhưng đặt ở góc chân trang giới thiệu cửa hàng.",
      "Tầng 3 xác nhận không có bất kỳ ô nhập OTP, PIN, mật khẩu hay CCCD (0.06).",
      "Loại trừ cảnh báo giả (False Positive) cho điểm bán hợp pháp.",
    ],
    rules: ["MERCHANT_ACCEPTANCE_BADGE_NO_CREDENTIAL_FORM"],
  },
};

export function buildMockScanResult(
  rawUrl: string,
  source: ScanSource = "QUICK_CHECK",
  existingCases: ScanResult[] = INITIAL_MOCK_CASES
): ScanResult {
  const normalized = rawUrl.trim();
  const matchedCase = existingCases.find(
    (c) => c.input_url === normalized || c.capture.final_url === normalized
  );
  if (matchedCase) {
    return matchedCase;
  }

  const pill = QUICK_SAMPLE_PILLS.find((p) => p.url === normalized);
  const { host } = parseUrlParts(normalized);
  const preset = pill ? SYNTHETIC_PILL_DETAILS[pill.id] : undefined;

  if (preset && pill) {
    const prob = Number((preset.risk_score / 100).toFixed(3));
    const isImpostor = pill.expected_verdict === "IMPOSTOR_SUSPECTED";
    return {
      case_id: preset.case_id,
      scanned_at: "2026-11-27T16:35:00+07:00",
      input_url: normalized,
      source,
      capture: {
        status: "OK",
        final_url: normalized,
        redirect_chain: [normalized],
        http_status: 200,
        tls_valid: true,
        tls_issuer: "DigiCert Global G2 TLS RSA SHA256 2020 CA1",
        screenshot_url: preset.screenshot_url ?? "/mock-assets/screenshots/case_001.png",
        official_reference_url: "/mock-assets/brands/momo_official.png",
        capture_ms: 1790,
      },
      signals: {
        layer1_lexical: {
          registered_domain: host,
          is_allowlisted: false,
          matched_brand_lexical: isImpostor ? "MoMo" : null,
          typosquat_similarity: preset.l1_score,
          homograph_detected: false,
          suspicious_keywords: isImpostor ? ["xac-thuc", "qua-tang"] : ["thanh-toan"],
          suspicious_tld: false,
          baseline_score: preset.l1_score,
          baseline_verdict: preset.l1_score >= 0.6 ? "IMPOSTOR_SUSPECTED" : "BENIGN",
        },
        layer2_visual: {
          detected_brand: preset.brand,
          visual_similarity: preset.l2_sim,
          brand_domain_mismatch: isImpostor,
          matched_reference: "reference_brands/momo/logo_primary.png",
          logo_bbox: preset.logo_bbox ?? {
            x: 0.42,
            y: 0.08,
            w: 0.16,
            h: 0.11,
            label: isImpostor ? "BRAND MISMATCH" : "BRAND REFERENCE",
            confidence: preset.l2_sim,
          },
          visual_latency_ms: 228,
        },
        layer3_intention: {
          has_credential_form: preset.fields.length > 0,
          sensitive_fields: preset.fields,
          external_form_action: isImpostor,
          urgency_cues: preset.urgency,
          intention_score: preset.l3_score,
          form_bbox:
            preset.form_bbox ??
            (preset.fields.length > 0
              ? {
                  x: 0.31,
                  y: 0.34,
                  w: 0.38,
                  h: 0.42,
                  label: "CREDENTIAL FORM",
                  confidence: preset.l3_score,
                }
              : null),
          biometric_bbox: preset.biometric_bbox ?? null,
        },
      },
      decision: {
        verdict: pill.expected_verdict,
        risk_score: preset.risk_score,
        calibrated_prob: prob,
        confidence: isImpostor ? prob : Number((1 - prob).toFixed(3)),
        abstain_reason: null,
        triggered_rules: preset.rules,
      },
      evidence_summary: {
        summary_vi: preset.summary_vi,
        evidence_bullets: preset.bullets,
        recommended_action: isImpostor
          ? "Chuyển chuyên viên SecOps xác nhận cảnh báo sớm và lập hồ sơ yêu cầu chặn tên miền."
          : "Không cần gỡ trang; đánh dấu 'Không phải mạo danh' (Chưa phát hiện dấu hiệu giả mạo) để giảm tỷ lệ False Takedown.",
        sha256_hash: "a665a45920422f9d417e4867efdc4fb8a04a1f3fff1fa07e998e86f7f7a27ae3",
        prompt_injection_detected: false,
      },
      review: {
        status: "PENDING",
        analyst_note: "",
        reviewed_by: null,
        reviewed_at: null,
      },
    };
  }

  // Fallback for arbitrary custom URLs pasted by judges in Mock Mode
  const allowlisted = host === "momo.vn" || host.endsWith(".momo.vn");
  const looksSuspicious = /m0mo|momo|otp|pin|paylater|nhan-qua|xac-thuc/i.test(normalized) && !allowlisted;
  const verdict: Verdict = allowlisted
    ? "BENIGN"
    : looksSuspicious
      ? "IMPOSTOR_SUSPECTED"
      : "ABSTAIN_NEEDS_REVIEW";
  const riskScore = allowlisted ? 5.0 : looksSuspicious ? 87.5 : 51.0;
  const prob = Number((riskScore / 100).toFixed(3));
  const suffix = String(Math.floor(100 + Math.random() * 899));

  return {
    case_id: `case_20261127_${suffix}`,
    scanned_at: "2026-11-27T16:40:00+07:00",
    input_url: normalized,
    source,
    capture: {
      status: "OK",
      final_url: normalized,
      redirect_chain: [normalized],
      http_status: 200,
      tls_valid: normalized.startsWith("https://"),
      tls_issuer: normalized.startsWith("https://")
        ? "Let's Encrypt / DigiCert TLS"
        : null,
      screenshot_url:
        verdict === "IMPOSTOR_SUSPECTED"
          ? "/mock-assets/screenshots/case_001.png"
          : "/mock-assets/screenshots/case_008.png",
      official_reference_url: "/mock-assets/brands/momo_official.png",
      capture_ms: 1680,
    },
    signals: {
      layer1_lexical: {
        registered_domain: host,
        is_allowlisted: allowlisted,
        matched_brand_lexical: looksSuspicious ? "MoMo" : null,
        typosquat_similarity: looksSuspicious ? 0.76 : 0.16,
        homograph_detected: false,
        suspicious_keywords: looksSuspicious ? ["xac-thuc"] : [],
        suspicious_tld: /\.(xyz|top|click)$/i.test(host),
        baseline_score: looksSuspicious ? 0.72 : allowlisted ? 0.04 : 0.38,
        baseline_verdict: looksSuspicious ? "IMPOSTOR_SUSPECTED" : "BENIGN",
      },
      layer2_visual: {
        detected_brand: allowlisted ? "MoMo" : looksSuspicious ? "MoMo" : null,
        visual_similarity: allowlisted ? 0.96 : looksSuspicious ? 0.85 : 0.52,
        brand_domain_mismatch: looksSuspicious,
        matched_reference: "reference_brands/momo/logo_primary.png",
        logo_bbox: {
          x: 0.42,
          y: 0.08,
          w: 0.16,
          h: 0.11,
          label: looksSuspicious ? "BRAND MISMATCH" : "UNCERTAIN BRAND",
          confidence: looksSuspicious ? 0.85 : 0.52,
        },
        visual_latency_ms: 220,
      },
      layer3_intention: {
        has_credential_form: looksSuspicious,
        sensitive_fields: looksSuspicious ? ["phone", "otp_6_digits"] : [],
        external_form_action: looksSuspicious,
        urgency_cues: looksSuspicious ? ["Xác nhận tài khoản ngay"] : [],
        intention_score: looksSuspicious ? 0.86 : allowlisted ? 0.05 : 0.46,
        form_bbox: looksSuspicious
          ? {
              x: 0.31,
              y: 0.34,
              w: 0.38,
              h: 0.42,
              label: "CREDENTIAL FORM",
              confidence: 0.86,
            }
          : null,
      },
    },
    decision: {
      verdict,
      risk_score: riskScore,
      calibrated_prob: prob,
      confidence: verdict === "BENIGN" ? 0.95 : prob,
      abstain_reason:
        verdict === "ABSTAIN_NEEDS_REVIEW"
          ? "Xác suất hiệu chỉnh nằm trong vùng bất định [0.25, 0.75] ở chế độ Mock-First; cần chuyên viên xác minh thêm."
          : null,
      triggered_rules:
        verdict === "IMPOSTOR_SUSPECTED"
          ? ["MOCK_SUSPICIOUS_URL_PATTERN"]
          : verdict === "BENIGN"
            ? ["ALLOWLISTED_OFFICIAL_DOMAIN"]
            : ["ABSTAIN_UNCERTAIN_PROBABILITY_BAND"],
    },
    evidence_summary: {
      summary_vi: allowlisted
        ? `Tên miền ${host} thuộc danh sách chính chủ đã xác thực (Allowlist).`
        : looksSuspicious
          ? `Đường dẫn trên ${host} chứa dấu hiệu mạo danh từ khóa thương hiệu ngoài Allowlist.`
          : `Đường dẫn trên ${host} chưa đủ tín hiệu để kết luận tự động ở chế độ Mock-First; chuyển hàng đợi SecOps xem xét.`,
      evidence_bullets: [
        `Tên miền kiểm tra: ${host} (${allowlisted ? "thuộc Allowlist" : "ngoài Allowlist"}).`,
        `Kết quả mô phỏng từ frontend Mock-First (bật Backend thật ở K3.1 để chụp trang trực tiếp).`,
        "Mã SHA-256 khóa toàn vẹn gói bằng chứng.",
      ],
      recommended_action:
        verdict === "BENIGN"
          ? "Chưa phát hiện dấu hiệu giả mạo thương hiệu; có thể đánh dấu 'Không phải mạo danh'."
          : "Chuyển hàng đợi SecOps xác minh thủ công.",
      sha256_hash: "c3ab8ff13720e8ad9047dd39466b3c8974e592c2fa383d4a3960714caef0c4f2",
      prompt_injection_detected: false,
    },
    review: {
      status: "PENDING",
      analyst_note: "",
      reviewed_by: null,
      reviewed_at: null,
    },
  };
}
