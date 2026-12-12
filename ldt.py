"""Latency-Deflated Throughput (LDT)."""
import csv
import math
import os


def ldt(T, p, d_min, d_avg, sigma, k=2.0):
    return T * (1.0 - p) * d_min / (d_avg + k * sigma)


def ldt_from_samples(T, p, idle_rtt, loaded_rtt, k=2.0):
    n = len(loaded_rtt)
    d_avg = sum(loaded_rtt) / n
    sigma = math.sqrt(sum((x - d_avg) ** 2 for x in loaded_rtt) / n)
    return ldt(T, p, min(idle_rtt), d_avg, sigma, k)


if __name__ == "__main__":
    print(f"LDT = {ldt(80, 0.001, 20, 24, 2):.2f} Mb/s")

    D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    rtt = {}
    for r in csv.DictReader(open(os.path.join(D, "ping_samples.csv"))):
        rtt.setdefault((r["network"], r["phase"]), []).append(float(r["rtt_ms"]))
    for r in csv.DictReader(open(os.path.join(D, "iperf3_samples.csv"))):
        n = r["network"]
        T = float(r["sent_MB"]) * 8 / float(r["duration_s"])
        p = float(r["datagrams_lost"]) / float(r["datagrams_sent"])
        print(f"{n}: LDT = {ldt_from_samples(T, p, rtt[(n, 'idle')], rtt[(n, 'loaded')]):.2f} Mb/s")
