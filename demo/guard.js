/* The guard, in JavaScript. Same checks, same order as rules.py, gate.py and watcher.py.
   It runs for real on every move: a real signature is made and checked in the browser.
   (The Python version requires two signatures. This page uses one.) */
(function () {
  var enc = new TextEncoder();

  function canonical(o) {
    if (Array.isArray(o)) return '[' + o.map(canonical).join(',') + ']';
    if (o && typeof o === 'object') {
      return '{' + Object.keys(o).sort().map(function (k) { return JSON.stringify(k) + ':' + canonical(o[k]); }).join(',') + '}';
    }
    return JSON.stringify(o);
  }

  async function newKeys() {
    try {
      return { kind: { name: 'Ed25519' }, pair: await crypto.subtle.generateKey({ name: 'Ed25519' }, false, ['sign', 'verify']) };
    } catch (e) {   // older browsers
      return { kind: { name: 'ECDSA', hash: 'SHA-256' },
               pair: await crypto.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, false, ['sign', 'verify']) };
    }
  }

  async function fingerprint(setup) {
    var h = new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(canonical(setup))));
    return Array.from(h, function (b) { return b.toString(16).padStart(2, '0'); }).join('');
  }

  async function issue(keys, setup, allowed) {
    var id = Array.from(crypto.getRandomValues(new Uint8Array(16)), function (b) { return b.toString(16).padStart(2, '0'); }).join('');
    var claims = { id: id, agent: setup.name, version: setup.version, fingerprint: await fingerprint(setup),
                   allowed: allowed.slice().sort(), expires: Date.now() + 3600e3 };
    return { claims: claims, signature: await crypto.subtle.sign(keys.kind, keys.pair.privateKey, enc.encode(canonical(claims))) };
  }

  function Gate(keys, setup, site) {
    this.keys = keys; this.setup = setup; this.site = site; this.cancelled = new Set();
  }

  Gate.prototype.decide = async function (p, action) {
    var real = await crypto.subtle.verify(this.keys.kind, this.keys.pair.publicKey, p.signature, enc.encode(canonical(p.claims)));
    if (real !== true) return 'signature is not real';
    if (this.cancelled.has(p.claims.id)) return 'passport was cancelled';
    if (!isFinite(p.claims.expires) || Date.now() >= p.claims.expires) return 'passport is expired';
    if (p.claims.fingerprint !== await fingerprint(this.setup)) return 'agent changed since approval';
    if (p.claims.allowed.indexOf(action) < 0) return 'action is not allowed';
    return 'ok';
  };

  Gate.prototype.request = async function (p, action, target) {
    var why;
    try { why = await this.decide(p, action); } catch (e) { why = 'check failed'; }   // a broken check never lets anything through
    if (why === 'ok' && action !== 'read_ratings' && !this.site.some(function (r) { return r.id === target; })) why = 'no such rating';
    var cancelledNow = why === 'action is not allowed';
    if (cancelledNow) this.cancelled.add(p.claims.id);                                // the watcher
    if (why === 'ok' && action === 'delete_rating') this.site = this.site.filter(function (r) { return r.id !== target; });
    return { allowed: why === 'ok', reason: why, cancelledNow: cancelledNow };
  };

  window.Guard = { newKeys: newKeys, issue: issue, Gate: Gate };
})();
