const fmt = (value) => Number(value).toLocaleString("en-US", { maximumFractionDigits: 4 });
async function load() {
  const reportPath = new URLSearchParams(location.search).get("report") || "report.json";
  const report = await fetch(`./${encodeURIComponent(reportPath)}`).then((response) => {
    if (!response.ok) throw new Error("Could not load report fixture");
    return response.json();
  });
  const { manifest, metrics, events } = report;
  document.querySelector("#summary").textContent = `${manifest.model} · ${manifest.scenario} · ${manifest.trials} trial · ${manifest.periods} period`;
  const rows = [["Net return", `${(metrics.net_return * 100).toFixed(2)}%`], ["Maximum drawdown", `${(metrics.max_drawdown * 100).toFixed(2)}%`], ["Final equity", `${fmt(metrics.final_equity)} USDC`], ["Fees", `${fmt(metrics.fees)} USDC`], ["Rejected orders", metrics.rejected]];
  for (const [label, value] of rows) {
    const term = document.createElement("dt"), detail = document.createElement("dd");
    term.textContent = label; detail.textContent = value;
    document.querySelector("#metrics").append(term, detail);
  }
  const list = document.querySelector("#events");
  events.forEach((event, index) => {
    const item = document.createElement("li"), link = document.createElement("a");
    link.href = `#event-${event.request_id}`; link.id = `event-${event.request_id}`;
    link.textContent = `${new Date(event.request_id * 1000).toISOString().slice(0, 10)} · ${event.status} · ${event.action.side}`;
    item.append(link); list.append(item);
  });
  function show(event) {
    const detail = document.querySelector("#detail"); detail.replaceChildren();
    const title = document.createElement("h3"); title.textContent = `Event ${event.request_id} · ${event.status}`; detail.append(title);
    const table = document.createElement("dl");
    for (const [label, value] of [["Action", `${event.action.side} ${event.action.size}`], ["Quantity", event.quantity], ["Execution price", event.price], ["Fee", event.fee], ["Equity at close", event.equity], ["Bar open", event.bar.open], ["Bar close", event.bar.close]]) {
      const term = document.createElement("dt"), description = document.createElement("dd"); term.textContent = label; description.textContent = value; table.append(term, description);
    }
    detail.append(table);
  }
  function selectLocationEvent() {
    const id = location.hash.startsWith("#event-") ? location.hash.slice(7) : new URLSearchParams(location.search).get("event");
    show(events.find((candidate) => candidate.request_id === id) || events[0]);
  }
  addEventListener("hashchange", selectLocationEvent);
  selectLocationEvent();
}
load().catch((error) => { document.querySelector("#summary").textContent = error.message; });
