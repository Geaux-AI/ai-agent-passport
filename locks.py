"""The signatures a passport needs. Changing the kind of lock means changing one line: IN_USE.

Two on purpose. Ed25519 is today's standard, and a big enough quantum computer could break it.
ML-DSA is the newer US standard (FIPS 204), designed to survive one. A forger has to beat both.
"""
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PrivateKey, MLDSA87PrivateKey

KINDS = {"ed25519": Ed25519PrivateKey, "ml-dsa-65": MLDSA65PrivateKey, "ml-dsa-87": MLDSA87PrivateKey}
IN_USE = ("ed25519", "ml-dsa-65")


def new_keys(kinds=IN_USE):
    """Private keys for signing passports. Only the person who approves agents holds these."""
    return {kind: KINDS[kind].generate() for kind in kinds}


def public(keys):
    """The matching public keys. The guard only needs these, and they can't sign anything."""
    return {kind: key.public_key() for kind, key in keys.items()}
