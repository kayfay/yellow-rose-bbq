/**
 * Yellow Rose BBQ - shop-timezone + hourly-actuals helpers.
 * Pure functions (no DOM) so they can be verified under node.
 * Shop timezone is America/New_York; never rely on the browser's timezone.
 */
(function (root) {
  const SHOP_TZ = 'America/New_York';
  const HAS_ZONE = /(Z|[+-]\d{2}:?\d{2})$/;

  let simulatedNow = null;
  let lastSyncedAt = null;

  function setSimulatedNow(val) {
    if (!val) {
      simulatedNow = null;
      return null;
    }
    const d = val instanceof Date ? new Date(val.getTime()) : new Date(val);
    simulatedNow = isNaN(d.getTime()) ? null : d;
    return simulatedNow;
  }

  function clearSimulatedNow() {
    simulatedNow = null;
  }

  function setLastSyncedAt(val) {
    if (!val) {
      lastSyncedAt = null;
      return null;
    }
    const d = val instanceof Date ? new Date(val.getTime()) : new Date(val);
    lastSyncedAt = isNaN(d.getTime()) ? null : d;
    return lastSyncedAt;
  }

  function getLastSyncedAt() {
    return lastSyncedAt ? new Date(lastSyncedAt.getTime()) : null;
  }

  function getSyncHealth(syncIsoOrDate, now) {
    const effNow = now instanceof Date ? now : (now ? new Date(now) : new Date());
    const syncDate = syncIsoOrDate instanceof Date
      ? syncIsoOrDate
      : (syncIsoOrDate ? new Date(syncIsoOrDate) : getLastSyncedAt());
    if (!syncDate || isNaN(syncDate.getTime()) || isNaN(effNow.getTime())) {
      return { ageMinutes: 0, state: 'fresh', label: 'Live Sync', badgeText: '● Live Sync' };
    }
    const ageMinutes = Math.max(0, Math.round((effNow.getTime() - syncDate.getTime()) / 60000));
    const effDow = new Intl.DateTimeFormat('en-US', { timeZone: SHOP_TZ, weekday: 'short' }).format(effNow);
    const effHour = parseInt(new Intl.DateTimeFormat('en-US', {
      timeZone: SHOP_TZ, hour: 'numeric', hourCycle: 'h23'
    }).format(effNow), 10) % 24;
    const isClosed = (effDow === 'Mon') || effHour < 10 || effHour >= 21;
    if (isClosed && ageMinutes <= 1440) {
      return { ageMinutes, state: 'fresh', label: 'Closed · Synced', badgeText: '● Closed · Synced' };
    }
    if (ageMinutes < 30) {
      return { ageMinutes, state: 'fresh', label: 'Live Sync', badgeText: '● Live Sync' };
    }
    if (ageMinutes <= 120) {
      return { ageMinutes, state: 'warning', label: 'Sync Lag', badgeText: `⚠ Sync Lag (${ageMinutes}m ago)` };
    }
    const hours = Math.max(2, Math.round(ageMinutes / 60));
    return { ageMinutes, state: 'stale', label: 'Stale Sync', badgeText: `⚠ Stale Sync (${hours}h ago)` };
  }

  function getEffectiveNow() {
    return simulatedNow ? new Date(simulatedNow.getTime()) : new Date();
  }

  function isSimulating() {
    return simulatedNow !== null;
  }

  /** YYYY-MM-DD of an instant in the shop timezone. */
  function shopDateStr(date) {
    const d = date || getEffectiveNow();
    return new Intl.DateTimeFormat('en-CA', {
      timeZone: SHOP_TZ, year: 'numeric', month: '2-digit', day: '2-digit'
    }).format(d);
  }

  /** Hour (0-23) of an instant in the shop timezone. */
  function shopHour(date) {
    const d = date || getEffectiveNow();
    const h = new Intl.DateTimeFormat('en-US', {
      timeZone: SHOP_TZ, hour: 'numeric', hourCycle: 'h23'
    }).format(d);
    return parseInt(h, 10) % 24;
  }

  /** Minute (0-59) of an instant in the shop timezone. */
  function shopMinute(date) {
    const d = date || getEffectiveNow();
    const m = new Intl.DateTimeFormat('en-US', {
      timeZone: SHOP_TZ, minute: 'numeric'
    }).format(d);
    return parseInt(m, 10) % 60;
  }

  /** Construct a Date instant matching YYYY-MM-DD and integer hour (0-23) in shop timezone. */
  function createShopInstant(dateStr, hour) {
    if (!dateStr) dateStr = shopDateStr();
    const [y, m, d] = dateStr.split('-').map(Number);
    const noonUtc = new Date(Date.UTC(y, m - 1, d, 12, 0, 0, 0));
    const dtf = new Intl.DateTimeFormat('en-US', {
      timeZone: SHOP_TZ,
      hourCycle: 'h23',
      hour: 'numeric'
    });
    const parts = Object.fromEntries(dtf.formatToParts(noonUtc).map(p => [p.type, p.value]));
    const nyHourAtNoonUtc = parseInt(parts.hour, 10);
    const targetHour = (hour !== undefined && hour !== null ? hour : 12);
    const diffHours = targetHour - nyHourAtNoonUtc;
    let candidate = new Date(noonUtc.getTime() + diffHours * 3600000);
    // Adjust 1h if crossing a 2:00 AM DST boundary (spring-forward / fall-back)
    const actualParts = Object.fromEntries(dtf.formatToParts(candidate).map(p => [p.type, p.value]));
    const actualHour = parseInt(actualParts.hour, 10) % 24;
    if (actualHour !== targetHour) {
      let delta = targetHour - actualHour;
      if (delta > 12) delta -= 24;
      if (delta < -12) delta += 24;
      candidate = new Date(candidate.getTime() + delta * 3600000);
    }
    return candidate;
  }

  /**
   * "October 14, 2026 at 11:38 PM EDT" for a tz-aware ISO string.
   * Legacy naive strings are treated as shop wall-clock time and shown with "ET".
   */
  function formatShopTimestamp(iso) {
    if (!iso || typeof iso !== 'string') return null;
    if (HAS_ZONE.test(iso.trim())) {
      const d = new Date(iso);
      if (isNaN(d.getTime())) return null;
      const datePart = d.toLocaleDateString('en-US', {
        timeZone: SHOP_TZ, month: 'long', day: 'numeric', year: 'numeric'
      });
      const timePart = d.toLocaleTimeString('en-US', {
        timeZone: SHOP_TZ, hour: 'numeric', minute: '2-digit', timeZoneName: 'short'
      });
      return `${datePart} at ${timePart}`;
    }
    const m = iso.trim().match(/^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/);
    if (!m) return null;
    const wall = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]));
    const datePart = wall.toLocaleDateString('en-US', {
      timeZone: 'UTC', month: 'long', day: 'numeric', year: 'numeric'
    });
    const timePart = wall.toLocaleTimeString('en-US', {
      timeZone: 'UTC', hour: 'numeric', minute: '2-digit'
    });
    return `${datePart} at ${timePart} EST`;
  }

  function weekdayIndexMon0(dateStr) {
    const d = new Date(dateStr + 'T00:00:00Z');
    return (d.getUTCDay() + 6) % 7;
  }

  function resolveEffectiveCutoff(actuals, dayData, targetDate, effNow, syncNow) {
    const today = shopDateStr(effNow);
    const isToday = targetDate === today;
    const isPast = targetDate < today;
    const isFuture = targetDate > today;
    let cutoff = isPast ? 23 : (isToday ? shopHour(effNow) : -1);
    let effMinute = shopMinute(effNow);
    let isMidDaySynced = false;

    const hasRealActuals = !!(dayData && dayData.buckets && (dayData.total_orders > 0 || dayData.total_sales_usd > 0));
    let lastActiveBucketHour = -1;
    if (hasRealActuals && Array.isArray(dayData.buckets)) {
      for (let h = 23; h >= 0; h--) {
        const b = dayData.buckets[h];
        if (b && (Number(b.sales_usd) > 0 || Number(b.orders) > 0)) {
          lastActiveBucketHour = h;
          break;
        }
      }
    }

    if (!isSimulating()) {
      const rawSync = syncNow !== undefined ? syncNow : (lastSyncedAt || (actuals && actuals.generated_at) || null);
      const syncInst = rawSync ? (rawSync instanceof Date ? rawSync : new Date(rawSync)) : null;
      const validSync = syncInst && !isNaN(syncInst.getTime());

      if (validSync && shopDateStr(syncInst) === targetDate) {
        const syncHr = shopHour(syncInst);
        const syncMin = shopMinute(syncInst);
        // If sync timestamp is on targetDate during active service (10 <= hour < 20), and either today's clock is ahead
        // of syncInst or targetDate was only synced mid-day (lastActiveBucketHour < 19), anchor cutoff to syncInst.
        if (syncHr >= 10 && syncHr < 20 && ((isToday && syncInst.getTime() < effNow.getTime()) || (isPast && lastActiveBucketHour < 19))) {
          cutoff = syncHr;
          effMinute = syncMin;
          isMidDaySynced = true;
        }
      }

      // Additional safeguard: if viewing Today after 8 PM wall-clock (cutoff >= 20) or an incomplete mid-day sync
      // (including a past date where recorded POS buckets stopped mid-day before dinner rush), bound cutoff to lastActiveBucketHour.
      if ((isToday || isPast || isMidDaySynced) && cutoff >= 20 && hasRealActuals && lastActiveBucketHour >= 10 && lastActiveBucketHour <= 16) {
        cutoff = lastActiveBucketHour;
        effMinute = 59;
        isMidDaySynced = true;
      } else if ((isToday || isMidDaySynced) && cutoff >= 20 && hasRealActuals && lastActiveBucketHour >= 10 && lastActiveBucketHour < 19) {
        cutoff = lastActiveBucketHour;
        effMinute = 59;
        isMidDaySynced = true;
      }
    }

    return { today, isToday, isPast, isFuture, cutoff, effMinute, isMidDaySynced, hasRealActuals, lastActiveBucketHour };
  }

  /**
   * Build chart series + summary for one shop-local date.
   * forecastRecords: [{hour, predicted_orders, predicted_revenue}]
   * Returns null when the date is in the future (forecast-only).
   */
  function buildActualsOverlay(actuals, snapshots, dateStr, forecastRecords, now, syncNow) {
    const effNow = now || getEffectiveNow();
    const today = shopDateStr(effNow);
    if (dateStr > today) return null;
    const dayData = actuals && actuals.days ? actuals.days[dateStr] : null;
    const resolved = resolveEffectiveCutoff(actuals, dayData, dateStr, effNow, syncNow);
    const isToday = resolved.isToday || resolved.isMidDaySynced;
    const cutoff = resolved.cutoff;
    const recs = Array.isArray(forecastRecords) ? forecastRecords : [];

    const actualOrders = recs.map(r => {
      if (!dayData || r.hour > cutoff) return null;
      return dayData.buckets[r.hour] ? dayData.buckets[r.hour].orders : null;
    });

    // Reconstructed baseline: same-weekday average, excluding the picked date.
    let baselineOrders = null;
    const base = actuals && actuals.weekday_baseline
      ? actuals.weekday_baseline[String(weekdayIndexMon0(dateStr))] : null;
    if (base) {
      const n = base.n - (dayData ? 1 : 0);
      if (n > 0) {
        baselineOrders = recs.map(r => {
          const own = dayData && dayData.buckets[r.hour] ? dayData.buckets[r.hour].orders : 0;
          const sum = base.orders_sum[r.hour] - own;
          return Math.round((sum / n) * 10) / 10;
        });
      }
    }

    const snap = snapshots && snapshots[dateStr] ? snapshots[dateStr].hourly_forecast : null;
    const snapshotOrders = snap
      ? recs.map(r => { const s = snap.find(x => x.hour === r.hour); return s ? s.predicted_orders : null; })
      : null;

    let actualSales = 0;
    let actualOrderCount = 0;
    let forecastToHour = 0;
    let forecastFullDay = 0;
    recs.forEach(r => {
      const rev = r.predicted_revenue || 0;
      forecastFullDay += rev;
      if (r.hour <= cutoff) {
        forecastToHour += rev;
        if (dayData && dayData.buckets[r.hour]) {
          actualSales += dayData.buckets[r.hour].sales_usd;
          actualOrderCount += dayData.buckets[r.hour].orders;
        }
      }
    });

    return {
      date: dateStr,
      isToday,
      cutoffHour: cutoff,
      hasActuals: !!dayData,
      actualOrders,
      baselineOrders,
      snapshotOrders,
      summary: {
        actualSales: Math.round(actualSales * 100) / 100,
        actualOrders: actualOrderCount,
        forecastToHour: Math.round(forecastToHour * 100) / 100,
        forecastFullDay: Math.round(forecastFullDay * 100) / 100
      }
    };
  }

  /**
   * Compute hour-by-hour turnover and blended summary for a given date.
   * Distinguishes:
   *   - 'actual': hour has elapsed (< cutoff on today, or all hours on past date)
   *   - 'live': current hour in progress (=== cutoff on today)
   *   - 'predicted': upcoming hour (> cutoff on today, or future date)
   */
  function computeBlendedDayMetrics(actuals, forecastRecords, now, dateStr, syncNow) {
    const effNow = now || getEffectiveNow();
    const today = shopDateStr(effNow);
    const targetDate = dateStr || today;
    const dayData = actuals && actuals.days ? actuals.days[targetDate] : null;
    const resolved = resolveEffectiveCutoff(actuals, dayData, targetDate, effNow, syncNow);
    const isToday = resolved.isToday;
    const isPast = resolved.isPast && !resolved.isMidDaySynced;
    const isFuture = resolved.isFuture;
    const isInProgressDay = isToday || resolved.isMidDaySynced;
    const cutoff = resolved.cutoff;
    const recs = Array.isArray(forecastRecords) ? forecastRecords : [];

    // Fallback baseline for dates or simulations where POS actuals haven't yet been synced/recorded
    let fallbackBuckets = null;
    const hasRealActuals = resolved.hasRealActuals;
    const liveFrac = (isInProgressDay && hasRealActuals && !isSimulating()) ? resolved.effMinute / 60 : 1;
    // Never fabricate "actuals" from weekday history in live mode; only allow fallback buckets if explicitly simulating.
    if (isSimulating() && !hasRealActuals && actuals && actuals.weekday_baseline && weekdayIndexMon0(targetDate) !== 0) {
      const dowIdx = String(weekdayIndexMon0(targetDate));
      const base = actuals.weekday_baseline[dowIdx];
      if (base && base.n > 0) {
        fallbackBuckets = [];
        for (let h = 0; h < 24; h++) {
          fallbackBuckets.push({
            hour: h,
            sales_usd: Math.round((base.sales_sum[h] / base.n) * 100) / 100,
            orders: Math.round(base.orders_sum[h] / base.n)
          });
        }
      }
    }

    const hourly = [];
    let actualSalesSoFar = 0;
    let actualOrdersSoFar = 0;
    let forecastToHour = 0;
    let forecastRemaining = 0;
    let forecastFullDay = 0;
    let forecastBrisketToHour = 0;
    let forecastPorkToHour = 0;
    let remainingBrisketCooked = 0;
    let remainingPorkCooked = 0;

    for (let h = 0; h < 24; h++) {
      const rec = recs.find(r => r.hour === h) || {};
      let actualBucket = (dayData && dayData.buckets && dayData.buckets[h])
        ? dayData.buckets[h]
        : (fallbackBuckets ? fallbackBuckets[h] : null);

      if (!actualBucket) {
        actualBucket = {
          hour: h,
          sales_usd: 0.0,
          orders: 0
        };
      }

      const predRev = Number(rec.predicted_revenue || 0);
      const predOrders = Number(rec.predicted_orders || 0);
      const brisketLbs = Number(rec.brisket_cooked_lbs || 0);
      const porkLbs = Number(rec.pork_cooked_lbs || 0);
      forecastFullDay += predRev;

      let status = 'predicted';
      if (isPast) {
        status = 'actual';
      } else if (isInProgressDay) {
        if (h < cutoff) {
          status = 'actual';
        } else if (h === cutoff) {
          status = 'live';
        } else {
          status = 'predicted';
        }
      } else {
        status = 'predicted';
      }

      const actSales = actualBucket.sales_usd;
      const actOrders = actualBucket.orders;

      if (status === 'actual') {
        actualSalesSoFar += actSales;
        actualOrdersSoFar += actOrders;
        forecastToHour += predRev;
        forecastBrisketToHour += brisketLbs;
        forecastPorkToHour += porkLbs;
      } else if (status === 'live') {
        actualSalesSoFar += actSales;
        actualOrdersSoFar += actOrders;
        forecastToHour += predRev;
        forecastBrisketToHour += brisketLbs * liveFrac;
        forecastPorkToHour += porkLbs * liveFrac;
        remainingBrisketCooked += brisketLbs * (1 - liveFrac);
        remainingPorkCooked += porkLbs * (1 - liveFrac);
      } else {
        forecastRemaining += predRev;
        remainingBrisketCooked += brisketLbs;
        remainingPorkCooked += porkLbs;
      }

      // Variance calculation
      const varSales = Math.round((actSales - predRev) * 100) / 100;
      const varOrders = actOrders - predOrders;
      const varPct = predRev > 0 ? Math.round(((actSales - predRev) / predRev) * 1000) / 10 : 0;

      // Format 12-hour display string (Eastern Standard Time)
      const hour12 = h === 0 ? 12 : (h > 12 ? h - 12 : h);
      const ampm = h >= 12 ? 'PM' : 'AM';
      const hourDisplay = `${hour12}:00 ${ampm} EST`;

      hourly.push({
        hour: h,
        hourDisplay,
        status, // 'actual' | 'live' | 'predicted'
        actualSales: actSales,
        actualOrders: actOrders,
        predictedRevenue: predRev,
        predictedOrders: predOrders,
        varianceSales: varSales,
        varianceOrders: varOrders,
        variancePct: varPct,
        brisketCookedLbs: brisketLbs,
        porkCookedLbs: porkLbs
      });
    }

    // Projected Day Total = Current POS + (remaining-hours weight x historical weekday average).
    // Both come from real POS history (weekday_baseline), so the projection does not collapse to
    // "actual so far" when the hourly forecast is on a different scale than the POS.
    let historicalDayAvg = null;
    let remainingHoursWeight = null;
    let typicalToHour = null;
    // Monday is the closed day: never project a Monday total from history (time travel included).
    const dowIdx = weekdayIndexMon0(targetDate);
    const dowBase = (dowIdx !== 0 && actuals && actuals.weekday_baseline) ? actuals.weekday_baseline[String(dowIdx)] : null;
    if (dowBase && dowBase.n > 0 && Array.isArray(dowBase.sales_sum) && dowBase.sales_sum.length === 24) {
      const avgByHour = dowBase.sales_sum.map(v => (Number(v) || 0) / dowBase.n);
      const dayAvg = avgByHour.reduce((a, b) => a + b, 0);
      if (dayAvg > 0) {
        // The live hour counts only for the part that has elapsed (minutes/60) when running on the real clock
        // or anchored to a mid-day sync timestamp; a simulated clock, a past day, fallback day, or full hour bucket counts it as 1.
        const elapsedWeight = h => (h < cutoff ? 1 : (h === cutoff ? liveFrac : 0));
        typicalToHour = avgByHour.reduce((a, v, h) => a + v * elapsedWeight(h), 0);
        const remainingAvg = avgByHour.reduce((a, v, h) => a + v * (1 - elapsedWeight(h)), 0);
        historicalDayAvg = dayAvg;
        remainingHoursWeight = remainingAvg / dayAvg;
      }
    }
    const blendedTotalRevenue = historicalDayAvg !== null
      ? Math.round((actualSalesSoFar + remainingHoursWeight * historicalDayAvg) * 100) / 100
      : Math.round((actualSalesSoFar + forecastRemaining) * 100) / 100;
    // Pace is measured against what this weekday has really sold by this hour (POS history),
    // falling back to the hourly forecast only when no history exists.
    let paceBaseline = (typicalToHour !== null && typicalToHour > 0) ? typicalToHour : forecastToHour;
    if (isInProgressDay && hasRealActuals && !isSimulating() && dowBase && dowBase.n > 0 && typicalToHour !== null && typicalToHour < 50) {
      const cutoffAvg = (Number(dowBase.sales_sum[cutoff]) || 0) / dowBase.n;
      if (cutoffAvg > 0) {
        paceBaseline = Math.max(paceBaseline, typicalToHour + cutoffAvg * Math.max(0.25 - liveFrac, 0));
      }
    }
    const pacingUsd = hasRealActuals ? Math.round((actualSalesSoFar - paceBaseline) * 100) / 100 : 0;
    const pacingPct = (hasRealActuals && paceBaseline > 0) ? Math.round(((actualSalesSoFar - paceBaseline) / paceBaseline) * 1000) / 10 : 0;
    const pacingRatio = (hasRealActuals && paceBaseline > 0) ? (actualSalesSoFar / paceBaseline) : 1.0;
    const meatPacingRatio = Math.min(2.5, Math.max(0.25, pacingRatio));
    const actualBrisketCooked = Math.round(forecastBrisketToHour * meatPacingRatio * 10) / 10;
    const actualPorkCooked = Math.round(forecastPorkToHour * meatPacingRatio * 10) / 10;
    const blendedBrisketCooked = Math.round((actualBrisketCooked + remainingBrisketCooked) * 10) / 10;
    const blendedPorkCooked = Math.round((actualPorkCooked + remainingPorkCooked) * 10) / 10;

    return {
      date: targetDate,
      isToday,
      isPast,
      isFuture,
      cutoffHour: cutoff,
      hasActuals: hasRealActuals,
      isFallback: !hasRealActuals && !!fallbackBuckets,
      hourly,
      summary: {
        actualSalesSoFar: Math.round(actualSalesSoFar * 100) / 100,
        actualOrdersSoFar,
        forecastToHour: Math.round(forecastToHour * 100) / 100,
        forecastRemaining: Math.round(forecastRemaining * 100) / 100,
        forecastFullDay: Math.round(forecastFullDay * 100) / 100,
        blendedTotalRevenue,
        historicalDayAvg: historicalDayAvg === null ? null : Math.round(historicalDayAvg * 100) / 100,
        typicalToHour: typicalToHour === null ? null : Math.round(typicalToHour * 100) / 100,
        remainingHoursWeight: remainingHoursWeight === null ? null : Math.round(remainingHoursWeight * 1000) / 1000,
        pacingUsd,
        pacingPct,
        pacingRatio: Math.round(pacingRatio * 100) / 100,
        actualBrisketCooked,
        remainingBrisketCooked: Math.round(remainingBrisketCooked * 10) / 10,
        blendedBrisketCooked,
        actualPorkCooked,
        remainingPorkCooked: Math.round(remainingPorkCooked * 10) / 10,
        blendedPorkCooked
      }
    };
  }

  const api = {
    SHOP_TZ,
    setSimulatedNow,
    clearSimulatedNow,
    getEffectiveNow,
    isSimulating,
    setLastSyncedAt,
    getLastSyncedAt,
    getSyncHealth,
    shopDateStr,
    shopHour,
    shopMinute,
    createShopInstant,
    formatShopTimestamp,
    buildActualsOverlay,
    computeBlendedDayMetrics
  };
  const frozenApi = Object.freeze(api);
  if (typeof module !== 'undefined' && module.exports) module.exports = frozenApi;
  root.ShopTime = frozenApi;
})(typeof window !== 'undefined' ? window : globalThis);

