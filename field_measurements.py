"""
E9: real measurements on a campus network (Telkom University, AS133357), collected on
24 Nov 2026 from Google Chrome on an iMac (macOS) against the Cloudflare speed-test
server in Singapore. Raw samples are in data/field_runs.json; see Section 3 (E9).

RTT probe  : HTTP GET of a zero-byte object; RTT = responseStart - requestStart - server time
Idle phase : 60 probes, 100 ms apart
Loaded     : 4 parallel TCP streams for 20 s (first 4 s discarded), probes every 150 ms
T          : application goodput of the 4 streams (Mb/s); p = 0 (TCP rule)
"""
import json
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
PAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e3e3",
    "grid.linewidth": 0.6, "lines.linewidth": 2.0, "legend.frameon": False,
    "savefig.bbox": "tight", "savefig.dpi": 600,
})
runs = json.load(open(os.path.join(HERE, "data", "field_runs.json")))["runs"]
rng = np.random.default_rng(2026)


def clean(a):
    return np.array([x for x in a if x is not None], float)


rows = []
# session minimum: smallest RTT observed in the whole session (idle and loaded probes of all runs)
DSESS = min(min(clean(r["idle"]).min(), clean(r["drtt"]).min(), clean(r["urtt"]).min()) for r in runs)
for i, r in enumerate(runs):
    idle = clean(r["idle"])
    dmin_run = idle.min()
    dmin = DSESS
    for d, key, tkey in [("Download", "drtt", "dmbps"), ("Upload", "urtt", "umbps")]:
        x = clean(r[key])
        T = r[tkey]
        dbar, sd = x.mean(), x.std()
        p95 = np.percentile(x, 95)
        Dk = dbar + 2 * sd
        ldt = T * dmin / Dk
        rows.append(dict(run=i + 1, when=r["when"], dir=d, T=T, dmin=dmin, dmin_run=dmin_run, ldt_run=T * dmin_run / Dk, idle_med=float(np.median(idle)),
                         idle_p5=float(np.percentile(idle, 5)), n_idle=len(idle),
                         n_load=len(x), n_timeout=len(r[key]) - len(x) + len(r["idle"]) - len(idle),
                         dbar=dbar, sd=sd, p95=p95, phi=Dk / dmin, ldt=ldt,
                         ldt95=T * dmin / p95, ldta300=ldt * min(1, 300 / Dk),
                         ldta100=ldt * min(1, 100 / Dk)))

# d_min estimator on real idle samples (E6 cross-check): bootstrap n = 20
boot = []
for r in runs:
    idle = clean(r["idle"])
    mins = [rng.choice(idle, 20, replace=False).min() for _ in range(2000)]
    p5s = [np.percentile(rng.choice(idle, 20, replace=False), 5) for _ in range(2000)]
    boot.append(dict(full_min=float(idle.min()), min20_mean=float(np.mean(mins)), min20_sd=float(np.std(mins)),
                     p5_20_mean=float(np.mean(p5s)), p5_20_sd=float(np.std(p5s))))

summary = {}
for d in ["Download", "Upload"]:
    s = [x for x in rows if x["dir"] == d]
    summary[d] = {k: (float(np.mean([x[k] for x in s])), float(np.std([x[k] for x in s], ddof=1)))
                  for k in ["T", "dmin_run", "dbar", "sd", "phi", "ldt", "ldt_run", "ldt95", "ldta300", "ldta100"]}
all_idle = np.concatenate([clean(r["idle"]) for r in runs])
all_d = np.concatenate([clean(r["drtt"]) for r in runs])
all_u = np.concatenate([clean(r["urtt"]) for r in runs])
summary["pooled"] = dict(dsess=float(DSESS), idle_med=float(np.median(all_idle)), down_med=float(np.median(all_d)),
                         up_med=float(np.median(all_u)), idle_n=len(all_idle), down_n=len(all_d), up_n=len(all_u),
                         idle_min=float(all_idle.min()))

# figure: (a) ECDF of RTT, (b) per-run throughput and LDT
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.7))
for i, (lab, a) in enumerate([("Idle", all_idle), ("During download", all_d), ("During upload", all_u)]):
    xs = np.sort(a); ys = np.arange(1, len(xs) + 1) / len(xs)
    ax[0].step(xs, ys, where="post", color=PAL[i], label=f"{lab} (n = {len(xs)})")
ax[0].set_xscale("log")
ax[0].set(xlabel="RTT (ms)", ylabel="Empirical CDF (–)")
ax[0].legend(loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=1, fontsize=7.5)
ax[0].set_title("(a) RTT distributions, all runs", pad=50)
n = len(runs)
xi = np.arange(1, n + 1)
w = 0.36
dl = [x for x in rows if x["dir"] == "Download"]; ul = [x for x in rows if x["dir"] == "Upload"]
ax[1].bar(xi - w / 2, [x["ldt"] for x in dl], w * 0.92, color=PAL[0], label=r"Download LDT$_2$")
ax[1].bar(xi + w / 2, [x["ldt"] for x in ul], w * 0.92, color=PAL[1], label=r"Upload LDT$_2$")
ax[1].plot(xi - w / 2, [x["ldt95"] for x in dl], "D", color="#222222", ms=4, mec="white", mew=0.8, label=r"LDT$_{(95)}$")
ax[1].plot(xi + w / 2, [x["ldt95"] for x in ul], "D", color="#222222", ms=4, mec="white", mew=0.8)
ax[1].set(xlabel="Run (–)", ylabel="Mb/s")
ax[1].set_title(r"(b) LDT per run ($d_{\min}$ = session minimum)", pad=48)
ax[1].set_xticks(xi)
ax[1].legend(loc="lower center", bbox_to_anchor=(0.5, 1.13), ncol=3, fontsize=7.5)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "fig", "fig_field.pdf")); plt.close(fig)

json.dump(dict(rows=rows, summary=summary, boot=boot), open(os.path.join(HERE, "results_field.json"), "w"),
          indent=1, default=float)
for r in rows:
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
print(json.dumps(summary, indent=1))
for b in boot:
    print({k: round(v, 2) for k, v in b.items()})
