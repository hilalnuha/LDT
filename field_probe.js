// LDT field-measurement probe (experiment E9).
// Paste into the developer console of https://speed.cloudflare.com/ (same-origin endpoints).
// Results accumulate in window.__ldtRuns; each run = 60 idle RTT probes, then a 20 s download
// phase and a 20 s upload phase with 4 parallel TCP streams and RTT probes every 150 ms.
performance.setResourceTimingBufferSize(1000000);
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function probe() {
  const u = '/__down?bytes=0&p=' + Math.random().toString(36).slice(2);
  const ctl = new AbortController(); const to = setTimeout(() => ctl.abort(), 3000);
  try {
    const t0 = performance.now();
    const r = await fetch(u, { cache: 'no-store', signal: ctl.signal });
    await r.arrayBuffer(); clearTimeout(to);
    const t1 = performance.now();
    let st = 0; const h = r.headers.get('server-timing');
    if (h) { const m = h.match(/dur=([\d.]+)/); if (m) st = parseFloat(m[1]); }
    const e = performance.getEntriesByName(location.origin + u).pop();
    // RTT = time from request start to first response byte, minus server processing time
    const rtt = (e && e.responseStart > 0) ? (e.responseStart - e.requestStart - st) : (t1 - t0 - st);
    return { t: t0, rtt };
  } catch (err) { clearTimeout(to); return { t: performance.now(), rtt: null }; }  // null = timeout (> 3 s)
}
async function probeLoop(stopAt, gap, arr) { while (performance.now() < stopAt) { arr.push(await probe()); await sleep(gap); } }
async function dlStream(stopAt, warm, acc, sig) {
  while (performance.now() < stopAt && !sig.aborted) {
    try {
      const r = await fetch('/__down?bytes=20000000&s=' + Math.random().toString(36).slice(2), { cache: 'no-store', signal: sig });
      const rd = r.body.getReader();
      while (true) { const { done, value } = await rd.read(); if (done) break; const now = performance.now(); if (now >= warm && now < stopAt) acc.bytes += value.length; }
    } catch (e) { if (sig.aborted) break; }
  }
}
async function ulStream(stopAt, warm, acc, sig) {
  const body = new Uint8Array(2000000);
  while (performance.now() < stopAt && !sig.aborted) {
    const t0 = performance.now();
    try { await fetch('/__up?s=' + Math.random().toString(36).slice(2), { method: 'POST', body, cache: 'no-store', signal: sig }); } catch (e) { break; }
    const t1 = performance.now();
    const a = Math.max(t0, warm), b = Math.min(t1, stopAt);
    if (b > a) acc.bytes += body.length * (b - a) / (t1 - t0);   // bytes inside the measurement window
  }
}
async function phase(kind, dur, warmup) {
  const start = performance.now(); const stopAt = start + dur; const warm = start + warmup;
  const acc = { bytes: 0 }; const probes = []; const ctl = new AbortController();
  const killer = setTimeout(() => ctl.abort(), dur + 500);
  const jobs = [probeLoop(stopAt, 150, probes)];
  for (let i = 0; i < 4; i++) jobs.push(kind === 'down' ? dlStream(stopAt, warm, acc, ctl.signal) : ulStream(stopAt, warm, acc, ctl.signal));
  await Promise.race([Promise.all(jobs), sleep(dur + 4000)]);
  clearTimeout(killer); ctl.abort();
  const mbps = acc.bytes * 8 / ((dur - warmup) / 1000) / 1e6;
  return { mbps, rtt: probes.filter(p => p.t >= warm).map(p => p.rtt) };
}
window.__ldtRun = async function () {
  const res = { when: new Date().toISOString() };
  const idle = []; for (let i = 0; i < 60; i++) { idle.push((await probe()).rtt); await sleep(100); }
  res.idle = idle;
  res.down = await phase('down', 20000, 4000);
  await sleep(3000);
  res.up = await phase('up', 20000, 4000);
  return res;
};
window.__ldtRuns = window.__ldtRuns || [];
(async () => { for (let k = 0; k < 6; k++) { window.__ldtRuns.push(await window.__ldtRun()); await sleep(15000); } console.log('LDT runs done'); })();
