/**
 * Yellow Rose BBQ — Staff Catering Prep Calculator (#subtab-view-catering)
 * Uses KITCHEN_UNIT_SPECS as the single source of truth for unit conversions.
 * Defaults: 0.5 lb cooked meat/guest split across chosen meats + two 4 oz sides/guest.
 * Rounding: Math.ceil to whole units, with NO daily +1 extra cushion added.
 */
(function (global) {
  'use strict';

  const STORAGE_KEY = 'yrb_catering_orders_v1';
  const MAX_ORDERS = 50;

  const DEFAULT_SIDES = [
    'Mac & Cheese',
    'Smoked Baked Beans',
    'Potato Salad',
    'Coleslaw',
    'Collard Greens'
  ];

  const MEAT_META = [
    { key: 'brisket', specKey: 'brisket', label: 'Brisket', unit: 'packer', plural: 'packers', cookedPerUnit: 6.5, rawPerUnit: 16.4, unitsPerCase: 5 },
    { key: 'pork_butt', specKey: 'pork', label: 'Pulled Pork', unit: 'butt', plural: 'butts', cookedPerUnit: 3.0, rawPerUnit: 5.0, unitsPerCase: 4 },
    { key: 'pork_ribs', specKey: 'pork_ribs', label: 'Pork Ribs', unit: 'rack', plural: 'racks', cookedPerUnit: 3.0, rawPerUnit: 5.0, unitsPerCase: 6 },
    { key: 'turkey', specKey: 'turkey', label: 'Smoked Turkey', unit: 'breast', plural: 'breasts', cookedPerUnit: 3.5, rawPerUnit: 4.5, unitsPerCase: 4 },
    { key: 'sausage', specKey: 'sausage', label: 'House Sausage', unit: 'lb', plural: 'lbs', cookedPerUnit: 1.0, rawPerUnit: 1.18, unitsPerCase: 60 }
  ];

  function safeReadOrders() {
    try {
      const raw = global.localStorage && global.localStorage.getItem(STORAGE_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch (_e) {
      return [];
    }
  }

  function safeWriteOrders(orders) {
    try {
      const trimmed = orders.slice(-MAX_ORDERS);
      if (global.localStorage) {
        global.localStorage.setItem(STORAGE_KEY, JSON.stringify(trimmed));
      }
      return true;
    } catch (_e) {
      return false;
    }
  }

  function getSpec(meta) {
    const specs = global.KITCHEN_UNIT_SPECS || {};
    const s = specs[meta.specKey || meta.key];
    if (!s) return meta;
    const raw = Number(s.lbsPerCut || s.lbsPerRack || s.raw_lbs_per_unit || meta.rawPerUnit);
    const yieldRatio = Number(s.yieldRatio || 0);
    const computedCooked = raw && yieldRatio ? Number((raw * yieldRatio).toFixed(2)) : meta.cookedPerUnit;
    return {
      key: meta.key,
      label: meta.label,
      unit: meta.unit,
      plural: meta.plural,
      cookedPerUnit: Number(s.lbs_per_unit || s.owner_reported_cooked_lbs_per_unit || computedCooked),
      rawPerUnit: raw,
      unitsPerCase: Number(s.cutsPerCase || s.racksPerCase || s.lbsPerBatch || s.units_per_case || meta.unitsPerCase)
    };
  }

  function isMondayIso(dateStr) {
    if (!dateStr || !/^\d{4}-\d{2}-\d{2}$/.test(dateStr)) return false;
    const parts = dateStr.split('-').map(Number);
    const d = new Date(Date.UTC(parts[0], parts[1] - 1, parts[2]));
    return d.getUTCDay() === 1;
  }

  function computeCateringPrep(opts) {
    const guests = Number(opts.guests);
    const lbPerGuest = Number(opts.lbPerGuest);
    const sideCount = Number(opts.sideCount);
    const sideOz = Number(opts.sideOz);
    const selectedMeats = Array.isArray(opts.selectedMeats) ? opts.selectedMeats : [];
    const shares = opts.shares || {};

    if (!Number.isFinite(guests) || guests < 10 || guests > 1000) {
      return { error: 'Enter between 10 and 1,000 guests.' };
    }
    if (!Number.isFinite(lbPerGuest) || lbPerGuest < 0.25 || lbPerGuest > 1.0) {
      return { error: 'Meat per guest must be between 0.25 and 1.0 lb.' };
    }
    if (selectedMeats.length === 0) {
      return { error: 'Pick at least one meat.' };
    }
    if (opts.pickupDate && isMondayIso(opts.pickupDate)) {
      return { error: 'Closed Monday — pick Tuesday through Sunday.' };
    }

    const totalCookedLbs = +(guests * lbPerGuest).toFixed(2);
    let rawShareSum = 0;
    selectedMeats.forEach(function (k) {
      const v = Number(shares[k]);
      rawShareSum += Number.isFinite(v) && v > 0 ? v : 1;
    });

    const meats = selectedMeats.map(function (k) {
      const base = MEAT_META.find(function (m) { return m.key === k; });
      const spec = getSpec(base);
      const w = Number(shares[k]);
      const share = (Number.isFinite(w) && w > 0 ? w : 1) / rawShareSum;
      const cookedLbs = +(totalCookedLbs * share).toFixed(2);
      const units = Math.ceil(cookedLbs / spec.cookedPerUnit);
      const rawLbs = +(units * spec.rawPerUnit).toFixed(1);
      const cases = Math.ceil(units / spec.unitsPerCase);
      return {
        key: spec.key,
        label: spec.label,
        sharePct: Math.round(share * 100),
        cookedLbs: cookedLbs,
        units: units,
        unitLabel: units === 1 ? spec.unit : spec.plural,
        rawLbs: rawLbs,
        cases: cases
      };
    });

    const validSideCount = Number.isFinite(sideCount) && sideCount >= 0 ? sideCount : 2;
    const validSideOz = Number.isFinite(sideOz) && sideOz > 0 ? sideOz : 4;
    const totalSideOz = guests * validSideCount * validSideOz;
    const totalSideLbs = +(totalSideOz / 16).toFixed(1);
    const cornbreadCount = opts.includeCornbread ? guests : 0;

    const payloadSides =
      global.BBQ_PAYLOADS &&
      global.BBQ_PAYLOADS.menu_mix &&
      Array.isArray(global.BBQ_PAYLOADS.menu_mix.top_sides) &&
      global.BBQ_PAYLOADS.menu_mix.top_sides.length
        ? global.BBQ_PAYLOADS.menu_mix.top_sides
        : DEFAULT_SIDES;

    return {
      error: null,
      guests: guests,
      lbPerGuest: lbPerGuest,
      totalCookedLbs: totalCookedLbs,
      summaryLine: guests + ' guests × ' + lbPerGuest + ' lb = ' + totalCookedLbs + ' lb cooked meat',
      meats: meats,
      sides: {
        servingsPerGuest: validSideCount,
        ozPerServing: validSideOz,
        totalServings: guests * validSideCount,
        totalLbs: totalSideLbs,
        options: payloadSides
      },
      cornbreadCount: cornbreadCount
    };
  }

  function initCateringCalculator() {
    const root = document.getElementById('subtab-view-catering');
    if (!root || root.dataset.cateringInit === '1') return;
    root.dataset.cateringInit = '1';

    const guestsEl = document.getElementById('catering-guests');
    const lbEl = document.getElementById('catering-lb-per-guest');
    const sideCountEl = document.getElementById('catering-side-count');
    const sideOzEl = document.getElementById('catering-side-oz');
    const cornbreadEl = document.getElementById('catering-cornbread');
    const dateEl = document.getElementById('catering-pickup-date');
    const timeEl = document.getElementById('catering-pickup-time');
    const errorEl = document.getElementById('catering-error');
    const noticeEl = document.getElementById('catering-short-notice');
    const summaryEl = document.getElementById('catering-summary-line');
    const resultsEl = document.getElementById('catering-results-body');
    const savedEl = document.getElementById('catering-saved-orders');
    const printBtn = document.getElementById('btn-catering-print');
    const saveBtn = document.getElementById('btn-catering-save');

    function getSelectedMeats() {
      return Array.from(root.querySelectorAll('input[name="catering-meat"]:checked')).map(function (cb) {
        return cb.value;
      });
    }

    function renderSaved() {
      if (!savedEl) return;
      const orders = safeReadOrders();
      savedEl.textContent = '';
      if (!orders.length) {
        const p = document.createElement('p');
        p.className = 'catering-empty';
        p.textContent = 'No saved catering orders yet.';
        savedEl.appendChild(p);
        return;
      }
      orders.slice().reverse().forEach(function (ord) {
        const row = document.createElement('div');
        row.className = 'catering-saved-row';
        const info = document.createElement('span');
        info.textContent = (ord.pickupDate || 'Unscheduled') + ' ' + (ord.pickupTime || '') + ' — ' + ord.summaryLine;
        const del = document.createElement('button');
        del.type = 'button';
        del.className = 'btn-catering-del';
        del.textContent = 'Remove';
        del.addEventListener('click', function () {
          const next = safeReadOrders().filter(function (o) { return o.id !== ord.id; });
          safeWriteOrders(next);
          renderSaved();
        });
        row.appendChild(info);
        row.appendChild(del);
        savedEl.appendChild(row);
      });
    }

    function getMeatShares() {
      const shares = {};
      root.querySelectorAll('.catering-share-input').forEach(function (inp) {
        shares[inp.dataset.meat] = Number(inp.value);
      });
      return shares;
    }

    function recalc() {
      const res = computeCateringPrep({
        guests: guestsEl ? guestsEl.value : 50,
        lbPerGuest: lbEl ? lbEl.value : 0.5,
        sideCount: sideCountEl ? sideCountEl.value : 2,
        sideOz: sideOzEl ? sideOzEl.value : 4,
        includeCornbread: cornbreadEl ? cornbreadEl.checked : false,
        pickupDate: dateEl ? dateEl.value : '',
        selectedMeats: getSelectedMeats(),
        shares: getMeatShares()
      });

      if (noticeEl && dateEl && dateEl.value) {
        const pickupTs = Date.parse(dateEl.value + 'T12:00:00');
        const diffHours = (pickupTs - Date.now()) / 3600000;
        noticeEl.hidden = !(Number.isFinite(diffHours) && diffHours >= 0 && diffHours < 24);
      } else if (noticeEl) {
        noticeEl.hidden = true;
      }

      if (res.error) {
        if (errorEl) {
          errorEl.textContent = res.error;
          errorEl.hidden = false;
        }
        if (summaryEl) summaryEl.textContent = '';
        if (resultsEl) resultsEl.textContent = '';
        return null;
      }

      if (errorEl) {
        errorEl.textContent = '';
        errorEl.hidden = true;
      }
      if (summaryEl) summaryEl.textContent = res.summaryLine;
      if (resultsEl) {
        resultsEl.textContent = '';
        const headers = ['Item', 'Prep Count (Raw)', 'Cooked Target', 'Cases / Notes'];
        res.meats.forEach(function (m) {
          const tr = document.createElement('tr');
          [
            m.label,
            m.units + ' ' + m.unitLabel + ' (' + m.rawLbs + ' lb raw)',
            m.cookedLbs + ' lb (' + m.sharePct + '%)',
            m.cases + (m.cases === 1 ? ' case' : ' cases')
          ].forEach(function (cellText, idx) {
            const td = document.createElement('td');
            td.setAttribute('data-label', headers[idx]);
            td.textContent = cellText;
            tr.appendChild(td);
          });
          resultsEl.appendChild(tr);
        });
        const sideTr = document.createElement('tr');
        [
          'Sides (' + res.sides.servingsPerGuest + ' × ' + res.sides.ozPerServing + ' oz)',
          res.sides.totalServings + ' servings',
          res.sides.totalLbs + ' lb total',
          res.cornbreadCount ? (res.cornbreadCount + ' cornbread') : '—'
        ].forEach(function (cellText, idx) {
          const td = document.createElement('td');
          td.setAttribute('data-label', headers[idx]);
          td.textContent = cellText;
          sideTr.appendChild(td);
        });
        resultsEl.appendChild(sideTr);
      }
      return res;
    }

    root.addEventListener('input', recalc);
    root.addEventListener('change', recalc);

    if (printBtn) {
      printBtn.addEventListener('click', function () {
        if (global.print) global.print();
      });
    }
    if (saveBtn) {
      saveBtn.addEventListener('click', function () {
        const res = recalc();
        if (!res) return;
        const orders = safeReadOrders();
        orders.push({
          id: 'cat_' + Date.now(),
          pickupDate: dateEl ? dateEl.value : '',
          pickupTime: timeEl ? timeEl.value : '',
          summaryLine: res.summaryLine,
          meats: res.meats,
          sides: res.sides,
          cornbreadCount: res.cornbreadCount
        });
        safeWriteOrders(orders);
        renderSaved();
      });
    }

    renderSaved();
    recalc();

    const subtabBtn = document.getElementById('btn-subtab-catering');
    if (subtabBtn) {
      subtabBtn.addEventListener('click', function () {
        document.querySelectorAll('[id^="subtab-view-"]').forEach(function (el) {
          el.style.display = el.id === 'subtab-view-catering' ? 'block' : 'none';
        });
        document.querySelectorAll('[id^="btn-subtab-"]').forEach(function (btn) {
          btn.classList.toggle('active', btn.id === 'btn-subtab-catering');
        });
        document.title = 'Catering Prep — Yellow Rose BBQ';
      });
      document.querySelectorAll('[id^="btn-subtab-"]').forEach(function (btn) {
        if (btn.id !== 'btn-subtab-catering') {
          btn.addEventListener('click', function () {
            root.style.display = 'none';
            subtabBtn.classList.remove('active');
          });
        }
      });
    }
    const topCatBtn = document.getElementById('tab-btn-catering');
    if (topCatBtn && subtabBtn) {
      topCatBtn.addEventListener('click', function () {
        const fcTab = document.getElementById('tab-btn-forecasting');
        if (fcTab) fcTab.click();
        subtabBtn.click();
      });
    }
  }

  function getCateringOrdersForDate(isoDate) {
    if (!isoDate) return [];
    return safeReadOrders().filter(function (o) { return o.pickupDate === isoDate; });
  }

  global.YRB_CATERING = {
    computeCateringPrep: computeCateringPrep,
    initCateringCalculator: initCateringCalculator,
    isMondayIso: isMondayIso,
    getCateringOrdersForDate: getCateringOrdersForDate
  };

  if (typeof document !== 'undefined') {
    document.addEventListener('DOMContentLoaded', initCateringCalculator);
  }
})(typeof window !== 'undefined' ? window : globalThis);
