// Modified from Henrik66’s report components (Apache-2.0). Modified for s24 Bench trading data, December 2026. See Apache-2.0.txt.
(() => {
  const esc = (s) =>
    String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  const pct = (n, d = 1) => (n == null ? "n/a" : (+n).toFixed(d) + "%");
  const sc = (n) => (n == null ? "n/a" : (+n).toFixed(2));
  const signed = (n) =>
    (n > 0 ? "+" : n < 0 ? "−" : "") + Math.abs(n).toFixed(2);
  const svg = (w, h, body, label) =>
    `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${esc(label)}" class="fsvg">${body}</svg>`;
  const text = (x, y, s, o = {}) =>
    `<text x="${x}" y="${y}"${o.anchor ? ` text-anchor="${o.anchor}"` : ""} class="${o.cls || "t"}"${o.fill ? ` fill="${o.fill}"` : ""}${o.size ? ` font-size="${o.size}"` : ""}${o.weight ? ` font-weight="${o.weight}"` : ""}>${esc(s)}</text>`;
  /* hover / tap tooltips: any element with data-tip */
  const wireTips = (plot) => {
    let tip = plot.querySelector(".ftip");
    if (!tip) {
      tip = document.createElement("div");
      tip.className = "ftip";
      plot.appendChild(tip);
    }
    const show = (e) => {
      const el = e.target.closest("[data-tip]");
      if (!el || !plot.contains(el)) {
        tip.classList.remove("on");
        return;
      }
      const r = plot.getBoundingClientRect(),
        b = el.getBoundingClientRect();
      tip.innerHTML = el.getAttribute("data-tip");
      tip.classList.add("on");
      const x = Math.min(
        Math.max(b.left + b.width / 2 - r.left, 90),
        r.width - 90,
      );
      tip.style.left = x + "px";
      tip.style.top =
        (b.top - r.top < tip.offsetHeight + 12
          ? b.bottom - r.top + tip.offsetHeight + 18
          : b.top - r.top) + "px";
    };
    plot.onpointermove = show;
    plot.onpointerdown = show;
    plot.onpointerleave = () => tip.classList.remove("on");
  };

  window.tradingFigures = (runs, models, name, inspect) => {
    const markets = ["Rising", "Falling", "Sideways"];
    const avg = (rs, k) => rs.reduce((a, r) => a + r[k], 0) / rs.length;
    const short = (m) =>
      name(m)
        .replace("Nemotron 3.5 ", "")
        .replace("Nemotron 3 ", "")
        .replace("Reversion", "R")
        .replace("Defensive", "D")
        .replace("Trend", "T");
    const el = (id) => document.getElementById(id);
    function data(id, head, rows) {
      el("data-" + id).innerHTML =
        "<table><thead><tr>" +
        head.map((h) => "<th>" + esc(h) + "</th>").join("") +
        "</tr></thead><tbody>" +
        rows
          .map(
            (row) =>
              "<tr>" +
              row.map((v) => "<td>" + esc(v) + "</td>").join("") +
              "</tr>",
          )
          .join("") +
        "</tbody></table>";
    }
    document.querySelectorAll(".fig-tools button").forEach(
      (b) =>
        (b.onclick = () => {
          const t = el(b.getAttribute("aria-controls"));
          t.hidden = !t.hidden;
          b.setAttribute("aria-expanded", String(!t.hidden));
          b.textContent = t.hidden ? "Show data" : "Hide data";
        }),
    );
    function stats(market) {
      return [...models, "Buy & hold"]
        .map((model) => {
          const rs = runs.filter(
            (r) => r.model === model && (!market || r.scenario === market),
          );
          const row = {
            model: name(model),
            label: short(model),
            net: avg(rs, "net"),
            dd: avg(rs, "drawdown"),
          };
          for (const k of markets)
            row[k] = avg(
              runs.filter((r) => r.scenario === k && r.model === model),
              "net",
            );
          return row;
        })
        .sort((a, b) => b.net - a.net);
    }
    const d = { rows: stats() };
    function matrix(plot) {
      const W = Math.max(300, plot.clientWidth),
        narrow = W < 560;
      const cols = [
        ["Rising", narrow ? "Up" : "Rising", "grey"],
        ["Falling", narrow ? "Down" : "Falling", "grey"],
        ["Sideways", narrow ? "Flat" : "Sideways", "grey"],
        ["net", "Mean", "accent"],
      ];
      const lab = narrow ? 88 : 238,
        top = 30,
        rh = 30,
        cw = (W - lab) / cols.length,
        H = top + d.rows.length * rh + 4;
      let s = "";
      cols.forEach(([, name], j) => {
        s += text(lab + cw * (j + 0.5), top - 10, name, {
          anchor: "middle",
          cls: "tk",
          size: narrow ? 10 : null,
        });
      });
      d.rows.forEach((r, i) => {
        const y = top + i * rh;
        s += text(lab - 10, y + rh / 2 + 4, narrow ? r.label : r.model, {
          anchor: "end",
          size: narrow ? 10 : 13,
        });
        cols.forEach(([k, name, tone], j) => {
          const v = Math.min(1, Math.abs(r[k]) / 50),
            x = lab + cw * j;
          const label = (narrow ? r[k].toFixed(1) : signed(r[k])) + "%";
          const fill =
            tone === "accent"
              ? `rgba(121,168,255,${(0.08 + 0.82 * v).toFixed(3)})`
              : `rgba(242,242,242,${(0.04 + 0.26 * v).toFixed(3)})`;
          s += `<rect class="hit" x="${x + 1.5}" y="${y + 1.5}" width="${cw - 3}" height="${rh - 3}" rx="2" fill="${fill}" data-tip="${esc(`<b>${esc(r.model)}</b><br>${name}: ${label}`)}"/>`;
          s += text(x + cw / 2, y + rh / 2 + 4, label, {
            anchor: "middle",
            cls: tone === "accent" && v > 0.62 ? "cd" : "vl",
            size: narrow ? 9 : 12,
          });
        });
      });
      plot.innerHTML = svg(W, H, s, "Mean returns by market");
      wireTips(plot);
    }
    const families = [...new Set(models.map((m) => m.split("#")[0]))];
    const palette = [
      "#338fe8",
      "#e16a32",
      "#08ae93",
      "#977cdb",
      "#d55591",
      "#67af61",
    ];
    const modelId = (m) => m.split("#")[0];
    const color = (m) => palette[families.indexOf(modelId(m)) % palette.length];
    const label = (m) =>
      name(m)
        .replace("Nemotron 3.5 ", "")
        .replace("Nemotron 3 ", "")
        .replace("Reversion", "Rev.")
        .replace("Defensive", "Def.");
    let family = "",
      market = "";
    function tabs(container, items, onChange) {
      for (const [value, title, tone] of items) {
        const b = document.createElement("button");
        b.className = "fam";
        b.type = "button";
        b.setAttribute("aria-pressed", String(!value));
        b.innerHTML =
          (tone ? '<i style="background:' + tone + '"></i>' : "") + esc(title);
        b.onclick = () => {
          for (const c of container.children)
            c.setAttribute("aria-pressed", String(c === b));
          onChange(value);
        };
        container.append(b);
      }
    }
    const base = runs.filter((r) => r.model === "Buy & hold");
    const returns = (r) =>
      r.events.map(
        (e, i) =>
          e.state.equity / (i ? r.events[i - 1].state.equity : 10000) - 1,
      );
    function frequencies(m) {
      const rs = runs.filter((r) => r.model === m);
      let up = 0,
        beat = 0,
        n = 0;
      for (const r of rs) {
        const ref = returns(base.find((b) => b.scenario === r.scenario));
        returns(r).forEach((v, i) => {
          up += v > 1e-12;
          beat += v - ref[i] > 1e-12;
          n++;
        });
      }
      const rate = up / n,
        z = 1.96,
        den = 1 + (z * z) / n;
      const center = (rate + (z * z) / (2 * n)) / den;
      const half =
        (z * Math.sqrt((rate * (1 - rate)) / n + (z * z) / (4 * n * n))) / den;
      return {
        m,
        rate,
        n,
        beat: beat / n,
        ci: [Math.max(0, center - half), Math.min(1, center + half)],
      };
    }
    const daily = models
      .map(frequencies)
      .sort((a, b) => b.rate - a.rate || b.beat - a.beat);
    function legend(lab, narrow, left, right, pair) {
      const x = narrow ? 3 : lab,
        y = 12,
        x2 = narrow ? 3 : x + 215,
        y2 = narrow ? 32 : y;
      return (
        (pair
          ? '<circle cx="' +
            (x + 5) +
            '" cy="' +
            y +
            '" r="4" stroke="#aaa" fill="#161616"/>'
          : '<path d="M' + x + " " + y + 'h15" stroke="#ddd"/>') +
        text(x + 19, y + 4, left, { cls: "legend-text" }) +
        '<circle cx="' +
        (x2 + 5) +
        '" cy="' +
        y2 +
        '" r="4" stroke="' +
        (pair ? "#79a8ff" : "#eee") +
        '" fill="' +
        (pair ? "#79a8ff" : "#161616") +
        '"/>' +
        text(x2 + 16, y2 + 4, right, { cls: "legend-text" })
      );
    }
    function scale(plot, count) {
      const W = Math.max(287, plot.clientWidth),
        narrow = W < 600,
        lab = narrow ? 112 : 245,
        rh = narrow ? 31 : 26,
        top = narrow ? 55 : 37,
        H = top + rh * count + 32;
      const pw = W - lab - (narrow ? 48 : 68);
      return { W, narrow, lab, rh, top, H, pw };
    }
    function axis(x, top, H, ticks) {
      return ticks
        .map(
          (t) =>
            '<line x1="' +
            x(t) +
            '" x2="' +
            x(t) +
            '" y1="' +
            (top - 7) +
            '" y2="' +
            (H - 26) +
            '" stroke="#303030"/>' +
            text(x(t), H - 7, Math.round(t * 100) + "%", {
              anchor: "middle",
              cls: "tk",
            }),
        )
        .join("");
    }
    function bars() {
      const plot = el("bars"),
        rows = daily.filter((r) => !family || modelId(r.m) === family);
      const { W, narrow, lab, rh, top, H, pw } = scale(plot, rows.length);
      const x = (v) => lab + v * pw;
      let s =
        legend(
          lab,
          narrow,
          "Positive days, 95% interval",
          "Days ahead of buy-and-hold",
          false,
        ) + axis(x, top, H, [0, 0.25, 0.5, 0.75, 1]);
      const table = el("ranking");
      table.replaceChildren();
      rows.forEach((r, i) => {
        const cy = top + i * rh + rh / 2;
        const ci = pct(100 * r.ci[0]) + " – " + pct(100 * r.ci[1]);
        const tip = esc(
          "<b>" +
            esc(name(r.m)) +
            "</b><br>Positive " +
            pct(r.rate * 100) +
            "<br>Interval " +
            ci +
            "<br>Ahead " +
            pct(r.beat * 100),
        );
        s +=
          '<g data-tip="' +
          tip +
          '">' +
          text(lab - 10, cy + 4, narrow ? label(r.m) : name(r.m), {
            anchor: "end",
          });
        s +=
          '<rect x="' +
          lab +
          '" y="' +
          (cy - 6) +
          '" width="' +
          r.rate * pw +
          '" height="12" rx="2" fill="' +
          color(r.m) +
          '"/>';
        s +=
          '<line x1="' +
          x(r.ci[0]) +
          '" x2="' +
          x(r.ci[1]) +
          '" y1="' +
          cy +
          '" y2="' +
          cy +
          '" stroke="#eee" stroke-width="1.2" opacity=".78"/>';
        s +=
          '<circle cx="' +
          x(r.beat) +
          '" cy="' +
          cy +
          '" r="3.8" fill="#161616" stroke="#eee" stroke-width="1.5"/>';
        s +=
          text(W - 1, cy + 4, (r.rate * 100).toFixed(1), {
            anchor: "end",
            cls: "vl",
          }) + "</g>";
        const tr = table.insertRow();
        for (const v of [
          name(r.m),
          pct(100 * r.rate),
          ci,
          pct(100 * r.beat),
          r.n,
        ])
          tr.insertCell().textContent = v;
      });
      plot.innerHTML = svg(
        W,
        H,
        s,
        "Profitable days and daily outperformance by agent",
      );
      wireTips(plot);
    }
    function pairs() {
      const plot = el("ranges");
      const group = runs.filter((r) => !market || r.scenario === market);
      const baseline = avg(
        group.filter((r) => r.model === "Buy & hold"),
        "net",
      );
      const rows = models
        .map((m) => {
          const rs = group.filter((r) => r.model === m);
          const net = avg(rs, "net");
          return { m, net, delta: net - baseline, rs };
        })
        .sort((a, b) => b.delta - a.delta);
      const { W, narrow, lab, rh, top, H, pw } = scale(plot, rows.length);
      const all = [baseline, ...rows.map((r) => r.net)];
      const min = Math.min(...all),
        max = Math.max(...all);
      const tick =
        [0.5, 1, 2, 5, 10, 15, 20, 25, 50, 100].find(
          (t) => t >= (max - min) / (narrow ? 3 : 5),
        ) || 100;
      const low = Math.floor(min / tick) * tick - tick * 0.5,
        high = Math.ceil(max / tick) * tick + tick * 0.5;
      const x = (v) => lab + (pw * (v - low)) / (high - low);
      let s = legend(lab, narrow, "Buy-and-hold", "Agent return", true);
      const ticks = [];
      for (let t = low + tick * 0.5; t < high; t += tick) ticks.push(t);
      for (const t of ticks)
        s +=
          '<path d="M' +
          x(t) +
          " " +
          (top - 5) +
          "V" +
          (H - 25) +
          '" stroke="#303030"/>' +
          text(x(t), H - 6, t + "%", { anchor: "middle", cls: "tk" });
      rows.forEach(({ m, net, delta }, i) => {
        const cy = top + i * rh + rh / 2,
          deltaLabel = signed(delta);
        const tip = esc(
          "<b>" +
            esc(name(m)) +
            "</b><br>Buy-and-hold " +
            pct(baseline, 2) +
            "<br>Agent " +
            pct(net, 2) +
            "<br>Gap " +
            deltaLabel +
            " pp",
        );
        s +=
          '<g role="button" tabindex="0" data-row="' +
          i +
          '" aria-label="' +
          esc(name(m)) +
          " " +
          deltaLabel +
          ' percentage points, replay" data-tip="' +
          tip +
          '">';
        s +=
          '<rect x="1" y="' +
          (cy - rh / 2) +
          '" width="' +
          (W - 2) +
          '" height="' +
          rh +
          '" fill="transparent"/>';
        s += text(lab - 10, cy + 4, narrow ? label(m) : name(m), {
          anchor: "end",
        });
        s +=
          '<line x1="' +
          x(baseline) +
          '" x2="' +
          x(net) +
          '" y1="' +
          cy +
          '" y2="' +
          cy +
          '" stroke="' +
          (delta > 0 ? "#82a8de" : "#999") +
          '" stroke-width="1.6"/>';
        s +=
          '<circle cx="' +
          x(baseline) +
          '" cy="' +
          cy +
          '" r="4.3" fill="#161616" stroke="#aaa" stroke-width="1.5"/>';
        s +=
          '<circle cx="' + x(net) + '" cy="' + cy + '" r="4" fill="#79a8ff"/>';
        s +=
          text(W - 1, cy + 4, deltaLabel, { anchor: "end", cls: "vl" }) +
          "</g>";
      });
      plot.innerHTML = svg(
        W,
        H,
        s,
        "Agent return compared to buy-and-hold, gap in percentage points",
      );
      wireTips(plot);
      for (const g of plot.querySelectorAll("[data-row]")) {
        const open = () => inspect(rows[Number(g.dataset.row)].rs[0]);
        g.onclick = open;
        g.onkeydown = (e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            open();
          }
        };
      }
      data(
        4,
        [
          "Agent",
          "Buy-and-hold",
          "Agent return",
          "Gap (pp)",
          "Drawdown",
          "Trades",
          "Blocked",
        ],
        rows.map((r) => [
          name(r.m),
          pct(baseline, 2),
          pct(r.net, 2),
          signed(r.delta),
          pct(avg(r.rs, "drawdown"), 2),
          r.rs.reduce((s, x) => s + x.trades, 0),
          r.rs.reduce((s, x) => s + x.blocks, 0),
        ]),
      );
    }
    tabs(
      el("families"),
      [["", "All"], ...families.map((m) => [m, name(m), color(m)])],
      (v) => {
        family = v;
        bars();
      },
    );
    tabs(
      el("markets"),
      [["", "All markets"], ...markets.map((k) => [k, k])],
      (v) => {
        market = v;
        pairs();
      },
    );
    const redraw = () => {
      matrix(el("matrix"));
      bars();
      pairs();
    };
    const resize = new ResizeObserver(redraw);
    resize.observe(el("matrix"));
    resize.observe(el("bars"));
    resize.observe(el("ranges"));
    redraw();
    let previous;
    return {
      ledger(r) {
        if (previous === r) return;
        previous = r;
        data(
          1,
          ["Day", "SOL close", "Order", "Size", "Outcome", "Fee", "Equity"],
          r.events.map(({ state: s, decision: a }, i) => [
            i + 1,
            sc(s.close),
            a.action,
            pct(a.percent, 0),
            s.blocked || (s.qty ? sc(s.qty) + " SOL" : "Hold"),
            sc(s.fee),
            sc(s.equity),
          ]),
        );
      },
    };
  };
})();
