# LDT: Latency-Deflated Throughput

Code and data accompanying the paper "LDT: Latency-Deflated Throughput" (under review).

LDT combines throughput, loss and round-trip time into a single value in Mb/s. Its inputs come from `ping` and `iperf3`. The full definition and discussion are in the paper.

## Usage

```python
from ldt import ldt, ldt_from_samples

ldt(T=80, p=0.001, d_min=20, d_avg=24, sigma=2)   # 57.09 Mb/s
```

Running `python3 ldt.py` prints this example and the examples computed from `data/`. Only the Python standard library is needed.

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
