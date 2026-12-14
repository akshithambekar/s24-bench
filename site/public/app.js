const $ = (s) => document.querySelector(s);
const money = (x) =>
  x.toLocaleString("en-US", {
    maximumFractionDigits: 2,
    minimumFractionDigits: 2,
  });
const pct = (x) => (x > 0 ? "+" : "") + x.toFixed(2) + "%";
const date = (t) => new Date(t * 1000).toISOString().slice(0, 10);
const name = (m) =>
  ({
    "nvidia/nemotron-3-ultra-550b-a55b:free": "Nemotron 3 Ultra",
    "nvidia/nemotron-3.5-lightning:free": "Nemotron 3.5 Lightning",
    "nvidia/nemotron-3.5-super-vl:free": "Nemotron 3.5 Super VL",
  })[m] || m;
const id = (r) => [r.scenario, r.model, r.rep].join("/");
const gold = "#ffd666",
  blue = "#8faeff";
function line(
  values,
  color,
  width,
  height,
  lo = Math.min(...values),
  hi = Math.max(...values),
  count = values.length,
) {
  const points = values.map((v, i) =>
    [
      (i * width) / (count - 1),
      5 + ((height - 10) * (hi - v)) / (hi - lo || 1),
    ].join(","),
  );
  return (
    '<polyline points="' +
    points.join(" ") +
    '" fill="none" stroke="' +
    color +
    '" stroke-width="2" stroke-linejoin="round"/>'
  );
}
async function load() {
  const { models, runs } = await fetch("/results.json").then((r) => r.json());
  const { windows } = await fetch("/v1.json").then((r) => r.json());
  const ai = runs.filter((r) => r.model !== "Buy & hold");
  const pilot = ai.length !== 27;
  $("#status").textContent =
    "SOL / USDC   ·   " +
    (pilot ? "PILOT" : "V1") +
    "   ·   HISTORICAL SIMULATION";
  $("#models").textContent =
    "Free OpenRouter routes in this study — " +
    models.join(", ") +
    ". All are NVIDIA models.";
  let by = "net",
    direction = -1,
    timer,
    url;
  const select = $("#runs"),
    slider = $("input"),
    filter = $("#filter");
  const first = ai[0] || runs[0];
  for (const r of [...ai, ...runs.filter((r) => r.model === "Buy & hold")]) {
    select.add(
      new Option(name(r.model) + " · " + r.scenario + " · " + r.rep, id(r)),
    );
  }
  select.value = new URLSearchParams(location.search).get("run") || id(first);
  if (!select.value) select.value = id(first);
  slider.value = new URLSearchParams(location.search).get("day") || 21;
  for (const [label, w] of Object.entries(windows)) {
    const values = w.slice(7).map((b) => b[4]);
    values.unshift(w[7][1]);
    const change = 100 * (values.at(-1) / values[0] - 1);
    const color =
      label === "Rising" ? "#70dfbb" : label === "Falling" ? "#ff9488" : gold;
    const button = document.createElement("button");
    button.innerHTML =
      "<small>" +
      label +
      ' · SOL</small><strong style="color:' +
      color +
      '">' +
      pct(change) +
      '</strong><small class="dates">' +
      date(w[7][0]) +
      " — " +
      date(w.at(-1)[0]) +
      '</small><svg viewBox="0 0 260 60">' +
      line(values, color, 260, 60) +
      "</svg>";
    button.onclick = () => {
      filter.value = label;
      filter.onchange();
    };
    button.dataset.label = label;
    $("#markets").append(button);
  }
  const csv = [
    "model,market,trial,net_return_pct,max_drawdown_pct,trades,blocked,block_pct,tokens,seconds",
    ...runs.map((r) =>
      [
        r.model,
        r.scenario,
        r.rep,
        r.net,
        r.drawdown,
        r.trades,
        r.blocks,
        r.trades + r.blocks ? (100 * r.blocks) / (r.trades + r.blocks) : "",
        r.events.reduce((n, e) => n + (e.tokens || 0), 0),
        r.events.reduce((n, e) => n + (e.latency || 0), 0),
      ].join(","),
    ),
  ];
  $("#csv").href = URL.createObjectURL(
    new Blob([csv.join("\r\n")], { type: "text/csv" }),
  );
  function inspect(r) {
    select.value = id(r);
    select.onchange();
    location.hash = "replay";
    $("#replay").scrollIntoView();
  }
  function ranges() {
    $("#ranges").replaceChildren();
    for (const scenario of Object.keys(windows)) {
      if (filter.selectedIndex && filter.value !== scenario) continue;
      const card = document.createElement("div");
      const title = document.createElement("strong");
      title.textContent = scenario;
      card.append(title);
      const group = runs.filter((r) => r.scenario === scenario);
      const values = group.map((r) => r.net);
      const min = Math.floor(Math.min(...values, 0) / 5) * 5;
      const max = Math.ceil(Math.max(...values, 0) / 5) * 5;
      const x = (n) => 5 + (90 * (n - min)) / (max - min || 1);
      for (const model of [...models, "Buy & hold"]) {
        const trials = group.filter((r) => r.model === model);
        if (!trials.length) continue;
        const label = document.createElement("small");
        label.textContent = name(model);
        const track = document.createElement("div");
        track.className = "track";
        track.style.setProperty("--zero", x(0) + "%");
        const line = document.createElement("span");
        const positions = trials.map((r) => x(r.net));
        line.style.left = Math.min(...positions) + "%";
        line.style.width =
          Math.max(...positions) - Math.min(...positions) + "%";
        track.append(line);
        for (const r of trials) {
          const dot = document.createElement("button");
          dot.title =
            name(model) +
            " · " +
            scenario +
            " · Trial " +
            r.rep +
            " · " +
            pct(r.net);
          dot.setAttribute("aria-label", dot.title);
          dot.style.left = x(r.net) + "%";
          dot.style.top =
            50 + (trials.length === 1 ? 0 : (r.rep - 2) * 25) + "%";
          dot.style.background = r.net >= 0 ? "#70dfbb" : "#ff9488";
          dot.onclick = () => inspect(r);
          track.append(dot);
        }
        card.append(label, track);
      }
      const axis = document.createElement("small");
      axis.className = "row";
      axis.innerHTML = "<span>" + min + "%</span><span>" + max + "%</span>";
      card.append(axis);
      $("#ranges").append(card);
    }
  }
  function table() {
    ranges();
    document
      .querySelectorAll("#markets button")
      .forEach((b) =>
        b.classList.toggle("selected", b.dataset.label === filter.value),
      );
    const subset = runs.filter(
      (r) => !filter.selectedIndex || r.scenario === filter.value,
    );
    const rows = [...new Set(subset.map((r) => r.model))].map((m) => {
      const group = subset.filter((r) => r.model === m);
      const sum = (k) => group.reduce((a, r) => a + r[k], 0);
      return {
        m,
        group,
        net: sum("net") / group.length,
        drawdown: sum("drawdown") / group.length,
        trades: sum("trades"),
        blocks: sum("blocks"),
      };
    });
    $("#summary").textContent = pilot
      ? "Pilot · " +
        ai.length +
        " of 27 AI runs verified. Coverage varies by model. Compare within a market until the study is complete."
      : "27 AI runs across three markets. Each model ran three times per market.";
    $("tbody").replaceChildren();
    for (const r of rows.sort((a, b) => direction * (a[by] - b[by]))) {
      const tr = $("tbody").insertRow(),
        b = document.createElement("button");
      b.textContent = name(r.m) + " ↗";
      b.onclick = () => inspect(r.group[0]);
      tr.insertCell().append(b);
      for (const v of [
        pct(r.net),
        r.drawdown.toFixed(2) + "%",
        r.trades,
        r.blocks + r.trades
          ? ((100 * r.blocks) / (r.blocks + r.trades)).toFixed(1) + "%"
          : "—",
        r.group.length,
      ])
        tr.insertCell().textContent = v;
    }
  }
  filter.onchange = () => {
    table();
    const r = [...ai, ...runs].find(
      (r) => !filter.selectedIndex || r.scenario === filter.value,
    );
    select.value = id(r);
    select.onchange();
  };
  document.querySelectorAll("[data-by]").forEach(
    (b) =>
      (b.onclick = () => {
        direction = by === b.dataset.by ? -direction : -1;
        by = b.dataset.by;
        table();
      }),
  );
  function render() {
    const r = runs.find((r) => id(r) === select.value),
      n = Number(slider.value),
      e = r.events[n - 1],
      s = e.state,
      d = e.decision;
    const start = windows[r.scenario][7][1];
    const a = [0, ...r.events.map((x) => x.state.equity / 100 - 100)],
      b = [0, ...r.events.map((x) => 100 * (x.state.close / start - 1))];
    const lo = Math.min(...a, ...b),
      hi = Math.max(...a, ...b);
    let plot = "";
    for (let i = 0; i <= 4; i++) {
      const y = 10 + 50 * i;
      plot +=
        '<path d="M0 ' +
        y +
        ' H775" stroke="#33415c"/><text x="783" y="' +
        (y + 5) +
        '" fill="#bcc7df" font-size="16">' +
        (hi - ((hi - lo) * i) / 4).toFixed(1) +
        "%</text>";
    }
    for (const [values, color] of [
      [b, blue],
      [a, gold],
    ])
      plot +=
        '<g transform="translate(0 5)">' +
        line(values.slice(0, n + 1), color, 775, 210, lo, hi, 22) +
        "</g>";
    r.events.slice(0, n).forEach(({ state }, i) => {
      if (state.qty)
        plot +=
          '<circle cx="' +
          (775 * (i + 1)) / 21 +
          '" cy="' +
          (10 + (200 * (hi - a[i + 1])) / (hi - lo || 1)) +
          '" r="5" fill="' +
          (state.qty > 0 ? "#70dfbb" : "#ff9488") +
          '"><title>' +
          (state.qty > 0 ? "Buy" : "Sell") +
          " · " +
          date(state.time) +
          "</title></circle>";
    });
    $("#chart").innerHTML = plot;
    $("#day").textContent =
      date(s.time) + " UTC · Day " + n + " / 21 · SOL $" + money(s.close);
    $("#equity").textContent = money(s.equity) + " USDC   " + pct(a[n]);
    $("#decision").replaceChildren();
    for (const [tag, value] of [
      [
        "strong",
        d.action.toUpperCase() +
          " " +
          (d.percent ? d.percent + "%" : "") +
          " · " +
          (s.blocked ||
            (s.qty
              ? Math.abs(s.qty).toFixed(4) + " SOL at $" + money(s.fill)
              : "No fill")),
      ],
      ["p", d.reason],
      [
        "small",
        money(s.cash) +
          " USDC available · " +
          s.sol.toFixed(4) +
          " SOL · " +
          money(s.fee) +
          " USDC fee",
      ],
    ]) {
      const el = document.createElement(tag);
      el.textContent = value;
      $("#decision").append(el);
    }
    $("#inputDetails").hidden = !e.observation;
    if (e.observation) {
      $("#wallet").textContent =
        money(e.observation.cash) +
        " USDC · " +
        e.observation.sol.toFixed(4) +
        " SOL before the decision";
      $("#candles").replaceChildren();
      for (const [index, bar] of e.observation.bars.entries()) {
        const row = $("#candles").insertRow();
        row.insertCell().textContent = "T−" + (7 - index);
        for (const value of bar) row.insertCell().textContent = money(value);
      }
    }
    const peers = runs.filter(
      (x) => x.scenario === r.scenario && x.model === r.model,
    );
    $("#trials").replaceChildren();
    for (const trial of peers) {
      const btn = document.createElement("button");
      btn.textContent = "Trial " + trial.rep + "   " + pct(trial.net);
      btn.setAttribute("aria-pressed", trial === r);
      btn.onclick = () => {
        select.value = id(trial);
        select.onchange();
      };
      $("#trials").append(btn);
    }
    $("#compute").textContent =
      r.model === "Buy & hold"
        ? "Deterministic strategy"
        : r.events.reduce((a, x) => a + x.tokens, 0).toLocaleString("en-US") +
          " tokens · " +
          r.events.reduce((a, x) => a + x.latency, 0).toFixed(1) +
          " s total request time · $0 verified response cost";
    const base = runs.find(
      (x) => x.scenario === r.scenario && x.model === "Buy & hold",
    );
    $("#stats").textContent =
      "Full run · " +
      pct(r.net) +
      " net · " +
      r.drawdown.toFixed(2) +
      "% maximum drawdown · " +
      (r.net - base.net).toFixed(2) +
      " percentage points vs. buy & hold · " +
      r.trades +
      " trades · " +
      r.blocks +
      " blocked";
    $("#link").textContent = "Copy link";
  }
  function stop() {
    clearInterval(timer);
    timer = null;
    $("#play").textContent = "▶ Play";
  }
  select.onchange = () => {
    stop();
    slider.value = 21;
    download();
    render();
  };
  function download() {
    if (url) URL.revokeObjectURL(url);
    const r = runs.find((r) => id(r) === select.value);
    url = URL.createObjectURL(
      new Blob([JSON.stringify(r, null, 2)], { type: "application/json" }),
    );
    $("#download").href = url;
    $("#download").download =
      name(r.model) + "-" + r.scenario + "-" + r.rep + ".json";
  }
  $("#chart").onclick = (event) => {
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(
      $("#chart").getScreenCTM().inverse(),
    );
    slider.value = Math.round((point.x * 21) / 775);
    slider.oninput();
  };
  slider.oninput = () => {
    stop();
    render();
  };
  $("#play").onclick = () => {
    if (timer) return stop();
    if (+slider.value === 21) slider.value = 1;
    render();
    $("#play").textContent = "Ⅱ Pause";
    timer = setInterval(() => {
      slider.stepUp();
      render();
      if (+slider.value === 21) stop();
    }, 850);
  };
  $("#link").onclick = async () => {
    const link =
      location.origin +
      "/?run=" +
      encodeURIComponent(select.value) +
      "&day=" +
      slider.value +
      "#replay";
    history.replaceState(null, "", link);
    try {
      await navigator.clipboard.writeText(link);
      $("#link").textContent = "Copied";
    } catch {
      $("#link").textContent = "URL updated";
    }
  };
  table();
  download();
  render();
  const target = location.hash.slice(1) || location.pathname.split("/")[1];
  if (target === "leaderboard") $("#results").scrollIntoView();
  else if (target === "methodology") $("#method").scrollIntoView();
  else if (target) document.getElementById(target)?.scrollIntoView();
}
load().catch((e) => {
  $("#summary").textContent = "Unable to load the study. Reload to try again.";
  console.error(e);
});
