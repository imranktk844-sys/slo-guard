# SLO Guard

[![Reliability checks](https://github.com/imranktk844-sys/slo-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/imranktk844-sys/slo-guard/actions/workflows/ci.yml)

Should a deployment proceed if every request succeeds but the response times are too slow? SLO Guard checks both conditions and returns an exit code that a CI job can use to stop a rollout.

## Try it locally

Use Python 3.10 or newer. The tool uses only the standard library.

```sh
git clone https://github.com/imranktk844-sys/slo-guard.git
cd slo-guard
python -m unittest -v
python guard.py sample.csv --minimum 10
python guard.py sample.csv --minimum 10 --p95-ms 150
```

On Windows you can replace `python` with `py -3`. On Linux use `python3`.

The ten synthetic requests have 100% availability and a p95 of 190 ms. With the default 300 ms limit they pass. The last command deliberately blocks the release.

| Exit | Meaning | Pipeline action |
| --- | --- | --- |
| 0 | Both objectives met | Continue |
| 1 | Availability or latency missed | Stop and inspect failed_checks |
| 2 | Invalid input or too few requests | Fix data collection before retrying |

## Use your own measurements

Export one representative time window from a load test. Keep only the two columns below and omit client identifiers, URLs and credentials.

```csv
status,latency_ms
200,94.5
503,410
```

Run this step after collecting data and before deployment.

```sh
python guard.py window.csv --minimum 1000 --availability 99.9 --p95-ms 300
```

- **Availability** counts 5xx responses as failures. A 4xx response counts as served. Only final statuses from 200 through 599 are accepted.
- **Error budget** is the whole number of failures allowed in this window minus the observed failures. At 99.9% over 1,000 requests, one failure is allowed. A negative value blocks the release.
- **Latency** is the nearest-rank 95th percentile across all rows, including errors. A value exactly at the limit passes.
- **Sample size** defaults to 100. The demo lowers this threshold for illustration. With ten samples the p95 is the maximum.

The workflow runs seven unit tests and checks both demo outcomes on pushes and pull requests. It does not deploy a service. The CLI reads a single CSV into memory and sorts the response times. It cannot detect requests missing from the export, so track timeouts separately.
