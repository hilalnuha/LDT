"""
LDT (Latency-Deflated Throughput) — experiments for the paper.

LDT = Thr * (1 - p) * RTT_min / (RTT_avg + k * sigma)

Inputs are exactly what iperf3 (Thr, retransmissions) and ping
(min/avg/mdev, % loss) print. Default k = 2.

Mapping of the section labels below to the experiments of the paper:
  script E1 -> paper E1 (access links)
  script E2 -> paper E2, M/M/1 analysis (Figures 3-4)
  script E3 -> paper E2, TCP Reno bufferbloat model (Figure 2, Table 5)
  script E4 -> paper E3 (Kendall rank correlation, Figure 5)
  script E5 -> paper E4 (number of ping probes, Figure 6)
"""
import json
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import kendalltau

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fig")
os.makedirs(OUT, exist_ok=True)
PAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e3e3",
    "grid.linewidth": 0.6, "lines.linewidth": 2.0, "legend.frameon": False,
    "savefig.bbox": "tight", "savefig.dpi": 600,
})
RES = {}


def ldt(thr, p, rtt_min, rtt_avg, sigma, k=2.0):
    return thr * (1.0 - p) * rtt_min / (rtt_avg + k * sigma)


def power(thr, rtt_avg):
    return thr / rtt_avg  # Kleinrock power (Mb/s per s)


def rpm(rtt_avg_ms):
    return 60000.0 / rtt_avg_ms


def r_factor(rtt_avg_ms, sigma_ms, p):
    """Simplified E-model (Cole & Rosenbluth 2001), G.711 with PLC.
    One-way delay d = RTT/2 + 2*sigma (jitter buffer) + 10 ms (codec)."""
    d = rtt_avg_ms / 2 + 2 * sigma_ms + 10.0
    Id = 0.024 * d + 0.11 * (d - 177.3) * (d > 177.3)
    Ie = 30.0 * np.log(1 + 15 * p)
    return 93.2 - Id - Ie


def mos(R):
    R = np.clip(R, 0, 100)
    return 1 + 0.035 * R + 7e-6 * R * (R - 60) * (100 - R)


# ---------------------------------------------------------------- E1
# Illustrative (hypothetical) ping/iperf3 summaries for five access links
E1 = [
    # name, Thr Mb/s, retrans p, rtt_min, rtt_avg, mdev (ms)
    ("A: FTTH (fiber)",            300.0, 0.0005,  4.0,   6.0,  1.0),
    ("B: Cable, bloated buffer",   450.0, 0.0010, 10.0, 180.0, 60.0),
    ("C: 4G LTE",                   60.0, 0.0050, 30.0,  55.0, 12.0),
    ("D: LEO satellite",           150.0, 0.0100, 25.0,  45.0, 15.0),
    ("E: GEO satellite",            80.0, 0.0050, 560.0, 640.0, 40.0),
]
rows = []
for n, thr, p, mn, av, sd in E1:
    infl = (av + 2 * sd) / mn
    rows.append(dict(name=n, thr=thr, p=p, rtt_min=mn, rtt_avg=av, sd=sd,
                     phi=infl, ldt=ldt(thr, p, mn, av, sd),
                     power=power(thr, av / 1000), rpm=rpm(av),
                     R=r_factor(av, sd, p), mos=float(mos(r_factor(av, sd, p)))))
def rank(vals):
    order = np.argsort(-np.asarray(vals))
    r = np.empty(len(vals), int); r[order] = np.arange(1, len(vals) + 1)
    return r.tolist()
for key in ["thr", "ldt", "power", "rpm", "R"]:
    rk = rank([r[key] for r in rows])
    for r, x in zip(rows, rk):
        r["rank_" + key] = x
RES["E1"] = rows
# k-sensitivity of E1 ranks
ks = [0, 1, 2, 3, 4]
RES["E1_k"] = {k: rank([ldt(r["thr"], r["p"], r["rtt_min"], r["rtt_avg"], r["sd"], k)
                        for r in rows]) for k in ks}

# ---------------------------------------------------------------- E2
# M/M/1 bottleneck: closed-form LDT vs utilisation
C = 100e6; L = 1500 * 8; mu = C / L
rho = np.linspace(0.001, 0.999, 2000)
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.8))
E2 = []
for i, d0 in enumerate([0.002, 0.020, 0.100]):
    W = 1.0 / (mu * (1 - rho))
    l = rho * C * d0 / (d0 + 3 * W)          # k = 2 (sigma_W = W for M/M/1)
    pw = rho * C / (d0 + W)
    c = 3.0 / (d0 * mu)
    rs = 1 + c - np.sqrt(c * c + c)
    cp = 1.0 / (d0 * mu); rp = 1 + cp - np.sqrt(cp * cp + cp)
    E2.append(dict(d0_ms=d0 * 1e3, rho_star_ldt=rs, rho_star_power=rp,
                   ldt_max_frac=float(l.max() / C)))
    lab = f"$d_0$={d0*1e3:g} ms"
    ax[0].plot(rho, l / C, color=PAL[i], label=lab)
    ax[0].plot(rs, (rs * d0 / (d0 + 3 / (mu * (1 - rs)))), "o", ms=6,
               color=PAL[i], mec="white", mew=1.5)
    ax[1].plot(rho, pw / pw.max(), color=PAL[i], label=lab)
ax[0].set(xlabel=r"Utilisation $\rho$ (–)", ylabel=r"LDT$_2$ / C (–)", title=r"(a) LDT$_2$ (k = 2)")
ax[1].set(xlabel=r"Utilisation $\rho$ (–)", ylabel="Power / max. power (–)",
          title="(b) Kleinrock power (normalised)")
ax[0].legend(loc="upper left")
fig.savefig(f"{OUT}/fig_mm1.pdf"); plt.close(fig)
RES["E2"] = E2
# rho* as a function of c
cc = np.logspace(-3, 2, 400)
fig, ax = plt.subplots(figsize=(3.5, 2.6))
for i, k in enumerate([0, 1, 2, 3]):
    c = (1 + k) * cc
    ax.semilogx(cc, 1 + c - np.sqrt(c * c + c), color=PAL[i], label=f"k = {k}")
ax.axhline(0.5, color="#888", lw=0.8, ls="--")
ax.set(xlabel=r"$1/(\mu d_0)$: service time / base RTT (–)", ylabel=r"Optimal utilisation $\rho^*$ (–)",
       title="Optimal operating point")
ax.legend(loc="lower left")
fig.savefig(f"{OUT}/fig_rhostar.pdf"); plt.close(fig)

# ---------------------------------------------------------------- E3
# Fluid per-RTT TCP Reno over a drop-tail (or AQM) bottleneck + ping probes
rng = np.random.default_rng(2026)


def sim_reno(buf_bdp, aqm_ms=None, C=100e6, d0=0.040, T=120.0, cross=0.05):
    pkt = 1500 * 8
    bdp = C * d0 / pkt                      # packets
    B = max(1.0, buf_bdp * bdp)
    W = 10.0; t = 0.0; sent = 0.0; deliv = 0.0; lost = 0.0
    rtts = []
    ss = True
    while t < T:
        # cross-traffic noise adds a random queue component
        qx = rng.exponential(cross * bdp * 0.1)
        q = max(0.0, W - bdp) + qx
        q = min(q, B)
        rtt = d0 + q * pkt / C
        rate = min(W / rtt, C / pkt)
        n = rate * rtt
        sent += n
        drop = (W - bdp > B) or (aqm_ms is not None and q * pkt / C > aqm_ms / 1000 and W > bdp)
        if drop:
            lost += 1.0 + max(0.0, W - bdp - B)
            deliv += n - 1.0
            W = max(2.0, W / 2); ss = False
        else:
            deliv += n
            W = W * 2 if ss else W + 1
        # ~5 ping probes per RTT step, small host noise
        m = rng.poisson(max(1.0, rtt / 0.01))
        rtts.extend((rtt + rng.exponential(0.0002, m)).tolist())
        t += rtt
    rtts = np.array(rtts) * 1e3
    return dict(thr=deliv * pkt / t / 1e6, p=lost / sent, rtt_min=rtts.min(),
                rtt_avg=rtts.mean(), sd=rtts.std(), samples=rtts)


bufs = [0.1, 0.25, 0.5, 1, 2, 4, 8]
E3 = []
for b in bufs:
    for name, aqm in [("Drop-tail", None), ("AQM (5 ms)", 5.0)]:
        s = sim_reno(b, aqm)
        s["ldt"] = ldt(s["thr"], 0.0, s["rtt_min"], s["rtt_avg"], s["sd"])  # TCP goodput: p = 0
        s["power"] = power(s["thr"], s["rtt_avg"] / 1e3)
        s["R"] = float(r_factor(s["rtt_avg"], s["sd"], s["p"]))
        s["buf"] = b; s["q"] = name
        E3.append(s)
fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.5))
for i, name in enumerate(["Drop-tail", "AQM (5 ms)"]):
    ss = [s for s in E3 if s["q"] == name]
    x = [s["buf"] for s in ss]
    ax[0].semilogx(x, [s["thr"] for s in ss], "-o", color=PAL[i], ms=5, mec="white", label=name)
    ax[1].semilogx(x, [s["rtt_avg"] for s in ss], "-o", color=PAL[i], ms=5, mec="white")
    ax[2].semilogx(x, [s["ldt"] for s in ss], "-o", color=PAL[i], ms=5, mec="white")
ax[0].set(xlabel="Buffer size (× BDP)", ylabel="Throughput (Mb/s)", title="(a) Throughput")
ax[1].set(xlabel="Buffer size (× BDP)", ylabel="Mean RTT (ms)", title="(b) Mean RTT under load")
ax[2].set(xlabel="Buffer size (× BDP)", ylabel=r"LDT$_2$ (Mb/s)", title=r"(c) LDT$_2$")
ax[0].legend(loc="lower right", fontsize=8)
ax[0].set_ylim(0, 105)
fig.tight_layout(); fig.savefig(f"{OUT}/fig_buffer.pdf"); plt.close(fig)
RES["E3"] = [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items()
              if k != "samples"} for s in E3]

# ---------------------------------------------------------------- E4
# Kendall tau among metrics over random scenarios
N = 2000
thr = 10 ** rng.uniform(0, 3, N)
rmin = 10 ** rng.uniform(0, np.log10(600), N)
infl = 1 + 10 ** rng.uniform(-2, 1.3, N)
ravg = rmin * infl
sd = (ravg - rmin) * rng.uniform(0.1, 1.0, N) + 0.05 * rmin
p = 10 ** rng.uniform(-4, -1, N)
M = {"Thr": thr, "LDT": ldt(thr, p, rmin, ravg, sd), "Power": thr / ravg,
     "RPM": rpm(ravg), "R-factor": r_factor(ravg, sd, p), "1-p": 1 - p}
names = list(M)
tau = np.array([[kendalltau(M[a], M[b])[0] for b in names] for a in names])
RES["E4"] = dict(names=names, tau=tau.round(3).tolist())
# pairwise disagreement throughput vs LDT
idx = rng.integers(0, N, (20000, 2))
dis = np.mean(np.sign(thr[idx[:, 0]] - thr[idx[:, 1]]) !=
              np.sign(M["LDT"][idx[:, 0]] - M["LDT"][idx[:, 1]]))
RES["E4"]["disagree_thr_ldt"] = float(dis)
fig, ax = plt.subplots(figsize=(3.6, 3.0))
im = ax.imshow(tau, cmap="Blues", vmin=0, vmax=1)
ax.set_xticks(range(len(names))); ax.set_xticklabels(names, rotation=45, ha="right")
ax.set_yticks(range(len(names))); ax.set_yticklabels(names); ax.grid(False)
for i in range(len(names)):
    for j in range(len(names)):
        ax.text(j, i, f"{tau[i,j]:.2f}", ha="center", va="center", fontsize=7,
                color="white" if abs(tau[i, j]) > 0.6 else "#222")
fig.colorbar(im, ax=ax, fraction=0.046, label=r"Kendall $\tau$ (–)")
fig.savefig(f"{OUT}/fig_tau.pdf"); plt.close(fig)

# ---------------------------------------------------------------- E5
# Measurement cost: how many ping probes are enough?
ref = [s for s in E3 if s["q"] == "Drop-tail" and s["buf"] == 1][0]
ref2 = [s for s in E3 if s["q"] == "AQM (5 ms)" and s["buf"] == 1][0]
Ns = [5, 10, 20, 50, 100, 200]
E5 = []
fig, ax = plt.subplots(figsize=(3.5, 2.6))
for i, (lab, s) in enumerate([("Drop-tail, B = BDP", ref), ("AQM, B = BDP", ref2)]):
    full = ldt(s["thr"], 0.0, s["rtt_min"], s["rtt_avg"], s["sd"])
    med, lo, hi = [], [], []
    for n in Ns:
        est = []
        for _ in range(2000):
            x = rng.choice(s["samples"], n, replace=False)
            est.append(ldt(s["thr"], 0.0, s["rtt_min"], x.mean(), x.std()))
        err = np.abs(np.array(est) - full) / full * 100
        med.append(np.median(err)); lo.append(np.percentile(err, 5)); hi.append(np.percentile(err, 95))
        E5.append(dict(case=lab, n=n, med_err=float(np.median(err)),
                       p95_err=float(np.percentile(err, 95))))
    ax.loglog(Ns, med, "-o", color=PAL[i], ms=5, mec="white", label=lab)
    ax.fill_between(Ns, np.maximum(lo, 0.01), hi, color=PAL[i], alpha=0.15, lw=0)
ax.set(xlabel="Number of ping probes n (–)", ylabel=r"|LDT$_2$ error| (%)",
       title="Estimation error vs probe count")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.12), ncol=2, fontsize=8)
fig.savefig(f"{OUT}/fig_probes.pdf"); plt.close(fig)
RES["E5"] = E5

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), "w") as f:
    json.dump(RES, f, indent=1, default=float)
print(json.dumps({k: RES[k] for k in ["E1_k", "E2", "E4", "E5"]}, indent=1, default=float))
for r in RES["E1"]:
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
for s in RES["E3"]:
    print(s)
