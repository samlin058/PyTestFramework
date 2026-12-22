() => {
  const MAX_ELEMENTS = 2500;

  function cssEscape(value) {
    if (window.CSS && CSS.escape) return CSS.escape(value);
    return String(value).replace(/[^a-zA-Z0-9_-]/g, "\\$&");
  }

  function isExcludedTag(tag) {
    return [
      "SCRIPT",
      "STYLE",
      "NOSCRIPT",
      "META",
      "LINK",
      "HEAD",
      "BR",
      "HR",
      "TEMPLATE",
    ].includes(tag);
  }

  function visibleStyle(el) {
    const style = window.getComputedStyle(el);
    if (!style) return false;
    if (style.display === "none" || style.visibility === "hidden") return false;
    if (parseFloat(style.opacity || "1") === 0) return false;
    return true;
  }

  function hasSize(el) {
    const r = el.getBoundingClientRect();
    if (r.width >= 1 && r.height >= 1) return true;
    return (el.offsetWidth || 0) >= 1 || (el.offsetHeight || 0) >= 1;
  }

  function ancestorsHidden(el) {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      if (!visibleStyle(cur)) return true;
      cur = cur.parentElement;
    }
    return false;
  }

  function isOccluded(el) {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return false;
    const vw = window.innerWidth || document.documentElement.clientWidth || 0;
    const vh = window.innerHeight || document.documentElement.clientHeight || 0;
    if (r.bottom < 0 || r.right < 0 || r.top > vh || r.left > vw) {
      // off-viewport: cannot reliably hit-test; treat as not occluded for inventory
      return false;
    }
    const x = Math.min(Math.max(r.left + r.width / 2, 0), Math.max(vw - 1, 0));
    const y = Math.min(Math.max(r.top + r.height / 2, 0), Math.max(vh - 1, 0));
    const topEl = document.elementFromPoint(x, y);
    if (!topEl) return false;
    return !(el === topEl || el.contains(topEl) || topEl.contains(el));
  }

  function getCssPath(el) {
    if (el.id) return `#${cssEscape(el.id)}`;
    const parts = [];
    let cur = el;
    let depth = 0;
    while (cur && cur.nodeType === 1 && depth < 8) {
      let part = cur.tagName.toLowerCase();
      if (cur.id) {
        parts.unshift(`#${cssEscape(cur.id)}`);
        break;
      }
      const parent = cur.parentElement;
      if (parent) {
        const siblings = Array.from(parent.children).filter(
          (c) => c.tagName === cur.tagName
        );
        if (siblings.length > 1) {
          const idx = siblings.indexOf(cur) + 1;
          part += `:nth-of-type(${idx})`;
        }
      }
      parts.unshift(part);
      cur = parent;
      depth += 1;
    }
    return parts.join(" > ");
  }

  function getXPath(el) {
    if (el.id) return `//*[@id="${el.id}"]`;
    const parts = [];
    let cur = el;
    while (cur && cur.nodeType === 1) {
      let ix = 1;
      let sib = cur.previousElementSibling;
      while (sib) {
        if (sib.tagName === cur.tagName) ix += 1;
        sib = sib.previousElementSibling;
      }
      parts.unshift(`${cur.tagName.toLowerCase()}[${ix}]`);
      cur = cur.parentElement;
      if (parts.length > 12) break;
    }
    return "/" + parts.join("/");
  }

  function cleanText(el) {
    const aria = (el.getAttribute("aria-label") || "").trim();
    if (aria) return aria.slice(0, 120);
    let t = (el.innerText || el.textContent || "").replace(/\s+/g, " ").trim();
    if (t.length > 80) t = t.slice(0, 80);
    return t;
  }

  function interesting(el) {
    const tag = el.tagName;
    if (isExcludedTag(tag)) return false;
    const role = (el.getAttribute("role") || "").toLowerCase();
    const interactiveTags = [
      "A",
      "BUTTON",
      "INPUT",
      "TEXTAREA",
      "SELECT",
      "OPTION",
      "LABEL",
      "IMG",
      "SVG",
      "TABLE",
      "THEAD",
      "TBODY",
      "TR",
      "TH",
      "TD",
      "SUMMARY",
      "DETAILS",
    ];
    if (interactiveTags.includes(tag)) return true;
    if (role) return true;
    if (el.getAttribute("tabindex") !== null) return true;
    if (el.getAttribute("contenteditable") === "true") return true;
    if (el.getAttribute("data-testid") || el.getAttribute("data-test")) return true;
    // landmark / structure
    if (["HEADER", "NAV", "MAIN", "FOOTER", "ASIDE", "SECTION", "FORM", "H1", "H2", "H3"].includes(tag))
      return true;
    // short text leaf / headings
    const text = cleanText(el);
    if (["H1", "H2", "H3", "H4", "H5", "H6"].includes(tag) && text) return true;
    if (text && el.children.length === 0 && text.length <= 40) return true;
    // class hint for custom components
    const cls = el.className && typeof el.className === "string" ? el.className : "";
    if (
      /btn|button|menu|tab|dialog|drawer|modal|switch|checkbox|radio|upload|pagination|tree|icon|link/i.test(
        cls
      )
    )
      return true;
    return false;
  }

  function collectFromRoot(root, frameInfo) {
    const out = [];
    const seen = new Set();

    function walk(node, inShadow) {
      if (!node || out.length >= MAX_ELEMENTS) return;
      if (node.nodeType !== 1) return;
      const el = node;
      if (!interesting(el)) {
        // still descend
      } else if (!ancestorsHidden(el) && visibleStyle(el) && hasSize(el)) {
        const key = getXPath(el) + "|" + (frameInfo.iframe_selector || "");
        if (!seen.has(key)) {
          seen.add(key);
          const r = el.getBoundingClientRect();
          const testId =
            el.getAttribute("data-testid") ||
            el.getAttribute("data-test") ||
            el.getAttribute("data-qa") ||
            "";
          out.push({
            tag: el.tagName.toLowerCase(),
            text: cleanText(el),
            aria_label: (el.getAttribute("aria-label") || "").trim(),
            aria_labelledby: (el.getAttribute("aria-labelledby") || "").trim(),
            aria_role: (el.getAttribute("role") || "").trim(),
            placeholder: (el.getAttribute("placeholder") || "").trim(),
            title: (el.getAttribute("title") || "").trim(),
            id_attr: el.id || "",
            class_name:
              typeof el.className === "string"
                ? el.className
                : el.className && el.className.baseVal
                  ? el.className.baseVal
                  : "",
            name_attr: (el.getAttribute("name") || "").trim(),
            href: (el.getAttribute("href") || "").trim(),
            type_attr: (el.getAttribute("type") || "").trim(),
            tabindex: el.getAttribute("tabindex") || "",
            test_id: testId,
            xpath: getXPath(el),
            css_path: getCssPath(el),
            bbox: {
              x: r.x,
              y: r.y + (window.scrollY || 0),
              width: r.width,
              height: r.height,
              top: r.top + (window.scrollY || 0),
              left: r.left + (window.scrollX || 0),
            },
            visible: true,
            occluded: isOccluded(el),
            in_iframe: !!frameInfo.in_iframe,
            iframe_selector: frameInfo.iframe_selector || "",
            in_shadow: !!inShadow,
            parent_tag: el.parentElement ? el.parentElement.tagName.toLowerCase() : "",
            parent_text: el.parentElement
              ? (el.parentElement.getAttribute("aria-label") ||
                  (el.parentElement.innerText || "").replace(/\s+/g, " ").trim().slice(0, 40))
              : "",
            depth: 0,
          });
        }
      }

      // shadow root
      if (el.shadowRoot) {
        const children = el.shadowRoot.querySelectorAll("*");
        for (const c of children) walk(c, true);
      }

      for (const child of el.children || []) walk(child, inShadow);
    }

    const start = root.body || root.documentElement || root;
    walk(start, false);
    return out;
  }

  return collectFromRoot(document, { in_iframe: false, iframe_selector: "" });
}
