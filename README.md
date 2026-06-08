# XFedAgent

XFedAgent is a reproducible experiment framework for Proof-of-Validation federated learning in cross-chain edge-agent settings. The code follows the simulation-only scope described in the manuscript: local agents train models, a validation challenge gates accepted updates, reputations weight aggregation, relay events account for cross-chain finality, and energy is reported from a configurable power model.

## Quick Start

```bash
cd XFedAgent
python3 -m pip install -e .
python3 -m xfedagent validate-config --config configs/smoke.json
python3 -m xfedagent run --config configs/smoke.json --output results
```

The smoke run uses a deterministic synthetic ICU-style time-series generator. It is an execution-path test, not publication evidence. Full paper experiments should use `configs/full.json` with the processed MIMIC-III CSV on cloud hardware.

## Outputs

Each run writes:

- `config.json`: exact configuration used for the run.
- `rounds.csv`: round-level accuracy, AUC, F1, accepted updates, rejected updates, reputation state, and the per-round global-model Merkle root with its input-binding hash.
- `summary.json`: final metrics, the final global-model root, integrity counters, cross-chain relay accounting (quorum, per-update gas, finality), and modeled proof and energy statistics.
- `readiness_report.md`: human-readable assessment of smoke readiness versus full Q1 evidence requirements.
- `models/round_XXXX.pt`: per-round global-model snapshots, written only when `output.save_round_models` is enabled.

## Full Experiment Boundary

The framework does not bundle datasets, manuscript files, or generated LaTeX artifacts. The full configuration expects the MIMIC-III preprocessing output at `data/processed/mimic_mortality_24h.csv`. Keep raw and processed datasets outside version control and pass their location through configuration.

The default smoke proof backend is `software`, which verifies the PoV admission relation with Merkle commitments and deterministic challenge rotation. It is suitable for local framework validation and metric generation. Cryptographic proof generation for publication runs should be executed on the cloud environment with Circom/SnarkJS artifacts and recorded in the run manifest.
