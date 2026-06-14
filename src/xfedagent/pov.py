"""Software Proof-of-Validation backend.

The model weights and the validation subset are each bound to a single
commitment over the whole quantised vector, matching the in-circuit
construction (one streaming hash, no Merkle indirection or selective opening).
This software backend uses SHA3-256 as a stand-in for the Poseidon-2 sponge
that the Circom circuit uses; both are collision-resistant 256-bit commitments,
and the substitution keeps the simulation free of a native field-arithmetic
dependency without changing the commitment's binding semantics.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import asdict, dataclass
import time

import numpy as np
import torch

from .commitments import array_payload, digest_bytes, quantize_vector
from .config import ModelConfig, PoVConfig
from .metrics import BinaryMetrics
from .model import TorchModel, state_to_vector


@dataclass(frozen=True)
class ValidationChallenge:
    round_index: int
    indices: np.ndarray
    seed_material: str
    validation_root: str


@dataclass(frozen=True)
class ProofTranscript:
    client_id: int
    round_index: int
    model_root: str
    validation_root: str
    proof_hash: str
    accuracy: float
    threshold: float
    copy_distance: float
    accepted: bool
    backend: str
    proof_seconds: float
    modeled_proof_seconds: float

    def to_dict(self) -> dict:
        return asdict(self)


class ValidationRotator:
    def __init__(self, cfg: PoVConfig, pool_x: np.ndarray, pool_y: np.ndarray) -> None:
        self.cfg = cfg
        self.pool_x = pool_x
        self.pool_y = pool_y

    def challenge(self, round_index: int, master_seed: int) -> ValidationChallenge:
        seed_material = digest_bytes(f"{master_seed}:{round_index}:{self.cfg.rotation}".encode("utf-8"), self.cfg.hash_algorithm)
        seed = int(seed_material[:16], 16)
        rng = np.random.default_rng(seed)
        indices = rng.choice(self.pool_y.size, size=self.cfg.validation_size, replace=False)
        payload = array_payload(self.pool_x[indices]) + array_payload(self.pool_y[indices])
        root = digest_bytes(payload, self.cfg.hash_algorithm)
        return ValidationChallenge(round_index=round_index, indices=indices, seed_material=seed_material, validation_root=root)

    def data_for(self, challenge: ValidationChallenge) -> tuple[np.ndarray, np.ndarray]:
        return self.pool_x[challenge.indices], self.pool_y[challenge.indices]


class SoftwarePoVBackend:
    def __init__(self, cfg: PoVConfig, model_cfg: ModelConfig) -> None:
        if cfg.backend != "software":
            raise ValueError("SoftwarePoVBackend requires backend=software")
        self.cfg = cfg
        self.model_cfg = model_cfg

    def prove(
        self,
        client_id: int,
        round_index: int,
        model: TorchModel,
        global_state: OrderedDict[str, torch.Tensor],
        client_state: OrderedDict[str, torch.Tensor],
        challenge: ValidationChallenge,
        validation_x: np.ndarray,
        validation_y: np.ndarray,
    ) -> tuple[ProofTranscript, BinaryMetrics]:
        start = time.perf_counter()
        metrics = model.evaluate_state(client_state, validation_x, validation_y)
        vector = state_to_vector(client_state)
        quantized, scale = quantize_vector(vector, self.model_cfg.quantization_bits)
        model_payload = array_payload(quantized) + np.asarray([scale], dtype=np.float64).tobytes()
        model_root = digest_bytes(model_payload, self.cfg.hash_algorithm)
        copy_distance = float(np.linalg.norm(vector - state_to_vector(global_state)))
        accepted = bool(metrics.accuracy + self.cfg.tolerance >= self.cfg.threshold and copy_distance >= self.model_cfg.copy_epsilon)
        transcript_payload = (
            str(client_id).encode("ascii")
            + str(round_index).encode("ascii")
            + bytes.fromhex(model_root)
            + bytes.fromhex(challenge.validation_root)
            + f"{metrics.accuracy:.12f}:{self.cfg.threshold:.12f}:{copy_distance:.12f}".encode("ascii")
        )
        proof_hash = digest_bytes(transcript_payload, self.cfg.hash_algorithm)
        proof_seconds = time.perf_counter() - start
        modeled = self.cfg.proof_seconds_per_sample * self.cfg.validation_size
        transcript = ProofTranscript(
            client_id=client_id,
            round_index=round_index,
            model_root=model_root,
            validation_root=challenge.validation_root,
            proof_hash=proof_hash,
            accuracy=metrics.accuracy,
            threshold=self.cfg.threshold,
            copy_distance=copy_distance,
            accepted=accepted,
            backend=self.cfg.backend,
            proof_seconds=proof_seconds,
            modeled_proof_seconds=modeled,
        )
        return transcript, metrics
