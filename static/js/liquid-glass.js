/**
 * ==============================================================================
 * DermaAI — Official Aceternity UI Liquid Glass Engine
 * Direct 1:1 adaptation from https://ui.aceternity.com/components/liquid-glass
 * 
 * Features:
 *  - Snell's-law displacement refraction map via <feDisplacementMap>
 *  - Signed Distance Field (SDF) rounded box mathematics (sdRoundedBox)
 *  - Squircle dome slope calculation for true optical lens curvature
 *  - 3-Channel RGB Chromatic Aberration via <feColorMatrix> & <feBlend mode="screen">
 *  - HTML5 Canvas PNG Blob URL displacement map generator
 *  - Dynamic SVG <filter> injection with unique IDs and cache-busting
 *  - Automatic fallback for Safari, Firefox, and prefers-reduced-transparency
 *  - Zero external dependencies; native Flask/Jinja2 compatible
 * ==============================================================================
 */

(function () {
  "use strict";

  // Check browser capabilities matching official Aceternity component logic
  function supportsUrlBackdropFilter() {
    if (typeof CSS === "undefined" || !CSS.supports) return false;
    return (
      CSS.supports("backdrop-filter", "url(#x)") ||
      CSS.supports("-webkit-backdrop-filter", "url(#x)")
    );
  }

  function prefersReducedTransparency() {
    if (typeof window === "undefined" || !window.matchMedia) return false;
    return window.matchMedia("(prefers-reduced-transparency: reduce)").matches;
  }

  function isSafariLike() {
    if (typeof navigator === "undefined") return false;
    const ua = navigator.userAgent;
    return /Safari/.test(ua) && !/Chrome|Chromium|Edg|OPR/.test(ua);
  }

  /** Signed distance to a rounded box centred at the origin. <0 inside. */
  function sdRoundedBox(px, py, halfW, halfH, r) {
    const qx = Math.abs(px) - halfW + r;
    const qy = Math.abs(py) - halfH + r;
    const outside = Math.hypot(Math.max(qx, 0), Math.max(qy, 0));
    const inside = Math.min(Math.max(qx, qy), 0);
    return inside + outside - r;
  }

  /** Squircle-dome slope -> Snell's-law bend. x = 0 at the rim, 1 at centre. */
  function bendFromDepth(x) {
    const u = 1 - Math.min(1, Math.max(0, x));
    const denom = Math.pow(1 - Math.pow(u, 4), 0.75);
    if (denom < 1e-6) return 0;
    const thetaI = Math.atan(Math.min(Math.pow(u, 3) / denom, 8));
    const sinT = Math.sin(thetaI) / 1.5;
    if (sinT >= 1) return Math.sin(thetaI);
    return Math.sin(thetaI - Math.asin(sinT));
  }

  /** phi(d) = integral bend along the distance from the rim. */
  function buildPhiTable(bevelPx) {
    const n = Math.max(1, Math.ceil(bevelPx));
    const phi = new Float32Array(n + 1);
    for (let d = 1; d <= n; d++) phi[d] = phi[d - 1] + bendFromDepth(d / n);
    return phi;
  }

  function samplePhi(phi, depth) {
    const max = phi.length - 1;
    if (depth <= 0) return phi[0];
    if (depth >= max) return phi[max];
    const i = Math.floor(depth);
    const f = depth - i;
    return phi[i] * (1 - f) + phi[i + 1] * f;
  }

  function computeDisplacementData(opts) {
    const dpr = opts.dpr || 1;
    const gain = opts.gain !== undefined ? opts.gain : 1.35;
    const light = opts.light || { x: -0.55, y: -0.85 };
    const lightLen = Math.hypot(light.x, light.y) || 1;
    const lx = light.x / lightLen;
    const ly = light.y / lightLen;

    const W = Math.max(1, Math.round(opts.width * dpr));
    const H = Math.max(1, Math.round(opts.height * dpr));
    const halfW = W / 2;
    const halfH = H / 2;
    const r = Math.min(opts.radius * dpr, halfW, halfH);
    const bevel = Math.max(1, opts.bevelDepth * dpr);
    const phi = buildPhiTable(bevel);

    // Height field over the shape, then displace along its gradient
    const field = new Float32Array(W * H);
    for (let y = 0; y < H; y++) {
      const py = y - halfH + 0.5;
      for (let x = 0; x < W; x++) {
        const d = sdRoundedBox(x - halfW + 0.5, py, halfW, halfH, r);
        field[y * W + x] = d > 0 ? 0 : samplePhi(phi, Math.min(bevel, -d));
      }
    }

    const data = new Uint8ClampedArray(W * H * 4);
    for (let y = 0; y < H; y++) {
      const py = y - halfH + 0.5;
      for (let x = 0; x < W; x++) {
        const px = x - halfW + 0.5;
        const i = (y * W + x) << 2;
        const d = sdRoundedBox(px, py, halfW, halfH, r);

        if (d > 0) {
          data[i] = data[i + 1] = data[i + 2] = 128;
          data[i + 3] = 0;
          continue;
        }

        const x0 = Math.max(0, x - 1);
        const x1 = Math.min(W - 1, x + 1);
        const y0 = Math.max(0, y - 1);
        const y1 = Math.min(H - 1, y + 1);
        const dPhiX = (field[y * W + x1] - field[y * W + x0]) / (x1 - x0 || 1);
        const dPhiY = (field[y1 * W + x] - field[y0 * W + x]) / (y1 - y0 || 1);

        // Cap so the rim compresses but never folds over itself
        const dx = Math.max(-1, Math.min(1, dPhiX * gain));
        const dy = Math.max(-1, Math.min(1, dPhiY * gain));

        let specular = 0;
        if (d >= -bevel) {
          const gx =
            sdRoundedBox(px + 1, py, halfW, halfH, r) -
            sdRoundedBox(px - 1, py, halfW, halfH, r);
          const gy =
            sdRoundedBox(px, py + 1, halfW, halfH, r) -
            sdRoundedBox(px, py - 1, halfW, halfH, r);
          const len = Math.hypot(gx, gy) || 1;
          const dot = (gx / len) * lx + (gy / len) * ly;
          const rim = 1 - Math.min(1, -d / bevel);
          specular = (Math.max(0, dot) + Math.max(0, -dot) * 0.35) * rim;
        }

        data[i] = 128 + dx * 127;
        data[i + 1] = 128 + dy * 127;
        data[i + 2] = Math.round(specular * 255);
        data[i + 3] = 255;
      }
    }

    return { data, width: W, height: H };
  }

  /** PNG blob URL for feImage (WebKit/Chromium rejects raw data: URIs in feImage) */
  function generateDisplacementBlobUrl(opts) {
    return new Promise(function (resolve, reject) {
      const res = computeDisplacementData(opts);
      const canvas = document.createElement("canvas");
      canvas.width = res.width;
      canvas.height = res.height;
      const ctx = canvas.getContext("2d");
      if (!ctx) {
        reject(new Error("2d context unavailable"));
        return;
      }
      ctx.putImageData(new ImageData(res.data, res.width, res.height), 0, 0);
      canvas.toBlob(function (blob) {
        if (!blob) {
          reject(new Error("Failed to encode displacement map"));
          return;
        }
        resolve(URL.createObjectURL(blob));
      }, "image/png");
    });
  }

  /** Builds SVG filter string with Snell's law displacement and chromatic aberration */
  function buildFilterSvg(opts) {
    const pad = Math.ceil(opts.scale + opts.aberration + 4);
    const px = (pad / Math.max(1, opts.width)) * 100;
    const py = (pad / Math.max(1, opts.height)) * 100;
    const region = 'x="-' + px.toFixed(3) + '%" y="-' + py.toFixed(3) + '%" width="' + (100 + 2 * px).toFixed(3) + '%" height="' + (100 + 2 * py).toFixed(3) + '%"';

    const map = '<feImage href="' + opts.mapUrl + '" xlink:href="' + opts.mapUrl + '" x="0" y="0" width="' + opts.width + '" height="' + opts.height + '" result="map" preserveAspectRatio="none"/>';

    function displace(s, result) {
      return '<feDisplacementMap in="SourceGraphic" in2="map" scale="' + s + '" xChannelSelector="R" yChannelSelector="G" result="' + result + '"/>';
    }

    let body = "";
    if (opts.aberration <= 0) {
      body = displace(opts.scale, "rgb");
    } else {
      body =
        displace(opts.scale + opts.aberration, "dispR") +
        '\n  <feColorMatrix in="dispR" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="red"/>\n  ' +
        displace(opts.scale, "dispG") +
        '\n  <feColorMatrix in="dispG" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="green"/>\n  ' +
        displace(Math.max(0, opts.scale - opts.aberration), "dispB") +
        '\n  <feColorMatrix in="dispB" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="blue"/>\n  ' +
        '<feBlend in="red" in2="green" mode="screen" result="rg"/>\n  ' +
        '<feBlend in="rg" in2="blue" mode="screen" result="rgb"/>';
    }

    return (
      '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="0" height="0" aria-hidden="true" style="position:absolute;width:0;height:0;overflow:hidden">\n' +
      '  <filter id="' + opts.id + '" color-interpolation-filters="sRGB" ' + region + '>\n' +
      '    ' + map + '\n' +
      '    ' + body + '\n' +
      '    <feGaussianBlur in="rgb" stdDeviation="' + opts.frost + '"/>\n' +
      '  </filter>\n' +
      '</svg>'
    );
  }

  // Active instances registry
  const instances = new Map();
  let filterContainer = null;

  function getFilterContainer() {
    if (!filterContainer) {
      filterContainer = document.createElement("div");
      filterContainer.id = "aceternity-liquid-glass-filters";
      filterContainer.setAttribute("aria-hidden", "true");
      filterContainer.style.cssText = "position:absolute;width:0;height:0;overflow:hidden;pointer-events:none;z-index:-9999;";
      document.body.appendChild(filterContainer);
    }
    return filterContainer;
  }

  /**
   * Attaches the official Aceternity Liquid Glass lens refraction to an element.
   */
  function attachLiquidGlass(el, options) {
    if (!el || !(el instanceof HTMLElement)) return;
    if (instances.has(el)) {
      instances.get(el).update(options);
      return;
    }

    const opts = Object.assign(
      {
        radius: parseInt(el.dataset.radius || "24", 10),
        bevelDepth: parseFloat(el.dataset.bevelDepth || "16"),
        scale: parseFloat(el.dataset.scale || "42"),
        aberration: parseFloat(el.dataset.aberration || "5"),
        frost: parseFloat(el.dataset.frost || "0.4"),
        tint: parseFloat(el.dataset.tint || "0.38"),
      },
      options || {}
    );

    // Determine mode
    let mode = "pending";
    if (prefersReducedTransparency()) {
      mode = "opaque";
    } else if (isSafariLike() || !supportsUrlBackdropFilter()) {
      mode = "simple";
    }

    let blobUrl = null;
    let currentFilterId = null;
    let filterSvgEl = null;
    let isDisposed = false;

    // Apply baseline styling
    el.style.borderRadius = opts.radius >= 999 ? "9999px" : opts.radius + "px";

    if (mode === "opaque") {
      el.setAttribute("data-refract", "false");
      el.style.backgroundColor = "rgba(255, 255, 255, 0.95)";
      el.style.backdropFilter = "none";
      el.style.webkitBackdropFilter = "none";
      return;
    }

    if (mode === "simple") {
      el.setAttribute("data-refract", "false");
      el.style.backgroundColor = "rgba(255, 255, 255, 0.75)";
      el.style.backdropFilter = "blur(24px) saturate(1.5)";
      el.style.webkitBackdropFilter = "blur(24px) saturate(1.5)";
      return;
    }

    // Full Chromium Snell's-law displacement refraction mode
    el.style.backgroundColor = "rgba(255, 255, 255, " + opts.tint + ")";
    el.style.backdropFilter = "blur(10px) saturate(1.6) brightness(1.04)";
    el.style.webkitBackdropFilter = "blur(10px) saturate(1.6) brightness(1.04)";

    async function rebuild(width, height) {
      if (isDisposed || width <= 1 || height <= 1) return;

      const r = Math.min(opts.radius, width / 2, height / 2);
      const bevel = Math.min(opts.bevelDepth, Math.min(width, height) / 2);

      try {
        const newMapUrl = await generateDisplacementBlobUrl({
          width: width,
          height: height,
          radius: r,
          bevelDepth: bevel,
          dpr: Math.min(window.devicePixelRatio || 1, 2),
        });

        if (isDisposed) {
          URL.revokeObjectURL(newMapUrl);
          return;
        }

        // Preload displacement map image before attaching
        await new Promise(function (resolve) {
          const img = new Image();
          img.onload = img.onerror = resolve;
          img.src = newMapUrl;
        });

        if (isDisposed) {
          URL.revokeObjectURL(newMapUrl);
          return;
        }

        if (blobUrl) URL.revokeObjectURL(blobUrl);
        blobUrl = newMapUrl;

        // Fresh filter ID on each rebuild to bust browser SVG filter caches
        const filterId = "lg-" + Math.random().toString(36).substring(2, 8) + "-" + width + "x" + height;
        const svgContent = buildFilterSvg({
          id: filterId,
          mapUrl: blobUrl,
          width: width,
          height: height,
          scale: opts.scale,
          aberration: opts.aberration,
          frost: opts.frost,
        });

        // Remove old filter
        if (filterSvgEl && filterSvgEl.parentNode) {
          filterSvgEl.parentNode.removeChild(filterSvgEl);
        }

        const span = document.createElement("span");
        span.innerHTML = svgContent;
        filterSvgEl = span.firstElementChild;
        getFilterContainer().appendChild(filterSvgEl);

        currentFilterId = filterId;
        const backdropStyle = "url(#" + filterId + ") blur(0.5px) saturate(1.85) brightness(1.02)";
        el.style.backdropFilter = backdropStyle;
        el.style.webkitBackdropFilter = backdropStyle;
        el.setAttribute("data-refract", "true");
      } catch (err) {
        console.warn("[DermaAI LiquidGlass] Refraction fallback:", err);
        el.style.backdropFilter = "blur(20px) saturate(1.4)";
        el.style.webkitBackdropFilter = "blur(20px) saturate(1.4)";
      }
    }

    // Monitor element size changes using ResizeObserver
    let resizeTimer = null;
    const ro = new ResizeObserver(function (entries) {
      if (!entries || !entries[0] || isDisposed) return;
      const box = entries[0].borderBoxSize && entries[0].borderBoxSize[0];
      const w = Math.round(box ? box.inlineSize : entries[0].contentRect.width);
      const h = Math.round(box ? box.blockSize : entries[0].contentRect.height);

      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(function () {
        rebuild(w, h);
      }, 35);
    });

    ro.observe(el);

    const instance = {
      update: function (newOpts) {
        Object.assign(opts, newOpts || {});
        const rect = el.getBoundingClientRect();
        rebuild(Math.round(rect.width), Math.round(rect.height));
      },
      destroy: function () {
        isDisposed = true;
        ro.disconnect();
        clearTimeout(resizeTimer);
        if (blobUrl) URL.revokeObjectURL(blobUrl);
        if (filterSvgEl && filterSvgEl.parentNode) {
          filterSvgEl.parentNode.removeChild(filterSvgEl);
        }
        instances.delete(el);
      },
    };

    instances.set(el, instance);
  }

  // Scan and auto-initialize all liquid glass surfaces
  function initAll() {
    const targets = document.querySelectorAll(
      "[data-liquid-glass], .liquid-glass-surface, .glass-panel, .role-card, .scanner-container, .result-card, .doctor-card-item, .modal-dialog, .upi-modal-card"
    );
    targets.forEach(function (el) {
      attachLiquidGlass(el);
    });
  }

  // Initialize on DOM ready
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initAll);
  } else {
    initAll();
  }

  // Expose global API
  window.LiquidGlass = {
    attach: attachLiquidGlass,
    initAll: initAll,
    supportsRefraction: function () {
      return !prefersReducedTransparency() && !isSafariLike() && supportsUrlBackdropFilter();
    },
  };
})();

