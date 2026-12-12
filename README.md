# LDT: Latency-Deflated Throughput

Code and data accompanying the paper "LDT: Latency-Deflated Throughput" (under review).

LDT combines throughput, loss and round-trip time into a single value in Mb/s. Its inputs come from `ping` and `iperf3`. The full definition and discussion are in the paper.

## Contents

```
hand_examples.py             worked examples
ldt_experiments.py           simulation experiments, part 1
ldt_revision_experiments.py  simulation experiments, part 2
field_measurements.py        processing of the field measurements
field_probe.js               browser script used to collect field data
data/                        sample and measured data
fig/topology.tex             topology figure (TikZ)
```

## Usage

```bash
pip install -r requirements.txt
python3 hand_examples.py
python3 ldt_experiments.py
python3 ldt_revision_experiments.py
python3 field_measurements.py
```

The scripts write their figures to `fig/` and their results to JSON files.

## Citation

If you use this code or data, please cite:

Nuha HH, Istiqfarri AQ, Hanifan A, Pahlevi RR. LDT: Latency-Deflated Throughput. *Computers, Materials & Continua*. 2026. Under review.

```bibtex
@article{nuha2026ldt,
  title   = {{LDT}: Latency-Deflated Throughput},
  author  = {Nuha, Hilal Hudan and Istiqfarri, Ayu Qatrunnada and Hanifan, Abdullah and Pahlevi, Rizka Reza},
  journal = {Computers, Materials \& Continua},
  year    = {2026},
  note    = {Under review}
}
```

## Contact

Hilal Hudan Nuha, Telkom University. hilalnuha@ieee.org
