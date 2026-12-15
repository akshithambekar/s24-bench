// Adapted from Henrik66/verity, site/public/bench (Apache-2.0). Modified for s24 Bench trading data, December 2026. See Apache-2.0.txt.
(() => {
  const COLORS = {
    accent: "#79a8ff",
    accentSoft: "rgba(121,168,255,.28)",
    grey: "#8d8d8d",
    greyDark: "#4a4a4a",
    line: "#2c2c2c",
    axis: "#5a5a5a",
    text: "#f2f2f2",
    muted: "#8b8b8b",
  };
  const esc = (s) =>
    String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  const usd = (n) =>
    n == null ? "n/a" : "$" + Math.round(n).toLocaleString("en-US");
  const pct = (n, d = 1) => (n == null ? "n/a" : (+n).toFixed(d) + "%");
  const sc = (n) => (n == null ? "n/a" : (+n).toFixed(2));
  const signed = (n) =>
    (n > 0 ? "+" : n < 0 ? "−" : "") + Math.abs(n).toFixed(2);
  const minus = (s) => String(s).replace(/^-/, "−");
  const armName = (a) =>
    a === "O" ? "outcome only" : a === "R" ? "outcome + buyer reason" : a;

  const svg = (w, h, body, label) =>
    `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${esc(label)}" class="fsvg">${body}</svg>`;
  const text = (x, y, s, o = {}) =>
    `<text x="${x}" y="${y}"${o.anchor ? ` text-anchor="${o.anchor}"` : ""} class="${o.cls || "t"}"${o.fill ? ` fill="${o.fill}"` : ""}${o.size ? ` font-size="${o.size}"` : ""}${o.weight ? ` font-weight="${o.weight}"` : ""}>${esc(s)}</text>`;
  const fitLabel = (s, px, size) => {
    const max = Math.floor(px / (size * 0.56));
    return s.length > max ? s.slice(0, Math.max(3, max - 1)) + "…" : s;
  };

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
      tip.style.top = b.top - r.top + "px";
    };
    plot.onpointermove = show;
    plot.onpointerdown = show;
    plot.onpointerleave = () => tip.classList.remove("on");
  };

  window.tradingFigures = (runs, models, name, select) => {
    const markets = ["Rising", "Falling", "Sideways"];
    const avg = (rs, k) => rs.reduce((a, r) => a + r[k], 0) / rs.length;
    const short = (m) =>
      name(m).replace("Nemotron 3.5 ", "").replace("Nemotron 3 ", "");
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
    data(
      2,
      ["Strategy", ...markets, "Mean"],
      d.rows.map((r) => [
        r.model,
        ...[...markets, "net"].map((k) => pct(r[k], 2)),
      ]),
    );
    data(
      4,
      [
        "Strategy",
        "Market",
        "Trial",
        "Return",
        "Drawdown",
        "Trades",
        "Blocked",
      ],
      runs.map((r) => [
        name(r.model),
        r.scenario,
        r.rep,
        pct(r.net, 2),
        pct(r.drawdown, 2),
        r.trades,
        r.blocks,
      ]),
    );
    function matrix(plot) {
      const W = plot.clientWidth,
        narrow = W < 560;
      const cols = [
        ["Rising", narrow ? "Up" : "Rising", "grey"],
        ["Falling", narrow ? "Down" : "Falling", "grey"],
        ["Sideways", narrow ? "Flat" : "Sideways", "grey"],
        ["net", "Mean", "accent"],
      ];
      const lab = narrow ? 68 : 200,
        top = 30,
        rh = 40,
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
    let market = "";
    function draw(plot) {
      const W = plot.clientWidth,
        narrow = W < 560,
        rows = stats(market);
      const lab = narrow ? 76 : 200,
        padR = narrow ? 50 : 72,
        top = 20,
        rh = 42,
        H = top + rows.length * rh + 32;
      const low =
        Math.floor(
          Math.min(0, ...rows.map((r) => Math.min(r.net, -r.dd))) / 5,
        ) * 5;
      const high = Math.ceil(Math.max(0, ...rows.map((r) => r.net)) / 5) * 5;
      const x = (v) => lab + ((v - low) / (high - low || 1)) * (W - lab - padR);
      let s = "";
      const stride = narrow ? 3 : 7;
      const step =
        [1, 2, 5, 10, 20, 25, 50].find((v) => (high - low) / v <= stride) || 50;
      for (let v = Math.ceil(low / step) * step; v <= high; v += step) {
        s +=
          '<line x1="' +
          x(v) +
          '" x2="' +
          x(v) +
          '" y1="6" y2="' +
          (H - 28) +
          '" stroke="' +
          (v === 0 ? COLORS.grey : COLORS.line) +
          '"/>' +
          text(x(v), H - 8, v + "%", { anchor: "middle", cls: "tk" });
      }
      rows.forEach((r, i) => {
        const cy = top + i * rh + rh / 2;
        const tip = esc(
          "<b>" +
            esc(r.model) +
            "</b><br>Return " +
            pct(r.net, 2) +
            "<br>Drawdown " +
            pct(r.dd, 2),
        );
        s +=
          '<g data-tip="' +
          tip +
          '">' +
          text(lab - 10, cy + 4, narrow ? r.label : r.model, { anchor: "end" });
        s +=
          '<rect x="' +
          Math.min(x(r.net), x(0)) +
          '" y="' +
          (cy - 8) +
          '" width="' +
          Math.abs(x(r.net) - x(0)) +
          '" height="16" rx="2" fill="' +
          (r.label === "Buy & hold" ? COLORS.grey : COLORS.accent) +
          '"/>';
        s +=
          '<circle cx="' +
          x(-r.dd) +
          '" cy="' +
          cy +
          '" r="4.2" fill="#161616" stroke="' +
          COLORS.text +
          '" stroke-width="1.5"/>';
        s +=
          text(W - 1, cy + 4, pct(r.net, narrow ? 1 : 2), {
            anchor: "end",
            cls: "vl",
          }) + "</g>";
      });
      plot.innerHTML = svg(
        W,
        H,
        s,
        "Mean return and maximum drawdown by strategy",
      );
      wireTips(plot);
    }
    const resize = new ResizeObserver(() => {
      matrix(el("matrix"));
      draw(el("bars"));
    });
    resize.observe(el("matrix"));
    resize.observe(el("bars"));
    let previous;
    return {
      update(value) {
        market = markets.includes(value) ? value : "";
        draw(el("bars"));
      },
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
