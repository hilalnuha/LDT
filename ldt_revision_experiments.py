"""Simulation experiments for LDT, part 2. Field data are processed in field_measurements.py."""
import json
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import kendalltau

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fig")
os.makedirs(OUT, exist_ok=True)
PAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e3e3",
    "grid.linewidth": 0.6, "lines.linewidth": 2.0, "legend.frameon": False,
    "savefig.bbox": "tight", "savefig.dpi": 600,
})
rng = np.random.default_rng(2026)
RES = {}


def ldt(thr, p, dmin, dbar, sigma, k=2.0):
    return thr * (1.0 - p) * dmin / (dbar + k * sigma)


def ldt_q(thr, p, dmin, dq):
    """Percentile variant: tail delay = measured q-th percentile."""
    return thr * (1.0 - p) * dmin / dq


# ------------------------------------------------------------------ R1
def queue_samples(family, m, n):
    """Queueing-delay samples with mean m (ms)."""
    if family == "Exponential":
        return rng.exponential(m, n)
    if family == "Lognormal":
        s = 1.0
        return rng.lognormal(np.log(m) - s * s / 2, s, n)
    if family == "Pareto":
        a = 2.5                       # finite variance, heavy tail
        xm = m * (a - 1) / a
        return xm * (1 + rng.pareto(a, n))
    if family == "Bimodal":
        # 85 % short queue, 15 % long bursts (e.g. Wi-Fi retries / periodic scans)
        z = rng.random(n) < 0.15
        lo = rng.exponential(0.3 * m, n)
        hi = rng.normal(m * (1 - 0.85 * 0.3) / 0.15, 0.1 * m, n).clip(0)
        return np.where(z, hi, lo)
    raise ValueError(family)


FAM = ["Exponential", "Lognormal", "Pareto", "Bimodal"]
# (a) tail coverage of mean + k sigma
tail = {}
for f in FAM:
    x = 20 + queue_samples(f, 20, 200000)
    mu, sd = x.mean(), x.std()
    tail[f] = dict(
        frac_k1=float(np.mean(x > mu + sd)), frac_k2=float(np.mean(x > mu + 2 * sd)),
        frac_k3=float(np.mean(x > mu + 3 * sd)),
        D2_over_P95=float((mu + 2 * sd) / np.percentile(x, 95)),
        D2_over_P99=float((mu + 2 * sd) / np.percentile(x, 99)))
RES["R1_tail"] = tail

# (b) ranking agreement over random scenarios
N = 1000
rows = []
for i in range(N):
    f = FAM[i % 4]
    thr = 10 ** rng.uniform(0, 3)
    dmin = 10 ** rng.uniform(np.log10(5), np.log10(200))
    m = dmin * 10 ** rng.uniform(-1.3, 1.0)
    p = 10 ** rng.uniform(-4, -1.5)
    x = dmin + queue_samples(f, m, 100)
    r = dict(f=f, thr=thr, p=p, dmin=dmin, dbar=x.mean(), sd=x.std(),
             p95=np.percentile(x, 95), p99=np.percentile(x, 99))
    for k in range(5):
        r[f"k{k}"] = ldt(thr, p, dmin, r["dbar"], r["sd"], k)
    r["P95"] = ldt_q(thr, p, dmin, r["p95"])
    r["P99"] = ldt_q(thr, p, dmin, r["p99"])
    rows.append(r)
variants = ["k0", "k1", "k3", "k4", "P95", "P99"]
agree = {}
for scope in ["All"] + FAM:
    sub = [r for r in rows if scope == "All" or r["f"] == scope]
    ref = [r["k2"] for r in sub]
    agree[scope] = {v: float(kendalltau(ref, [r[v] for r in sub])[0]) for v in variants}
RES["R1_tau"] = agree

fig, ax = plt.subplots(figsize=(7.0, 2.6))
w = 0.13
for j, v in enumerate(variants):
    vals = [agree[s][v] for s in ["All"] + FAM]
    ax.bar(np.arange(5) + (j - 2.5) * w, vals, w * 0.9, color=(PAL[:5] + ["#6b6b6b"])[j],
           label={"k0": "k = 0", "k1": "k = 1", "k3": "k = 3", "k4": "k = 4",
                  "P95": "95th pct.", "P99": "99th pct."}[v])
ax.set_xticks(range(5)); ax.set_xticklabels(["All"] + FAM)
ax.set_ylim(0.8, 1.0); ax.set_ylabel(r"Kendall $\tau$ with LDT$_2$ (–)")
ax.set_xlabel("RTT distribution family")
ax.legend(ncol=6, loc="upper center", bbox_to_anchor=(0.5, 1.22), fontsize=8)
fig.savefig(f"{OUT}/fig_ktail.pdf"); plt.close(fig)

# ------------------------------------------------------------------ R2
def idle_model(n, d0=20.0):
    noise = rng.exponential(0.8, n)
    spikes = (rng.random(n) < 0.05) * rng.exponential(15.0, n)
    return d0 + noise + spikes


est_rows = []
for n in [10, 20, 50, 100, 200]:
    mins, p5s, p10s = [], [], []
    for _ in range(3000):
        x = idle_model(n)
        mins.append(x.min()); p5s.append(np.percentile(x, 5)); p10s.append(np.percentile(x, 10))
    for name, a in [("Minimum", mins), ("5th percentile", p5s), ("10th percentile", p10s)]:
        a = np.array(a)
        est_rows.append(dict(n=n, est=name, bias=float(a.mean() - 20.0),
                             sd=float(a.std()), rel_ldt=float(a.std() / a.mean() * 100)))
RES["R2_dmin"] = est_rows

# ------------------------------------------------------------------ R3 + R4
def simulate(cc, n_flows=4, buf_bdp=1.0, rand_loss=0.0, C=100e6, d0=0.040, T=60.0,
             warm=10.0, dt=0.0005, seed=1):
    """Fluid model of n_flows long-lived flows sharing a drop-tail bottleneck.
    cc in {'reno','cubic','bbr'}; rand_loss = non-congestion (e.g. wireless) loss ratio."""
    r = np.random.default_rng(seed)
    pkt = 1500 * 8
    bdp_pk = C * d0 / pkt
    B = buf_bdp * bdp_pk * pkt                      # buffer in bits
    q = 0.0
    W = np.full(n_flows, 10.0)                      # cwnd in packets
    ss = np.ones(n_flows, bool)
    wmax = np.full(n_flows, 10.0); tlast = np.zeros(n_flows); last_cut = np.full(n_flows, -1.0)
    # BBR state
    btl = np.full(n_flows, 10 * pkt / d0); rtprop = np.full(n_flows, 1.0)
    dhist = [[] for _ in range(n_flows)]; mode = ["startup"] * n_flows
    full_cnt = np.zeros(n_flows); last_btl = np.zeros(n_flows); round_t = np.zeros(n_flows)
    phase_i = (np.arange(n_flows) * 3) % 8; phase_t = np.zeros(n_flows)
    probe_rtt_until = np.full(n_flows, -1.0); rtprop_stamp = np.zeros(n_flows)
    gains = [1.25, 0.75, 1, 1, 1, 1, 1, 1]
    sent = deliv = lost = 0.0
    probes = []
    next_probe = warm
    t = 0.0
    while t < T:
        rtt = d0 + q / C
        if cc in ("reno", "cubic"):
            x = W * pkt / rtt
        else:
            x = np.empty(n_flows)
            for i in range(n_flows):
                if mode[i] == "startup":
                    g = 2.89
                elif mode[i] == "drain":
                    g = 1 / 2.89
                else:
                    g = gains[int(phase_i[i])]
                rate = g * btl[i]
                cwnd = 2 * btl[i] * rtprop[i]
                if t < probe_rtt_until[i]:
                    cwnd = 4 * pkt
                x[i] = min(rate, cwnd / rtt)
        X = x.sum()
        # queue evolution
        out_rate = C if (q > 0 or X > C) else X
        q_new = q + (X - out_rate) * dt
        drop_bits = 0.0
        if q_new > B:
            drop_bits = q_new - B
            q_new = B
        q = max(0.0, q_new)
        share = x / X if X > 0 else np.zeros(n_flows)
        dl = out_rate * dt * share                  # delivered bits per flow
        cong_drop = drop_bits * share
        rnd_drop = dl * rand_loss
        dl = dl - rnd_drop
        if t >= warm:
            sent += X * dt; deliv += dl.sum(); lost += cong_drop.sum() + rnd_drop.sum()
        # loss events (at most one window reduction per RTT)
        p_evt = 1 - np.exp(-(cong_drop + rnd_drop) / pkt)
        evt = r.random(n_flows) < p_evt
        for i in range(n_flows):
            if cc == "bbr":
                # delivery-rate sample and model update
                dhist[i].append((t, dl[i] / dt))
                while dhist[i] and dhist[i][0][0] < t - 10 * rtprop[i]:
                    dhist[i].pop(0)
                if len(dhist[i]) % 20 == 0:
                    btl[i] = max(v for _, v in dhist[i])
                if rtt < rtprop[i] or t - rtprop_stamp[i] > 10.0:
                    if t - rtprop_stamp[i] > 10.0 and rtt >= rtprop[i]:
                        probe_rtt_until[i] = t + 0.2 + rtt
                    rtprop[i] = rtt; rtprop_stamp[i] = t
                if t - round_t[i] >= rtprop[i]:
                    round_t[i] = t
                    if mode[i] == "startup":
                        if btl[i] < 1.25 * last_btl[i]:
                            full_cnt[i] += 1
                        else:
                            full_cnt[i] = 0; last_btl[i] = btl[i]
                        if full_cnt[i] >= 3:
                            mode[i] = "drain"
                    elif mode[i] == "drain":
                        if x[i] * rtt <= btl[i] * rtprop[i]:
                            mode[i] = "probe"
                if mode[i] == "probe" and t - phase_t[i] >= rtprop[i]:
                    phase_t[i] = t; phase_i[i] = (phase_i[i] + 1) % 8
                continue
            if evt[i] and t - last_cut[i] > rtt:
                last_cut[i] = t; ss[i] = False
                if cc == "reno":
                    W[i] = max(2.0, W[i] / 2)
                else:
                    wmax[i] = W[i]; W[i] = max(2.0, W[i] * 0.7); tlast[i] = t
            else:
                if ss[i]:
                    W[i] += W[i] / rtt * dt
                elif cc == "reno":
                    W[i] += dt / rtt
                else:
                    Kc = np.cbrt(wmax[i] * 0.3 / 0.4)
                    tt = t - tlast[i]
                    w_cubic = 0.4 * (tt - Kc) ** 3 + wmax[i]
                    w_est = wmax[i] * 0.7 + 3 * 0.3 / 1.7 * tt / rtt
                    target = max(w_cubic, w_est)
                    W[i] += max(0.0, min(target - W[i], W[i])) * dt / rtt
        if t >= next_probe:
            probes.append((d0 + q / C) * 1e3 + r.exponential(0.2))
            next_probe += 0.010
        t += dt
    pr = np.array(probes)
    span = T - warm
    return dict(cc=cc, buf=buf_bdp, rl=rand_loss, thr=deliv / span / 1e6, p=lost / max(sent, 1),
                dmin=d0 * 1e3, dbar=float(pr.mean()), sd=float(pr.std()),
                p95=float(np.percentile(pr, 95)))


R4 = []
for cc in ["reno", "cubic", "bbr"]:
    for b in [0.25, 0.5, 1, 2, 4]:
        s = simulate(cc, buf_bdp=b)
        s["ldt"] = ldt(s["thr"], 0.0, s["dmin"], s["dbar"], s["sd"])
        R4.append(s)
        print("R4", cc, b, {k: round(v, 4) if isinstance(v, float) else v for k, v in s.items()})
RES["R4"] = R4

R3 = []
for b in [0.25, 1.0]:
    for rl in [0.0, 0.001, 0.005, 0.01, 0.02]:
        s = simulate("cubic", buf_bdp=b, rand_loss=rl)
        s["ldt_tcp"] = ldt(s["thr"], 0.0, s["dmin"], s["dbar"], s["sd"])
        s["ldt_rtx"] = ldt(s["thr"], s["p"], s["dmin"], s["dbar"], s["sd"])
        R3.append(s)
        print("R3", b, rl, {k: round(v, 4) if isinstance(v, float) else v for k, v in s.items()})
RES["R3"] = R3

fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.5))
for i, cc in enumerate(["reno", "cubic", "bbr"]):
    ss_ = [s for s in R4 if s["cc"] == cc]
    x = [s["buf"] for s in ss_]
    lab = {"reno": "Reno", "cubic": "CUBIC", "bbr": "BBR-like"}[cc]
    ax[0].semilogx(x, [s["thr"] for s in ss_], "-o", color=PAL[i], ms=5, mec="white", label=lab)
    ax[1].semilogx(x, [s["dbar"] for s in ss_], "-o", color=PAL[i], ms=5, mec="white")
    ax[2].semilogx(x, [s["ldt"] for s in ss_], "-o", color=PAL[i], ms=5, mec="white")
for a in ax:
    a.set_xlabel("Buffer size (× BDP)")
    a.set_xticks([0.25, 0.5, 1, 2, 4]); a.set_xticklabels(["0.25", "0.5", "1", "2", "4"])
    a.minorticks_off()
ax[0].set(ylabel="Throughput (Mb/s)", title="(a) Aggregate throughput")
ax[1].set(ylabel="Mean RTT (ms)", title="(b) Mean RTT under load")
ax[2].set(ylabel=r"LDT$_2$ (Mb/s)", title=r"(c) LDT$_2$")
ax[0].legend(loc="lower right", fontsize=8)
ax[0].set_ylim(0, 105)
fig.tight_layout(); fig.savefig(f"{OUT}/fig_multiflow.pdf"); plt.close(fig)

# ------------------------------------------------------------------ R5: LDT-A on E1
E1 = [("A: FTTH", 300.0, 0.0005, 4.0, 6.0, 1.0), ("B: Cable, bloated", 450.0, 0.0010, 10.0, 180.0, 60.0),
      ("C: 4G LTE", 60.0, 0.0050, 30.0, 55.0, 12.0), ("D: LEO satellite", 150.0, 0.0100, 25.0, 45.0, 15.0),
      ("E: GEO satellite", 80.0, 0.0050, 560.0, 640.0, 40.0)]
R5 = []
for n, thr, p, mn, av, sd in E1:
    L = ldt(thr, p, mn, av, sd); Dk = av + 2 * sd
    R5.append(dict(name=n, ldt=L, Dk=Dk, a100=L * min(1, 100 / Dk), a300=L * min(1, 300 / Dk)))
RES["R5"] = R5

with open(os.path.join(HERE, "results_revision.json"), "w") as f:
    json.dump(RES, f, indent=1, default=float)
print(json.dumps({k: RES[k] for k in ["R1_tail", "R1_tau", "R5"]}, indent=1, default=float))
for r_ in RES["R2_dmin"]:
    print(r_)
