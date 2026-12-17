/* Calendar-window report. All inputs and decisions are recorded simulations. */
(() => {
  const $ = (id) => document.getElementById(id);
  const query = new URLSearchParams(location.search);
  const incoming = query.get("run");
  if (incoming && /^(Rising|Falling|Flat|Sideways)\//i.test(incoming)) {
    location.replace("/v1.html" + location.search + location.hash);
    return;
  }
  const dollars = (n) => Number(n).toFixed(2);
  const pct = (n) => (n > 0 ? "+" : "") + dollars(100 * n) + "%";
  const percent = (n) => dollars(100 * n) + "%";
  const day = (time) => new Date(time * 1000).toISOString().slice(0, 10);
  const slider = document.querySelector("input[type=range]");
  const state = (entry) => entry.fill_result;
  const months = {"2026-05":"May","2026-06":"June","2026-07":"July"};
  const names = {
    "gemma4:e2b-it-qat":"Gemma 4 E2B QAT",
    "granite4.2:8b":"Granite 4.2 8B",
    "lfm2.5:8b":"Liquid LFM 2.5 8B",
    "nemotron-3.5-bolt:e2b-q4_K_M":"Nemotron 3.5 Bolt E2B",
    "qwen3.5:4b":"Qwen 3.5 4B",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free":"Nemotron 3 Nano Omni",
    "nvidia/nemotron-3-ultra-550b-a55b:free":"Nemotron 3 Ultra",
    "nvidia/nemotron-3.5-lightning:free":"Nemotron 3.5 Lightning",
    "nvidia/nemotron-3.5-super-vl:free":"Nemotron 3.5 Super VL",
    "scaledown/toolcall:free":"ScaleDown ToolCall",
    "rule":"Seven-close rule",
  };
  const name = (id) => names[id] || id;
  function heading(row, text) {
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = text;
    row.append(th);
    return th;
  }
  const valid = (r, baseline) =>
    r?.ledger?.length === 21 &&
    [r.net_return, r.max_drawdown, ...(baseline ? [] : [r.clipped, r.blocked])].every(Number.isFinite) &&
    r.ledger.every((e) => e.decision && e.observation?.bars?.length === 7 &&
      Number.isFinite(state(e)?.equity) && Number.isFinite(state(e)?.close) && Number.isFinite(state(e)?.time));
  fetch("/calendar-v2.json").then((response) => {
    if (!response.ok) throw new Error("No study data");
    return response.json();
  }).then((study) => {
    const runs = study.runs || {}, rows = study.rows || [], windows = Object.keys(study.windows || {}).sort();
    const modelRows = rows.filter(row => row.cohort !== "Baseline");
    const baselineRows = rows.filter(row => row.cohort === "Baseline");
    const baseline = rows.find(row => row.model === "Buy and hold");
    const cash = rows.find(row => row.model === "All cash");
    const expected = windows.flatMap(month => [
      ...modelRows.flatMap(r => [1,2,3].map(t => [r.model+"/"+month+"/trial-"+t,r.model,month,t,r.cohort])),
      ...baselineRows.map(r => {
        const id = r.model === "Seven-close rule" ? "rule" : r.model;
        return [id+"/"+month,id,month,null,r.cohort];
      }),
    ]);
    const statsValid = v => v && [v.return,v.drawdown,v.sol_exposure,v.blocked,v.decisions,v.replays].every(Number.isFinite);
    if (!/^[a-f0-9]{64}$/.test(study.dataset_sha256 || "") ||
        windows.join(",") !== Object.keys(months).join(",") ||
        study.protocol?.trials?.join(",") !== "1,2,3" ||
        rows.length !== 13 || new Set(rows.map(r => r.model)).size !== 13 ||
        modelRows.filter(r => r.cohort === "Hosted").length !== 5 ||
        modelRows.filter(r => r.cohort === "Ollama").length !== 5 ||
        !baseline || !cash || !baselineRows.find(r => r.model === "Seven-close rule") ||
        rows.some(r => !statsValid(r.overall) || windows.some(m => !statsValid(r.windows?.[m]))) ||
        Object.keys(runs).length !== 99 || expected.some(([k,model,month,trial]) => {
          const r = runs[k];
          return !valid(r, trial === null) || r.model !== (model === "rule" ? "Seven-close rule" : model) || r.month !== month || (r.trial ?? null) !== trial;
        })) throw new Error("Study coverage is incomplete");
    const entries = expected.map(([key,id,month,trial,cohort]) =>
      ({clipped: 0, blocked: 0, ...runs[key], key, cohort, label: name(id) + (trial ? " / trial " + trial : "")}));
    const replayHref = (key, n) => "?" + new URLSearchParams({run:key, day:n}) + "#replay";
    const market = $("result-market"), trialMarket = $("trial-market"), select = $("runs");
    let timer, download, current;
    market.add(new Option("All windows", "all"));
    for (const month of windows) {
      market.add(new Option(months[month]+" 2026", month));
      trialMarket.add(new Option(months[month]+" 2026", month));
    }
    for (const r of entries) select.add(new Option(months[r.month]+" / "+r.label, r.key));
    const exceptions = modelRows.filter(r => r.overall.return > cash.overall.return);
    const winners = exceptions.map(r => name(r.model));
    $("overall-finding").textContent = (winners.length ? "Models ahead of all cash overall: " + winners.join(", ") + "." :
      "No model beat all cash across the three windows.") + " All cash returned " + pct(cash.overall.return) +
      " and buy and hold returned " + pct(baseline.overall.return) + " on the three-window average.";
    for (const month of windows) {
      const eligible = modelRows.filter(r => r.windows[month].return > baseline.windows[month].return)
        .sort((a,b) => b.windows[month].return-a.windows[month].return);
      const row = document.createElement("li");
      const title = document.createElement("strong");
      title.textContent = months[month] + " / " + eligible.length + " of " + modelRows.length;
      row.append(title, document.createTextNode(" beat buy and hold (" + pct(baseline.windows[month].return) + "): " +
        (eligible.length ? eligible.map(r => name(r.model)).join(", ") : "none") + "."));
      $("window-wins").append(row);
    }
    const low = [...modelRows].sort((a,b) => a.overall.sol_exposure-b.overall.sol_exposure)[0];
    const high = [...modelRows].sort((a,b) => b.overall.sol_exposure-a.overall.sol_exposure)[0];
    $("exposure-finding").textContent = name(low.model) + " averaged " + percent(low.overall.sol_exposure) +
      " SOL exposure while " + name(high.model) + " averaged " + percent(high.overall.sol_exposure) +
      ". Compare each with the cash and buy-and-hold baselines before attributing lower losses to better timing.";
    function renderSummary() {
      const filter = market.value;
      const get = r => filter === "all" ? r.overall : r.windows[filter];
      const tbody = $("summary-rows");
      tbody.replaceChildren();
      for (const item of [...modelRows].sort((a,b) => get(b).return-get(a).return).concat(baselineRows)) {
        const s = get(item), tr = tbody.insertRow(), th = heading(tr, name(item.model));
        const tag = document.createElement("small");
        tag.className = "cohort";
        tag.textContent = item.cohort;
        th.append(tag);
        for (const value of [pct(s.return), percent(s.drawdown), percent(s.sol_exposure)]) tr.insertCell().textContent = value;
        const block = tr.insertCell();
        if (s.blocked && Object.keys(s.blocked_reasons || {}).length) {
          const details = document.createElement("details"), summary = document.createElement("summary");
          summary.textContent = s.blocked+"/"+s.decisions+" ("+percent(s.blocked/s.decisions)+")";
          details.append(summary);
          for (const [reason,count] of Object.entries(s.blocked_reasons)) {
            const detail = document.createElement("div"); detail.textContent = reason+": "+count; details.append(detail);
          }
          block.append(details);
        } else block.textContent = "0/"+s.decisions+" (0.00%)";
        const delta = s.return-get(baseline).return;
        tr.insertCell().textContent = (delta > 0 ? "+" : "") + dollars(100*delta) + " pp";
      }
    }
    market.onchange = renderSummary;
    renderSummary();
    function renderResults() {
      const tbody = $("result-rows"); tbody.replaceChildren();
      for (const r of entries.filter(r => r.month === trialMarket.value).sort((a,b) => b.net_return-a.net_return)) {
        const row = tbody.insertRow(), th = heading(row, "");
        const anchor = document.createElement("a");
        anchor.textContent = r.label;
        anchor.href = replayHref(r.key, r.ledger.length);
        anchor.addEventListener("click", (event) => {
          if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey || event.button !== 0) return;
          event.preventDefault();
          history.replaceState(null,"",anchor.href);
          choose(r.key, r.ledger.length);
          $("replay").scrollIntoView();
          select.focus({preventScroll:true});
        });
        th.append(anchor);
        for (const value of [pct(r.net_return), percent(r.max_drawdown),r.clipped,r.blocked]) row.insertCell().textContent = value;
      }
    }
    function stop() {
      clearInterval(timer);
      timer = null;
      $("play").textContent = "▶ Play";
    }
    function render() {
      const n = Number(slider.value), rows = current.ledger, e = rows[n-1], s = state(e);
      const firstOpen = study.windows[current.month].candles[study.protocol.warmup_days][1];
      const values = [
        [0, ...rows.map((q) => state(q).equity/10000-1)],
        [0, ...rows.map((q) => state(q).close/firstOpen-1)],
      ];
      const lo = Math.min(...values.flat()), hi = Math.max(...values.flat());
      const svg = $("chart");
      svg.replaceChildren();
      values.forEach((series, i) => {
        const line = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
        line.setAttribute("points", series.slice(0,n+1).map((v,j) =>
          [j*850/rows.length, 10+210*(hi-v)/(hi-lo || 1)].join(",")).join(" "));
        line.setAttribute("fill","none");
        line.setAttribute("stroke",i ? "#bdbdbd" : "#79a8ff");
        line.setAttribute("stroke-width","2");
        svg.append(line);
      });
      $("day").textContent = day(s.time) + " UTC · Day " + n + " / " + rows.length + " · SOL $" + dollars(s.close);
      $("equity").textContent = dollars(s.equity) + " USDC · " + pct(values[0][n]);
      const fill = s.blocked || (s.qty ? Math.abs(s.qty).toFixed(4) + " SOL at $" + dollars(s.fill) + (e.clipped ? " (clipped)" : "") : "No fill");
      const headline = document.createElement("strong"), reason = document.createElement("p");
      headline.textContent = e.decision.action.toUpperCase() + " " + (e.decision.percent || "") +
        (e.decision.percent ? "% · " : "· ") + fill;
      reason.textContent = e.decision.reason;
      $("decision").replaceChildren(headline, reason);
      $("inputDetails").querySelector("summary").textContent = "What inputs were available?";
      $("wallet").textContent = dollars(e.observation.cash) + " USDC · " + e.observation.sol.toFixed(4) + " SOL before the decision";
      $("candles").replaceChildren();
      e.observation.bars.forEach((bar,i) => {
        const row = $("candles").insertRow();
        row.insertCell().textContent = "T−" + (7-i);
        for (const v of bar) row.insertCell().textContent = dollars(v);
      });
      $("stats").textContent = "Full run · " + pct(current.net_return) + " net · " +
        dollars(100*current.max_drawdown) + "% maximum drawdown · " +
        current.clipped + " clipped · " + current.blocked + " blocked";
      $("link").textContent = "Copy link";
    }
    function choose(key, n) {
      stop();
      current = entries.find((r) => r.key === key) || entries[0];
      select.value = current.key;
      trialMarket.value = current.month;
      renderResults();
      slider.max = current.ledger.length;
      slider.value = Number.isInteger(n) && n >= 1 && n <= slider.max ? n : slider.max;
      if (download) URL.revokeObjectURL(download);
      download = URL.createObjectURL(new Blob([JSON.stringify(current,null,2)], {type:"application/json"}));
      $("download").href = download;
      $("download").download = "s24-calendar-" + current.key.replaceAll("/","-") + ".json";
      render();
    }
    trialMarket.onchange = renderResults;
    select.onchange = () => choose(select.value);
    slider.oninput = () => { stop(); render(); };
    $("chart").onclick = (e) => {
      const rect = $("chart").getBoundingClientRect();
      slider.value = Math.max(1,Math.round((e.clientX-rect.left)*Number(slider.max)/rect.width));
      slider.oninput();
    };
    $("play").onclick = () => {
      if (timer) return stop();
      if (slider.value === slider.max) slider.value = 1;
      render();
      $("play").textContent = "Ⅱ Pause";
      timer = setInterval(() => {
        slider.stepUp();
        render();
        if (timer) $("play").textContent = "Pause";
        if (slider.value === slider.max) stop();
      },850);
    };
    $("link").onclick = async () => {
      history.replaceState(null, "", replayHref(current.key, slider.value));
      try {
        await navigator.clipboard.writeText(location.href);
        $("link").textContent = "Copied";
      } catch {
        $("link").textContent = "URL updated";
      }
    };


    $("calendar-results").hidden = $("calendar-replay").hidden = false;
    $("trials").hidden = $("compute").hidden = true;
    choose(query.get("run"), Number(query.get("day")));
    $("calendar-status").textContent = "Coverage verified: 45 Ollama replays, 45 hosted replays and 9 deterministic baseline replays.";
    if (location.hash === "#replay" || location.pathname === "/replay") $("replay").scrollIntoView();
  }).catch(() => {
    $("calendar-results").hidden = $("calendar-replay").hidden = true;
    $("calendar-status").textContent = "Study data is unavailable. The report does not display partial rankings.";
  });
})();
