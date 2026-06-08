# XFedAgent

XFedAgent is a reproducible experiment framework for Proof-of-Validation federated learning in cross-chain edge-agent settings. Local agents train models, a validation challenge gates accepted updates, reputations weight aggregation, relay events account for cross-chain finality, and energy is reported from a configurable power model.

## Quick Start

```bash
cd XFedAgent
python3 -m pip install -e .
python3 -m xfedagent validate-config --config configs/full.json
python3 -m xfedagent run --config configs/full.json --output results
```

The run reads the experiment configuration from `configs/full.json`, including the dataset location, federation schedule, Proof-of-Validation parameters, cross-chain relay topology, and the energy power model.

## Outputs

Each run writes:

- `config.json`: exact configuration used for the run.
- `rounds.csv`: round-level accuracy, AUC, F1, accepted updates, rejected updates, reputation state, and the per-round global-model Merkle root with its input-binding hash.
- `summary.json`: final metrics, the final global-model root, integrity counters, cross-chain relay accounting (quorum, per-update gas, finality), and modeled proof and energy statistics.
- `models/round_XXXX.pt`: per-round global-model snapshots, written only when `output.save_round_models` is enabled.

## Tests

```bash
PYTHONPATH=src python3 -m pytest -q
```
