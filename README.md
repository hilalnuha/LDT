# LDT: Latency-Deflated Throughput

Code and data for the paper **"LDT: Latency-Deflated Throughput"** by Hilal Hudan Nuha, Ayu Qatrunnada Istiqfarri, Abdullah Hanifan and Rizka Reza Pahlevi (School of Computing, Telkom University, Indonesia).

LDT is a network performance metric in bits per second. It deflates the delivered throughput by how much the round-trip time (RTT) is inflated under load. All of its inputs are printed by the standard `ping` and `iperf3` tools, so it can be computed by hand.

## The metric

```
LDT_k   = T * (1 - p) * d_min / (d_avg + k * sigma)        default k = 2
LDT_(q) = T * (1 - p) * d_min / d_q                        q-th percentile of the loaded RTT
LDT-A_k = LDT_k * min(1, D_b / (d_avg + k * sigma))        D_b = application RTT budget, e.g. 300 ms
```

The ratio `Phi_k = (d_avg + k * sigma) / d_min >= 1` is the delay-inflation factor.

| Symbol | Meaning | How to measure |
|---|---|---|
| `T` | throughput (Mb/s) | TCP: `iperf3` receiver goodput. UDP (`iperf3 -u`): sending rate |
| `p` | undelivered fraction | TCP: `0`, because goodput already reflects retransmissions. UDP: datagram loss ratio. ICMP (ping) loss is a diagnostic only |
| `d_min` | minimum RTT (ms) | `ping -c 50 -i 0.2` on the idle path; with several tests, take the smallest RTT of the whole session |
| `d_avg`, `sigma` | mean and standard deviation of the loaded RTT (ms) | `avg` and `mdev` of `ping -i 0.2 -c 100` run while `iperf3 -t 30` is running |
| `d_q` | q-th percentile of the loaded RTT (ms) | from the raw ping samples (use `q = 95`) |
| `D_b` | RTT budget of the application (ms) | 300 ms for conversational use (ITU-T G.114 one-way limit of 150 ms); 100 ms for gaming |

**Which variant to report.**
- **`LDT_2`:** when only ping's summary line is available.
- **`LDT_(95)`:** when raw RTT samples are available; it is more robust to rare delay spikes.
- **`LDT-A_2`:** together with LDT, when you compare paths of very different length (for example fibre against a satellite link).

### Worked example (hand calculation)

A UDP test sends 300 MB in 30 s, and 200 of 200,000 datagrams are lost. The minimum idle RTT is 20 ms. The ten loaded RTT samples have a mean of 24 ms and a standard deviation of 2 ms.

```
T     = 300 MB * 8 / 30 s           = 80 Mb/s
p     = 200 / 200000                = 0.001
Phi_2 = (24 + 2*2) / 20             = 1.4
LDT_2 = 80 * (1 - 0.001) / 1.4      = 57.09 Mb/s
```

`hand_examples.py` reproduces this example and two more from the CSV files in `data/`.

## Experiments

The paper reports nine experiments.

| ID | Experiment | What it shows | Script |
|---|---|---|---|
| E1 | Five illustrative access links (FTTH, bloated cable, 4G LTE, LEO and GEO satellite) | Throughput ranks the 450 Mb/s bloated cable link first; LDT ranks it last. LDT-A also penalises the long GEO path | `ldt_experiments.py` |
| E2 | Fluid TCP Reno model over a 100 Mb/s, 40 ms bottleneck; drop-tail buffer of 0.1–8 BDP or a 5 ms AQM | Throughput favours the largest buffer (329 ms mean RTT); LDT favours 0.1–0.25 BDP or the AQM. Also gives the closed-form M/M/1 optimum `rho* = 1 + c - sqrt(c^2 + c)` | `ldt_experiments.py` |
| E3 | Kendall rank correlation over 2000 random scenarios | LDT reverses the throughput ranking in 15.5% of random scenario pairs and is not redundant with power, RPM or the E-model R-factor | `ldt_experiments.py` |
| E4 | Number of ping probes needed | 20 probes give a median LDT error below 2.4% | `ldt_experiments.py` |
| E5 | Tail weight `k` and tail shape (exponential, lognormal, Pareto, bimodal) | Rankings agree with the 95th/99th-percentile variants at Kendall tau ≥ 0.946; `mean + 2 sigma` underestimates multimodal tails | `ldt_revision_experiments.py` |
| E6 | Estimator of `d_min` (sample minimum against the 5th/10th percentile) | The minimum has the smallest bias and spread; on a shared network, use the session minimum | `ldt_revision_experiments.py` |
| E7 | Four CUBIC flows with 0–2% random loss | Loss acts through the goodput; the retransmission double count is at most 2.0% | `ldt_revision_experiments.py` |
| E8 | Four concurrent Reno, CUBIC or BBR-like flows over buffers of 0.25–4 BDP | Equal throughput, but LDT ranks CUBIC/Reno first in shallow buffers and BBR-like first in deep buffers | `ldt_revision_experiments.py` |
| E9 | Real measurements: 6 runs on the Telkom University campus network (AS133357) against a Cloudflare server in Singapore, 24 Nov 2026 | Stable goodput of about 32 Mb/s, but a 14–19-fold delay inflation, so LDT is only 2.1–2.5 Mb/s. LDT ranks upload above download; throughput does not | `field_measurements.py` (data from `field_probe.js`) |

E1–E8 use analytical or fluid models with a fixed random seed (2026), so their results are reproducible. E9 uses real data that is published unmodified in `data/field_runs.json`.

## Repository contents

```
README.md                    this file
CITATION.cff                 citation metadata
requirements.txt             Python dependencies
hand_examples.py             hand-calculated examples (Section 2.5 of the paper)
ldt_experiments.py           experiments E1-E4 and their figures
ldt_revision_experiments.py  experiments E5-E8 and their figures
field_measurements.py        experiment E9 (real measurements)
field_probe.js               browser script that collected the E9 data
data/ping_samples.csv        ping samples of the hand-calculated examples
data/iperf3_samples.csv      iperf3 summaries of the hand-calculated examples
data/field_runs.json         raw RTT and throughput samples of E9
fig/topology.tex             TikZ source of the topology figure (Figure 1)
```

## How to run

Python 3.9 or later is needed.

```bash
pip install -r requirements.txt

python3 hand_examples.py               # prints the hand-calculated table
python3 ldt_experiments.py             # E1-E4, writes fig/*.pdf and results.json
python3 ldt_revision_experiments.py    # E5-E8 (about 2 minutes), writes results_revision.json
python3 field_measurements.py          # E9, writes fig/fig_field.pdf and results_field.json
pdflatex fig/topology.tex              # topology figure (needs a LaTeX installation)
```

### Collecting your own field data (E9)

1. Open https://speed.cloudflare.com/ in Chrome.
2. Open the developer console and paste the contents of `field_probe.js`.
3. Each run takes about 80 s: 60 idle RTT probes, then 20 s of download and 20 s of upload over 4 parallel TCP streams, with RTT probes every 150 ms. Results accumulate in `window.__ldtRuns`.
4. Save them with `copy(JSON.stringify(window.__ldtRuns))` and put the array under `"runs"` in `data/field_runs.json`.

The browser probes are HTTP requests, not ICMP. The RTT is measured from request start to the first response byte, minus the server processing time. Six runs transfer roughly 0.5 GB.

## Citation

The paper is under review at *Computers, Materials & Continua* (Tech Science Press, manuscript 95950). Please cite it as follows; this entry will be updated with volume, pages and DOI after publication.

Nuha HH, Istiqfarri AQ, Hanifan A, Pahlevi RR. LDT: Latency-Deflated Throughput. *Computers, Materials & Continua*. 2026. Under review.

```bibtex
@article{nuha2026ldt,
  title   = {{LDT}: Latency-Deflated Throughput},
  author  = {Nuha, Hilal Hudan and Istiqfarri, Ayu Qatrunnada and Hanifan, Abdullah and Pahlevi, Rizka Reza},
  journal = {Computers, Materials \& Continua},
  publisher = {Tech Science Press},
  year    = {2026},
  note    = {Under review},
  url     = {https://github.com/hilalnuha/LDT}
}
```

## Contact

Hilal Hudan Nuha, School of Computing, Telkom University, Bandung, Indonesia. Email: hilalnuha@ieee.org. ORCID: [0000-0002-3018-6788](https://orcid.org/0000-0002-3018-6788).
