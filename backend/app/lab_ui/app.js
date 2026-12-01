(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  let currentCase = null;
  let timerId = null;

  async function checkHealth() {
    const pill = $("health-pill");
    try {
      const res = await fetch("/health");
      const data = await res.json();
      pill.textContent = `Backend: ${data.status} | Chromium: ${data.chromium_ready} | ONNX: ${data.onnx_ready}`;
      pill.classList.toggle("ok", data.status === "ok");
    } catch {
      pill.textContent = "Backend unreachable";
    }
  }

  function setLoading(on) {
    $("scan-btn").disabled = on;
    $("loading-box").classList.toggle("hidden", !on);
    if (on) {
      $("error-box").classList.add("hidden");
      $("result-section").classList.add("hidden");
      const start = Date.now();
      clearInterval(timerId);
      timerId = setInterval(() => {
        $("loading-timer").textContent = `${((Date.now() - start) / 1000).toFixed(1)}s`;
      }, 100);
    } else {
      clearInterval(timerId);
      timerId = null;
    }
  }

  function renderKV(container, pairs) {
    container.replaceChildren(
      ...pairs.map(([k, v]) => {
        const div = document.createElement("div");
        const label = document.createElement("span");
        label.className = "muted";
        label.textContent = `${k}: `;
        const val = document.createElement("strong");
        val.textContent = String(v ?? "—");
        div.appendChild(label);
        div.appendChild(val);
        return div;
      })
    );
  }

  function drawBbox(layer, box, cls) {
    if (!box) return;
    const div = document.createElement("div");
    div.className = `bbox ${cls}`;
    div.style.left = `${box.x * 100}%`;
    div.style.top = `${box.y * 100}%`;
    div.style.width = `${box.w * 100}%`;
    div.style.height = `${box.h * 100}%`;

    const label = document.createElement("span");
    label.className = "bbox-label";
    label.textContent = `${box.label} (${Math.round(box.confidence * 100)}%)`;
    if (box.y < 0.06) label.style.top = "100%";
    div.appendChild(label);
    layer.appendChild(div);
  }

  function renderCase(data) {
    currentCase = data;
    $("error-box").classList.add("hidden");
    $("result-section").classList.remove("hidden");

    const badge = $("verdict-badge");
    badge.textContent = data.decision.verdict;
    badge.className = `verdict-badge ${data.decision.verdict}`;

    $("result-domain").textContent =
      data.signals.layer1_lexical.registered_domain || data.input_url;
    $("risk-score").textContent = data.decision.risk_score;
    $("summary-vi").textContent = data.evidence_summary.summary_vi;

    const bulletsEl = $("evidence-bullets");
    bulletsEl.replaceChildren(
      ...(data.evidence_summary.evidence_bullets || []).map((b) => {
        const li = document.createElement("li");
        li.textContent = b;
        return li;
      })
    );

    $("meta-case-id").textContent = data.case_id;
    $("meta-capture").textContent = `${data.capture.status} (${data.capture.capture_ms} ms)`;
    $("meta-tls").textContent = data.capture.tls_valid
      ? `Valid (${data.capture.tls_issuer || "CA"})`
      : "Invalid / None";
    $("meta-sha").textContent = data.evidence_summary.sha256_hash;

    const l1 = data.signals.layer1_lexical;
    renderKV($("tier1-info"), [
      ["Domain", l1.registered_domain],
      ["Allowlisted", l1.is_allowlisted],
      ["Matched Brand", l1.matched_brand_lexical],
      ["Typosquat Sim", l1.typosquat_similarity],
      ["Homograph", l1.homograph_detected],
      ["Suspicious TLD", l1.suspicious_tld],
      ["Baseline Score", l1.baseline_score],
      ["Keywords", (l1.suspicious_keywords || []).join(", ") || "—"],
    ]);

    const l2 = data.signals.layer2_visual;
    renderKV($("tier2-info"), [
      ["Detected Brand", l2.detected_brand],
      ["Visual Similarity", l2.visual_similarity],
      ["Domain Mismatch", l2.brand_domain_mismatch],
      ["Reference", l2.matched_reference],
      ["Latency", `${l2.visual_latency_ms} ms`],
    ]);

    const l3 = data.signals.layer3_intention;
    renderKV($("tier3-info"), [
      ["Has Credential Form", l3.has_credential_form],
      ["Sensitive Fields", (l3.sensitive_fields || []).join(", ") || "—"],
      ["External Action", l3.external_form_action],
      ["Urgency Cues", (l3.urgency_cues || []).join(", ") || "—"],
      ["Modal / Popup", `${l3.has_modal} (form: ${l3.modal_credential_form})`],
      ["QR Codes", (data.capture.qr_codes || []).map((q) => `${q.type}: ${q.text}`).join("; ") || "—"],
      ["JS Dialogs / Tabs", `${(data.capture.dialogs || []).length} dialogs / ${(data.capture.opened_pages || []).length} tabs`],
      ["Intention Score", l3.intention_score],
      ["Prompt Injection", data.evidence_summary.prompt_injection_detected],
    ]);

    $("review-current").textContent = data.review.status;
    $("review-note").value = data.review.analyst_note || "";
    $("review-feedback").textContent = "";
    $("raw-json").textContent = JSON.stringify(data, null, 2);

    const img = $("screenshot-img");
    const dl = $("html-download");
    const bboxLayer = $("bbox-layer");
    bboxLayer.replaceChildren();
    if (data.capture.screenshot_url) {
      img.src = data.capture.screenshot_url;
      dl.href = `/api/v1/artifacts/${data.case_id}/html`;
      dl.classList.remove("hidden");
      drawBbox(bboxLayer, l2.logo_bbox, "logo");
      drawBbox(bboxLayer, l3.form_bbox, "form");
      if (l3.biometric_bbox) drawBbox(bboxLayer, l3.biometric_bbox, "biometric");
      (data.capture.qr_codes || []).forEach((q) => {
        if (q.bbox) drawBbox(bboxLayer, q.bbox, "qr");
      });
    } else {
      img.removeAttribute("src");
      dl.classList.add("hidden");
    }
  }

  async function runScan(url) {
    setLoading(true);
    try {
      const res = await fetch("/api/v1/scan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url,
          source: $("source-select") ? $("source-select").value : "QUICK_CHECK",
          force_rescan: $("force-rescan").checked,
        }),
      });
      const body = await res.json();
      if (!res.ok) {
        $("error-box").classList.remove("hidden");
        const detail = body.detail || {};
        $("error-title").textContent = detail.code || `HTTP ${res.status}`;
        $("error-msg").textContent = detail.message || JSON.stringify(body);
        return;
      }
      renderCase(body);
      loadCases();
    } catch (err) {
      $("error-box").classList.remove("hidden");
      $("error-title").textContent = "Lỗi kết nối";
      $("error-msg").textContent = String(err);
    } finally {
      setLoading(false);
    }
  }

  async function loadCases() {
    try {
      const res = await fetch("/api/v1/cases?limit=15");
      const data = await res.json();
      const list = $("cases-list");
      if (!data.items || !data.items.length) {
        const empty = document.createElement("div");
        empty.className = "muted";
        empty.textContent = "Chưa có ca nào được quét.";
        list.replaceChildren(empty);
        return;
      }
      list.replaceChildren(
        ...data.items.map((item) => {
          const row = document.createElement("div");
          row.className = "case-row";

          const left = document.createElement("div");
          const badge = document.createElement("span");
          badge.className = `verdict-badge ${item.decision.verdict}`;
          badge.textContent = item.decision.verdict;
          const urlEl = document.createElement("strong");
          urlEl.style.marginLeft = "8px";
          urlEl.textContent = item.input_url;
          left.appendChild(badge);
          left.appendChild(urlEl);

          const right = document.createElement("div");
          right.className = "muted";
          right.textContent = `Risk: ${item.decision.risk_score} | Review: ${item.review.status}`;

          row.appendChild(left);
          row.appendChild(right);
          row.addEventListener("click", () => renderCase(item));
          return row;
        })
      );
    } catch {
      /* ignore */
    }
  }

  $("scan-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const url = $("url-input").value.trim();
    if (url) runScan(url);
  });

  document.querySelectorAll(".preset").forEach((btn) => {
    btn.addEventListener("click", () => {
      $("url-input").value = btn.dataset.url;
      runScan(btn.dataset.url);
    });
  });

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.add("hidden"));
      tab.classList.add("active");
      $(`tab-${tab.dataset.tab}`).classList.remove("hidden");
    });
  });

  document.querySelectorAll("[data-review]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!currentCase) return;
      const res = await fetch(`/api/v1/cases/${currentCase.case_id}/review`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          status: btn.dataset.review,
          analyst_note: $("review-note").value,
          reviewed_by: "nam-lab@brandshield.local",
        }),
      });
      if (res.ok) {
        const updated = await res.json();
        $("review-current").textContent = updated.review.status;
        $("review-feedback").textContent = `Đã lưu duyệt lúc ${updated.review.reviewed_at}`;
        loadCases();
      }
    });
  });

  $("refresh-cases").addEventListener("click", loadCases);

  checkHealth();
  loadCases();
})();
