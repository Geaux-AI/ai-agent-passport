"""Passport tools: fingerprint an agent's setup, sign a passport, check a signature.

Claude wrote this file, based on the original lab. Read it until you can explain it.
"""
import base64
import hashlib
import json
import uuid

from cryptography.exceptions import InvalidSignature


def canonical(obj):
    """Turn data into bytes the same way every time, so equal data always hashes the same."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def fingerprint(setup):
    """SHA-256 of the agent's exact setup. Change anything and this changes."""
    return hashlib.sha256(canonical(setup)).hexdigest()


def issue(private_key, setup, allowed, expires):
    """Sign a passport. `expires` is a time in seconds, like time.time() returns."""
    claims = {
        "id": uuid.uuid4().hex,         # every passport is unique, so one agent can be cancelled alone
        "agent": setup["name"],
        "version": setup["version"],
        "fingerprint": fingerprint(setup),
        "allowed": sorted(allowed),
        "expires": expires,
    }
    if isinstance(private_key, dict):       # several kinds of signature, see locks.py
        return {"claims": claims, "signatures": {
            kind: base64.b64encode(key.sign(canonical(claims))).decode() for kind, key in private_key.items()}}
    signature = base64.b64encode(private_key.sign(canonical(claims))).decode()
    return {"claims": claims, "signature": signature}


def signature_ok(public_key, passport):
    """True only if these exact claims were signed by our private key.

    With several keys, every one must match. The guard's own list decides which signatures
    are needed. The passport never gets a say, or a forger would just leave out the strong one.
    """
    try:
        if isinstance(public_key, dict):
            if not public_key:
                return False
            for kind, key in public_key.items():
                key.verify(base64.b64decode(passport["signatures"][kind], validate=True),
                           canonical(passport["claims"]))
            return True
        signature = base64.b64decode(passport["signature"], validate=True)
        public_key.verify(signature, canonical(passport["claims"]))
        return True
    except (InvalidSignature, ValueError, KeyError, TypeError):
        return False
