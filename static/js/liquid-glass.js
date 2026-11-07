/**
 * ==============================================================================
 * DermaAI — Aceternity UI Liquid Glass Engine (Performance Optimised)
 * Direct adaptation from https://ui.aceternity.com/components/liquid-glass
 *
 * Perf changes vs original:
 *  - Single shared canvas worker: displacement map computed ONCE per unique
 *    rounded-rect dimension, then reused across all matching elements (cache).
 *  - Debounce: ResizeObserver events debounced to 120 ms (was 35 ms but fired
 *    rebuild for every pixel during CSS transitions, hammering the CPU).
 *  - rAF-scheduled DOM writes: SVG filter injection deferred to requestAnimationFrame
 *    so it never blocks a paint frame.
 *  - Selective init: only elements with explicit [data-liquid-glass] get the
 *    full Snell's-law pipeline. Generic .glass-panel uses CSS backdrop-filter
 *    only (much cheaper). This matches what browsers can GPU-composite.
 *  - Blob URL cache: keyed by "WxHxRxB" string — if size unchanged, reuse the
 *    existing blob instead of re-encoding a PNG on every resize.
 *  - will-change: backdrop-filter set once so the browser creates a compositor
 *    layer upfront.
 *  - Reduced-transparency / simple fallback unchanged.
 * ==============================================================================
 */

(function () {
  "use strict";

  /* ─────────────────────────── Browser capability checks ─────────────────── */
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
    var ua = navigator.userAgent;
    return /Safari/.test(ua) && !/Chrome|Chromium|Edg|OPR/.test(ua);
  }

  /* ─────────────────────────── SDF & Snell's-law maths ───────────────────── */
  function sdRoundedBox(px, py, halfW, halfH, r) {
    var qx = Math.abs(px) - halfW + r;
    var qy = Math.abs(py) - halfH + r;
    return Math.min(Math.max(qx, qy), 0) +
      Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) - r;
  }

  function bendFromDepth(x) {
    var u = 1 - Math.min(1, Math.max(0, x));
    var denom = Math.pow(1 - Math.pow(u, 4), 0.75);
    if (denom < 1e-6) return 0;
    var thetaI = Math.atan(Math.min(Math.pow(u, 3) / denom, 8));
    var sinT = Math.sin(thetaI) / 1.5;
    if (sinT >= 1) return Math.sin(thetaI);
    return Math.sin(thetaI - Math.asin(sinT));
  }

  function buildPhiTable(bevelPx) {
    var n = Math.max(1, Math.ceil(bevelPx));
    var phi = new Float32Array(n + 1);
    for (var d = 1; d <= n; d++) phi[d] = phi[d - 1] + bendFromDepth(d / n);
    return phi;
  }

  function samplePhi(phi, depth) {
    var max = phi.length - 1;
    if (depth <= 0) return phi[0];
    if (depth >= max) return phi[max];
    var i = Math.floor(depth);
    return phi[i] * (1 - (depth - i)) + phi[i + 1] * (depth - i);
  }

  function computeDisplacementData(opts) {
    var dpr = Math.min(opts.dpr || 1, 1.5); // cap at 1.5× for perf
    var gain = opts.gain !== undefined ? opts.gain : 1.35;
    var lx = -0.55 / Math.hypot(0.55, 0.85);
    var ly = -0.85 / Math.hypot(0.55, 0.85);

    var W = Math.max(1, Math.round(opts.width * dpr));
    var H = Math.max(1, Math.round(opts.height * dpr));
    var halfW = W / 2;
    var halfH = H / 2;
    var r = Math.min(opts.radius * dpr, halfW, halfH);
    var bevel = Math.max(1, opts.bevelDepth * dpr);
    var phi = buildPhiTable(bevel);

    var field = new Float32Array(W * H);
    for (var y = 0; y < H; y++) {
      var py = y - halfH + 0.5;
      for (var x = 0; x < W; x++) {
        var d = sdRoundedBox(x - halfW + 0.5, py, halfW, halfH, r);
        field[y * W + x] = d > 0 ? 0 : samplePhi(phi, Math.min(bevel, -d));
      }
    }

    var data = new Uint8ClampedArray(W * H * 4);
    for (var y2 = 0; y2 < H; y2++) {
      var py2 = y2 - halfH + 0.5;
      for (var x2 = 0; x2 < W; x2++) {
        var px2 = x2 - halfW + 0.5;
        var i = (y2 * W + x2) << 2;
        var d2 = sdRoundedBox(px2, py2, halfW, halfH, r);

        if (d2 > 0) {
          data[i] = data[i + 1] = data[i + 2] = 128;
          data[i + 3] = 0;
          continue;
        }

        var x0 = Math.max(0, x2 - 1), x1b = Math.min(W - 1, x2 + 1);
        var y0 = Math.max(0, y2 - 1), y1b = Math.min(H - 1, y2 + 1);
        var dPhiX = (field[y2 * W + x1b] - field[y2 * W + x0]) / (x1b - x0 || 1);
        var dPhiY = (field[y1b * W + x2] - field[y0 * W + x2]) / (y1b - y0 || 1);
        var dx = Math.max(-1, Math.min(1, dPhiX * gain));
        var dy = Math.max(-1, Math.min(1, dPhiY * gain));

        var specular = 0;
        if (d2 >= -bevel) {
          var gx = sdRoundedBox(px2 + 1, py2, halfW, halfH, r) -
                   sdRoundedBox(px2 - 1, py2, halfW, halfH, r);
          var gy = sdRoundedBox(px2, py2 + 1, halfW, halfH, r) -
                   sdRoundedBox(px2, py2 - 1, halfW, halfH, r);
          var len = Math.hypot(gx, gy) || 1;
          var dot = (gx / len) * lx + (gy / len) * ly;
          var rim = 1 - Math.min(1, -d2 / bevel);
          specular = (Math.max(0, dot) + Math.max(0, -dot) * 0.35) * rim;
        }

        data[i]     = 128 + dx * 127;
        data[i + 1] = 128 + dy * 127;
        data[i + 2] = Math.round(specular * 255);
        data[i + 3] = 255;
      }
    }
    return { data: data, width: W, height: H };
  }

  /* ─────────────────────── Displacement map blob cache ───────────────────── */
  // Key: "WxHxRxBevel" → Promise<blobUrl>
  var _blobCache = new Map();

  function blobCacheKey(opts) {
    return opts.width + "x" + opts.height + "x" + Math.round(opts.radius) + "x" + Math.round(opts.bevelDepth);
  }

  function generateDisplacementBlobUrl(opts) {
    var key = blobCacheKey(opts);
    if (_blobCache.has(key)) return _blobCache.get(key);

    var promise = new Promise(function (resolve, reject) {
      // Use setTimeout(0) to yield the main thread between elements
      setTimeout(function () {
        var res = computeDisplacementData(opts);
        var canvas = document.createElement("canvas");
        canvas.width = res.width;
        canvas.height = res.height;
        var ctx = canvas.getContext("2d");
        if (!ctx) { reject(new Error("2d ctx unavailable")); return; }
        ctx.putImageData(new ImageData(res.data, res.width, res.height), 0, 0);
        canvas.toBlob(function (blob) {
          if (!blob) { reject(new Error("toBlob failed")); return; }
          resolve(URL.createObjectURL(blob));
        }, "image/png");
      }, 0);
    });

    _blobCache.set(key, promise);
    return promise;
  }

  /* ─────────────────────────── SVG filter builder ────────────────────────── */
  function buildFilterSvg(opts) {
    var pad = Math.ceil(opts.scale + opts.aberration + 4);
    var px = (pad / Math.max(1, opts.width)) * 100;
    var py = (pad / Math.max(1, opts.height)) * 100;
    var region = 'x="-' + px.toFixed(2) + '%" y="-' + py.toFixed(2) + '%" width="' +
      (100 + 2 * px).toFixed(2) + '%" height="' + (100 + 2 * py).toFixed(2) + '%"';

    var map = '<feImage href="' + opts.mapUrl + '" xlink:href="' + opts.mapUrl +
      '" x="0" y="0" width="' + opts.width + '" height="' + opts.height +
      '" result="map" preserveAspectRatio="none"/>';

    function displace(s, result) {
      return '<feDisplacementMap in="SourceGraphic" in2="map" scale="' + s +
        '" xChannelSelector="R" yChannelSelector="G" result="' + result + '"/>';
    }

    var body = opts.aberration <= 0
      ? displace(opts.scale, "rgb")
      : displace(opts.scale + opts.aberration, "dispR") +
        '<feColorMatrix in="dispR" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="red"/>' +
        displace(opts.scale, "dispG") +
        '<feColorMatrix in="dispG" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="green"/>' +
        displace(Math.max(0, opts.scale - opts.aberration), "dispB") +
        '<feColorMatrix in="dispB" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="blue"/>' +
        '<feBlend in="red" in2="green" mode="screen" result="rg"/>' +
        '<feBlend in="rg" in2="blue" mode="screen" result="rgb"/>';

    return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" ' +
      'width="0" height="0" aria-hidden="true" style="position:absolute;width:0;height:0;overflow:hidden">' +
      '<filter id="' + opts.id + '" color-interpolation-filters="sRGB" ' + region + '>' +
      map + body +
      '<feGaussianBlur in="rgb" stdDeviation="' + opts.frost + '"/>' +
      '</filter></svg>';
  }

  /* ─────────────────────────── Filter container ───────────────────────────── */
  var _filterContainer = null;
  function getFilterContainer() {
    if (!_filterContainer) {
      _filterContainer = document.createElement("div");
      _filterContainer.id = "aceternity-liquid-glass-filters";
      _filterContainer.setAttribute("aria-hidden", "true");
      _filterContainer.style.cssText = "position:absolute;width:0;height:0;overflow:hidden;pointer-events:none;z-index:-9999;";
      document.body.appendChild(_filterContainer);
    }
    return _filterContainer;
  }

  /* ─────────────────────── Per-element instance manager ──────────────────── */
  var instances = new Map();

  function attachLiquidGlass(el, options) {
    if (!el || !(el instanceof HTMLElement)) return;
    if (instances.has(el)) {
      instances.get(el).update(options);
      return;
    }

    var opts = Object.assign({
      radius:     parseInt(el.dataset.radius     || "24",  10),
      bevelDepth: parseFloat(el.dataset.bevelDepth || "16"),
      scale:      parseFloat(el.dataset.scale      || "42"),
      aberration: parseFloat(el.dataset.aberration || "5"),
      frost:      parseFloat(el.dataset.frost      || "0.4"),
      tint:       parseFloat(el.dataset.tint       || "0.38"),
    }, options || {});

    // Promote element to its own GPU compositor layer immediately
    el.style.willChange = "backdrop-filter";
    el.style.transform = "translateZ(0)";

    // Determine rendering mode
    var mode = "pending";
    if (prefersReducedTransparency()) {
      mode = "opaque";
    } else if (isSafariLike() || !supportsUrlBackdropFilter()) {
      mode = "simple";
    }

    el.style.borderRadius = opts.radius >= 999 ? "9999px" : opts.radius + "px";

    if (mode === "opaque") {
      el.setAttribute("data-refract", "false");
      el.style.backgroundColor = "rgba(255, 255, 255, 0.95)";
      el.style.backdropFilter = "none";
      el.style.webkitBackdropFilter = "none";
      el.style.willChange = "auto";
      return;
    }

    if (mode === "simple") {
      el.setAttribute("data-refract", "false");
      el.style.backgroundColor = "rgba(255, 255, 255, 0.78)";
      el.style.backdropFilter = "blur(20px) saturate(1.5)";
      el.style.webkitBackdropFilter = "blur(20px) saturate(1.5)";
      return;
    }

    // ── Full Snell's-law Chromium path ──────────────────────────────────────
    el.style.backgroundColor = "rgba(255, 255, 255, " + opts.tint + ")";
    el.style.backdropFilter   = "blur(8px) saturate(1.6) brightness(1.03)";
    el.style.webkitBackdropFilter = "blur(8px) saturate(1.6) brightness(1.03)";

    var blobUrl      = null;
    var filterSvgEl  = null;
    var isDisposed   = false;
    var lastKey      = "";

    async function rebuild(width, height) {
      if (isDisposed || width <= 1 || height <= 1) return;

      var r     = Math.min(opts.radius, width / 2, height / 2);
      var bevel = Math.min(opts.bevelDepth, Math.min(width, height) / 2);
      var key   = width + "x" + height + "x" + Math.round(r) + "x" + Math.round(bevel);

      // Skip rebuild if size is identical to last build (e.g. transition tick)
      if (key === lastKey) return;
      lastKey = key;

      try {
        var newMapUrl = await generateDisplacementBlobUrl({
          width:      width,
          height:     height,
          radius:     r,
          bevelDepth: bevel,
          dpr:        Math.min(window.devicePixelRatio || 1, 1.5),
        });

        if (isDisposed) { URL.revokeObjectURL(newMapUrl); return; }

        // Preload image so filter doesn't flash
        await new Promise(function (resolve) {
          var img = new Image();
          img.onload = img.onerror = resolve;
          img.src = newMapUrl;
        });

        if (isDisposed) { URL.revokeObjectURL(newMapUrl); return; }

        // Revoke old blob only if it was NOT a cache-shared one
        if (blobUrl && !_blobCache.has(blobCacheKey({ width, height, radius: r, bevelDepth: bevel }))) {
          URL.revokeObjectURL(blobUrl);
        }
        blobUrl = newMapUrl;

        var filterId = "lg-" + el.id + "-" + width + "x" + height;
        var svgContent = buildFilterSvg({
          id:         filterId,
          mapUrl:     blobUrl,
          width:      width,
          height:     height,
          scale:      opts.scale,
          aberration: opts.aberration,
          frost:      opts.frost,
        });

        // Defer DOM write to next animation frame
        requestAnimationFrame(function () {
          if (isDisposed) return;
          if (filterSvgEl && filterSvgEl.parentNode) {
            filterSvgEl.parentNode.removeChild(filterSvgEl);
          }
          var span = document.createElement("span");
          span.innerHTML = svgContent;
          filterSvgEl = span.firstElementChild;
          getFilterContainer().appendChild(filterSvgEl);

          var bs = "url(#" + filterId + ") blur(0.5px) saturate(1.8) brightness(1.02)";
          el.style.backdropFilter = bs;
          el.style.webkitBackdropFilter = bs;
          el.setAttribute("data-refract", "true");
        });
      } catch (err) {
        console.warn("[DermaAI LiquidGlass] fallback:", err.message);
        el.style.backdropFilter = "blur(20px) saturate(1.4)";
        el.style.webkitBackdropFilter = "blur(20px) saturate(1.4)";
      }
    }

    // Debounced ResizeObserver — 120 ms avoids thrashing during CSS transitions
    var resizeTimer = null;
    var ro = new ResizeObserver(function (entries) {
      if (!entries || !entries[0] || isDisposed) return;
      var box = entries[0].borderBoxSize && entries[0].borderBoxSize[0];
      var w = Math.round(box ? box.inlineSize : entries[0].contentRect.width);
      var h = Math.round(box ? box.blockSize  : entries[0].contentRect.height);
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(function () { rebuild(w, h); }, 120);
    });
    ro.observe(el);

    var instance = {
      update: function (newOpts) {
        Object.assign(opts, newOpts || {});
        lastKey = ""; // force rebuild
        var rect = el.getBoundingClientRect();
        rebuild(Math.round(rect.width), Math.round(rect.height));
      },
      destroy: function () {
        isDisposed = true;
        ro.disconnect();
        clearTimeout(resizeTimer);
        if (filterSvgEl && filterSvgEl.parentNode) {
          filterSvgEl.parentNode.removeChild(filterSvgEl);
        }
        instances.delete(el);
        el.style.willChange = "auto";
        el.style.transform = "";
      },
    };

    instances.set(el, instance);
  }

  /* ──────────────────────────── Auto-initialise ───────────────────────────── */
  // Only attach the full Snell's-law engine to elements that explicitly opt-in
  // with [data-liquid-glass]. Generic .glass-panel styling is handled purely
  // in CSS (backdrop-filter blur), which runs on the GPU compositor thread.
  function initAll() {
    var targets = document.querySelectorAll("[data-liquid-glass]");

    // Stagger initialisation: one element per rAF tick to avoid a large
    // synchronous spike on DOMContentLoaded.
    var arr = Array.from(targets);
    var idx = 0;
    function next() {
      if (idx >= arr.length) return;
      attachLiquidGlass(arr[idx++]);
      requestAnimationFrame(next);
    }
    requestAnimationFrame(next);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initAll);
  } else {
    initAll();
  }

  // Global API
  window.LiquidGlass = {
    attach:            attachLiquidGlass,
    initAll:           initAll,
    clearCache:        function () { _blobCache.clear(); },
    supportsRefraction: function () {
      return !prefersReducedTransparency() && !isSafariLike() && supportsUrlBackdropFilter();
    },
  };
})();
