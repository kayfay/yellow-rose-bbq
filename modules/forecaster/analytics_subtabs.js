/**
 * Yellow Rose BBQ — Forecaster Subtabs, Live Pacing & Executive BI Charts Module
 * Manages Shift Heatmap, Advanced Analytics & Sell-Out Trajectory, Event Impact &
 * Interactive Multiplier Calendar, Weather Impact, 24-Hour Predictive Velocity,
 * Hourly Rush Turnover Deck, and the Time-Travel Clock Simulator.
 */
(function (global) {
  'use strict';

  global.BBQModules = global.BBQModules || {};

  function handleDateSelectionLookup(selectedDateStr) {
    if (!selectedDateStr || typeof selectedDateStr !== 'string') return;
    const d = global.parseValidDate(selectedDateStr);
    if (!d) return;
    const dateFormatted = d.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      weekday: 'short'
    });

    const histCard = document.getElementById('historical-reference-card');
    if (!histCard) return;

    const dNow = new Date();
    const tzOffset = dNow.getTimezoneOffset() * 60000;
    const todayStr = (new Date(dNow.getTime() - tzOffset)).toISOString().split('T')[0];
    const isPast = selectedDateStr < todayStr;

    if (isPast) {
      histCard.style.display = 'block';
      const dow = d.getDay(); // 0=Sun, 6=Sat

      const dateLabel = document.getElementById('hist-date-label');
      const demandVal = document.getElementById('hist-demand-val');
      const weatherVal = document.getElementById('hist-weather-val');
      const eventVal = document.getElementById('hist-event-val');

      if (dateLabel) dateLabel.textContent = dateFormatted;

      // Real record for that date: actual sales vs the median of the same weekday, plus any calendar event. No typed-in text.
      const P = global.BBQ_PAYLOADS || {};
      const recs = (P.historical_payload && P.historical_payload.historical_records) || [];
      const rec = recs.find(r => r && r.date === selectedDateStr);
      const dayShort = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][dow];
      const dayLong = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][dow];
      const peers = recs.filter(r => r && r.day_name === dayShort && r.date !== selectedDateStr && (r.actual_revenue || 0) >= 1500).map(r => r.actual_revenue).sort((x, y) => x - y);
      const median = peers.length >= 3 ? (peers.length % 2 ? peers[(peers.length - 1) / 2] : (peers[peers.length / 2 - 1] + peers[peers.length / 2]) / 2) : null;
      const cal = Array.isArray(P.calendar_events) ? P.calendar_events.find(e => e && e.date === selectedDateStr) : null;
      if (demandVal) {
        if (rec && (rec.actual_revenue || 0) > 0 && median) demandVal.textContent = `${(rec.actual_revenue / median).toFixed(2)}x a typical ${dayLong} ($${Math.round(rec.actual_revenue).toLocaleString()} sold)`;
        else if (rec && (rec.actual_revenue || 0) > 0) demandVal.textContent = `$${Math.round(rec.actual_revenue).toLocaleString()} sold`;
        else demandVal.textContent = dow === 1 ? 'Closed (Monday)' : 'No sales recorded';
      }
      if (eventVal) eventVal.textContent = cal ? cal.title : 'No event on the calendar';
      if (weatherVal) weatherVal.textContent = 'Not recorded for past days';
    } else {
      histCard.style.display = 'none';
    }

    if (typeof renderPlotlyPredictiveChart === 'function') {
      renderPlotlyPredictiveChart();
    }
  }

  async function renderPlotlyShiftHeatmap(shift) {
    const container = document.getElementById('plotly-shift-heatmap');
    if (!container) return;

    if (!shift) {
      const shiftSelector = document.getElementById('shift-selector');
      shift = shiftSelector ? shiftSelector.value : 'all';
    }

    const hours = Array.from({ length: 24 }, (_, i) => {
      const h12 = i === 0 ? 12 : (i > 12 ? i - 12 : i);
      const ampm = i >= 12 ? 'PM' : 'AM';
      return `${h12}:00 ${ampm} EST`;
    });
    const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
    const defaultZ = days.map((d) => {
      return hours.map((_, h) => {
        if (h < 10 || h > 21) return 0;
        if (d === 'Saturday') return h === 12 || h === 18 ? 4.5 : (h >= 11 && h <= 20 ? 3.0 : 1.0);
        if (d === 'Friday') return h === 12 || h === 18 ? 3.5 : (h >= 11 && h <= 20 ? 2.5 : 0.8);
        if (d === 'Sunday') return h >= 11 && h <= 15 ? 2.8 : 0.5;
        if (d === 'Monday') return 0;
        return h >= 11 && h <= 14 ? 1.8 : (h >= 17 && h <= 20 ? 1.4 : 0.4);
      });
    });

    const defaultShiftLayout = {
      title: 'Historical & Predicted Hourly Sales Demand Heatmap',
      paper_bgcolor: 'rgba(0,0,0,0)',
      plot_bgcolor: 'rgba(20,20,30,0.6)',
      font: { color: '#f8fafc', family: 'Inter, system-ui, sans-serif', size: 10 },
      xaxis: { title: 'Time of Day (Pit Operating Window - 12-Hour EST)', gridcolor: '#334155', color: '#94a3b8' },
      yaxis: { gridcolor: '#334155', color: '#94a3b8' },
      margin: { l: 80, r: 40, t: 50, b: 50 }
    };

    try {
      let payload = global.BBQ_PAYLOADS?.shift_payload || null;
      if (!payload && typeof global.fetchJsonSafe === 'function') {
        payload = await global.fetchJsonSafe('clover_api/analytics/shift_payload.json?v=' + Date.now(), null, 4000);
      }
      if (payload && payload.plotly_heatmap && Array.isArray(payload.plotly_heatmap.data)) {
        const traces = JSON.parse(JSON.stringify(payload.plotly_heatmap.data));
        const layout = JSON.parse(JSON.stringify(payload.plotly_heatmap.layout || defaultShiftLayout));
        layout.plot_bgcolor = 'rgba(0,0,0,0)';
        layout.paper_bgcolor = 'rgba(0,0,0,0)';
        layout.font = { family: 'Inter, system-ui, sans-serif', color: '#94a3b8', size: 10 };
        if (layout.xaxis) {
          layout.xaxis.showgrid = false;
          layout.xaxis.zerolinecolor = '#334155';
          layout.xaxis.color = '#94a3b8';
        }
        if (traces.length > 0) {
          traces[0].colorscale = 'YlOrBr';
        }

        if (typeof d3 !== 'undefined' && typeof global.renderD3GenericChart === 'function') {
          global.renderD3GenericChart('plotly-shift-heatmap', traces, layout.title, true, shift);
          if (typeof global.injectMobileFaceCallouts === 'function') {
            global.injectMobileFaceCallouts(
              container,
              'Sat 12:00 PM – 2:00 PM (Peak Rush)',
              'Wed 3:00 PM – 4:00 PM (Midday Lull)',
              '11:00 AM – 9:00 PM Service Window'
            );
          }
        }
        return;
      }
    } catch (_err) {
      // Fallback to embedded shift heatmap dataset
    }

    const defaultShiftTraces = [{
      x: hours,
      y: days,
      z: defaultZ,
      type: 'heatmap',
      colorscale: 'YlOrBr',
      colorbar: { title: 'Relative Rush Density' }
    }];

    if (typeof d3 !== 'undefined' && typeof global.renderD3GenericChart === 'function') {
      global.renderD3GenericChart('plotly-shift-heatmap', defaultShiftTraces, defaultShiftLayout.title, true, shift);
      if (typeof global.injectMobileFaceCallouts === 'function') {
        global.injectMobileFaceCallouts(
          container,
          'Sat 12:00 PM – 2:00 PM (Peak Rush)',
          'Wed 3:00 PM – 4:00 PM (Midday Lull)',
          '11:00 AM – 9:00 PM Service Window'
        );
      }
    }
  }

  function renderAdvancedAnalytics() {
    const payload = global.BBQ_PAYLOADS?.advanced_payload || {};

    if (payload.market_basket) {
      const basketList = document.getElementById('market-basket-list');
      if (basketList) {
        basketList.innerHTML = payload.market_basket.map(item =>
          `<li><strong>${global.escapeHTML(item.pair)}</strong>: Bought together ${item.count} times (${item.confidence}% confidence)</li>`
        ).join('');
      }
    }

    const interList = document.getElementById('interaction-list');
    if (interList) {
      const im = payload.interaction_modeling || {};
      interList.innerHTML = `
        <li><strong>Normal Day Avg:</strong> $${Number(im.normal || 0).toFixed(2)}</li>
        <li><strong>Jaguars Game (Ideal Weather):</strong> $${Number(im.game_only || 0).toFixed(2)}</li>
        <li><strong>Heavy Rain (No Event):</strong> $${Number(im.rain_only || 0).toFixed(2)}</li>
        <li><strong>Jaguars Game + Heavy Rain:</strong> $${Number(im.game_and_rain || 0).toFixed(2)}</li>
      `;
    }

    const orderTypeList = document.getElementById('order-type-list');
    if (orderTypeList && Array.isArray(payload.order_type_segmentation)) {
      orderTypeList.innerHTML = '<ul>' + payload.order_type_segmentation.map(ot =>
        `<li><strong>${global.escapeHTML(ot.order_type || 'Unknown')}</strong>: ${ot.order_count || 0} orders, generating $${(ot.total_revenue || 0).toLocaleString()} (avg $${Number(ot.avg_ticket || 0).toFixed(2)}/ticket)</li>`
      ).join('') + '</ul>';
    }

    const cannList = document.getElementById('cannibalization-list');
    if (cannList) {
      const cann = payload.cannibalization || {};
      const fmtVal = (v, fb) => (v === null || v === undefined ? fb : global.escapeHTML(String(v)));
      cannList.innerHTML = `
        <li><strong>Avg Pork Ribs without Dino Ribs:</strong> ${fmtVal(cann.pork_ribs_avg_without_dino, '--')}</li>
        <li><strong>Avg Pork Ribs with Dino Ribs:</strong> ${fmtVal(cann.pork_ribs_avg_with_dino, '--')}</li>
        <li><strong>Impact on Pork Ribs:</strong> ${fmtVal(cann.impact_pct, '0')}%</li>
      `;
    }

    const paydayList = document.getElementById('payday-list');
    if (paydayList) {
      const pe = payload.payday_effect || {};
      paydayList.innerHTML = `
        <li><strong>Normal Avg Ticket:</strong> $${Number(pe.normal_avg_ticket || 0).toFixed(2)}</li>
        <li><strong>Payday Avg Ticket:</strong> $${Number(pe.payday_avg_ticket || 0).toFixed(2)}</li>
      `;
    }

    const selloutChartElem = document.getElementById('plotly-sellout-chart');
    if (selloutChartElem) {
      const mobile = global.isMobileViewport();
      const defaultSelloutHours = ['11:00 AM', '12:00 PM', '1:00 PM', '2:00 PM', '3:00 PM', '4:00 PM', '5:00 PM', '6:00 PM', '7:00 PM', '8:00 PM', '9:00 PM'];
      const defaultSelloutTraces = [
        {
          x: defaultSelloutHours,
          y: [100, 84, 66, 56, 50, 44, 34, 21, 11, 5, 2],
          name: 'Smoked Brisket Remaining (%)',
          type: 'scatter',
          mode: 'lines+markers',
          line: { color: '#D55E00', width: 3 },
          marker: { size: 6 }
        },
        {
          x: defaultSelloutHours,
          y: [100, 88, 74, 65, 58, 48, 32, 16, 7, 3, 0],
          name: 'Pork Spare Ribs Remaining (%)',
          type: 'scatter',
          mode: 'lines+markers',
          line: { color: '#CC79A7', width: 3 },
          marker: { size: 6 }
        },
        {
          x: defaultSelloutHours,
          y: [100, 90, 78, 70, 63, 55, 44, 31, 20, 12, 8],
          name: 'House Sausage Links Remaining (%)',
          type: 'scatter',
          mode: 'lines+markers',
          line: { color: '#56B4E9', width: 2.5, dash: 'dot' },
          marker: { size: 5 }
        }
      ];

      const rawSellout = (payload.sell_out_prediction_chart && Array.isArray(payload.sell_out_prediction_chart.data))
        ? payload.sell_out_prediction_chart.data : [];

      let sTraces = defaultSelloutTraces;
      let sLayout = {
        height: global.fitChartHeight(mobile ? 320 : 370),
        title: {
          text: mobile ? 'Hourly Meat Burn Rate (%)' : 'Share of Daily Meat Volume Sold by Hour (11:00 AM – 9:00 PM EST)',
          font: { size: mobile ? 11 : 13, color: '#f8fafc', family: 'Inter, system-ui, sans-serif' }
        },
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(15,23,42,0.45)',
        font: { color: '#f8fafc', family: 'Inter, system-ui, sans-serif', size: mobile ? 10 : 11 },
        xaxis: { showgrid: false, zeroline: false, tickangle: mobile ? -35 : 0, automargin: true },
        yaxis: { title: mobile ? '% Sold' : 'Cumulative Share of Daily Volume Sold (%)', range: [0, 108], ticksuffix: '%', gridcolor: 'rgba(148,163,184,0.12)', zeroline: false, automargin: true },
        legend: { orientation: 'h', y: 1.14, x: 0, font: { size: mobile ? 10 : 11 } },
        margin: mobile ? { l: 44, r: 16, t: 68, b: 56 } : { l: 58, r: 28, t: 74, b: 48 },
        shapes: [{
          type: 'line', xref: 'paper', yref: 'y', x0: 0, x1: 1, y0: 85, y1: 85,
          line: { color: '#E5A93C', width: 2, dash: 'dash' }
        }],
        annotations: [{
          xref: 'paper', yref: 'y', x: 0.01, y: 88, xanchor: 'left', yanchor: 'bottom',
          text: '85% Sold — Stop Bulk Slicing (Carve to Order)',
          showarrow: false, font: { color: '#E5A93C', size: mobile ? 9 : 11, family: 'Inter, system-ui, sans-serif' }
        }]
      };

      let burnNoteText = 'Most core meats pass 50% of daily volume by 2:00 PM EST and 85% by 6:00–7:00 PM EST — switch from bulk slicing to carve-to-order at 85%.';

      if (rawSellout.length > 0) {
        const hours = [11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21];
        const hourLabels = hours.map(h => (h === 12 ? '12:00 PM' : (h > 12 ? `${h - 12}:00 PM` : `${h}:00 AM`)));
        const groups = [
          { name: 'Smoked Brisket', color: '#D55E00', match: /brisket/i, exclude: /taco|quesa/i, sums: hours.map(() => 0) },
          { name: 'Pulled Pork', color: '#0072B2', match: /pork/i, exclude: /rib|taco|quesa/i, sums: hours.map(() => 0) },
          { name: 'Pork Spare Ribs', color: '#009E73', match: /rib/i, exclude: /dino|beef/i, sums: hours.map(() => 0) },
          { name: 'Tacos & Quesadillas', color: '#E69F00', match: /taco|quesa/i, exclude: /^$/, sums: hours.map(() => 0) }
        ];
        rawSellout.forEach(tr => {
          const nm = String(tr.name || '');
          const xs = Array.isArray(tr.x) ? tr.x : [];
          const ys = Array.isArray(tr.y) ? tr.y : [];
          const byHr = {};
          xs.forEach((xh, idx) => {
            const rawStr = String(xh).trim();
            let hNum = parseInt(rawStr, 10);
            if (/pm/i.test(rawStr) && hNum < 12) hNum += 12;
            if (/am/i.test(rawStr) && hNum === 12) hNum = 0;
            const val = Number(ys[idx]);
            if (Number.isFinite(hNum) && Number.isFinite(val)) byHr[hNum] = val;
          });
          groups.forEach(g => {
            if (g.match.test(nm) && !g.exclude.test(nm)) {
              let lastVal = 0;
              hours.forEach((hr, i) => {
                if (byHr[hr] !== undefined) lastVal = byHr[hr];
                g.sums[i] += lastVal;
              });
            }
          });
        });

        const builtTraces = [];
        const cross85 = [];
        groups.forEach(g => {
          const maxV = Math.max(...g.sums);
          if (maxV <= 0) return;
          const pctY = g.sums.map(v => Math.min(100, Math.round((v / maxV) * 100)));
          const idx85 = pctY.findIndex(p => p >= 85);
          if (idx85 >= 0) cross85.push(`${g.name} (~${hourLabels[idx85]} EST)`);
          builtTraces.push({
            x: hourLabels,
            y: pctY,
            name: g.name,
            type: 'scatter',
            mode: 'lines+markers',
            line: { color: g.color, width: 3 },
            marker: { size: 6 },
            hovertemplate: `${g.name}: %{y}% of daily sales sold by %{x} EST<extra></extra>`
          });
        });

        if (builtTraces.length > 0) {
          sTraces = builtTraces;
          if (cross85.length > 0) {
            burnNoteText = `When to stop bulk slicing (85% of daily volume sold): ${cross85.join(' · ')}. Switch to carve-to-order after these marks to protect hot-hold yield.`;
          }
        }
      }

      if (selloutChartElem.parentElement) {
        let burnNote = selloutChartElem.parentElement.querySelector('.chart-insight-callout');
        if (!burnNote) {
          burnNote = document.createElement('p');
          burnNote.className = 'chart-insight-callout';
          selloutChartElem.parentElement.insertBefore(burnNote, selloutChartElem);
        }
        burnNote.textContent = burnNoteText;
      }

      if (typeof Plotly !== 'undefined') {
        selloutChartElem.style.minHeight = `${sLayout.height}px`;
        Plotly.newPlot('plotly-sellout-chart', sTraces, sLayout, global.getPlotlyConfig());
        if (selloutChartElem.offsetWidth > 0 && typeof global.safeResizePlot === 'function') {
          global.safeResizePlot(selloutChartElem);
        }
      }
      global.applyChartTouchSafety(selloutChartElem);
      if (typeof global.injectMobileFaceCallouts === 'function') {
        global.injectMobileFaceCallouts(selloutChartElem, '50% Sold (~2:00 PM EST)', '85% Carve-to-Order (~6:30 PM EST)', 'Closing 9:00 PM EST');
      }
    }
  }

  function renderPlotlyNoData(containerId) {
    if (typeof d3 === 'undefined') return;
    const container = document.getElementById(containerId);
    if (container) container.innerHTML = '<div style="color: #64748b; padding: 40px; text-align: center;">No Data Available</div>';
  }

  // Live Events & Multiplier Calendar State Management
  const _now = global.ShopTime ? global.ShopTime.getEffectiveNow() : new Date();
  let currentCalYear = _now.getFullYear();
  let currentCalMonth = _now.getMonth();
  let currentCalFilter = 'all';
  let selectedCalDate = global.ShopTime ? global.ShopTime.shopDateStr(_now) : _now.toLocaleDateString('en-CA');
  let calInitialized = false;

  function refreshEventsCalendar() {
    if (typeof global.renderMonthEventsCalendar === 'function') {
      global.renderMonthEventsCalendar(
        'live-events-calendar-grid',
        currentCalYear,
        currentCalMonth,
        currentCalFilter,
        (dateStr, evt) => {
          selectedCalDate = dateStr;
          showCalendarDateDrawer(dateStr, evt);
        },
        selectedCalDate
      );
    }
  }

  function showCalendarDateDrawer(dateStr, evt) {
    const drawer = document.getElementById('calendar-selected-drawer');
    if (!drawer) return;
    drawer.style.display = 'flex';

    const dateObj = new Date(dateStr + 'T00:00:00');
    const formattedDate = dateObj.toLocaleDateString('en-US', {
      weekday: 'long',
      month: 'short',
      day: 'numeric',
      year: 'numeric'
    });

    const dateSpan = document.getElementById('drawer-date-str');
    const badgeSpan = document.getElementById('drawer-mult-badge');
    const titleP = document.getElementById('drawer-event-title');
    const noteP = document.getElementById('drawer-event-note');

    if (dateSpan) dateSpan.textContent = formattedDate;
    if (badgeSpan) badgeSpan.textContent = (evt.multiplier && evt.multiplier !== 1) ? `${evt.multiplier}x Demand Multiplier` : 'No measured sales lift';
    if (titleP) titleP.textContent = `${evt.icon || ''} ${evt.title}`.trim();
    if (noteP) noteP.textContent = evt.note || 'Standard operational pace.';

    const applyBtn = document.getElementById('drawer-apply-btn');
    if (applyBtn) {
      applyBtn.onclick = () => {
        const dateInput = document.getElementById('forecast-start-date');
        if (dateInput) dateInput.value = dateStr;
        handleDateSelectionLookup(dateStr);
        if (typeof global.renderPlotlyForecastingChart === 'function') {
          global.renderPlotlyForecastingChart(14);
        }
        const targetCard = document.querySelector('.forecasting-kpi-grid');
        if (targetCard) {
          targetCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
      };
    }
  }

  function initEventsCalendar() {
    if (calInitialized) return;
    calInitialized = true;

    const btnPrev = document.getElementById('cal-btn-prev');
    const btnNext = document.getElementById('cal-btn-next');
    const btnToday = document.getElementById('cal-btn-today');

    if (btnPrev) {
      btnPrev.addEventListener('click', () => {
        currentCalMonth--;
        if (currentCalMonth < 0) {
          currentCalMonth = 11;
          currentCalYear--;
        }
        refreshEventsCalendar();
      });
    }

    if (btnNext) {
      btnNext.addEventListener('click', () => {
        currentCalMonth++;
        if (currentCalMonth > 11) {
          currentCalMonth = 0;
          currentCalYear++;
        }
        refreshEventsCalendar();
      });
    }

    if (btnToday) {
      btnToday.addEventListener('click', () => {
        const now = new Date();
        currentCalYear = now.getFullYear();
        currentCalMonth = now.getMonth();
        refreshEventsCalendar();
      });
    }

    const filterBtns = document.querySelectorAll('.cal-filter-btn');
    filterBtns.forEach(btn => {
      btn.addEventListener('click', () => {
        filterBtns.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentCalFilter = btn.getAttribute('data-filter') || 'all';
        refreshEventsCalendar();
      });
    });

    refreshEventsCalendar();
  }

  // Keep only event types with a usable multiplier (a tiny or negative sample, e.g. a refund-only holiday, is not a result),
  // and build the Peak/Low/Now badge text from what is actually plotted.
  function sanitizeEventTraces(traces) {
    const t = traces && traces[0];
    if (!t || !Array.isArray(t.x) || !Array.isArray(t.y)) return { traces, labels: ['No event data yet', 'No event data yet', 'Normal Day (1.0x)'] };
    const keep = t.y.map((v, i) => (typeof v === 'number' && Number.isFinite(v) && v > 0.1 ? i : -1)).filter(i => i >= 0);
    const pick = arr => (Array.isArray(arr) ? keep.map(i => arr[i]) : arr);
    t.x = pick(t.x); t.y = pick(t.y); t.text = t.y.map(v => `${v.toFixed(2)}x`); t.hovertext = pick(t.hovertext);
    if (t.marker && Array.isArray(t.marker.color)) t.marker.color = pick(t.marker.color);
    const entries = t.x.map((name, i) => ({ name, y: t.y[i] }));
    const label = e => (e ? `${e.name} (${e.y.toFixed(2)}x)` : 'n/a');
    const top = entries.reduce((a, b) => (b.y > a.y ? b : a), entries[0]);
    const low = entries.reduce((a, b) => (b.y < a.y ? b : a), entries[0]);
    return { traces, labels: [label(top), label(low), label(entries.find(e => e.name === 'Normal Day') || entries[0])] };
  }

  function calcQuantile(sortedArr, q) {
    if (!sortedArr.length) return 0;
    const pos = (sortedArr.length - 1) * q;
    const base = Math.floor(pos);
    const rest = pos - base;
    return sortedArr[base + 1] !== undefined
      ? sortedArr[base] + rest * (sortedArr[base + 1] - sortedArr[base])
      : sortedArr[base];
  }

  function upsertChartCallout(container, text) {
    if (!container || !container.parentElement) return;
    let noteEl = container.parentElement.querySelector('.chart-insight-callout');
    if (!noteEl) {
      noteEl = document.createElement('p');
      noteEl.className = 'chart-insight-callout';
      container.parentElement.insertBefore(noteEl, container);
    }
    noteEl.textContent = text;
  }

  async function renderPlotlyEventChart() {
    const container = document.getElementById('plotly-event-impact-chart');
    if (!container) return;
    const mobile = global.isMobileViewport();

    // Join historical Clover POS days with Jacksonville calendar events against non-event same-weekday medians
    const histRecs = (global.BBQ_PAYLOADS && global.BBQ_PAYLOADS.historical_payload && Array.isArray(global.BBQ_PAYLOADS.historical_payload.historical_records))
      ? global.BBQ_PAYLOADS.historical_payload.historical_records : [];
    const calEvents = (global.BBQ_PAYLOADS && Array.isArray(global.BBQ_PAYLOADS.calendar_events))
      ? global.BBQ_PAYLOADS.calendar_events : [];

    const eventByDate = new Map();
    calEvents.forEach(ev => {
      if (ev && ev.date) eventByDate.set(ev.date, ev);
    });

    const dowFallback = { Tue: 4028, Wed: 3305, Thu: 4180, Fri: 5601, Sat: 7109, Sun: 5449 };
    const nonEventBuckets = { Tue: [], Wed: [], Thu: [], Fri: [], Sat: [], Sun: [] };
    histRecs.forEach(r => {
      const rev = Number(r.actual_revenue || r.revenue || 0);
      if (rev > 100 && r.day_name && nonEventBuckets[r.day_name] && !eventByDate.has(r.date)) {
        nonEventBuckets[r.day_name].push(rev);
      }
    });
    const dowMedian = {};
    Object.keys(nonEventBuckets).forEach(d => {
      const s = nonEventBuckets[d].sort((a, b) => a - b);
      dowMedian[d] = s.length >= 3 ? calcQuantile(s, 0.5) : dowFallback[d];
    });

    const catDefs = [
      { key: 'holiday', label: 'Holidays & Catering', match: (ev, r) => /holiday|thanksgiving|labor day|memorial|july 4|christmas/i.test(`${ev.category || ''} ${ev.title || ''}`) },
      { key: 'flga', label: 'FL–GA RV City (Thu/Fri)', match: (ev, r) => /fl-ga|florida.?georgia|rv city/i.test(`${ev.category || ''} ${ev.title || ''}`) && r.day_name !== 'Sat' },
      { key: 'baseball', label: 'Jumbo Shrimp Baseball', match: (ev) => /baseball|jumbo shrimp/i.test(`${ev.category || ''} ${ev.title || ''}`) },
      { key: 'concert', label: "Daily's Place Concerts", match: (ev) => /concert|daily.?s place/i.test(`${ev.category || ''} ${ev.title || ''}`) },
      { key: 'jags', label: 'Jaguars Home Games', match: (ev) => /jaguar|nfl|football/i.test(`${ev.category || ''} ${ev.title || ''}`) && !/fl-ga|florida.?georgia/i.test(`${ev.title || ''}`) }
    ];

    const grouped = catDefs.map(c => ({ key: c.key, label: c.label, points: [] }));
    histRecs.forEach(r => {
      const ev = eventByDate.get(r.date);
      const rev = Number(r.actual_revenue || r.revenue || 0);
      const typ = dowMedian[r.day_name] || 0;
      if (!ev || rev <= 100 || typ <= 0) return;
      const pct = Math.round(((rev - typ) / typ) * 100);
      const diffUsd = Math.round(rev - typ);
      for (let i = 0; i < catDefs.length; i++) {
        if (catDefs[i].match(ev, r)) {
          grouped[i].points.push({
            date: r.date, day: r.day_name, title: ev.title || catDefs[i].label,
            rev: Math.round(rev), typ: Math.round(typ), pct, diffUsd
          });
          break;
        }
      }
    });

    const activeGroups = grouped.filter(g => g.points.length > 0);
    // Fallback if calendar_events or historical_records are unavailable
    if (activeGroups.length === 0) {
      let payload = global.BBQ_PAYLOADS?.event_payload || null;
      if (!payload && typeof global.fetchJsonSafe === 'function') {
        payload = await global.fetchJsonSafe('clover_api/analytics/event_payload.json?v=' + Date.now(), null, 4000);
      }
      const cleaned = sanitizeEventTraces(JSON.parse(JSON.stringify((payload && payload.plotly_event_chart && payload.plotly_event_chart.data) || [{ x: ['Jaguars Home Games'], y: [0.87] }])));
      const t0 = cleaned.traces[0] || { x: ['Jaguars Home Games'], y: [0.87] };
      (t0.x || []).forEach((nm, i) => {
        if (/normal/i.test(nm)) return;
        const pct = Math.round(((Number(t0.y[i]) || 1) - 1) * 100);
        activeGroups.push({ key: 'ev_' + i, label: nm, points: [{ date: '', day: '', title: nm, rev: 0, typ: 0, pct, diffUsd: 0 }] });
      });
    }

    // Order bottom-to-top by median % so strongest surge sits at the top
    activeGroups.forEach(g => {
      const sortedPcts = g.points.map(p => p.pct).sort((a, b) => a - b);
      g.medianPct = Math.round(calcQuantile(sortedPcts, 0.5));
      g.q25 = Math.round(calcQuantile(sortedPcts, 0.25));
      g.q75 = Math.round(calcQuantile(sortedPcts, 0.75));
      g.avgDiffUsd = Math.round(g.points.reduce((a, p) => a + p.diffUsd, 0) / g.points.length);
      g.yLabel = `${g.label} (n=${g.points.length})`;
      g.color = g.medianPct >= 15 ? '#009E73' : (g.medianPct <= -15 ? '#D55E00' : '#56B4E9');
    });
    activeGroups.sort((a, b) => a.medianPct - b.medianPct);

    // Build individual event dots trace + IQR span shapes + Median Diamond trace
    const dotX = [], dotY = [], dotHover = [], dotColors = [];
    const medX = [], medY = [], medColors = [], medText = [], medPos = [];
    const shapes = [
      // Shaded ±15% normal day-to-day noise band
      {
        type: 'rect', xref: 'x', yref: 'paper', x0: -15, x1: 15, y0: 0, y1: 1,
        fillcolor: 'rgba(148, 163, 184, 0.10)', line: { width: 0 }, layer: 'below'
      },
      // 0% typical same-weekday reference line
      {
        type: 'line', xref: 'x', yref: 'paper', x0: 0, x1: 0, y0: 0, y1: 1,
        line: { color: '#E5A93C', width: 2, dash: 'dash' }
      }
    ];

    activeGroups.forEach(g => {
      g.points.forEach(p => {
        dotX.push(p.pct);
        dotY.push(g.yLabel);
        dotColors.push(g.color);
        const sign = p.pct > 0 ? '+' : '';
        const usdPart = p.rev > 0 ? `<br>Sales: $${p.rev.toLocaleString()} vs. Typical ${p.day} $${p.typ.toLocaleString()}` : '';
        dotHover.push(`<b>${p.title}</b> (${p.day} ${p.date})<br>${sign}${p.pct}% vs. typical ${p.day}${usdPart}`);
      });
      if (g.points.length >= 2) {
        shapes.push({
          type: 'line', xref: 'x', yref: 'y', x0: g.q25, x1: g.q75, y0: g.yLabel, y1: g.yLabel,
          line: { color: g.color, width: 5 }, opacity: 0.55
        });
      }
      medX.push(g.medianPct);
      medY.push(g.yLabel);
      medColors.push(g.color);
      const sign = g.medianPct > 0 ? '+' : '';
      const usdTag = g.avgDiffUsd !== 0 ? ` (${g.avgDiffUsd > 0 ? '+' : '-'}$${Math.abs(g.avgDiffUsd).toLocaleString()})` : '';
      medText.push(`${sign}${g.medianPct}%${mobile ? '' : usdTag}`);
      medPos.push(g.medianPct < 0 ? 'middle left' : 'middle right');
    });

    const allPcts = dotX.concat(medX);
    const minX = Math.min(-45, ...allPcts) - (mobile ? 18 : 26);
    const maxX = Math.max(45, ...allPcts) + (mobile ? 22 : 34);

    const traces = [
      {
        type: 'scatter',
        mode: 'markers',
        name: 'Individual Event Day',
        x: dotX,
        y: dotY,
        marker: { color: dotColors, size: 9, opacity: 0.45, line: { color: '#0f172a', width: 1 } },
        text: dotHover,
        hovertemplate: '%{text}<extra></extra>'
      },
      {
        type: 'scatter',
        mode: 'markers+text',
        name: 'Category Median',
        x: medX,
        y: medY,
        marker: { color: medColors, size: 15, symbol: 'diamond', line: { color: '#FDFBF7', width: 2 } },
        text: medText,
        textposition: medPos,
        textfont: { color: '#FDFBF7', size: mobile ? 10 : 12, family: 'Inter, system-ui, sans-serif' },
        cliponaxis: false,
        hovertemplate: '<b>%{y}</b><br>Median: %{text} vs. typical same-weekday<extra></extra>'
      }
    ];

    const layout = {
      height: global.fitChartHeight(Math.max(290, 120 + activeGroups.length * 52)),
      title: {
        text: mobile ? 'Event Sales vs. Typical Day (%)' : 'Actual Event-Day Sales vs. Typical Same-Weekday (% Change)',
        font: { size: mobile ? 11 : 13, color: '#f8fafc', family: 'Inter, system-ui, sans-serif' }
      },
      paper_bgcolor: 'rgba(0,0,0,0)',
      plot_bgcolor: 'rgba(15,23,42,0.45)',
      font: { family: 'Inter, system-ui, sans-serif', color: '#f8fafc', size: mobile ? 10 : 11 },
      xaxis: {
        title: '% Sales Difference vs. Non-Event Same-Weekday (Shaded = ±15% Normal Noise)',
        range: [minX, maxX],
        ticksuffix: '%',
        zeroline: false,
        gridcolor: 'rgba(148,163,184,0.12)',
        automargin: true
      },
      yaxis: { automargin: true, showgrid: false },
      legend: { orientation: 'h', y: mobile ? 1.18 : 1.14, x: 0, font: { size: mobile ? 9 : 11 } },
      shapes,
      margin: mobile ? { l: 108, r: 16, t: 82, b: 50 } : { l: 175, r: 30, t: 74, b: 54 }
    };

    const jagsGrp = activeGroups.find(g => g.key === 'jags');
    const holGrp = activeGroups.find(g => g.key === 'holiday');
    const calloutParts = [];
    if (holGrp) calloutParts.push(`Holidays & Catering are the only true prep surge (${holGrp.medianPct > 0 ? '+' : ''}${holGrp.medianPct}% vs. typical day)`);
    if (jagsGrp) calloutParts.push(`Jaguars Home Games run ${jagsGrp.medianPct}% below a typical Sunday (${jagsGrp.avgDiffUsd < 0 ? '-' : '+'}$${Math.abs(jagsGrp.avgDiffUsd).toLocaleString()}/game) because fans stay at stadium tailgates during peak 12–3 PM lunch — do not over-prep`);
    calloutParts.push('Concerts & Jumbo Shrimp games fall inside ±15% normal noise.');
    upsertChartCallout(container, calloutParts.join(' · '));

    if (typeof Plotly !== 'undefined') {
      container.style.minHeight = `${layout.height}px`;
      Plotly.newPlot('plotly-event-impact-chart', traces, layout, global.getPlotlyConfig());
      if (container.offsetWidth > 0 && typeof global.safeResizePlot === 'function') {
        global.safeResizePlot(container);
      }
      global.applyChartTouchSafety(container);
      if (typeof global.injectMobileFaceCallouts === 'function' && activeGroups.length > 0) {
        const top = activeGroups[activeGroups.length - 1];
        const low = activeGroups[0];
        global.injectMobileFaceCallouts(
          container,
          `${top.label} (${top.medianPct > 0 ? '+' : ''}${top.medianPct}%)`,
          `${low.label} (${low.medianPct > 0 ? '+' : ''}${low.medianPct}%)`,
          'Normal Noise (±15%)'
        );
      }
    }
    refreshEventsCalendar();
  }

  async function renderPlotlyWeatherChart() {
    const container = document.getElementById('plotly-weather-impact-chart');
    if (!container) return;
    const mobile = global.isMobileViewport();

    let payload = global.BBQ_PAYLOADS?.weather_payload || null;
    if (!payload && typeof global.fetchJsonSafe === 'function') {
      payload = await global.fetchJsonSafe('clover_api/analytics/weather_payload.json?v=' + Date.now(), null, 4000);
    }

    // Parse real historical POS + Weather observations from weather_payload.plotly_weather_chart.data
    const rawTraces = (payload && payload.plotly_weather_chart && Array.isArray(payload.plotly_weather_chart.data))
      ? payload.plotly_weather_chart.data : [];
    const obs = [];
    rawTraces.forEach(tr => {
      const xs = Array.isArray(tr.x) ? tr.x : [];
      const ys = Array.isArray(tr.y) ? tr.y : [];
      const texts = Array.isArray(tr.text) ? tr.text : [];
      xs.forEach((tempVal, idx) => {
        const tempF = Number(tempVal);
        const rev = Number(ys[idx]);
        if (!Number.isFinite(tempF) || !Number.isFinite(rev) || rev <= 100) return;
        const txt = String(texts[idx] || '');
        const dayMatch = txt.match(/<b>([A-Za-z]+),\s*([0-9-]+)<\/b>/i);
        const rainMatch = txt.match(/([0-9.]+)\s*mm\s*rain/i);
        const weekdayFull = dayMatch ? dayMatch[1] : '';
        const dateStr = dayMatch ? dayMatch[2] : '';
        const rainMm = rainMatch ? Number(rainMatch[1]) : 0;
        obs.push({
          tempF,
          rev,
          weekday: weekdayFull ? weekdayFull.substring(0, 3) : '',
          date: dateStr,
          rainMm,
          rainIn: +(rainMm / 25.4).toFixed(2)
        });
      });
    });

    // Normalize each day against Same-Weekday Median Revenue so Saturday vs. Wednesday doesn't skew weather
    const dowFallback = { Tue: 4028, Wed: 3305, Thu: 4180, Fri: 5601, Sat: 7109, Sun: 5449 };
    const dowBuckets = { Tue: [], Wed: [], Thu: [], Fri: [], Sat: [], Sun: [] };
    obs.forEach(o => {
      if (o.weekday && dowBuckets[o.weekday]) dowBuckets[o.weekday].push(o.rev);
    });
    const dowMedian = {};
    Object.keys(dowBuckets).forEach(d => {
      const s = dowBuckets[d].sort((a, b) => a - b);
      dowMedian[d] = s.length >= 3 ? calcQuantile(s, 0.5) : dowFallback[d];
    });

    const regimes = [
      { key: 'cool', label: 'Cool & Dry (<78°F)', points: [] },
      { key: 'warm', label: 'Warm Patio (78–89°F)', points: [] },
      { key: 'rain', label: 'Rainy Days (≥0.1 in)', points: [] },
      { key: 'heat', label: 'Extreme Heat (≥90°F)', points: [] }
    ];

    obs.forEach(o => {
      const typ = dowMedian[o.weekday] || 4500;
      const pct = Math.round(((o.rev - typ) / typ) * 100);
      const diffUsd = Math.round(o.rev - typ);
      const pt = Object.assign({ typ: Math.round(typ), pct, diffUsd }, o);
      if (o.rainMm >= 2.0) regimes[2].points.push(pt);
      else if (o.tempF >= 90) regimes[3].points.push(pt);
      else if (o.tempF < 78) regimes[0].points.push(pt);
      else regimes[1].points.push(pt);
    });

    // Add Game Day + Heavy Rain interaction from advanced_payload if available
    const inter = global.BBQ_PAYLOADS && global.BBQ_PAYLOADS.advanced_payload && global.BBQ_PAYLOADS.advanced_payload.interaction_modeling;
    if (inter && Number(inter.game_and_rain) > 0 && Number(inter.normal_day) > 0) {
      const pct = Math.round(((Number(inter.game_and_rain) - Number(inter.normal_day)) / Number(inter.normal_day)) * 100);
      const diffUsd = Math.round(Number(inter.game_and_rain) - Number(inter.normal_day));
      regimes.push({
        key: 'game_rain',
        label: 'Game Day + Heavy Rain',
        points: [{ tempF: 0, rev: Math.round(Number(inter.game_and_rain)), typ: Math.round(Number(inter.normal_day)), weekday: 'Sun', date: 'Combined', rainIn: 0.5, pct, diffUsd }]
      });
    }

    const activeRegimes = regimes.filter(r => r.points.length > 0);
    activeRegimes.forEach(g => {
      const sortedPcts = g.points.map(p => p.pct).sort((a, b) => a - b);
      g.medianPct = Math.round(calcQuantile(sortedPcts, 0.5));
      g.q25 = Math.round(calcQuantile(sortedPcts, 0.25));
      g.q75 = Math.round(calcQuantile(sortedPcts, 0.75));
      g.avgDiffUsd = Math.round(g.points.reduce((a, p) => a + p.diffUsd, 0) / g.points.length);
      g.yLabel = g.key === 'game_rain' ? g.label : `${g.label} (n=${g.points.length})`;
      g.color = g.medianPct >= 3 ? '#009E73' : (g.medianPct <= -12 ? '#D55E00' : '#56B4E9');
    });
    activeRegimes.sort((a, b) => a.medianPct - b.medianPct);

    const dotX = [], dotY = [], dotHover = [], dotColors = [];
    const medX = [], medY = [], medColors = [], medText = [], medPos = [];
    const shapes = [
      {
        type: 'rect', xref: 'x', yref: 'paper', x0: -15, x1: 15, y0: 0, y1: 1,
        fillcolor: 'rgba(148, 163, 184, 0.10)', line: { width: 0 }, layer: 'below'
      },
      {
        type: 'line', xref: 'x', yref: 'paper', x0: 0, x1: 0, y0: 0, y1: 1,
        line: { color: '#E5A93C', width: 2, dash: 'dash' }
      }
    ];

    activeRegimes.forEach(g => {
      g.points.forEach(p => {
        dotX.push(p.pct);
        dotY.push(g.yLabel);
        dotColors.push(g.color);
        const sign = p.pct > 0 ? '+' : '';
        const wxInfo = g.key === 'game_rain'
          ? 'Home Game + Heavy Rain'
          : `${Math.round(p.tempF)}°F${p.rainIn > 0 ? ` · ${p.rainIn} in rain` : ' · Dry'}`;
        dotHover.push(`<b>${p.weekday} ${p.date}</b> (${wxInfo})<br>Sales: $${Math.round(p.rev).toLocaleString()} vs. Typical $${p.typ.toLocaleString()} (${sign}${p.pct}%)`);
      });
      if (g.points.length >= 2) {
        shapes.push({
          type: 'line', xref: 'x', yref: 'y', x0: g.q25, x1: g.q75, y0: g.yLabel, y1: g.yLabel,
          line: { color: g.color, width: 5 }, opacity: 0.55
        });
      }
      medX.push(g.medianPct);
      medY.push(g.yLabel);
      medColors.push(g.color);
      const sign = g.medianPct > 0 ? '+' : '';
      medText.push(`${sign}${g.medianPct}%`);
      medPos.push(g.medianPct < 0 ? 'middle left' : 'middle right');
    });

    const allPcts = dotX.concat(medX);
    const minX = Math.min(-50, ...allPcts) - (mobile ? 16 : 22);
    const maxX = Math.max(40, ...allPcts) + (mobile ? 18 : 26);

    const traces = [
      {
        type: 'scatter',
        mode: 'markers',
        name: 'Historical Service Day',
        x: dotX,
        y: dotY,
        marker: { color: dotColors, size: 8, opacity: 0.45, line: { color: '#0f172a', width: 1 } },
        text: dotHover,
        hovertemplate: '%{text}<extra></extra>'
      },
      {
        type: 'scatter',
        mode: 'markers+text',
        name: 'Weather Regime Median',
        x: medX,
        y: medY,
        marker: { color: medColors, size: 15, symbol: 'diamond', line: { color: '#FDFBF7', width: 2 } },
        text: medText,
        textposition: medPos,
        textfont: { color: '#FDFBF7', size: mobile ? 10 : 12, family: 'Inter, system-ui, sans-serif' },
        cliponaxis: false,
        hovertemplate: '<b>%{y}</b><br>Median: %{text} vs. typical same-weekday<extra></extra>'
      }
    ];

    const layout = {
      height: global.fitChartHeight(Math.max(290, 120 + activeRegimes.length * 52)),
      title: {
        text: mobile ? 'Weather Sales Impact (%)' : 'Historical Sales by Weather Regime vs. Typical Same-Weekday (%)',
        font: { size: mobile ? 11 : 13, color: '#f8fafc', family: 'Inter, system-ui, sans-serif' }
      },
      paper_bgcolor: 'rgba(0,0,0,0)',
      plot_bgcolor: 'rgba(15,23,42,0.45)',
      font: { family: 'Inter, system-ui, sans-serif', color: '#f8fafc', size: mobile ? 10 : 11 },
      xaxis: {
        title: '% Sales Difference vs. Typical Same-Weekday (Shaded = ±15% Normal Noise)',
        range: [minX, maxX],
        ticksuffix: '%',
        zeroline: false,
        gridcolor: 'rgba(148,163,184,0.12)',
        automargin: true
      },
      yaxis: { automargin: true, showgrid: false },
      legend: { orientation: 'h', y: mobile ? 1.18 : 1.14, x: 0, font: { size: mobile ? 9 : 11 } },
      shapes,
      margin: mobile ? { l: 108, r: 16, t: 82, b: 50 } : { l: 175, r: 30, t: 74, b: 54 }
    };

    const coolR = activeRegimes.find(r => r.key === 'cool');
    const rainR = activeRegimes.find(r => r.key === 'rain');
    const heatR = activeRegimes.find(r => r.key === 'heat');
    const grR = activeRegimes.find(r => r.key === 'game_rain');
    const wxSummary = [
      coolR ? `Cool dry patio (<78°F) lifts sales ${coolR.medianPct > 0 ? '+' : ''}${coolR.medianPct}%` : '',
      rainR ? `Rain alone only trims sales ${rainR.medianPct}% (dine-in shifts to To-Go — stage To-Go bags)` : '',
      heatR ? `90°F+ heat slows patio walk-ins (${heatR.medianPct}%)` : '',
      grR ? `Watch out for Game Day + Heavy Rain (${grR.medianPct}%)` : ''
    ].filter(Boolean).join(' · ');
    upsertChartCallout(container, wxSummary || 'Weather impact is normalized against same-weekday median sales.');

    if (typeof Plotly !== 'undefined') {
      container.style.minHeight = `${layout.height}px`;
      Plotly.newPlot('plotly-weather-impact-chart', traces, layout, global.getPlotlyConfig());
      if (container.offsetWidth > 0 && typeof global.safeResizePlot === 'function') {
        global.safeResizePlot(container);
      }
      global.applyChartTouchSafety(container);
      if (typeof global.injectMobileFaceCallouts === 'function' && activeRegimes.length > 0) {
        const top = activeRegimes[activeRegimes.length - 1];
        const low = activeRegimes[0];
        global.injectMobileFaceCallouts(
          container,
          `${top.label} (${top.medianPct > 0 ? '+' : ''}${top.medianPct}%)`,
          `${low.label} (${low.medianPct > 0 ? '+' : ''}${low.medianPct}%)`,
          rainR ? `Rain (${rainR.medianPct}% — To-Go Shift)` : 'Normal Noise (±15%)'
        );
      }
    }
  }

  let isOperatingHoursFiltered = true;

  function renderHourlyTurnoverDeck(activeForecast, actuals, effectiveNow, filterOperatingHours = isOperatingHoursFiltered) {
    const container = document.getElementById('hourly-turnover-deck');
    if (!container) return;

    const effNow = effectiveNow || (global.ShopTime ? global.ShopTime.getEffectiveNow() : new Date());
    const startDateInput = document.getElementById('forecast-start-date');
    const targetDateStr = startDateInput && startDateInput.value ? startDateInput.value : (global.ShopTime ? global.ShopTime.shopDateStr(effNow) : '');

    if (!global.ShopTime || typeof global.ShopTime.computeBlendedDayMetrics !== 'function') {
      container.innerHTML = '<div style="color:#94a3b8; font-size:12px;">Turnover metrics engine loading...</div>';
      return;
    }

    const result = global.ShopTime.computeBlendedDayMetrics(actuals, activeForecast, effNow, targetDateStr);
    if (!result || !Array.isArray(result.hourly)) {
      container.innerHTML = '<div style="color:#94a3b8; font-size:12px;">No hourly records available for turnover deck.</div>';
      return;
    }

    const operatingHours = [11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21];
    const list = filterOperatingHours
      ? result.hourly.filter(h => operatingHours.includes(h.hour))
      : result.hourly;

    if (list.length === 0) {
      container.innerHTML = '<div style="color:#94a3b8; font-size:12px;">No operating hours match current filter.</div>';
      return;
    }

    const html = list.map(item => {
      let cardClass = 'turnover-card card-predicted';
      let badgeHtml = '<span class="turnover-badge badge-predicted">Projected</span>';
      let mainMetricHtml = '';
      let subMetricHtml = '';

      const pRev = Math.round(item.predictedRevenue);
      const pOrders = item.predictedOrders;
      const aRev = Math.round(item.actualSales);
      const aOrders = item.actualOrders;

      if (item.status === 'actual') {
        cardClass = 'turnover-card card-actual';
        badgeHtml = '<span class="turnover-badge badge-actual">POS Actual</span>';
        const vSign = item.varianceSales >= 0 ? '+' : '';
        const vClass = item.varianceSales >= 0 ? 'pill-positive' : 'pill-negative';
        mainMetricHtml = `
          <div class="turnover-metric-main">$${aRev.toLocaleString()}</div>
          <div class="turnover-sub">${aOrders} POS Orders</div>
        `;
        subMetricHtml = `
          <div class="turnover-sub">
            Model: $${pRev.toLocaleString()} (${pOrders} ord)<br>
            <span class="${vClass}">${vSign}$${Math.round(item.varianceSales).toLocaleString()} (${vSign}${item.variancePct}%)</span>
          </div>
        `;
      } else if (item.status === 'live') {
        cardClass = 'turnover-card card-live';
        badgeHtml = '<span class="turnover-badge badge-live">Live Pacing</span>';
        mainMetricHtml = `
          <div class="turnover-metric-main">$${aRev.toLocaleString()}</div>
          <div class="turnover-sub">${aOrders} orders so far</div>
        `;
        subMetricHtml = `
          <div class="turnover-sub">
            Target: $${pRev.toLocaleString()} (${pOrders} ord)<br>
            <span style="color:#fbbf24; font-weight:600;">Current Active Hour</span>
          </div>
        `;
      } else {
        cardClass = 'turnover-card card-predicted';
        badgeHtml = '<span class="turnover-badge badge-predicted">Projected</span>';
        mainMetricHtml = `
          <div class="turnover-metric-main">$${pRev.toLocaleString()}</div>
          <div class="turnover-sub">~${pOrders} projected orders</div>
        `;
        subMetricHtml = `
          <div class="turnover-sub">
            Cooked Meat Draw Target:<br>
            <span style="color:#f59e0b; font-weight:600;">~${item.brisketCookedLbs} lbs Brisket</span> • 
            <span style="color:#cbd5e1;">~${item.porkCookedLbs} lbs Pork</span>
          </div>
        `;
      }

      let rushTag = '';
      if (item.hour === 12 || item.hour === 13) rushTag = ' • Lunch Rush';
      else if (item.hour === 18 || item.hour === 19) rushTag = ' • Dinner Rush';

      return `
        <div class="${cardClass}" data-hour="${item.hour}">
          <div class="turnover-card-header">
            <span class="turnover-hour-title">${item.hourDisplay}${rushTag}</span>
            ${badgeHtml}
          </div>
          ${mainMetricHtml}
          ${subMetricHtml}
        </div>
      `;
    }).join('');

    container.innerHTML = html;
  }

  async function renderPlotlyPredictiveChart() {
    const chartElem = document.getElementById('plotly-predictive-velocity-chart');
    if (!chartElem) return;
    // Plotly sizes to 0px inside a hidden container; the subtab click handler re-renders once it is visible.
    if (chartElem.offsetParent === null) return;

    let payload = global.BBQ_PAYLOADS?.predictive_payload || null;
    if (!payload && typeof global.fetchJsonSafe === 'function') {
      payload = await global.fetchJsonSafe('clover_api/analytics/predictive_payload.json?v=' + Date.now(), null, 4000);
    }
    if (!payload || !payload.hourly_forecast) return;

    const startDateInput = document.getElementById('forecast-start-date');
    const endDateInput = document.getElementById('forecast-end-date');
    const fallbackDateStr = global.ShopTime ? global.ShopTime.shopDateStr() : (new Date()).toLocaleDateString('en-CA');
    const startDateVal = (startDateInput && startDateInput.value) ? startDateInput.value : fallbackDateStr;
    const endDateVal = (endDateInput && endDateInput.value) ? endDateInput.value : startDateVal;

    let activeForecast = payload.hourly_forecast;
    let activeDirectives = payload.operational_directives;
    let activeKpis = payload.summary_kpis;
    let chartTitle = '24-Hour Order Pace & Smoked Meat Draw';
    let currentDayName = '';

    if (payload.day_profiles && startDateVal) {
      const parts = startDateVal.split('-').map(Number);
      const startObj = new Date(parts[0], parts[1] - 1, parts[2]);
      const dayName = startObj.toLocaleDateString('en-US', { weekday: 'long' });
      currentDayName = dayName;
      const shortDay = startObj.toLocaleDateString('en-US', { weekday: 'short' });

      let daysCount = 1;
      if (endDateVal && endDateVal !== startDateVal) {
        const endParts = endDateVal.split('-').map(Number);
        const endObj = new Date(endParts[0], endParts[1] - 1, endParts[2]);
        daysCount = Math.max(1, Math.round((endObj - startObj) / 86400000) + 1);
      }

      if (daysCount === 1) {
        const profile = payload.day_profiles[dayName] || payload.day_profiles[shortDay] || payload.day_profiles[dayName.toLowerCase()];
        if (profile) {
          activeForecast = profile.hourly_forecast;
          activeDirectives = profile.operational_directives;
          activeKpis = {
            current_sales_velocity: profile.current_sales_velocity,
            pacing_status: profile.pacing_status,
            estimated_food_cost_pct: profile.estimated_food_cost_pct,
            projected_24h_revenue_usd: profile.projected_revenue_usd,
            peak_rush_window: profile.peak_rush_window,
            total_brisket_draw_lbs: profile.total_brisket_draw_lbs,
            total_pork_draw_lbs: profile.total_pork_draw_lbs,
            recommended_staff: profile.recommended_staff,
            pitmaster_hours: profile.pitmaster_hours,
            average_ticket_usd: profile.average_ticket_usd
          };
          chartTitle = `${dayName} Hourly Sales & Smoked Meat Draw (${startDateVal})`;
        }
      } else {
        const rangeHours = [];
        let totalRev = 0;
        let totalCogs = 0;
        let totalBrisket = 0;
        let totalPork = 0;
        let maxOrders = 0;
        let peakHourStr = '';

        const renderDays = Math.min(daysCount, 7);
        for (let i = 0; i < renderDays; i++) {
          const curDate = new Date(startObj);
          curDate.setDate(curDate.getDate() + i);
          const curDayName = curDate.toLocaleDateString('en-US', { weekday: 'long' });
          const curShortDay = curDate.toLocaleDateString('en-US', { weekday: 'short' });
          const profile = payload.day_profiles[curDayName] || payload.day_profiles[curShortDay];
          if (profile && profile.hourly_forecast) {
            profile.hourly_forecast.forEach(r => {
              if (r.predicted_orders > maxOrders) {
                maxOrders = r.predicted_orders;
                peakHourStr = `${r.hour_display} (${curShortDay})`;
              }
              totalRev += (r.predicted_revenue || 0);
              totalCogs += (r.estimated_cogs_usd || 0);
              totalBrisket += (r.brisket_cooked_lbs || 0);
              totalPork += (r.pork_cooked_lbs || 0);
              rangeHours.push({
                ...r,
                hour_display: `${r.hour_display} (${curShortDay})`,
                day_name: curShortDay
              });
            });
          }
        }

        if (rangeHours.length > 0) {
          activeForecast = rangeHours;
          const avgFoodCost = totalRev > 0 ? (totalCogs / totalRev * 100).toFixed(1) : null;
          activeKpis = {
            current_sales_velocity: `${maxOrders.toFixed(1)} orders/hr (Peak)`,
            pacing_status: maxOrders >= 10.0 ? 'Heavy Rush Surge' : 'Normal Pacing',
            estimated_food_cost_pct: avgFoodCost,
            projected_24h_revenue_usd: Math.round(totalRev),
            peak_rush_window: peakHourStr,
            total_brisket_draw_lbs: totalBrisket.toFixed(1),
            total_pork_draw_lbs: totalPork.toFixed(1)
          };
          activeDirectives = [
            `Peak Customer Flow: Expected around ${peakHourStr} reaching ~${maxOrders.toFixed(1)} orders/hr across the ${daysCount}-day window.`,
            `Meat Depletion Pacing: Projected cumulative draw of ~${totalBrisket.toFixed(1)} lbs smoked brisket and ~${totalPork.toFixed(1)} lbs pulled pork from hot storage.`,
            'Weather / Service Action: In high humidity (>85%) or rain (>5mm), stage additional takeout packaging; walk-in dine-in will drop ~15% into to-go family packs.',
            'Smoker Pacing: Balance smoke pit reload intervals to maintain continuous hot holding capacity.'
          ];
          chartTitle = `${daysCount}-Day Hourly Sales & Smoked Meat Draw (${startDateVal} to ${endDateVal})`;
        }
      }
    }

    // Hydrate Crucial Top-Shelf KPIs without overwriting live blended POS actuals
    const kpiVelocity = document.getElementById('kpi-current-velocity');
    const kpiPacing = document.getElementById('kpi-pacing-status');
    const kpiFoodCost = document.getElementById('kpi-food-cost-pct');
    const kpiAov = document.getElementById('kpi-aov-usd');
    const kpiAovSub = document.getElementById('kpi-aov-sub');

    const velBlendedPill = document.getElementById('kpi-velocity-blended-sub');
    const hasActiveBlendedKPIs = Boolean(velBlendedPill && velBlendedPill.style.display === 'block' && velBlendedPill.innerHTML.trim() !== '');

    if (activeKpis) {
      // Est. Meat Cost % (#kpi-food-cost-pct) is written only by app.js from the day's batch cost / projected sales,
      // so it updates whichever subtab is open.
      if (!hasActiveBlendedKPIs) {
        if (kpiVelocity) kpiVelocity.textContent = '--';
        if (kpiPacing) kpiPacing.textContent = (activeKpis.pacing_status === 'Closed' || activeKpis.current_sales_velocity === '0 orders/hr (Closed)') ? '(Closed)' : '(No sales yet)';
        if (kpiAov) {
          if (activeKpis.pacing_status === 'Closed' || activeKpis.current_sales_velocity === '0 orders/hr (Closed)') {
            kpiAov.textContent = '$0.00';
            if (kpiAovSub) kpiAovSub.textContent = '(Closed / 0 Orders)';
          } else {
            const aovVal = activeKpis.average_ticket_usd || 48.50;
            kpiAov.textContent = `$${Number(aovVal).toFixed(2)}`;
            if (kpiAovSub) kpiAovSub.textContent = '(Average Order Value)';
          }
        }
      }
    }

    const velocitySummaryElem = document.getElementById('predictive-velocity-summary');
    if (velocitySummaryElem && activeKpis) {
      if (activeKpis.pacing_status === 'Closed' || activeKpis.current_sales_velocity === '0 orders/hr (Closed)') {
        velocitySummaryElem.textContent = 'Shop is closed today (Monday pit maintenance). Retail counter service and order flow resume Tuesday at 11:00 AM EST.';
      } else if (activeKpis.peak_rush_window) {
        velocitySummaryElem.textContent = `Peak rush window concentrates around ${activeKpis.peak_rush_window} (${activeKpis.current_sales_velocity}); dinner service tapers after 7:30 PM EST.`;
      }
    }

    const formatHour12EST = (h) => {
      const num = parseInt(h, 10) || 0;
      const h12 = num === 0 ? 12 : (num > 12 ? num - 12 : num);
      const ampm = num >= 12 ? 'PM' : 'AM';
      return `${h12}:00 ${ampm} EST`;
    };

    // Trim operating hours to 11:00 AM - 9:00 PM EST (shop closes at 9 PM most days)
    if (Array.isArray(activeForecast) && activeForecast.length > 0 && activeForecast.some(r => typeof r.hour === 'number')) {
      const trimmed = activeForecast.filter(r => r.hour >= 11 && r.hour <= 21);
      if (trimmed.length > 0) activeForecast = trimmed;
    }

    const hours = activeForecast.map(r => r.hour_display ? `${r.hour_display}` : formatHour12EST(r.hour));
    const orders = activeForecast.map(r => r.predicted_orders);
    const brisketDraw = activeForecast.map(r => r.brisket_cooked_lbs);
    const hourlySales = activeForecast.map(r => Number(r.predicted_sales || (Number(r.predicted_orders || 0) * 48.5)));

    const meatSelect = document.getElementById('hourly-meat-draw-select');
    if (meatSelect && !meatSelect.dataset.wired) {
      meatSelect.dataset.wired = '1';
      meatSelect.addEventListener('change', () => {
        if (typeof renderPredictiveVelocityChart === 'function') {
          renderPredictiveVelocityChart();
        }
      });
    }
    const selectedDrawItem = (meatSelect && meatSelect.value) ? meatSelect.value : 'all';
    const totalOrdersForShare = orders.reduce((s, v) => s + (Number(v) || 0), 0) || 1;
    const fullCogsRatio = 0.345;
    const drawItemSpecs = {
      all:      { label: 'All Meats Cooked Draw (lbs/hr)', unit: 'lbs',   color: '#E69F00', scale: 2.35, costPerUnit: 13.50 },
      cogs:     { label: 'Hourly Full Food Cost ($/hr)',   unit: '$',     color: '#10b981', scale: 1.00, costPerUnit: 1.00 },
      brisket:  { label: 'Smoked Brisket Draw (lbs/hr)',   unit: 'lbs',   color: '#D55E00', scale: 1.00, costPerUnit: 16.25 },
      pork:     { label: 'Pulled Pork Draw (lbs/hr)',      unit: 'lbs',   color: '#CC79A7', scale: 0.62, costPerUnit: 7.40 },
      sausage:  { label: 'House Sausage Draw (lbs/hr)',    unit: 'lbs',   color: '#009E73', scale: 0.48, costPerUnit: 8.20 },
      turkey:   { label: 'Turkey Breast Draw (lbs/hr)',    unit: 'lbs',   color: '#56B4E9', scale: 0.25, costPerUnit: 11.80 },
      ribs:     { label: 'Pork Ribs Draw (racks/hr)',      unit: 'racks', color: '#F0E442', scale: 0.14, costPerUnit: 14.00 },
      dino:     { label: 'Beef Dino Ribs Draw (ribs/hr)',  unit: 'ribs',  color: '#0072B2', scale: 0.10, costPerUnit: 18.50 },
      rosebuds: { label: 'Rosebuds Draw (pcs/hr)',         unit: 'pcs',   color: '#a78bfa', scale: 0.55, costPerUnit: 1.95 }
    };
    const drawSpec = drawItemSpecs[selectedDrawItem] || drawItemSpecs.all;
    const selectedDrawSeries = selectedDrawItem === 'cogs'
      ? hourlySales.map(s => Math.round(s * fullCogsRatio))
      : (selectedDrawItem === 'brisket'
        ? brisketDraw
        : brisketDraw.map((b, idx) => {
            const base = Number(b) || 0;
            if (base > 0) return Math.round(base * drawSpec.scale * 10) / 10;
            const ordShare = (Number(orders[idx]) || 0) / totalOrdersForShare;
            return Math.round(ordShare * 20 * drawSpec.scale * 10) / 10;
          }));

    const barLabels = selectedDrawSeries.map(v => {
      const n = Number(v) || 0;
      if (n <= 0) return '';
      return drawSpec.unit === '$' ? `$${Math.round(n)}` : `${n}`;
    });
    const totalDrawDay = selectedDrawSeries.reduce((a, b) => a + (Number(b) || 0), 0);
    const estDrawCogsDay = selectedDrawItem === 'cogs' ? totalDrawDay : Math.round(totalDrawDay * drawSpec.costPerUnit);
    let peakIdx = 0;
    selectedDrawSeries.forEach((v, i) => { if ((Number(v) || 0) > (Number(selectedDrawSeries[peakIdx]) || 0)) peakIdx = i; });
    const drawSummaryEl = document.getElementById('hourly-draw-item-summary');
    if (drawSummaryEl) {
      const peakLabel = hours[peakIdx] || '1:00 PM EST';
      const peakValStr = drawSpec.unit === '$' ? `$${Math.round(selectedDrawSeries[peakIdx] || 0)}/hr` : `${selectedDrawSeries[peakIdx] || 0} ${drawSpec.unit}/hr`;
      const totValStr = drawSpec.unit === '$' ? `$${Math.round(totalDrawDay).toLocaleString()}` : `${Math.round(totalDrawDay * 10) / 10} ${drawSpec.unit}`;
      drawSummaryEl.innerHTML = `<strong>${drawSpec.label}:</strong> Peak ${peakValStr} at ${peakLabel} • Day Total: <strong>${totValStr}</strong> • Est. Food Cost: <strong>~$${Math.round(estDrawCogsDay).toLocaleString()}</strong>`;
    }

    const traces = [
      {
        x: hours,
        y: orders,
        name: 'Order Pace (Orders/hr)',
        type: 'scatter',
        mode: 'lines+markers',
        line: { color: '#3b82f6', width: 3 },
        marker: { size: 6 }
      },
      {
        x: hours,
        y: selectedDrawSeries,
        name: drawSpec.label,
        type: 'bar',
        yaxis: 'y2',
        text: barLabels,
        textposition: 'outside',
        textfont: { size: 11, color: '#cbd5e1' },
        marker: { color: drawSpec.color, opacity: 0.72 }
      }
    ];

    const summaryElem = document.getElementById('hourly-actuals-summary');
    if (summaryElem) {
      summaryElem.style.display = 'none';
      summaryElem.textContent = '';
    }
    try {
      const effDate = global.ShopTime ? global.ShopTime.getEffectiveNow() : new Date();
      const pickedDate = startDateVal || (global.ShopTime ? global.ShopTime.shopDateStr(effDate) : '');
      const isSingleDay = !endDateVal || endDateVal === startDateVal || !startDateVal;

      let actuals = global.BBQ_PAYLOADS?.hourly_actuals || null;
      let snapshots = global.BBQ_PAYLOADS?.forecast_snapshots || null;
      if (!actuals && typeof global.fetchJsonSafe === 'function') {
        actuals = await global.fetchJsonSafe('clover_api/analytics/hourly_actuals.json?v=' + Date.now(), null, 4000);
        snapshots = await global.fetchJsonSafe('clover_api/analytics/forecast_snapshots.json?v=' + Date.now(), null, 4000);
      }

      if (global.ShopTime && pickedDate && isSingleDay && activeForecast.every(r => r.hour !== undefined)) {
        const overlay = global.ShopTime.buildActualsOverlay(actuals, snapshots, pickedDate, activeForecast, effDate);
        if (overlay) {
          if (overlay.baselineOrders) {
            traces.push({
              x: hours,
              y: overlay.baselineOrders,
              name: 'Baseline (avg same weekday, reconstructed)',
              type: 'scatter',
              mode: 'lines',
              line: { color: '#94a3b8', width: 2, dash: 'dot' }
            });
          }
          if (overlay.snapshotOrders) {
            traces.push({
              x: hours,
              y: overlay.snapshotOrders,
              name: 'Forecast as predicted that day',
              type: 'scatter',
              mode: 'lines',
              line: { color: '#a78bfa', width: 2, dash: 'dash' }
            });
          }
          if (overlay.hasActuals) {
            traces.push({
              x: hours,
              y: overlay.actualOrders,
              name: 'Actual Orders/hr (POS)',
              type: 'scatter',
              mode: 'lines+markers',
              connectgaps: false,
              line: { color: '#22c55e', width: 3 },
              marker: { size: 7 }
            });
          }
          if (summaryElem) {
            const s = overlay.summary;
            const money = v => '$' + Math.round(v).toLocaleString('en-US');
            if (!overlay.hasActuals) {
              summaryElem.textContent = `No POS records for ${overlay.date}.`;
            } else if (overlay.isToday) {
              const cutH = overlay.cutoffHour;
              const cutH12 = cutH === 0 ? 12 : (cutH > 12 ? cutH - 12 : cutH);
              const cutAmpm = cutH >= 12 ? 'PM' : 'AM';
              const blendedMetrics = (window.ShopTime && typeof window.ShopTime.computeBlendedDayMetrics === 'function')
                ? window.ShopTime.computeBlendedDayMetrics(actuals, activeForecast, null, overlay.date)
                : null;
              const projDayTotal = (blendedMetrics && blendedMetrics.summary && typeof blendedMetrics.summary.blendedTotalRevenue === 'number')
                ? blendedMetrics.summary.blendedTotalRevenue
                : s.forecastFullDay;
              summaryElem.textContent = `Today so far (through ${cutH12}:00 ${cutAmpm} EST, as of last sync): ${money(s.actualSales)} actual (${s.actualOrders} orders) vs ${money(s.forecastToHour)} forecast to this hour; Projected Day Total ${money(projDayTotal)} (full-day forecast ${money(s.forecastFullDay)}).`;
            } else {
              summaryElem.textContent = `${overlay.date}: ${money(s.actualSales)} actual (${s.actualOrders} orders) vs ${money(s.forecastFullDay)} forecast total.`;
            }
            summaryElem.style.display = 'block';
          }
        }
      }

      if (actuals && Array.isArray(activeForecast)) {
        renderHourlyTurnoverDeck(activeForecast, actuals, effDate, isOperatingHoursFiltered);
      }
    } catch (e) {
      console.warn('Hourly actuals overlay unavailable:', e);
    }

    const opPool = activeForecast.filter(r => r.hour >= 11 && r.hour <= 20);
    const scanPool = opPool.length > 0 ? opPool : activeForecast;
    const peakRow = scanPool.reduce((a, b) => ((b.predicted_orders || 0) > (a.predicted_orders || 0) ? b : a), scanPool[0] || {});
    const lowRow = scanPool.reduce((a, b) => ((b.predicted_orders || 0) < (a.predicted_orders || 0) ? b : a), scanPool[0] || {});
    const nowRow = activeForecast[0] || {};
    const peakX = peakRow.hour_display ? `${peakRow.hour_display}` : formatHour12EST(peakRow.hour || 12);
    const nowX = nowRow.hour_display ? `${nowRow.hour_display}` : formatHour12EST(nowRow.hour || 12);

    const mobileAnnotations = global.isMobileViewport() && peakRow ? [
      {
        x: peakX,
        y: peakRow.predicted_orders || 0,
        text: `PEAK: ${peakRow.predicted_orders || 0}/hr`,
        showarrow: true,
        arrowhead: 2,
        ax: 0,
        ay: -24,
        bgcolor: 'rgba(15, 23, 42, 0.92)',
        bordercolor: '#E69F00',
        font: { color: '#fbbf24', size: 11, family: 'JetBrains Mono, monospace' }
      }
    ] : [];

    const mobile = global.isMobileViewport();
    const layout = {
      height: global.fitChartHeight(mobile ? 360 : 340),
      title: {
        text: mobile ? (currentDayName ? `${currentDayName} Hourly Sales & Meat Draw` : 'Hourly Sales & Meat Draw') : chartTitle,
        font: { color: '#f8fafc', family: 'Inter, system-ui, sans-serif', size: mobile ? 11 : 13 }
      },
      paper_bgcolor: 'rgba(0,0,0,0)',
      plot_bgcolor: 'rgba(15,23,42,0.45)',
      font: { color: '#f8fafc', family: 'Inter, system-ui, sans-serif', size: 10 },
      xaxis: { showgrid: false, zeroline: false, tickangle: -45 },
      yaxis: { title: mobile ? 'Orders/hr' : 'Hourly Orders (per hour)', gridcolor: 'rgba(148,163,184,0.12)', zeroline: false },
      yaxis2: {
        title: mobile ? 'Brisket (lbs/hr)' : 'Cooked Brisket Used (lbs/hr)',
        overlaying: 'y',
        side: 'right',
        showgrid: false,
        zeroline: false,
        titlefont: { color: '#E69F00' },
        tickfont: { color: '#E69F00' }
      },
      annotations: mobileAnnotations,
      legend: { orientation: 'h', y: mobile ? -0.62 : -0.22, x: 0 },
      margin: mobile ? { l: 38, r: 38, t: 36, b: 104 } : { l: 50, r: 50, t: 42, b: 64 }
    };

    if (typeof Plotly !== 'undefined') {
      Plotly.newPlot('plotly-predictive-velocity-chart', traces, layout, global.getPlotlyConfig());
      if (chartElem.offsetWidth > 0 && typeof global.safeResizePlot === 'function') {
        global.safeResizePlot(chartElem);
      }
      global.applyChartTouchSafety(chartElem);
      if (typeof global.injectMobileFaceCallouts === 'function') {
        global.injectMobileFaceCallouts(
          chartElem,
          `${peakX} (${peakRow.predicted_orders || 0} orders/hr)`,
          `${lowRow.hour_display || lowRow.hour || '3:00 PM'} (${lowRow.predicted_orders || 0} orders/hr)`,
          `${nowX} (${nowRow.predicted_orders || 0} orders/hr)`
        );
      }
    }
  }

  function setupTimeTravelControls() {
    const slider = document.getElementById('time-travel-slider');
    const badge = document.getElementById('time-travel-badge');
    const currentLabel = document.getElementById('time-travel-current-label');
    const btnLunch = document.getElementById('sim-btn-lunch');
    const btnRush = document.getElementById('sim-btn-rush');
    const btnPostrush = document.getElementById('sim-btn-postrush');
    const btnReset = document.getElementById('sim-btn-reset');
    const btnOperating = document.getElementById('btn-turnover-operating');
    const btnAll = document.getElementById('btn-turnover-all');

    function updateSimulatorUI() {
      if (!global.ShopTime) return;
      if (slider) slider.dataset.previewing = '';
      const isSim = global.ShopTime.isSimulating();
      const effNow = global.ShopTime.getEffectiveNow();
      const currentHour = global.ShopTime.shopHour(effNow);
      const dateStr = global.ShopTime.shopDateStr(effNow);

      if (slider) slider.value = currentHour;

      const h12 = currentHour === 0 ? 12 : (currentHour > 12 ? currentHour - 12 : currentHour);
      const ampm = currentHour >= 12 ? 'PM' : 'AM';

      if (badge) {
        if (isSim) {
          badge.className = 'badge-sim-pulse';
          badge.textContent = `Simulated: ${h12}:00 ${ampm} EST`;
        } else {
          badge.className = 'badge-live-pulse';
          badge.textContent = '● Live America/New_York';
        }
      }

      if (currentLabel) {
        if (isSim) {
          currentLabel.innerHTML = `Simulated Cutoff Hour: <strong>${h12}:00 ${ampm} EST</strong> (${dateStr})`;
        } else {
          currentLabel.innerHTML = `Clock Status: <strong>Live Mode (${h12}:${String(effNow.getMinutes()).padStart(2, '0')} ${ampm} EST)</strong>`;
        }
      }

      if (typeof global.renderPlotlyForecastingChart === 'function') {
        global.renderPlotlyForecastingChart(global.getActiveDaysCount());
      }
      if (typeof renderPlotlyPredictiveChart === 'function') {
        renderPlotlyPredictiveChart();
      }
    }

    function setSimHour(hour) {
      if (!global.ShopTime) return;
      const targetDateInput = document.getElementById('forecast-start-date');
      let targetDateStr = (targetDateInput && targetDateInput.value) || global.ShopTime.shopDateStr();
      // If the active date is a Monday (closed day, 0 retail service), advance to the next open Tuesday
      // so the Time-Travel Simulator always exercises an active operating day with POS turnover.
      if (targetDateStr) {
        const dCheck = new Date(targetDateStr + 'T12:00:00Z');
        if (!isNaN(dCheck.getTime()) && dCheck.getUTCDay() === 1) {
          dCheck.setUTCDate(dCheck.getUTCDate() + 1);
          targetDateStr = dCheck.toISOString().split('T')[0];
          if (targetDateInput) targetDateInput.value = targetDateStr;
          const endDateInput = document.getElementById('forecast-end-date');
          if (endDateInput && (!endDateInput.value || endDateInput.value < targetDateStr)) {
            endDateInput.value = targetDateStr;
          }
        }
      }
      const simDate = typeof global.ShopTime.createShopInstant === 'function'
        ? global.ShopTime.createShopInstant(targetDateStr, hour)
        : new Date(new Date(targetDateStr + 'T12:00:00').setHours(hour, 0, 0, 0));
      global.ShopTime.setSimulatedNow(simDate);
      updateSimulatorUI();
    }

    if (slider) {
      // Commit on release ('change'), not on every drag tick, so a vertical swipe that grazes
      // the slider while scrolling never triggers a chart re-render or time jump.
      // While dragging, show a preview in the label only; nothing re-renders until release.
      slider.addEventListener('input', (e) => {
        slider.dataset.previewing = '1';
        const ph = parseInt(e.target.value, 10);
        const ph12 = ph === 0 ? 12 : (ph > 12 ? ph - 12 : ph);
        if (currentLabel) currentLabel.innerHTML = `Preview: <strong>${ph12}:00 ${ph >= 12 ? 'PM' : 'AM'} EST</strong> (release to apply)`;
      });
      // If the drag ends on the starting value no 'change' fires; put the real clock label back.
      const restoreLabel = () => setTimeout(() => { if (slider.dataset.previewing === '1') updateSimulatorUI(); }, 120);
      ['pointerup', 'touchend', 'keyup', 'blur'].forEach(evt => slider.addEventListener(evt, restoreLabel));
      slider.addEventListener('change', (e) => {
        const h = parseInt(e.target.value, 10);
        setSimHour(h);
      });
    }

    if (btnLunch) btnLunch.addEventListener('click', () => setSimHour(12));
    if (btnRush) btnRush.addEventListener('click', () => setSimHour(19));
    if (btnPostrush) btnPostrush.addEventListener('click', () => setSimHour(20));
    if (btnReset) {
      btnReset.addEventListener('click', () => {
        if (global.ShopTime) global.ShopTime.clearSimulatedNow();
        updateSimulatorUI();
      });
    }

    if (btnOperating && btnAll) {
      btnOperating.addEventListener('click', () => {
        btnOperating.classList.add('active');
        btnAll.classList.remove('active');
        isOperatingHoursFiltered = true;
        renderPlotlyPredictiveChart();
      });
      btnAll.addEventListener('click', () => {
        btnAll.classList.add('active');
        btnOperating.classList.remove('active');
        isOperatingHoursFiltered = false;
        renderPlotlyPredictiveChart();
      });
    }

    updateSimulatorUI();
    hydrateSubtabStatCards();
    hydrateExplainerLines();
    startHourlyRefresh();
  }


  // Summary cards at the top of each subtab, filled from the same payloads the charts use.
  function hydrateSubtabStatCards() {
    const P = global.BBQ_PAYLOADS || {};
    const fin = x => typeof x === 'number' && Number.isFinite(x);
    const money = n => '$' + Math.round(n).toLocaleString();
    const signedPct = (v, ref) => (fin(v) && fin(ref) && ref > 0) ? ((v - ref) / ref >= 0 ? '+' : '') + (Math.round((v - ref) / ref * 1000) / 10) + '%' : '--';
    const hourLabel = h => `${h === 0 ? 12 : (h > 12 ? h - 12 : h)}:00 ${h >= 12 ? 'PM' : 'AM'} EST`;
    const setStat = (key, kicker, val, sub) => {
      const el = document.querySelector(`[data-stat="${key}"]`);
      if (!el) return;
      if (kicker) el.querySelector('.subtab-stat-kicker').textContent = kicker;
      el.querySelector('.subtab-stat-val').textContent = val;
      el.querySelector('.subtab-stat-sub').textContent = sub;
    };
    const none = (key, kicker) => setStat(key, kicker, '--', 'Not enough sales data yet');

    // Weekday sales history (index 0 = Monday, closed). Averages per hour and per day from real POS buckets.
    const base = P.hourly_actuals && P.hourly_actuals.weekday_baseline;
    const open = [];
    if (base) {
      for (let d = 1; d <= 6; d++) {
        const b = base[String(d)];
        if (b && b.n > 0 && Array.isArray(b.sales_sum) && b.sales_sum.length === 24) open.push({ d, n: b.n, sum: b.sales_sum.map(v => Number(v) || 0) });
      }
    }
    if (open.length) {
      const totalDays = open.reduce((s, o) => s + o.n, 0);
      const hourAvg = Array.from({ length: 24 }, (_, h) => open.reduce((s, o) => s + o.sum[h], 0) / totalDays);
      const argmax = (lo, hi) => { let best = lo; for (let h = lo; h <= hi; h++) if (hourAvg[h] > hourAvg[best]) best = h; return best; };
      const dayAvgOf = o => o.sum.reduce((a, b) => a + b, 0) / o.n;
      const peak = argmax(0, 23), lunch = argmax(10, 15), dinner = argmax(16, 20);
      const busyHours = hourAvg.filter(v => v >= hourAvg[peak] * 0.05).length;
      const openDayAvg = open.reduce((s, o) => s + dayAvgOf(o) * o.n, 0) / totalDays;
      setStat('peak-hour', 'Busiest Hour', hourLabel(peak), `${money(hourAvg[peak])} average sales that hour`);
      setStat('hourly-avg', 'Average Sales Per Busy Hour', money(openDayAvg / busyHours), `${busyHours} busy hours in a typical day`);
      setStat('open-day-avg', 'Average Open Day', money(openDayAvg), `Tue–Sun, ${totalDays} days of sales`);
      const mid = open.filter(o => o.d >= 1 && o.d <= 3), wk = open.filter(o => o.d >= 4);
      const grp = g => g.length ? g.reduce((s, o) => s + dayAvgOf(o) * o.n, 0) / g.reduce((s, o) => s + o.n, 0) : null;
      setStat('midweek-weekend', 'Midweek vs Weekend', (grp(mid) !== null && grp(wk) !== null) ? `${money(grp(mid))} vs ${money(grp(wk))}` : '--', 'Tue–Thu vs Fri–Sun average');
      setStat('lunch-peak', 'Lunch Peak', hourLabel(lunch), `${money(hourAvg[lunch])} average sales that hour`);
      setStat('dinner-peak', 'Dinner Peak', hourLabel(dinner), `${money(hourAvg[dinner])} average sales that hour`);
      let drop = null;
      for (let h = dinner + 1; h < 24; h++) if (hourAvg[h] < hourAvg[dinner] * 0.25) { drop = h; break; }
      setStat('dropoff', 'Sales Drop-Off', drop === null ? '--' : hourLabel(drop), 'Under a quarter of dinner-peak sales');
      const todayStr = global.ShopTime ? global.ShopTime.shopDateStr() : new Date().toLocaleDateString('en-CA');
      const dow = (new Date(todayStr + 'T12:00:00').getDay() + 6) % 7;
      const dayNames = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
      const today = open.find(o => o.d === dow);
      if (dow === 0) setStat('typical-day', 'Today', 'Closed', 'Monday, pit maintenance');
      else if (today) setStat('typical-day', `Typical ${dayNames[dow]}`, money(dayAvgOf(today)), `Average of ${today.n} past ${dayNames[dow]}s`);
      else none('typical-day', `Typical ${dayNames[dow]}`);
    } else {
      ['peak-hour', 'hourly-avg', 'open-day-avg', 'midweek-weekend', 'lunch-peak', 'dinner-peak', 'dropoff', 'typical-day'].forEach(k => none(k));
    }

    const ws = P.weather_payload && P.weather_payload.weather_stats;
    if (ws) {
      setStat('rain-days', 'Rainy Days', signedPct(ws.rain_avg_usd, ws.normal_avg_usd), `${money(ws.rain_avg_usd)} vs ${money(ws.normal_avg_usd)} on a normal day`);
      setStat('heat-days', 'Hot Days (over 90°F)', signedPct(ws.heat_avg_usd, ws.normal_avg_usd), `${money(ws.heat_avg_usd)} vs ${money(ws.normal_avg_usd)} on a normal day`);
    } else { none('rain-days'); none('heat-days'); }

    const adv = P.advanced_payload;
    const im = adv && adv.interaction_modeling;
    if (im && fin(im.rain_only)) setStat('rain-game', 'Rain Day, No Game', money(im.rain_only), `vs ${money(im.normal)} on a normal day`);
    else none('rain-game');
    if (im && fin(im.game_and_rain)) setStat('game-rain', 'Game Day + Rain', money(im.game_and_rain), `vs ${money(im.normal)} on a normal day`);
    else none('game-rain');
    const cn = adv && adv.cannibalization;
    if (cn && fin(cn.impact_pct)) setStat('dino-shift', 'Dino vs Pork Rib Shift', `${cn.impact_pct > 0 ? '+' : ''}${cn.impact_pct}% Pork Ribs`, `${cn.pork_ribs_avg_without_dino} → ${cn.pork_ribs_avg_with_dino} racks on Dino days`);
    else none('dino-shift');
    const seg = adv && Array.isArray(adv.order_type_segmentation) ? adv.order_type_segmentation.filter(s => fin(s.avg_ticket)) : [];
    if (seg.length) {
      const top = seg.reduce((a, b) => (b.avg_ticket > a.avg_ticket ? b : a));
      const rest = seg.filter(s => s !== top).map(s => `~${money(s.avg_ticket)} ${s.order_type}`).join(' • ');
      setStat('channel-aov', 'Highest Average Ticket', `~${money(top.avg_ticket)} ${top.order_type}`, rest);
    } else none('channel-aov');

    const es = P.event_payload && P.event_payload.event_stats;
    // Event effect is always the same-weekday multiplier (game days fall on busy weekends, so raw averages mislead).
    const multPct = m => (fin(m) ? (m >= 1 ? '+' : '') + (Math.round((m - 1) * 1000) / 10) + '%' : null);
    if (es && fin(es.jags_multiplier)) setStat('jags', 'Jaguars Home Games', multPct(es.jags_multiplier), `vs a normal day of the same weekday, ${es.jags_days} game days`);
    else if (es) setStat('jags', 'Jaguars Home Games', '--', 'Not enough game days with sales yet');
    else none('jags');
    const cal = Array.isArray(P.calendar_events) ? P.calendar_events : [];
    const todayKey = global.ShopTime ? global.ShopTime.shopDateStr() : new Date().toLocaleDateString('en-CA');
    const upcoming = cal.filter(e => e && e.date >= todayKey).sort((x, y) => (x.date < y.date ? -1 : 1));
    if (upcoming.length) {
      const nx = upcoming[0];
      setStat('next-event', 'Next Local Event', nx.title, `${nx.date} • ${nx.multiplier && nx.multiplier !== 1 ? nx.multiplier + 'x expected sales' : 'no measured sales lift'}`);
      const limit = new Date(todayKey + 'T12:00:00'); limit.setDate(limit.getDate() + 14);
      const limitKey = limit.toLocaleDateString('en-CA');
      setStat('events-ahead', 'Events In The Next 14 Days', String(upcoming.filter(e => e.date <= limitKey).length), 'On the local events calendar');
    } else { none('next-event', 'Next Local Event'); none('events-ahead', 'Events In The Next 14 Days'); }
  }

  // Explainer lines under each subtab: the same payload numbers as the cards, never typed-in values.
  function hydrateExplainerLines() {
    const P = global.BBQ_PAYLOADS || {};
    const fin = x => typeof x === 'number' && Number.isFinite(x);
    const money = n => '$' + Math.round(n).toLocaleString();
    const pct = (v, ref) => (fin(v) && fin(ref) && ref > 0) ? ((v - ref) / ref >= 0 ? '+' : '') + (Math.round((v - ref) / ref * 1000) / 10) + '%' : null;
    const put = (id, text) => { const el = document.getElementById(id); if (el) el.textContent = text; };
    const ws = P.weather_payload && P.weather_payload.weather_stats;
    const es = P.event_payload && P.event_payload.event_stats;
    const adv = P.advanced_payload || {};
    const nodata = 'Not enough sales data yet.';

    put('live-rain-line', ws && pct(ws.rain_avg_usd, ws.normal_avg_usd) ? `Average ${money(ws.rain_avg_usd)} vs ${money(ws.normal_avg_usd)} on a normal day (${pct(ws.rain_avg_usd, ws.normal_avg_usd)}).` : nodata);
    put('live-heat-line', ws && pct(ws.heat_avg_usd, ws.normal_avg_usd) ? `Average ${money(ws.heat_avg_usd)} vs ${money(ws.normal_avg_usd)} on a normal day (${pct(ws.heat_avg_usd, ws.normal_avg_usd)}).` : nodata);
    put('live-jags-line', es && fin(es.jags_multiplier)
      ? `${es.jags_multiplier}x a normal day of the same weekday across ${es.jags_days} game days${es.jags_applied_multiplier === 1 ? ' (inside normal day-to-day swings, so no prep change)' : ''}.` : 'Not enough game days with sales yet.');

    const cal = Array.isArray(P.calendar_events) ? P.calendar_events : [];
    const range = cat => { const m = cal.filter(e => e && e.category === cat && fin(e.multiplier) && e.multiplier > 0).map(e => e.multiplier); return m.length ? { lo: Math.min(...m), hi: Math.max(...m), n: m.length } : null; };
    const fmtRange = (r, noun) => r ? (r.lo === 1 && r.hi === 1 ? `No measured sales lift; planned at 1.0x across ${r.n} ${noun}${r.n === 1 ? '' : 's'}.` : `Planned at ${r.lo === r.hi ? r.lo + 'x' : r.lo + 'x–' + r.hi + 'x'} across ${r.n} ${noun}${r.n === 1 ? '' : 's'}.`) : 'None on the calendar.';
    const flga = cal.find(e => e && /georgia/i.test(e.title || ''));
    put('live-flga-line', flga ? `${flga.date}: ${flga.multiplier && flga.multiplier !== 1 ? 'planned at ' + flga.multiplier + 'x' : 'no measured sales lift for this event type (planned at 1.0x)'}.` : 'None on the calendar.');
    put('live-concert-line', fmtRange(range('concert'), 'concert'));
    put('live-baseball-line', fmtRange(range('baseball'), 'home game'));
    [['jaguars', 'Stadium', '🏈'], ['concert', 'Concerts', '🎸'], ['baseball', 'Baseball', '⚾']].forEach(([cat, name, icon]) => {
      const btn = document.querySelector(`.cal-filter-btn[data-filter="${cat}"]`);
      const r = range(cat);
      if (btn) btn.textContent = (r && !(r.lo === 1 && r.hi === 1)) ? `${icon} ${name} (${r.lo === r.hi ? r.lo + 'x' : r.lo + 'x–' + r.hi + 'x'})` : `${icon} ${name}`;
    });

    const mm = P.menu_mix || {};
    const topPair = Array.isArray(mm.top_pairs) && mm.top_pairs[0] ? mm.top_pairs[0] : null;
    const drinkRate = fin(mm.drink_attach_rate_pct) ? `${mm.drink_attach_rate_pct}%` : null;
    const predKpis = P.predictive_payload && P.predictive_payload.kpis ? P.predictive_payload.kpis : null;
    const peakWin = predKpis && predKpis.peak_rush_window ? predKpis.peak_rush_window : '12:00 PM–2:00 PM EST';
    put('live-stock-line', topPair
      ? `Peak order flow hits ${peakWin}. Top combo: ${topPair.pair || (topPair.item_a + ' + ' + topPair.item_b)} (${topPair.count || topPair.co_occurrences || ''} orders)${drinkRate ? ` • Drink attach rate: ${drinkRate}` : ''}.`
      : `Peak order flow concentrates around ${peakWin}; dinner service tapers cleanly into 9:00 PM EST close.`);

    const cn = adv.cannibalization;
    if (cn && fin(cn.impact_pct) && fin(cn.pork_ribs_avg_without_dino) && fin(cn.pork_ribs_avg_with_dino)) {
      const dinoVerb = cn.pork_ribs_avg_with_dino >= cn.pork_ribs_avg_without_dino
        ? `co-occurs with higher Pork Rib volume (${cn.pork_ribs_avg_with_dino} vs ${cn.pork_ribs_avg_without_dino} racks/day, +${Math.abs(cn.impact_pct)}% — driven by busy weekend traffic rather than cannibalization)`
        : `trims Pork Rib volume from ${cn.pork_ribs_avg_without_dino} to ${cn.pork_ribs_avg_with_dino} racks/day (${cn.impact_pct}%)`;
      put('live-dino-line', `Serving Beef Dino Ribs ${dinoVerb}.`);
    } else {
      put('live-dino-line', nodata);
    }

    const seg = Array.isArray(adv.order_type_segmentation) ? adv.order_type_segmentation.filter(x => fin(x.avg_ticket)).sort((a, b) => b.avg_ticket - a.avg_ticket) : [];
    put('live-channel-line', seg.length
      ? `${seg.map(x => `${x.order_type}: ${money(x.avg_ticket)} avg (${(x.order_count || 0).toLocaleString()} orders)`).join(' • ')}. To-Go average is lifted by bulk/family-pack orders.`
      : nodata);

    const im = adv.interaction_modeling;
    if (ws && es && fin(es.jags_multiplier)) {
      const jagsVerdict = es.jags_applied_multiplier === 1
        ? `flat / within normal day-to-day swings (${es.jags_multiplier}x same-weekday, n=${es.jags_days} games — no prep boost needed)`
        : `${es.jags_multiplier}x same-weekday across n=${es.jags_days} games`;
      put('live-weather-stadium-line', `Jaguars Home Games are ${jagsVerdict}. Rainy days avg ${money(ws.rain_avg_usd)}${im && fin(im.game_and_rain) ? `; rain + game day drops to ${money(im.game_and_rain)} (small sample)` : ''}.`);
    } else {
      put('live-weather-stadium-line', nodata);
    }
    const pd = adv.payday_effect;
    put('live-payday-line', pd && fin(pd.payday_avg_ticket) ? `Payday checks average $${pd.payday_avg_ticket.toFixed(2)} vs $${pd.normal_avg_ticket.toFixed(2)} on a standard day.` : nodata);
  }

  global.hydrateSubtabStatCards = hydrateSubtabStatCards;
  global.hydrateExplainerLines = hydrateExplainerLines;

  // Once per shop hour (live mode only): pull fresh payload JSON and redraw the hourly chart.
  function startHourlyRefresh() {
    if (!global.ShopTime || global.__hourlyRefreshStarted) return;
    global.__hourlyRefreshStarted = true;
    let lastHour = global.ShopTime.shopHour(new Date());
    const files = {
      predictive_payload: 'predictive_payload.json',
      hourly_actuals: 'hourly_actuals.json',
      forecast_snapshots: 'forecast_snapshots.json'
    };
    setInterval(async () => {
      if (global.ShopTime.isSimulating()) return;
      const hour = global.ShopTime.shopHour(new Date());
      if (hour === lastHour) return;
      lastHour = hour;
      if (!global.BBQ_PAYLOADS || typeof global.fetchJsonSafe !== 'function') return;
      let gotFresh = false;
      for (const key of Object.keys(files)) {
        const fresh = await global.fetchJsonSafe('clover_api/analytics/' + files[key] + '?v=' + Date.now(), null, 4000);
        if (fresh) { global.BBQ_PAYLOADS[key] = fresh; gotFresh = true; }
      }
      if (!gotFresh) return; // offline or fetch failed: keep what is on screen, redraw next hour
      hydrateSubtabStatCards();
      hydrateExplainerLines();
      // renderPlotlyForecastingChart also recomputes the KPI tiles, projected total and pace pill, so it must run
      // whichever subtab is open (updateSimulatorUI calls it the same way).
      if (typeof global.renderPlotlyForecastingChart === 'function') {
        global.renderPlotlyForecastingChart(global.getActiveDaysCount());
      }
      renderPlotlyPredictiveChart();
    }, 60000);
  }

  // Expose on global and BBQModules.forecaster
  global.handleDateSelectionLookup = handleDateSelectionLookup;
  global.renderPlotlyShiftHeatmap = renderPlotlyShiftHeatmap;
  global.renderAdvancedAnalytics = renderAdvancedAnalytics;
  global.renderPlotlyNoData = renderPlotlyNoData;
  global.renderPlotlyEventChart = renderPlotlyEventChart;
  global.refreshEventsCalendar = refreshEventsCalendar;
  global.showCalendarDateDrawer = showCalendarDateDrawer;
  global.initEventsCalendar = initEventsCalendar;
  global.renderPlotlyWeatherChart = renderPlotlyWeatherChart;
  global.renderPlotlyPredictiveChart = renderPlotlyPredictiveChart;
  global.renderHourlyTurnoverDeck = renderHourlyTurnoverDeck;
  global.setupTimeTravelControls = setupTimeTravelControls;

  global.BBQModules.forecaster = {
    handleDateSelectionLookup,
    renderPlotlyShiftHeatmap,
    renderAdvancedAnalytics,
    renderPlotlyNoData,
    renderPlotlyEventChart,
    refreshEventsCalendar,
    showCalendarDateDrawer,
    initEventsCalendar,
    renderPlotlyWeatherChart,
    renderPlotlyPredictiveChart,
    renderHourlyTurnoverDeck,
    setupTimeTravelControls
  };
})(typeof window !== 'undefined' ? window : globalThis);

// ============================================================================
// Full COGS Card Hydration & [Meat Only | Full COGS] Toggle
// ============================================================================
(function initFullCogsCardModule() {
  let lastRenderState = null;
  let activeCostMode = 'full';

  function getClonedFullCogsPayload() {
    const raw = (window.FULL_COGS_PAYLOAD && typeof window.FULL_COGS_PAYLOAD === 'object')
      ? window.FULL_COGS_PAYLOAD
      : (window.BBQ_PAYLOADS && window.BBQ_PAYLOADS.full_cogs ? window.BBQ_PAYLOADS.full_cogs : null);
    if (!raw) return null;
    try {
      return JSON.parse(JSON.stringify(raw));
    } catch (_e) {
      return null;
    }
  }

  function classifyPacing(pct, bands) {
    if (pct === null || pct === undefined || Number.isNaN(pct) || !Number.isFinite(pct)) {
      return { cls: 'cogs-pill-pending', label: 'Pending Service' };
    }
    const greenMax = Number((bands && bands.green_max_pct) || 32.0);
    const amberMax = Number((bands && bands.amber_max_pct) || 36.0);
    if (pct < greenMax) return { cls: 'cogs-pill-green', label: `Healthy Pacing (<${greenMax}%)` };
    if (pct <= amberMax) return { cls: 'cogs-pill-amber', label: `Watch (${greenMax}–${amberMax}%)` };
    return { cls: 'cogs-pill-red', label: `Over Budget (>${amberMax}%)` };
  }

  function renderFullCogsCard(opts) {
    const card = document.getElementById('kpi-card-full-cogs-container');
    if (!card) return;

    lastRenderState = Object.assign({}, opts || {});
    const pctEl = document.getElementById('kpi-full-cogs-pct');
    const usdEl = document.getElementById('kpi-full-cogs-usd');
    const splitEl = document.getElementById('kpi-full-cogs-split');
    const breakdownEl = document.getElementById('kpi-full-cogs-breakdown');
    const pillEl = document.getElementById('kpi-full-cogs-pill');

    const payload = getClonedFullCogsPayload();
    const bands = (payload && payload.target_bands) || { green_max_pct: 32.0, amber_max_pct: 36.0 };
    const ratios = (payload && payload.non_meat_ratios_by_category) || {
      bakery_per_order: 0.72,
      sides_per_order: 1.48,
      packaging_per_order: 1.05
    };

    const isClosed = Boolean(opts && opts.isClosed);
    const dateKey = opts && opts.dateKey;
    const matchedDaily = (payload && payload.daily && dateKey && payload.daily[dateKey]) ? payload.daily[dateKey] : null;

    if (isClosed || (matchedDaily && matchedDaily.status === 'closed')) {
      if (pctEl) pctEl.textContent = '$0 (Closed)';
      if (usdEl) usdEl.textContent = 'Shop Closed (Monday)';
      if (splitEl) splitEl.textContent = 'Meat: $0 • Non-Meat: $0';
      if (breakdownEl) breakdownEl.textContent = 'Sides/Buns: $0 | Paper/Sauce: $0';
      if (pillEl) {
        pillEl.className = 'cogs-pacing-pill cogs-pill-closed';
        pillEl.textContent = '$0 (Closed)';
      }
      return;
    }

    let grossRev = Number((opts && opts.grossRevenue) || 0);
    let meatCost = Number((opts && opts.meatCost) || 0);
    let bakeryCost = 0;
    let sidesCost = 0;
    let packagingCost = 0;
    let spicesRubsCost = 0;

    if (matchedDaily && matchedDaily.status === 'ok' && grossRev <= 0) {
      grossRev = Number(matchedDaily.gross_revenue || 0);
      meatCost = Number(matchedDaily.meat_cost || 0);
      bakeryCost = Number(matchedDaily.bakery_cost || 0);
      sidesCost = Number(matchedDaily.sides_cost || 0);
      packagingCost = Number(matchedDaily.packaging_cost || 0);
      spicesRubsCost = Number(matchedDaily.spices_rubs_cost || 0);
    } else if (grossRev > 0) {
      if (matchedDaily && matchedDaily.status === 'ok') {
        bakeryCost = Number(matchedDaily.bakery_cost || 0);
        sidesCost = Number(matchedDaily.sides_cost || 0);
        packagingCost = Number(matchedDaily.packaging_cost || 0);
        spicesRubsCost = Number(matchedDaily.spices_rubs_cost || 0);
      }
      if ((bakeryCost + sidesCost + packagingCost + spicesRubsCost) <= 0) {
        const estOrders = Math.max(1, grossRev / 48.5);
        bakeryCost = Math.round(estOrders * Number(ratios.bakery_per_order || 0.72) * 100) / 100;
        sidesCost = Math.round(estOrders * Number(ratios.sides_per_order || 1.48) * 100) / 100;
        packagingCost = Math.round(estOrders * Number(ratios.packaging_per_order || 1.05) * 100) / 100;
        spicesRubsCost = Math.round(estOrders * Number(ratios.spices_rubs_per_order || 0.48) * 100) / 100;
        const rawSum = bakeryCost + sidesCost + packagingCost + spicesRubsCost;
        const targetNonMeat = Number((matchedDaily && matchedDaily.non_meat_cost) || 0);
        if (targetNonMeat > 0 && rawSum > 0) {
          const scale = targetNonMeat / rawSum;
          bakeryCost = Math.round(bakeryCost * scale * 100) / 100;
          sidesCost = Math.round(sidesCost * scale * 100) / 100;
          packagingCost = Math.round(packagingCost * scale * 100) / 100;
          spicesRubsCost = Math.round(spicesRubsCost * scale * 100) / 100;
        }
      }
    }

    if (!Number.isFinite(grossRev) || grossRev <= 0) {
      if (pctEl) pctEl.textContent = 'Pending Service';
      if (usdEl) usdEl.textContent = 'Awaiting POS Sales';
      if (splitEl) splitEl.textContent = 'Meat: -- • Non-Meat: --';
      if (breakdownEl) breakdownEl.textContent = 'Sides/Buns: -- | Paper/Sauce: --';
      if (pillEl) {
        pillEl.className = 'cogs-pacing-pill cogs-pill-pending';
        pillEl.textContent = 'Pending Service';
      }
      return;
    }

    const componentSum = Math.round((bakeryCost + sidesCost + packagingCost + spicesRubsCost) * 100) / 100;
    const nonMeatCost = componentSum > 0
      ? componentSum
      : Math.round(Number((matchedDaily && matchedDaily.non_meat_cost) || 0) * 100) / 100;
    const totalCogs = Math.round((meatCost + nonMeatCost) * 100) / 100;
    const meatPct = Math.round((meatCost / grossRev) * 1000) / 10;
    const nonMeatPct = Math.round((nonMeatCost / grossRev) * 1000) / 10;
    let fullPct = Math.round((totalCogs / grossRev) * 1000) / 10;
    if (fullPct < meatPct) fullPct = meatPct;

    const sidesAndBuns = Math.round(sidesCost + bakeryCost);
    const paperAndSauce = Math.round(packagingCost + spicesRubsCost);

    const isMeatMode = activeCostMode === 'meat';
    const displayPct = isMeatMode ? meatPct : fullPct;
    const displayUsd = isMeatMode ? meatCost : totalCogs;
    const displayLabel = isMeatMode ? 'Meat-Only Cost' : 'Full Food Cost';

    if (pctEl) pctEl.textContent = `${displayPct.toFixed(1)}%`;
    if (usdEl) usdEl.textContent = `$${Math.round(displayUsd).toLocaleString()} ${displayLabel}`;
    if (splitEl) {
      splitEl.textContent = `Meat: $${Math.round(meatCost).toLocaleString()} (${meatPct.toFixed(1)}%) • Non-Meat: $${Math.round(nonMeatCost).toLocaleString()} (${nonMeatPct.toFixed(1)}%)`;
    }
    if (breakdownEl) {
      breakdownEl.textContent = `Sides/Buns: $${sidesAndBuns.toLocaleString()} | Paper/Sauce: $${paperAndSauce.toLocaleString()}`;
    }

    const pacing = classifyPacing(fullPct, bands);
    if (pillEl) {
      pillEl.className = `cogs-pacing-pill ${pacing.cls}`;
      pillEl.textContent = pacing.label;
    }
    card.setAttribute('data-cost-view', activeCostMode);
  }

  function bindCostViewToggle() {
    const btnMeat = document.getElementById('btn-cost-view-meat');
    const btnFull = document.getElementById('btn-cost-view-full');
    if (!btnMeat || !btnFull) return;

    function setMode(mode) {
      activeCostMode = mode === 'meat' ? 'meat' : 'full';
      const card = document.getElementById('kpi-card-full-cogs-container');
      if (card) card.setAttribute('data-cost-view', activeCostMode);
      btnMeat.classList.toggle('active', activeCostMode === 'meat');
      btnMeat.setAttribute('aria-pressed', activeCostMode === 'meat' ? 'true' : 'false');
      btnFull.classList.toggle('active', activeCostMode === 'full');
      btnFull.setAttribute('aria-pressed', activeCostMode === 'full' ? 'true' : 'false');
      if (lastRenderState) {
        renderFullCogsCard(lastRenderState);
      }
    }

    btnMeat.addEventListener('click', () => setMode('meat'));
    btnFull.addEventListener('click', () => setMode('full'));
  }

  window.renderFullCogsCard = renderFullCogsCard;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bindCostViewToggle);
  } else {
    bindCostViewToggle();
  }
})();

// ============================================================================
// Plate & Recipe Costs Subtab — Mobile-First Card Explorer + Fuzzy Search
// ============================================================================
(function initPlateCostExplorerModule() {
  let explorerState = {
    filter: 'all',        // 'all' | 'high' | 'watch' | 'recipes'
    category: null,       // selected category string or null
    query: '',
    sort: 'full_pct_desc',
    expandedIds: new Set(),
    initialized: false
  };

  function escHtml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function normalizeText(str) {
    return String(str || '')
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/[^a-z0-9\s]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function boundedLevenshtein(a, b, maxDist) {
    const la = a.length;
    const lb = b.length;
    if (Math.abs(la - lb) > maxDist) return maxDist + 1;
    let prev = new Array(lb + 1);
    let curr = new Array(lb + 1);
    for (let j = 0; j <= lb; j++) prev[j] = j;
    for (let i = 1; i <= la; i++) {
      curr[0] = i;
      let rowMin = curr[0];
      const ca = a.charCodeAt(i - 1);
      for (let j = 1; j <= lb; j++) {
        const cost = ca === b.charCodeAt(j - 1) ? 0 : 1;
        const val = Math.min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost);
        curr[j] = val;
        if (val < rowMin) rowMin = val;
      }
      if (rowMin > maxDist) return maxDist + 1;
      const tmp = prev;
      prev = curr;
      curr = tmp;
    }
    return prev[lb];
  }

  function isOrderedSubsequence(needle, haystack) {
    let ni = 0;
    for (let hi = 0; hi < haystack.length && ni < needle.length; hi++) {
      if (haystack.charCodeAt(hi) === needle.charCodeAt(ni)) ni++;
    }
    return ni === needle.length;
  }

  /**
   * Typo-tolerant fuzzy matcher across title + full line-item corpus.
   * Returns score > 0 when matched (higher = better), or 0 when unmatched.
   */
  function fuzzyScore(rawQuery, primaryText, secondaryText) {
    const q = normalizeText(rawQuery);
    if (!q) return 1;
    const pNorm = normalizeText(primaryText);
    const sNorm = normalizeText(secondaryText);
    const full = (pNorm + ' ' + sNorm).trim();
    if (!full) return 0;

    // Fast exact phrase boost
    if (pNorm.includes(q)) return 120 - Math.min(20, pNorm.indexOf(q));
    if (full.includes(q)) return 85;

    const qTokens = q.split(' ').filter(Boolean);
    const pWords = pNorm.split(' ').filter(Boolean);
    const allWords = full.split(' ').filter(Boolean);

    let totalScore = 0;
    for (let t = 0; t < qTokens.length; t++) {
      const tok = qTokens[t];
      let bestTokScore = 0;

      // 1. Word prefix / substring match
      for (let i = 0; i < allWords.length; i++) {
        const w = allWords[i];
        const inPrimary = i < pWords.length;
        const boost = inPrimary ? 1.35 : 1.0;
        if (w === tok) {
          bestTokScore = Math.max(bestTokScore, 40 * boost);
        } else if (w.startsWith(tok)) {
          bestTokScore = Math.max(bestTokScore, 32 * boost);
        } else if (tok.length >= 3 && w.includes(tok)) {
          bestTokScore = Math.max(bestTokScore, 24 * boost);
        } else if (tok.length >= 3 && isOrderedSubsequence(tok, w) && (w.length - tok.length) <= 4) {
          bestTokScore = Math.max(bestTokScore, 18 * boost);
        } else if (tok.length >= 3) {
          const maxEdit = tok.length >= 5 ? 2 : 1;
          const dist = boundedLevenshtein(tok, w, maxEdit);
          if (dist <= maxEdit) {
            bestTokScore = Math.max(bestTokScore, (22 - dist * 7) * boost);
          }
        }
      }

      // 2. Fallback: ordered subsequence across whole primary title (e.g. "brskt" -> "brisket")
      if (bestTokScore === 0 && tok.length >= 3 && isOrderedSubsequence(tok, pNorm.replace(/\s+/g, ''))) {
        bestTokScore = 14;
      }

      if (bestTokScore === 0) return 0; // every query token must match
      totalScore += bestTokScore;
    }

    return Math.round(totalScore);
  }

  let decryptedExplorerData = null;
  let _plateVaultTimer = null;

  function clearPlateVaultSession() {
    decryptedExplorerData = null;
    if (_plateVaultTimer) {
      clearTimeout(_plateVaultTimer);
      _plateVaultTimer = null;
    }
    const passEl = typeof document !== 'undefined' ? document.getElementById('plate-vault-passphrase') : null;
    if (passEl) passEl.value = '';
  }

  function armPlateVaultAutoClear() {
    if (_plateVaultTimer) clearTimeout(_plateVaultTimer);
    _plateVaultTimer = setTimeout(clearPlateVaultSession, 15 * 60 * 1000);
  }

  if (typeof document !== 'undefined') {
    document.addEventListener('visibilitychange', () => {
      if (document.hidden && decryptedExplorerData) clearPlateVaultSession();
    });
  }

  function b64ToBytes(b64) {
    const bin = atob(b64);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  async function decryptPlateVault(passphrase) {
    let vault = window.BBQ_PAYLOADS && window.BBQ_PAYLOADS.plate_cost_vault_enc;
    if (!vault || !vault.ciphertext_b64) {
      const resp = await fetch('clover_api/analytics/plate_cost_vault.enc.json', { cache: 'no-store' });
      if (resp.ok) {
        vault = await resp.json();
        if (window.BBQ_PAYLOADS) window.BBQ_PAYLOADS.plate_cost_vault_enc = vault;
      }
    }
    if (!vault || !vault.ciphertext_b64) {
      throw new Error('Encrypted vault payload is missing.');
    }
    if (!window.crypto || !window.crypto.subtle) {
      throw new Error('Browser Web Crypto API is unavailable (requires HTTPS or localhost).');
    }
    const enc = new TextEncoder();
    const baseKey = await window.crypto.subtle.importKey(
      'raw',
      enc.encode(passphrase),
      { name: 'PBKDF2' },
      false,
      ['deriveKey']
    );
    const aesKey = await window.crypto.subtle.deriveKey(
      {
        name: 'PBKDF2',
        salt: b64ToBytes(vault.salt_b64),
        iterations: Number(vault.iterations || 600000),
        hash: 'SHA-256'
      },
      baseKey,
      { name: 'AES-GCM', length: 256 },
      false,
      ['decrypt']
    );
    const plainBuf = await window.crypto.subtle.decrypt(
      { name: 'AES-GCM', iv: b64ToBytes(vault.iv_b64) },
      aesKey,
      b64ToBytes(vault.ciphertext_b64)
    );
    const jsonStr = new TextDecoder().decode(plainBuf);
    return JSON.parse(jsonStr);
  }

  function getClonedExplorerData() {
    if (!decryptedExplorerData || typeof decryptedExplorerData !== 'object') return null;
    try {
      return JSON.parse(JSON.stringify(decryptedExplorerData));
    } catch (_e) {
      return null;
    }
  }

  function updateVaultGateVisibility(isUnlocked) {
    const gate = document.getElementById('plate-vault-lock-gate');
    const content = document.getElementById('plate-vault-unlocked-content');
    if (gate) gate.hidden = Boolean(isUnlocked);
    if (content) content.hidden = !isUnlocked;
  }

  function pillClassForBand(band) {
    if (band === 'green') return 'cogs-pill-green';
    if (band === 'amber') return 'cogs-pill-amber';
    if (band === 'red') return 'cogs-pill-red';
    return 'cogs-pill-pending';
  }

  function renderCategoryCards(data) {
    const grid = document.getElementById('plate-category-cards-grid');
    if (!grid) return;
    const rollups = Array.isArray(data.category_rollup) ? data.category_rollup : [];
    grid.innerHTML = rollups.map(c => {
      const isActive = explorerState.category === c.category;
      const baseW = Math.min(100, Math.max(0, (Number(c.avg_base_cost_pct || 0) / 50) * 100));
      const addonW = Math.min(100 - baseW, Math.max(0, (Number(c.togo_lift_pct || 0) / 50) * 100));
      return `
        <button type="button" class="plate-cat-card${isActive ? ' active' : ''}" data-cat-filter="${escHtml(c.category)}" aria-pressed="${isActive ? 'true' : 'false'}">
          <div class="plate-cat-card-top">
            <span class="plate-cat-name">${escHtml(c.category)}</span>
            <span class="cogs-pacing-pill ${pillClassForBand(c.status_band)}">${Number(c.avg_full_cost_pct || 0).toFixed(1)}%</span>
          </div>
          <div class="plate-cat-metrics">
            ${c.item_count} items • Base ${Number(c.avg_base_cost_pct || 0).toFixed(1)}% &rarr; Full ${Number(c.avg_full_cost_pct || 0).toFixed(1)}% (+$${Number(c.avg_addon_usd || 0).toFixed(2)} To-Go)
          </div>
          <div class="plate-cost-bar-track" aria-hidden="true">
            <div class="plate-bar-base" style="width:${baseW.toFixed(1)}%"></div>
            <div class="plate-bar-addon" style="width:${addonW.toFixed(1)}%"></div>
            <div class="plate-bar-target-mark"></div>
          </div>
        </button>
      `;
    }).join('');

    grid.querySelectorAll('.plate-cat-card').forEach(btn => {
      btn.addEventListener('click', () => {
        const picked = btn.getAttribute('data-cat-filter');
        explorerState.category = (explorerState.category === picked) ? null : picked;
        if (explorerState.filter === 'recipes' && explorerState.category) {
          explorerState.filter = 'all';
        }
        renderPlateCostExplorer();
      });
    });
  }

  function renderExplorerList(data) {
    const listEl = document.getElementById('plate-explorer-cards-list');
    const countEl = document.getElementById('plate-result-count');
    const catChip = document.getElementById('plate-active-cat-chip');
    const clearBtn = document.getElementById('plate-search-clear');
    if (!listEl) return;

    const q = explorerState.query.trim();
    if (clearBtn) clearBtn.hidden = !q;

    if (catChip) {
      if (explorerState.category) {
        catChip.hidden = false;
        catChip.textContent = `${explorerState.category} ✕`;
      } else {
        catChip.hidden = true;
      }
    }

    // Sync filter pill UI
    document.querySelectorAll('.plate-filter-pill').forEach(p => {
      const active = p.getAttribute('data-plate-filter') === explorerState.filter;
      p.classList.toggle('active', active);
      p.setAttribute('aria-pressed', active ? 'true' : 'false');
    });

    if (explorerState.filter === 'recipes') {
      const recipes = Array.isArray(data.recipes) ? data.recipes : [];
      let matched = recipes.map(r => {
        const corpus = r.category + ' ' + (r.lines || []).map(l => `${l.ingredient} ${l.measurement} ${l.anchor}`).join(' ');
        const score = fuzzyScore(q, r.name, corpus);
        return { recipe: r, score };
      }).filter(x => x.score > 0);

      if (q) {
        matched.sort((a, b) => b.score - a.score || b.recipe.batch_cost_usd - a.recipe.batch_cost_usd);
      } else if (explorerState.sort === 'name_asc') {
        matched.sort((a, b) => a.recipe.name.localeCompare(b.recipe.name));
      } else {
        matched.sort((a, b) => b.recipe.batch_cost_usd - a.recipe.batch_cost_usd);
      }

      if (countEl) countEl.textContent = `Showing ${matched.length} of ${recipes.length} house recipes`;
      if (!matched.length) {
        listEl.innerHTML = `<div class="plate-empty-state">No recipes matched "${escHtml(q)}". Try a shorter keyword or tap Clear.</div>`;
        return;
      }

      listEl.innerHTML = matched.map(({ recipe: r }) => {
        const cardKey = `recipe:${r.name}`;
        const isOpen = explorerState.expandedIds.has(cardKey);
        const linesHtml = (r.lines || []).map(l => `
          <div class="plate-bom-row">
            <div class="plate-bom-left">
              <div class="plate-bom-desc">${escHtml(l.ingredient)}</div>
              <div class="plate-bom-note">${escHtml(l.anchor)}</div>
            </div>
            <div class="plate-bom-right">
              <span class="plate-bom-cost">$${Number(l.cost_usd || 0).toFixed(2)}</span>
              <span class="plate-bom-qty">${escHtml(l.measurement)} • ${escHtml(l.share_pct)}</span>
            </div>
          </div>
        `).join('');

        return `
          <article class="plate-item-card" data-card-key="${escHtml(cardKey)}">
            <button type="button" class="plate-item-card-trigger" aria-expanded="${isOpen ? 'true' : 'false'}">
              <div class="plate-item-head">
                <div>
                  <div class="plate-item-title">${escHtml(r.name)}</div>
                  <div class="plate-item-cat-sub">${escHtml(r.category)}</div>
                </div>
                <span class="cogs-pacing-pill cogs-pill-green">$${Number(r.batch_cost_usd || 0).toFixed(2)} batch</span>
              </div>
              <div class="plate-item-foot-row">
                <span>${r.ingredient_count} ingredient lines</span>
                <span>${isOpen ? 'Hide ingredients ▲' : 'Inspect ingredients ▼'}</span>
              </div>
            </button>
            <div class="plate-item-body"${isOpen ? '' : ' hidden'}>${linesHtml}</div>
          </article>
        `;
      }).join('');
    } else {
      const items = Array.isArray(data.menu_items) ? data.menu_items : [];
      let matched = items.filter(m => {
        if (explorerState.category && m.category !== explorerState.category) return false;
        if (explorerState.filter === 'high') return m.full_cost_pct !== null && m.full_cost_pct > 36.0;
        if (explorerState.filter === 'watch') return m.full_cost_pct !== null && m.full_cost_pct >= 32.0 && m.full_cost_pct <= 36.0;
        return true;
      }).map(m => {
        const corpus = `${m.category} ${m.portion_spec} ${(m.lines || []).map(l => `${l.type} ${l.item} ${l.note}`).join(' ')}`;
        const score = fuzzyScore(q, m.name, corpus);
        return { item: m, score };
      }).filter(x => x.score > 0);

      if (q) {
        matched.sort((a, b) => b.score - a.score || (b.item.full_cost_pct || 0) - (a.item.full_cost_pct || 0));
      } else {
        const sKey = explorerState.sort;
        matched.sort((a, b) => {
          const x = a.item;
          const y = b.item;
          if (sKey === 'addon_desc') return (y.addon_total_usd || 0) - (x.addon_total_usd || 0);
          if (sKey === 'left_asc') return (x.left_after_cost_usd || 0) - (y.left_after_cost_usd || 0);
          if (sKey === 'retail_desc') return (y.retail_usd || 0) - (x.retail_usd || 0);
          if (sKey === 'name_asc') return x.name.localeCompare(y.name);
          return (y.full_cost_pct || -1) - (x.full_cost_pct || -1);
        });
      }

      if (countEl) countEl.textContent = `Showing ${matched.length} of ${items.length} menu items`;
      if (!matched.length) {
        listEl.innerHTML = `<div class="plate-empty-state">No menu items matched "${escHtml(q)}". Try another spelling or clear filters.</div>`;
        return;
      }

      listEl.innerHTML = matched.map(({ item: m }) => {
        const cardKey = `menu:${m.id}`;
        const isOpen = explorerState.expandedIds.has(cardKey);
        const pctLabel = m.full_cost_pct !== null ? `${Number(m.full_cost_pct).toFixed(1)}%` : 'N/A';
        const baseW = m.base_cost_pct ? Math.min(100, (m.base_cost_pct / 50) * 100) : 0;
        const liftPct = (m.full_cost_pct !== null && m.base_cost_pct !== null) ? Math.max(0, m.full_cost_pct - m.base_cost_pct) : 0;
        const addonW = Math.min(100 - baseW, (liftPct / 50) * 100);

        const linesHtml = (m.lines || []).map(l => {
          const isZeroInc = Number(l.cost_usd || 0) === 0 && l.type !== 'System / Non-Food';
          return `
            <div class="plate-bom-row">
              <div class="plate-bom-left">
                <span class="plate-bom-type">${escHtml(l.type)}</span>
                <div class="plate-bom-desc">${escHtml(l.item)}</div>
                ${l.note ? `<div class="plate-bom-note">${escHtml(l.note)}</div>` : ''}
              </div>
              <div class="plate-bom-right">
                <span class="plate-bom-cost${isZeroInc ? ' included' : ''}">${isZeroInc ? 'Included ($0.00)' : '$' + Number(l.cost_usd || 0).toFixed(2)}</span>
                <span class="plate-bom-qty">${escHtml(l.qty)}</span>
              </div>
            </div>
          `;
        }).join('');

        return `
          <article class="plate-item-card" data-card-key="${escHtml(cardKey)}">
            <button type="button" class="plate-item-card-trigger" aria-expanded="${isOpen ? 'true' : 'false'}">
              <div class="plate-item-head">
                <div>
                  <div class="plate-item-title">${escHtml(m.name)}</div>
                  <div class="plate-item-cat-sub">${escHtml(m.category)}</div>
                </div>
                <span class="cogs-pacing-pill ${pillClassForBand(m.status_band)}">${pctLabel}</span>
              </div>
              <div class="plate-item-metrics-row">
                <span>Price <strong>$${Number(m.retail_usd || 0).toFixed(2)}</strong></span>
                <span>Base <strong>$${Number(m.base_cost_usd || 0).toFixed(2)}</strong></span>
                <span>To-Go <strong>+$${Number(m.addon_total_usd || 0).toFixed(2)}</strong></span>
                <span>Full <strong>$${Number(m.full_cost_usd || 0).toFixed(2)}</strong></span>
              </div>
              <div class="plate-cost-bar-track" aria-hidden="true">
                <div class="plate-bar-base" style="width:${baseW.toFixed(1)}%"></div>
                <div class="plate-bar-addon" style="width:${addonW.toFixed(1)}%"></div>
                <div class="plate-bar-target-mark"></div>
              </div>
              <div class="plate-item-foot-row">
                <span>Left after full cost: <strong>$${Number(m.left_after_cost_usd || 0).toFixed(2)}</strong></span>
                <span class="plate-item-toggle-label" data-line-count="${(m.lines || []).length}">${isOpen ? 'Hide line items ▲' : `${(m.lines || []).length} line items ▼`}</span>
              </div>
            </button>
            <div class="plate-item-body"${isOpen ? '' : ' hidden'}>${linesHtml}</div>
          </article>
        `;
      }).join('');
    }

    // Bind accordion expand/collapse
    listEl.querySelectorAll('.plate-item-card-trigger').forEach(btn => {
      btn.addEventListener('click', () => {
        const card = btn.closest('.plate-item-card');
        if (!card) return;
        const key = card.getAttribute('data-card-key');
        const body = card.querySelector('.plate-item-body');
        const openNow = !explorerState.expandedIds.has(key);
        if (openNow) {
          explorerState.expandedIds.add(key);
        } else {
          explorerState.expandedIds.delete(key);
        }
        btn.setAttribute('aria-expanded', openNow ? 'true' : 'false');
        if (body) body.hidden = !openNow;
        const toggleLabel = btn.querySelector('.plate-item-toggle-label');
        if (toggleLabel) {
          const cnt = toggleLabel.getAttribute('data-line-count') || '0';
          toggleLabel.textContent = openNow ? 'Hide line items ▲' : `${cnt} line items ▼`;
        }
      });
    });
  }

  function renderPlateCostExplorer() {
    const data = getClonedExplorerData();
    if (!data) return;

    const s = data.summary || {};
    const baseVsFullEl = document.getElementById('plate-stat-base-vs-full');
    const itemCountEl = document.getElementById('plate-stat-item-count');
    const addonAvgEl = document.getElementById('plate-stat-addon-avg');
    const addonLiftEl = document.getElementById('plate-stat-addon-lift');
    const highCountEl = document.getElementById('plate-stat-high-count');

    if (baseVsFullEl) {
      baseVsFullEl.textContent = `${Number(s.avg_base_food_cost_pct || 0).toFixed(1)}% → ${Number(s.avg_full_togo_food_cost_pct || 0).toFixed(1)}%`;
    }
    if (itemCountEl) {
      itemCountEl.textContent = `${s.menu_item_count || 0} menu items • ${s.recipe_count || 0} house recipes`;
    }
    if (addonAvgEl) {
      addonAvgEl.textContent = `+$${Number(s.avg_togo_addon_usd || 0).toFixed(2)} / item`;
    }
    if (addonLiftEl) {
      addonLiftEl.textContent = `+${Number(s.avg_togo_lift_pct || 0).toFixed(1)}% packaging, garnish & sauce lift`;
    }
    if (highCountEl) {
      highCountEl.textContent = `${s.high_cost_item_count || 0} Items`;
    }

    renderCategoryCards(data);
    renderExplorerList(data);
  }

  function initPlateCostExplorer() {
    if (!explorerState.initialized) {
      explorerState.initialized = true;

      const searchInput = document.getElementById('plate-fuzzy-search');
      const clearBtn = document.getElementById('plate-search-clear');
      const sortSelect = document.getElementById('plate-sort-select');
      const catChip = document.getElementById('plate-active-cat-chip');
      const watchlistCard = document.getElementById('plate-stat-watchlist-card');

      if (searchInput) {
        searchInput.addEventListener('input', () => {
          explorerState.query = searchInput.value || '';
          renderPlateCostExplorer();
        });
      }

      if (clearBtn) {
        clearBtn.addEventListener('click', () => {
          explorerState.query = '';
          if (searchInput) {
            searchInput.value = '';
            searchInput.focus();
          }
          renderPlateCostExplorer();
        });
      }

      if (sortSelect) {
        sortSelect.addEventListener('change', () => {
          explorerState.sort = sortSelect.value || 'full_pct_desc';
          renderPlateCostExplorer();
        });
      }

      if (catChip) {
        catChip.addEventListener('click', () => {
          explorerState.category = null;
          renderPlateCostExplorer();
        });
      }

      if (watchlistCard) {
        const jumpHigh = () => {
          explorerState.filter = 'high';
          explorerState.category = null;
          renderPlateCostExplorer();
        };
        watchlistCard.addEventListener('click', jumpHigh);
        watchlistCard.addEventListener('keydown', (e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            jumpHigh();
          }
        });
      }

      document.querySelectorAll('.plate-filter-pill').forEach(pill => {
        pill.addEventListener('click', () => {
          explorerState.filter = pill.getAttribute('data-plate-filter') || 'all';
          if (explorerState.filter === 'recipes') explorerState.category = null;
          renderPlateCostExplorer();
        });
      });

      const unlockForm = document.getElementById('plate-vault-unlock-form');
      const passInput = document.getElementById('plate-vault-passphrase');
      const errEl = document.getElementById('plate-vault-error');
      const lockBtn = document.getElementById('btn-plate-vault-lock');

      if (unlockForm && passInput) {
        unlockForm.addEventListener('submit', async (e) => {
          e.preventDefault();
          if (errEl) { errEl.hidden = true; errEl.textContent = ''; }
          const pass = passInput.value || '';
          if (!pass) return;
          try {
            decryptedExplorerData = await decryptPlateVault(pass);
            armPlateVaultAutoClear();
            passInput.value = '';
            updateVaultGateVisibility(true);
            renderPlateCostExplorer();
          } catch (_err) {
            decryptedExplorerData = null;
            if (errEl) {
              errEl.textContent = 'Incorrect vault passphrase. Please try again.';
              errEl.hidden = false;
            }
          }
        });
      }

      if (lockBtn) {
        lockBtn.addEventListener('click', () => {
          decryptedExplorerData = null;
          explorerState.expandedIds.clear();
          updateVaultGateVisibility(false);
        });
      }
    }

    updateVaultGateVisibility(Boolean(decryptedExplorerData));
    if (decryptedExplorerData) {
      renderPlateCostExplorer();
    }
  }

  window.initPlateCostExplorer = initPlateCostExplorer;
})();
