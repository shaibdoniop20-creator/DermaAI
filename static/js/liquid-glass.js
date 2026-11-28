/**
 * ==============================================================================
 * DermaAI — Lightweight GPU-Composited Liquid Glass Controller (120fps)
 * Replaces per-frame SVG feDisplacementMap readbacks & CPU pixel loops with
 * pure GPU-composited CSS surfaces for zero-jank 120fps scrolling & motion.
 * ==============================================================================
 */

(function () {
  "use strict";

  var instances = new WeakMap();

  function attachLiquidGlass(el, options) {
    if (!el || !(el instanceof HTMLElement)) return;
    if (instances.has(el)) {
      instances.get(el).update(options);
      return;
    }

    var opts = Object.assign({
      radius: parseInt(el.dataset.radius || "24", 10),
    }, options || {});

    if (el.dataset.radius) {
      el.style.borderRadius = opts.radius >= 999 ? "9999px" : opts.radius + "px";
    }
    el.setAttribute("data-refract", "true");

    var instance = {
      update: function (newOpts) {
        Object.assign(opts, newOpts || {});
        if (opts.radius !== undefined) {
          el.style.borderRadius = opts.radius >= 999 ? "9999px" : opts.radius + "px";
        }
      },
      destroy: function () {
        el.removeAttribute("data-refract");
        instances.delete(el);
      },
    };

    instances.set(el, instance);
  }

  function initAll() {
    var targets = document.querySelectorAll("[data-liquid-glass]");
    for (var i = 0; i < targets.length; i++) {
      attachLiquidGlass(targets[i]);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initAll, { once: true });
  } else {
    initAll();
  }

  // Preserved public API
  window.LiquidGlass = {
    attach: attachLiquidGlass,
    initAll: initAll,
    clearCache: function () {},
    supportsRefraction: function () {
      return typeof CSS !== "undefined" && !!CSS.supports && CSS.supports("backdrop-filter", "blur(1px)");
    },
  };
})();
