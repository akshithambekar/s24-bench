"""Offline comparison artifacts; never writes to the public site or checkpoints."""
import html
import json
from collections import Counter
from pathlib import Path
from statistics import mean

from benchmark.__main__ import observe, save, step
from benchmark.calendar_study import load


def baseline(window, buy_hold=False):
    cash, sol, peak, worst = 10000, 0, 10000, 0
    ledger = []
    for i in range(21):
        decision = {'action':'buy' if buy_hold and i == 0 else 'hold',
                    'percent':100 if buy_hold and i == 0 else 0,
                    'reason':'Full entry then hold' if buy_hold else 'Remain in cash'}
        obs = observe(window, i, cash, sol)
        fill = step(cash, sol, window[i+7], decision, base=buy_hold)
        ledger.append({'observation':obs,'decision':decision,'fill_result':fill})
        cash, sol = fill['cash'], fill['sol']
        peak = max(peak,fill['equity'])
        worst = max(worst,1-fill['equity']/peak)
    return {'net_return':ledger[-1]['fill_result']['equity']/10000-1,
            'max_drawdown':worst,'ledger':ledger}


def metrics(runs):
    rows = [e for r in runs for e in r['ledger']]
    blocks = Counter(e['fill_result']['blocked'] for e in rows if e['fill_result']['blocked'])
    return {'return':mean(r['net_return'] for r in runs),
            'drawdown':mean(r['max_drawdown'] for r in runs),
            'sol_exposure':mean(e['fill_result']['sol']*e['fill_result']['close']/e['fill_result']['equity'] for e in rows),
            'blocked':sum(blocks.values()), 'decisions':len(rows),
            'blocked_reasons':dict(blocks), 'replays':len(runs)}


def stage_comparison(preview):
    hosted = json.loads((preview/'hosted-results.json').read_text())
    local = json.loads((preview/'local-results.json').read_text())
    windows = load()
    baselines = {}
    for name,buy in [('All cash',False),('Buy and hold',True)]:
        for month,window in windows.items():
            baselines[f'{name}/{month}'] = {**baseline(window,buy),'model':name,'month':month,'trial':None}
    for k,r in hosted['runs'].items():
        if r['model']=='rule':
            baselines[k] = {**r,'model':'Seven-close rule'}
    save(preview/'baselines.json',baselines)
    groups = [('Ollama',local),('Hosted',{k:r for k,r in hosted['runs'].items() if r['model']!='rule'}),('Baseline',baselines)]
    comparison = []
    for cohort,runs in groups:
        for model in sorted({r['model'] for r in runs.values()}):
            selected = [r for r in runs.values() if r['model']==model]
            comparison.append({'cohort':cohort,'model':model,'overall':metrics(selected),
                               'windows':{w:metrics([r for r in selected if r['month']==w]) for w in windows}})
    save(preview/'comparison.json',{'rows':comparison,
        'exposure_definition':'Mean of SOL market value / equity after each scored daily close; includes cash in equity.',
        'baseline_definition':'Buy and hold enters 100% of available cash at first scored open, including fee and slippage, then holds without terminal liquidation. Its one-time entry is exempt from the model 25% order cap. All cash earns no interest.'})
    pct = lambda n:f'{100*n:+.2f}%'
    dd = lambda n:f'{100*n:.2f}%'
    def table(rows,month=None):
        body=[]
        for row in rows:
            m=row['windows'][month] if month else row['overall']
            reason='; '.join(f'{k}: {v}' for k,v in m['blocked_reasons'].items()) or 'None'
            body.append(f'<tr><th scope="row">{html.escape(row["model"])}</th><td>{row["cohort"]}</td><td>{pct(m["return"])}</td><td>{dd(m["drawdown"])}</td><td>{dd(m["sol_exposure"])}</td><td>{m["blocked"]}/{m["decisions"]} ({dd(m["blocked"]/m["decisions"])})</td><td>{html.escape(reason)}</td></tr>')
        return '<div class="scroll"><table><thead><tr><th>Model / policy</th><th>Cohort</th><th>Net return</th><th>Max drawdown</th><th>Avg SOL exposure</th><th>Blocked / decisions</th><th>Block reasons</th></tr></thead><tbody>'+''.join(body)+'</tbody></table></div>'
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>s24 Calendar v2 comparison</title>
<style>body{font:16px system-ui;max-width:1400px;margin:32px auto;padding:0 16px;background:#111;color:#eee;line-height:1.5}a{color:#baf}h1,h2{line-height:1.2}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:10px;text-align:left;border-bottom:1px solid #444}td{white-space:nowrap}tbody th{min-width:220px;overflow-wrap:anywhere}thead{background:#242424}.note{max-width:1000px}select{padding:10px;font:inherit;background:#222;color:white}section{margin:32px 0}</style>
<h1>s24 Calendar v2 — review only</h1>
<p>Ollama: <b>45/45 complete replays · 945/945 decisions</b>. Hosted: <b>45/45 complete replays · 945/945 decisions</b>. Hosted inference cost: <b>$0</b>.</p>
<p><a href="local/calendar.html">Ollama replay viewer</a> · <a href="calendar.html">Hosted replay viewer</a> · <a href="comparison.json">Comparison data</a> · <a href="baselines.json">Baseline ledgers</a></p>
<section class="note"><h2>How to read this comparison</h2>
<p>May, June and July 2026 each use days 1–7 for warm-up and days 8–28 for 21 scored decisions. Each model has three repeats per window. Returns include 0.25% fees and 0.10% slippage. Drawdown uses daily closing equity, including initial equity, and excludes intraday extremes. Summary return and drawdown average the three repeats within each window and weight windows equally; they are not compounded returns or drawdown of a combined equity curve.</p>
<p><b>All cash</b> holds $10,000 without interest. <b>Buy and hold</b> spends available cash at the first scored open, pays the same fee and slippage, and holds through the final close without an exit trade. This reference has a one-time 100% entry exemption from the models’ 25% order cap. The seven-close rule obeys the 25% cap. Baselines run once per window because they are deterministic; their three replays are excluded from model completion counts.</p>
<p><b>SOL exposure</b> is the average fraction of equity held in SOL after each scored daily close. It measures market participation; low loss and low drawdown can result from staying in cash. Blocked counts include both size violations and insufficient balances. They use all 189 decisions per model overall (63 per window), versus 63 per deterministic baseline overall (21 per window); rates make the different denominators explicit. A zero-size hold is not blocked. Clipped trades that partially fill are not counted as blocked.</p>
<p><b>Comparability limits:</b> identical candles, prompt and simulator; different model sizes, quantization, interfaces and sampling. Ollama uses pinned local digests, structured JSON, 2,048 context, 256 output tokens, temperature 0.2 and three explicit seeds. Hosted NVIDIA uses JSON text with 4,096 output tokens; ScaleDown uses tool arguments with 512. Hosted sampling is not explicitly matched. Three repeats share the same market path; these are only three historical windows and may have appeared in training. Hosted retries preserved existing decisions and remained on free routes. No inference or new model replays are needed for these baselines.</p>
<p>Models are grouped by cohort, alphabetically, without a combined league ranking. Live v1 remains unchanged. Nothing is published.</p></section>
<section><h2>Equal-weight three-window means</h2>'''+table(comparison)+'''</section><section><h2>By calendar window</h2><label for="window">Window </label><select id="window">'''+''.join(f'<option>{w}</option>' for w in windows)+'''</select>'''+''.join(f'<div class="window" data-window="{w}"'+(' hidden' if i else '')+'>'+table(comparison,w)+'</div>' for i,w in enumerate(windows))+'''</section><script>document.querySelector('#window').addEventListener('change',e=>document.querySelectorAll('.window').forEach(d=>d.hidden=d.dataset.window!==e.target.value));</script></html>'''
    (preview/'index.html').write_text(page,encoding='utf-8')
    for row in comparison:
        print(row['cohort'],row['model'],json.dumps(row['overall']))

if __name__=='__main__':
    stage_comparison(Path('work/preview'))
