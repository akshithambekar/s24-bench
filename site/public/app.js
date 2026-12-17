const $ = (s) => document.querySelector(s);
const money = (x) =>
  x.toLocaleString("en-US", {
    maximumFractionDigits: 2,
    minimumFractionDigits: 2,
  });
const pct = (x) => (x > 0 ? "+" : "") + x.toFixed(2) + "%";
const date = (t) => new Date(t * 1000).toISOString().slice(0, 10);
const modelName = (m) =>
  ({
    "nvidia/nemotron-3-ultra-550b-a55b:free": "Nemotron 3 Ultra",
    "nvidia/nemotron-3.5-lightning:free": "Nemotron 3.5 Lightning",
    "nvidia/nemotron-3.5-super-vl:free": "Nemotron 3.5 Super VL",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free": "Nemotron 3 Nano",
    "scaledown/toolcall:free": "ScaleDown",
  })[m] || m;
const name = (m) => {
  const [base, strategy] = m.split("#");
  return modelName(base) + (strategy ? " · " + strategy : "");
};

const id = (r) => [r.scenario, r.model, r.rep].join("/");
const portfolioColor = "#79a8ff",
  marketColor = "#bdbdbd";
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
  const bases = [...new Set(models.map((m) => m.split("#")[0]))];
  const scenarios = ["Rising", "Falling", "Sideways"];
  const avg = (a, k = "net") => a.reduce((sum, x) => sum + x[k], 0) / a.length;
  const base = runs.filter((r) => r.model === "Buy & hold");
  const byMarket = (m, k) =>
    avg(ai.filter((r) => r.model === m && r.scenario === k));
  const leaders = models
    .map((m) => ({ m, net: avg(ai.filter((r) => r.model === m)) }))
    .sort((a, b) => b.net - a.net);
  const best = leaders[0];
  const mandates = [
    ...new Set(models.map((m) => m.split("#")[1]).filter(Boolean)),
  ];
  $("#overview").textContent =
    "We tested " +
    models.length +
    " trading agents across three 21-day SOL/USDC markets. " +
    (mandates.length
      ? "Each agent pairs one of " +
        bases.length +
        " free models with a strategy prompt. "
      : "") +
    "The study covers " +
    ai.length +
    " simulated runs and " +
    ai.reduce((n, r) => n + r.events.length, 0) +
    " decisions. Buy-and-hold starts with the same 10,000 USDC.";
  $("#finding").textContent =
    name(best.m) +
    " led the agents with a mean net return of " +
    pct(best.net) +
    ". Buy-and-hold averaged " +
    pct(avg(base)) +
    ". These averages give each market equal weight.";
  $("#models").textContent =
    "Free model routes: " +
    bases.join(", ") +
    ". " +
    (mandates.length
      ? "Strategy prompts: " +
        mandates.join(", ") +
        ". We ran each pairing once per market."
      : "Each model ran three times per market.");
  const winner = (k) =>
    models.slice().sort((a, b) => byMarket(b, k) - byMarket(a, k))[0];
  $("#outcomes").textContent = scenarios
    .map(
      (k) =>
        name(winner(k)) +
        " had the highest agent return in the " +
        k.toLowerCase() +
        " market (" +
        pct(byMarket(winner(k), k)) +
        ").",
    )
    .join(" ");
  $("#contrast").textContent =
    leaders.filter((x) => x.net > avg(base)).length +
    " of " +
    models.length +
    " agents beat buy-and-hold on mean net return after costs.";
  $("#summary").textContent = "";
  let timer, url;
  const select = $("#runs"),
    slider = $("input");
  const first =
    ai.find((r) => r.scenario === "Falling" && r.model === best.m) ||
    ai[0] ||
    runs[0];
  for (const r of [...ai, ...runs.filter((r) => r.model === "Buy & hold")]) {
    select.add(
      new Option(
        name(r.model) +
          " · " +
          r.scenario +
          (mandates.length ? "" : " · " + r.rep),
        id(r),
      ),
    );
  }
  select.value = new URLSearchParams(location.search).get("run") || id(first);
  if (!select.value) select.value = id(first);
  slider.value = new URLSearchParams(location.search).get("day") || 21;
  const plots = window.tradingFigures(runs, models, name, inspect);
  const csv = [
    "agent,market,trial,net_return_pct,max_drawdown_pct,trades,blocked,block_pct,tokens,seconds",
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
        ' H775" stroke="#363636"/><text x="783" y="' +
        (y + 5) +
        '" fill="#aaa" font-size="16">' +
        (hi - ((hi - lo) * i) / 4).toFixed(1) +
        "%</text>";
    }
    for (const [values, color] of [
      [b, marketColor],
      [a, portfolioColor],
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
          (state.qty > 0 ? "#79a8ff" : "#eeeeee") +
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
    $("#trials").hidden = peers.length < 2;
    $("#trials").replaceChildren();
    for (const trial of peers.length > 1 ? peers : []) {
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
    plots.ledger(r);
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
      "/v1.html?run=" +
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
