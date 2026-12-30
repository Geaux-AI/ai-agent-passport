import math

from passport import fingerprint, signature_ok


def is_expired(claims, now):
    # "Not a number" and "infinity" would never count as late, so refuse them outright.
    if not math.isfinite(claims["expires"]):
        return True
    return now >= claims["expires"]


def decide(public_key, passport, setup, action, now, cancelled=()):
    # 1. Is the signature real? Check first, because a fake passport can claim anything.
    if not signature_ok(public_key, passport):
        return False, "signature is not real"

    claims = passport["claims"]

    # Has someone cancelled this one passport?
    if claims.get("id") in cancelled:
        return False, "passport was cancelled"

    # 2. Is it too old?
    if is_expired(claims, now):
        return False, "passport is expired"

    # 3. Has the agent changed since it was approved?
    if claims["fingerprint"] != fingerprint(setup):
        return False, "agent changed since approval"

    # 4. Is this action on the list?
    if action not in claims["allowed"]:
        return False, "action is not allowed"

    return True, "all checks passed"