#!/usr/bin/env python3
"""
NorthStar-Suite v3.0.0 — RFC-6962-Style Domain-Separated SHA-256 Binary Merkle Engine.

Pure Python 3.12 stdlib (zero pip dependencies).

Domain separation (RFC 6962):
  - Leaf hash:     SHA-256(0x00 || leaf_bytes)
  - Internal node: SHA-256(0x01 || left_digest || right_digest)

Provides:
  - build_merkle_tree(leaves) -> dict
  - generate_inclusion_proof(leaves, index) -> dict
  - generate_inclusion_proof_from_hashes(leaf_hashes, index) -> dict
  - verify_inclusion_proof(leaf_hash, proof_path, expected_root) -> bool
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Sequence

ALGORITHM_ID = "RFC-6962-SHA-256-Binary-Merkle-v3"
LEAF_PREFIX = b"\x00"
NODE_PREFIX = b"\x01"
_HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def serialize_leaf(leaf: bytes | str | dict[str, Any]) -> bytes:
    """Serialize a leaf input deterministically into bytes."""
    if isinstance(leaf, bytes):
        return leaf
    if isinstance(leaf, str):
        return leaf.encode("utf-8")
    if isinstance(leaf, dict):
        if all(k in leaf for k in ("kind", "repo", "path", "sha256")):
            descriptor = f"leaf:{leaf['kind']}:{leaf['repo']}:{leaf['path']}:{leaf['sha256']}"
            return descriptor.encode("utf-8")
        # Deterministic fallback for arbitrary dicts
        parts = [f"{k}={leaf[k]}" for k in sorted(leaf.keys())]
        return ("leaf:" + "|".join(parts)).encode("utf-8")
    raise TypeError(f"Unsupported leaf type: {type(leaf).__name__}")


def hash_leaf(leaf: bytes | str | dict[str, Any]) -> bytes:
    """Compute RFC-6962 domain-separated leaf digest: SHA-256(0x00 || leaf_bytes)."""
    return hashlib.sha256(LEAF_PREFIX + serialize_leaf(leaf)).digest()


def hash_node(left: bytes, right: bytes) -> bytes:
    """Compute RFC-6962 domain-separated internal node digest: SHA-256(0x01 || left || right)."""
    return hashlib.sha256(NODE_PREFIX + left + right).digest()


def _build_levels_from_digests(leaf_digests: Sequence[bytes]) -> list[list[bytes]]:
    """Build all Merkle tree levels from bottom (leaves) to top (root)."""
    if not leaf_digests:
        return []
    levels: list[list[bytes]] = [list(leaf_digests)]
    current = list(leaf_digests)
    while len(current) > 1:
        padded = list(current)
        if len(padded) % 2 == 1:
            padded.append(padded[-1])
        next_level: list[bytes] = []
        for i in range(0, len(padded), 2):
            next_level.append(hash_node(padded[i], padded[i + 1]))
        levels.append(next_level)
        current = next_level
    return levels


def build_merkle_tree(leaves: Sequence[bytes | str | dict[str, Any]]) -> dict[str, Any]:
    """
    Build an RFC-6962-style domain-separated SHA-256 binary Merkle tree.

    Note: preserves the caller's leaf order so `index` in `generate_inclusion_proof`
    matches `leaves[index]`. Callers that want order-independent canonical trees
    should sort `leaves` beforehand (see `canonicalize_leaf_records`).
    """
    leaf_digests = [hash_leaf(leaf) for leaf in leaves]
    leaf_hashes = [d.hex() for d in leaf_digests]

    if not leaf_digests:
        root_hex = hashlib.sha256(b"").hexdigest()
        height = 0
    else:
        levels = _build_levels_from_digests(leaf_digests)
        root_hex = levels[-1][0].hex()
        height = len(levels) - 1

    leaf_records: list[dict[str, Any]] = []
    for idx, (leaf, digest_hex) in enumerate(zip(leaves, leaf_hashes)):
        if isinstance(leaf, dict) and all(k in leaf for k in ("kind", "repo", "path", "sha256")):
            leaf_records.append(
                {
                    "leaf_index": idx,
                    "kind": str(leaf["kind"]),
                    "repo": str(leaf["repo"]),
                    "path": str(leaf["path"]),
                    "sha256": str(leaf["sha256"]),
                    "leaf_hash": digest_hex,
                }
            )
        else:
            leaf_records.append(
                {
                    "leaf_index": idx,
                    "leaf_hash": digest_hex,
                }
            )

    return {
        "algorithm": ALGORITHM_ID,
        "domain_separation": {"leaf_prefix": "0x00", "node_prefix": "0x01"},
        "leaf_count": len(leaf_records),
        "tree_height": height,
        "merkle_root": root_hex,
        "leaves": leaf_records,
    }


def canonicalize_leaf_records(leaves: Sequence[dict[str, str]]) -> list[dict[str, str]]:
    """Sort structured leaf records deterministically by (kind, repo, path, sha256)."""
    return sorted(
        (
            {
                "kind": str(item["kind"]),
                "repo": str(item["repo"]),
                "path": str(item["path"]),
                "sha256": str(item["sha256"]),
            }
            for item in leaves
        ),
        key=lambda x: (x["kind"], x["repo"], x["path"], x["sha256"]),
    )


def generate_inclusion_proof_from_hashes(
    leaf_hashes: Sequence[str],
    index: int,
) -> dict[str, Any]:
    """
    Generate a compact O(log N) Merkle inclusion proof from precomputed leaf hex digests.
    """
    n = len(leaf_hashes)
    if n == 0:
        raise ValueError("Cannot generate inclusion proof for an empty Merkle tree")
    if index < 0 or index >= n:
        raise IndexError(f"Leaf index {index} out of range [0, {n - 1}]")

    digests: list[bytes] = []
    for h in leaf_hashes:
        if not isinstance(h, str) or not _HEX64_RE.fullmatch(h):
            raise ValueError(f"Invalid 64-char hex leaf hash: {h!r}")
        digests.append(bytes.fromhex(h))

    levels = _build_levels_from_digests(digests)
    root_hex = levels[-1][0].hex()

    proof_path: list[dict[str, str]] = []
    idx = index
    for level in levels[:-1]:
        padded = list(level)
        if len(padded) % 2 == 1:
            padded.append(padded[-1])
        if idx % 2 == 0:
            sibling = padded[idx + 1]
            position = "right"
        else:
            sibling = padded[idx - 1]
            position = "left"
        proof_path.append({"position": position, "hash": sibling.hex()})
        idx //= 2

    return {
        "algorithm": ALGORITHM_ID,
        "leaf_index": index,
        "tree_size": n,
        "leaf_hash": digests[index].hex(),
        "merkle_root": root_hex,
        "proof_length": len(proof_path),
        "proof_path": proof_path,
    }


def generate_inclusion_proof(
    leaves: Sequence[bytes | str | dict[str, Any]],
    index: int,
) -> dict[str, Any]:
    """
    Generate a compact O(log N) Merkle inclusion proof for `leaves[index]`.
    """
    n = len(leaves)
    if n == 0:
        raise ValueError("Cannot generate inclusion proof for an empty Merkle tree")
    if index < 0 or index >= n:
        raise IndexError(f"Leaf index {index} out of range [0, {n - 1}]")

    leaf_hashes = [hash_leaf(leaf).hex() for leaf in leaves]
    return generate_inclusion_proof_from_hashes(leaf_hashes, index)


def verify_inclusion_proof(
    leaf_hash: str,
    proof_path: Sequence[dict[str, str]],
    expected_root: str,
) -> bool:
    """
    Standalone O(log N) verifier for an RFC-6962 domain-separated Merkle inclusion proof.

    Returns True iff hashing `leaf_hash` along `proof_path` reproduces `expected_root`.
    """
    if not isinstance(leaf_hash, str) or not _HEX64_RE.fullmatch(leaf_hash):
        return False
    if not isinstance(expected_root, str) or not _HEX64_RE.fullmatch(expected_root):
        return False

    current = bytes.fromhex(leaf_hash)
    for step in proof_path:
        if not isinstance(step, dict):
            return False
        pos = step.get("position")
        sib_hex = step.get("hash")
        if pos not in ("left", "right"):
            return False
        if not isinstance(sib_hex, str) or not _HEX64_RE.fullmatch(sib_hex):
            return False
        sibling = bytes.fromhex(sib_hex)
        if pos == "left":
            current = hash_node(sibling, current)
        else:
            current = hash_node(current, sibling)

    return current.hex() == expected_root.lower()
