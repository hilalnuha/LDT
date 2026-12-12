"""Reproduce the hand-calculated LDT examples (Section 2.5) from the CSV samples."""
import csv, math, sys, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
pings = {}
for r in csv.DictReader(open(os.path.join(D, "ping_samples.csv"))):
    pings.setdefault((r["network"], r["phase"]), []).append(float(r["rtt_ms"]))
k = 2.0
print(f"{'Net':3} {'T':>6} {'p':>7} {'dmin':>6} {'dbar':>6} {'sigma':>6} {'Phi':>6} {'LDT':>7} {'Power':>7} {'RPM':>6}")
for r in csv.DictReader(open(os.path.join(D, "iperf3_samples.csv"))):
    n = r["network"]
    T = float(r["sent_MB"]) * 8 / float(r["duration_s"])          # Mb/s
    p = float(r["datagrams_lost"]) / float(r["datagrams_sent"])
    dmin = min(pings[(n, "idle")])
    x = pings[(n, "loaded")]
    dbar = sum(x) / len(x)
    sigma = math.sqrt(sum((v - dbar) ** 2 for v in x) / len(x))         # population std, as ping mdev
    phi = (dbar + k * sigma) / dmin
    ldt = T * (1 - p) / phi
    print(f"{n:3} {T:6.2f} {p:7.4f} {dmin:6.1f} {dbar:6.1f} {sigma:6.2f} {phi:6.3f} {ldt:7.2f} {T/(dbar/1000):7.0f} {60000/dbar:6.0f}")
