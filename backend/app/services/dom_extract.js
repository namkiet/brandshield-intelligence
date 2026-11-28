() => {
  const vw = Math.max(1, window.innerWidth || 1280);
  const vh = Math.max(1, window.innerHeight || 720);
  const r4 = (n) => Math.round(n * 10000) / 10000;
  const abs = (u) => {
    try {
      return new URL(u, document.baseURI).href;
    } catch (e) {
      return u || "";
    }
  };
  const textOf = (el, n) =>
    ((el && (el.innerText || el.textContent)) || "")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, n);
  const visible = (el) => {
    if (!el) return false;
    const style = window.getComputedStyle(el);
    if (
      style.display === "none" ||
      style.visibility === "hidden" ||
      style.opacity === "0"
    ) {
      return false;
    }
    const rect = el.getBoundingClientRect();
    return rect.width > 1 && rect.height > 1;
  };
  const box = (el) => {
    const rect = el.getBoundingClientRect();
    return {
      bbox: [
        r4(rect.x / vw),
        r4(rect.y / vh),
        r4(rect.width / vw),
        r4(rect.height / vh)
      ],
      px: [
        Math.round(rect.x),
        Math.round(rect.y),
        Math.round(rect.width),
        Math.round(rect.height)
      ],
      in_viewport:
        rect.width > 0 &&
        rect.height > 0 &&
        rect.right > 0 &&
        rect.bottom > 0 &&
        rect.left < vw &&
        rect.top < vh
    };
  };
  const inputInfo = (el) => {
    const type =
      el.tagName === "INPUT" ? (el.type || "text").toLowerCase() : el.tagName.toLowerCase();
    return {
      type,
      id: (el.id || "").slice(0, 80),
      name: (el.name || "").slice(0, 80),
      placeholder: (el.placeholder || "").slice(0, 120),
      autocomplete: (el.autocomplete || "").slice(0, 80),
      aria_label: (el.getAttribute("aria-label") || "").slice(0, 80),
      required: !!el.required,
      in_form: !!el.form,
      ...box(el)
    };
  };

  const visibleInputs = Array.from(
    document.querySelectorAll("input, select, textarea")
  ).filter(visible);

  const forms = Array.from(document.forms)
    .map((form) => {
      const formInputs = Array.from(
        form.querySelectorAll("input, select, textarea")
      ).filter(visible);
      if (!formInputs.length) return null;
      return {
        action: abs(form.getAttribute("action") || form.action || "").slice(0, 1000),
        method: (form.method || "get").toLowerCase(),
        text: textOf(form, 300),
        ...box(form),
        inputs: formInputs.slice(0, 40).map(inputInfo)
      };
    })
    .filter(Boolean);

  const images = Array.from(document.images)
    .filter((img) => visible(img) && img.naturalWidth >= 16)
    .slice(0, 80)
    .map((img) => {
      const src = abs(img.currentSrc || img.src);
      return {
        src: src.slice(0, 1000),
        alt: (img.alt || "").slice(0, 160),
        natural: [img.naturalWidth, img.naturalHeight],
        is_logo_hint: /logo|brand|momo|vietcombank|techcombank|bidv|agribank|vpbank|tpbank|sacombank|mbbank|acb|vib/i.test(
          (img.alt || "") + " " + src
        ),
        ...box(img)
      };
    });

  const buttons = Array.from(
    document.querySelectorAll(
      "button, input[type=submit], input[type=button], a[role=button], [class*=btn]"
    )
  )
    .filter(visible)
    .slice(0, 40)
    .map((el) => ({
      tag: el.tagName.toLowerCase(),
      text: textOf(el, 80) || (el.value || "").slice(0, 80),
      ...box(el)
    }));

  const headings = Array.from(document.querySelectorAll("h1, h2"))
    .filter(visible)
    .slice(0, 8)
    .map((el) => textOf(el, 160))
    .filter(Boolean);

  const otpRe =
    /(otp|one.?time|ma.?xac.?thuc|pin|cccd|cmnd|can.?cuoc|so.?dien.?thoai|phone|smart.?otp)/i;
  const otpLike = visibleInputs.filter((el) =>
    otpRe.test(
      [el.name, el.id, el.placeholder, el.getAttribute("aria-label")]
        .join(" ")
        .replace(/\s+/g, " ")
    )
  ).length;
  const passwordFields = visibleInputs.filter(
    (el) => (el.type || "").toLowerCase() === "password"
  ).length;

  const modalSelector =
    '[role="dialog"], [aria-modal="true"], dialog[open], [class*="modal"], [class*="popup"], [class*="overlay"], [id*="modal"], [id*="popup"]';
  const modalCandidates = Array.from(document.querySelectorAll(modalSelector)).filter((el) => {
    if (!visible(el)) return false;
    const rect = el.getBoundingClientRect();
    return rect.width >= 160 && rect.height >= 90;
  });
  const topModals = [];
  for (const el of modalCandidates) {
    if (topModals.some((parent) => parent.contains(el))) continue;
    topModals.push(el);
    if (topModals.length >= 5) break;
  }
  const modals = topModals.map((el) => {
    const mInputs = Array.from(el.querySelectorAll("input, select, textarea"))
      .filter(visible)
      .slice(0, 20)
      .map(inputInfo);
    const mButtons = Array.from(el.querySelectorAll("button, input[type=submit], a[role=button]"))
      .filter(visible)
      .slice(0, 10)
      .map((b) => textOf(b, 80) || (b.value || "").slice(0, 80))
      .filter(Boolean);
    const mLinks = Array.from(el.querySelectorAll("a[href]"))
      .filter(visible)
      .slice(0, 10)
      .map((a) => abs(a.getAttribute("href") || a.href))
      .filter(Boolean);
    return {
      text: textOf(el, 400),
      ...box(el),
      inputs: mInputs,
      buttons: mButtons,
      links: mLinks,
    };
  });

  const bodyText = (document.body ? document.body.innerText || "" : "")
    .replace(/\r/g, "")
    .slice(0, 12000);
  const meta = document.querySelector('meta[name="description"]');
  const favicon = document.querySelector('link[rel~="icon"]');

  return {
    title: (document.title || "").slice(0, 300),
    meta_description: meta ? (meta.content || "").slice(0, 500) : "",
    lang: (document.documentElement.lang || "").slice(0, 20),
    viewport: [vw, vh],
    scroll: [
      document.documentElement.scrollWidth || vw,
      document.documentElement.scrollHeight || vh
    ],
    counts: {
      images: images.length,
      forms: forms.length,
      inputs: visibleInputs.length,
      buttons: buttons.length,
      password_fields: passwordFields,
      otp_like_fields: otpLike,
      iframes: document.querySelectorAll("iframe").length,
      links: document.links ? document.links.length : 0
    },
    images,
    forms,
    modals,
    inputs: visibleInputs.slice(0, 80).map(inputInfo),
    buttons,
    headings,
    favicon: favicon ? abs(favicon.getAttribute("href") || favicon.href) : "",
    text_excerpt: bodyText.slice(0, 5000),
    text_length: bodyText.length
  };
}
