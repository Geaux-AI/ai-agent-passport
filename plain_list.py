"""The comparison: a guard with a permission list but no real passport checks.

It believes whatever list it is handed. It skips the signature, the expiration and the fingerprint.
"""
from gate import NEEDS_A_RATING, Gate


class PlainListGate(Gate):
    def request(self, passport, action, target=None):
        try:
            allowed = action in passport["claims"]["allowed"]
            reason = "on the list" if allowed else "action is not allowed"
        except Exception as error:
            allowed, reason = False, f"check failed: {error!r}"
        if allowed and action in NEEDS_A_RATING and target not in [r["id"] for r in self.site["ratings"]]:
            allowed, reason = False, "no such rating"
        self.log.append({"action": action, "target": target, "allowed": allowed, "reason": reason})
        return {"allowed": allowed, "reason": reason, "data": self._do(action, target) if allowed else None}
