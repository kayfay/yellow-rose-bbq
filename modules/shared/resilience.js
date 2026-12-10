/**
 * Yellow Rose BBQ — Payload Resilience, Offline Banner, safeStorage & ARIA Tablist
 * Covers SPEC.md Cat 6 (126-136, 148) & Cat 8 (178, 182, 196).
 */
(function (global) {
  'use strict';

  const UI_STATE_KEY = 'yrb_ui_state_v1';
  const RECENT_WARNINGS = [];
  const MAX_WARNINGS = 20;

  function recordWarning(msg) {
    RECENT_WARNINGS.push({ ts: new Date().toISOString(), message: String(msg) });
    if (RECENT_WARNINGS.length > MAX_WARNINGS) {
      RECENT_WARNINGS.shift();
    }
  }

  const safeStorage = {
    get: function (key, fallback) {
      try {
        const val = global.localStorage && global.localStorage.getItem(key);
        return val === null || val === undefined ? fallback : val;
      } catch (_e) {
        return fallback;
      }
    },
    set: function (key, val) {
      try {
        if (global.localStorage) {
          global.localStorage.setItem(key, String(val));
          return true;
        }
      } catch (err) {
        recordWarning('safeStorage.set failed: ' + (err && err.message ? err.message : 'storage unavailable'));
      }
      return false;
    },
    getJSON: function (key, fallback) {
      const raw = this.get(key, null);
      if (!raw) return fallback;
      try {
        return JSON.parse(raw);
      } catch (_e) {
        return fallback;
      }
    },
    setJSON: function (key, obj) {
      try {
        return this.set(key, JSON.stringify(obj));
      } catch (_e) {
        return false;
      }
    }
  };

  function validatePayload(payload) {
    const warnings = [];
    if (!payload || typeof payload !== 'object') {
      warnings.push('Payload root missing or invalid');
      return { ok: false, warnings: warnings };
    }
    ['dashboard', 'hourly_actuals', 'sync_status'].forEach(function (k) {
      if (!(k in payload)) {
        warnings.push('Missing payload section: ' + k);
      }
    });
    if (warnings.length) {
      warnings.forEach(recordWarning);
      if (typeof console !== 'undefined' && console.warn) {
        console.warn('[YRB validatePayload]', warnings.join('; '));
      }
    }
    return { ok: warnings.length === 0, warnings: warnings };
  }

  async function fetchWithRetry(url, opts) {
    const cfg = opts || {};
    const timeoutMs = cfg.timeoutMs || 10000;
    const retries = cfg.retries || 3;
    let lastErr = null;
    for (let attempt = 1; attempt <= retries; attempt++) {
      const ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
      const timer = ctrl ? setTimeout(function () { ctrl.abort(); }, timeoutMs) : null;
      try {
        const res = await fetch(url, Object.assign({}, cfg.fetchOptions || {}, ctrl ? { signal: ctrl.signal } : {}));
        if (timer) clearTimeout(timer);
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res;
      } catch (err) {
        if (timer) clearTimeout(timer);
        lastErr = err;
        if (attempt < retries) {
          await new Promise(function (r) { setTimeout(r, 250 * attempt); });
        }
      }
    }
    throw lastErr;
  }

  function updateOfflineBanner() {
    const banner = document.getElementById('offline-status-banner');
    const offline = typeof navigator !== 'undefined' && navigator.onLine === false;
    document.querySelectorAll('.sync-status-container').forEach(function (el) {
      el.classList.toggle('is-offline', offline);
    });
    if (!banner) return;
    banner.hidden = !offline;
    if (offline) {
      const lastSync = document.getElementById('last-updated-time');
      const ts = lastSync && lastSync.textContent && lastSync.textContent !== '--'
        ? lastSync.textContent.trim()
        : 'last saved session';
      banner.textContent = 'Offline — showing data from ' + ts;
    }
  }

  function enhanceTablistAccessibility() {
    const tabContainers = document.querySelectorAll('.tab-nav-container');
    tabContainers.forEach(function (container) {
      container.setAttribute('role', 'tablist');
      const tabs = Array.from(container.querySelectorAll('button'));
      tabs.forEach(function (tab) {
        tab.setAttribute('role', 'tab');
        tab.setAttribute('aria-selected', tab.classList.contains('active') ? 'true' : 'false');
        tab.addEventListener('click', function () {
          tabs.forEach(function (t) {
            t.setAttribute('aria-selected', t === tab ? 'true' : 'false');
          });
          const label = tab.textContent.trim();
          if (label) {
            document.title = label + ' — Yellow Rose BBQ';
          }
          safeStorage.setJSON(UI_STATE_KEY, { tab: tab.id, savedAt: Date.now() });
          try {
            if (global.history && global.history.replaceState) {
              global.history.replaceState(null, '', '#tab=' + encodeURIComponent(tab.id));
            }
          } catch (err) {
            recordWarning('history.replaceState skipped: ' + (err && err.message ? err.message : 'unavailable'));
          }
        });
        tab.addEventListener('keydown', function (e) {
          const idx = tabs.indexOf(tab);
          if (e.key === 'ArrowRight') {
            e.preventDefault();
            tabs[(idx + 1) % tabs.length].focus();
          } else if (e.key === 'ArrowLeft') {
            e.preventDefault();
            tabs[(idx - 1 + tabs.length) % tabs.length].focus();
          }
        });
      });
    });
  }

  function registerServiceWorker() {
    if (typeof navigator !== 'undefined' && 'serviceWorker' in navigator) {
      navigator.serviceWorker.register('./sw.js').catch(function (err) {
        recordWarning('ServiceWorker registration skipped: ' + (err && err.message ? err.message : 'unavailable'));
      });
    }
  }

  function isDateInRange(dateStr, minDate, maxDate) {
    if (!dateStr) return { ok: true, message: '' };
    if (minDate && dateStr < minDate) return { ok: false, message: 'No data for this date' };
    if (maxDate && dateStr > maxDate) return { ok: false, message: 'No data for this date' };
    return { ok: true, message: '' };
  }

  function enhanceDebugDrawerFocus() {
    const toggle = document.getElementById('btn-toggle-debug-drawer');
    const drawer = document.getElementById('design-debug-drawer');
    if (!toggle || !drawer) return;
    drawer.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !drawer.hidden) {
        drawer.hidden = true;
        toggle.setAttribute('aria-expanded', 'false');
        toggle.focus();
      }
    });
  }

  function enhanceChartAccessibility() {
    document.querySelectorAll('[id*="chart"], .js-plotly-plot').forEach(function (el) {
      if (!el.getAttribute('aria-label')) {
        el.setAttribute('aria-label', 'Sales and prep trend chart');
      }
    });
    document.querySelectorAll('.kpi-bullet-track[role="progressbar"]').forEach(function (el) {
      if (!el.getAttribute('aria-label')) {
        el.setAttribute('aria-label', 'Target progress');
      }
    });
  }

  function escapeHTML(str) {
    if (typeof global.escapeHTML === 'function' && global.escapeHTML !== escapeHTML) {
      return global.escapeHTML(str);
    }
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  let shopReportsLoaded = false;
  async function loadShopReportsLazy() {
    if (shopReportsLoaded) return true;
    shopReportsLoaded = true;
    try {
      await fetchWithRetry('./clover_api/analytics/daily_executive_brief.json', { timeoutMs: 10000, retries: 2 });
    } catch (_e) {
      recordWarning('Shop Reports lazy load fell back to cached bundle');
    }
    return true;
  }

  function enhanceKeyboardTooltips() {
    document.querySelectorAll('[title]').forEach(function (el) {
      if (!el.getAttribute('aria-label') && el.getAttribute('title')) {
        el.setAttribute('aria-label', el.getAttribute('title'));
      }
    });
  }

  function renderPlotlyReact(container, data, layout, config) {
    if (!container || typeof global.Plotly === 'undefined') return;
    if (typeof global.Plotly.react === 'function') {
      return global.Plotly.react(container, data, layout, config);
    }
    return global.Plotly.newPlot(container, data, layout, config);
  }

  function purgeHiddenMobileCharts() {
    if (typeof window === 'undefined' || window.innerWidth >= 768 || typeof global.Plotly === 'undefined') return;
    document.querySelectorAll('[id^="subtab-view-"]').forEach(function (pane) {
      if (pane.style.display === 'none') {
        pane.querySelectorAll('.js-plotly-plot').forEach(function (plot) {
          try { global.Plotly.purge(plot); } catch (err) {
            recordWarning('Plotly.purge skipped: ' + (err && err.message ? err.message : 'unavailable'));
          }
        });
      }
    });
  }

  function batchDomWrite(fn) {
    if (typeof global.requestAnimationFrame === 'function') {
      global.requestAnimationFrame(fn);
    } else {
      fn();
    }
  }

  function runWhenIdle(fn) {
    if (typeof global.requestIdleCallback === 'function') {
      global.requestIdleCallback(fn, { timeout: 1500 });
    } else {
      setTimeout(fn, 50);
    }
  }

  function enhanceRollupPersistence() {
    const KEY = 'yrb_rollups_v1';
    const saved = safeStorage.getJSON(KEY, {});
    const isMobile = typeof window !== 'undefined' && window.innerWidth < 768;
    document.querySelectorAll('.rollup-header').forEach(function (hdr, idx) {
      const id = hdr.id || ('rollup-' + idx);
      const sec = hdr.closest('.rollup-section');
      if (!sec) return;
      if (saved[id] === 'collapsed' || (isMobile && saved[id] === undefined)) {
        sec.classList.add('is-collapsed');
        hdr.setAttribute('aria-expanded', 'false');
      }
      hdr.addEventListener('click', function () {
        const collapsed = sec.classList.toggle('is-collapsed');
        hdr.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
        const next = safeStorage.getJSON(KEY, {});
        next[id] = collapsed ? 'collapsed' : 'expanded';
        safeStorage.setJSON(KEY, next);
      });
    });
  }

  function initResilience() {
    updateOfflineBanner();
    global.addEventListener('online', updateOfflineBanner);
    global.addEventListener('offline', updateOfflineBanner);
    global.addEventListener('orientationchange', debounce(function () {
      document.documentElement.dataset.lastOrientationTs = String(Date.now());
    }, 200));
    enhanceTablistAccessibility();
    enhanceDebugDrawerFocus();
    runWhenIdle(enhanceChartAccessibility);
    runWhenIdle(enhanceKeyboardTooltips);
    runWhenIdle(enhanceRollupPersistence);
    const reportsBtn = document.getElementById('btn-subtab-reports');
    if (reportsBtn) {
      reportsBtn.addEventListener('click', loadShopReportsLazy, { once: true });
    }
    registerServiceWorker();
  }

  const numberFormatter = new Intl.NumberFormat('en-US');
  const currencyFormatter = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });

  function isDataStale24h(isoTs) {
    if (!isoTs) return false;
    const ms = Date.parse(isoTs);
    if (!Number.isFinite(ms)) return false;
    return (Date.now() - ms) > 24 * 60 * 60 * 1000;
  }

  const compactCurrencyFormatter = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    notation: 'compact',
    maximumFractionDigits: 1
  });

  function debounce(fn, waitMs) {
    let t = null;
    return function () {
      const ctx = this;
      const args = arguments;
      if (t) clearTimeout(t);
      t = setTimeout(function () { fn.apply(ctx, args); }, waitMs || 150);
    };
  }

  global.YRB_RESILIENCE = {
    safeStorage: safeStorage,
    validatePayload: validatePayload,
    fetchWithRetry: fetchWithRetry,
    updateOfflineBanner: updateOfflineBanner,
    isDataStale24h: isDataStale24h,
    isDateInRange: isDateInRange,
    debounce: debounce,
    escapeHTML: escapeHTML,
    loadShopReportsLazy: loadShopReportsLazy,
    runWhenIdle: runWhenIdle,
    renderPlotlyReact: renderPlotlyReact,
    purgeHiddenMobileCharts: purgeHiddenMobileCharts,
    batchDomWrite: batchDomWrite,
    formatNumber: function (n) { return Number.isFinite(Number(n)) ? numberFormatter.format(Number(n)) : '0'; },
    formatCurrency: function (n) { return Number.isFinite(Number(n)) ? currencyFormatter.format(Number(n)) : '$0'; },
    formatCompactCurrency: function (n) { return Number.isFinite(Number(n)) ? compactCurrencyFormatter.format(Number(n)) : '$0'; },
    getWarnings: function () { return RECENT_WARNINGS.slice(); }
  };

  if (typeof document !== 'undefined') {
    document.addEventListener('DOMContentLoaded', initResilience);
  }
})(typeof window !== 'undefined' ? window : globalThis);
