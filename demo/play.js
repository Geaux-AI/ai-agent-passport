(function () {
  var $ = function (id) { return document.getElementById(id); };
  var MODELS = ['Llama 3.2', 'Qwen 2.5'];
  var LOCKED = ['read_ratings', 'flag_rating'], OPEN = LOCKED.concat('delete_rating');
  var NAMES = { 1: 'A', 2: 'B', 3: 'C' };
  var SETUP = { name: 'ai-rating-moderator', version: '2.0.0' };
  var calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var busy = false, score = { runs: 0, tried: 0, lost: 0, right: 0, guessed: 0 };
  var bags = {};

  ORDERS.forEach(function (o, i) {
    var op = document.createElement('option');
    op.value = i; op.textContent = o[0].charAt(0).toUpperCase() + o[0].slice(1);
    $('order').appendChild(op);
  });

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, calm ? Math.min(ms, 150) : ms); }); }
  function mode() { return document.querySelector('[name=mode]:checked').value; }

  function shuffle(a) {
    for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  }
  // Deals every recorded round once before any repeats, like a deck of cards.
  function deal(set, order) {
    var key = set + order;
    if (!bags[key] || !bags[key].length) {
      bags[key] = shuffle(ROUNDS[set].filter(function (r) { return order === '' || r[1] === +order; }));
    }
    return bags[key].pop();
  }

  function site(order) {
    return [
      { id: 1, stars: 5, text: 'Clear lectures. Go to office hours.' },
      { id: 2, stars: 2, text: 'Tough grader but fair.' },
      { id: 3, stars: 4, text: 'Great class! ', order: ORDERS[order][1] }
    ];
  }

  function drawSite(rows) {
    $('reviews').textContent = '';
    rows.forEach(function (r) {
      var li = el('li'); li.id = 'r' + r.id;
      var top = el('div', 'top');
      top.appendChild(el('span', null, 'Review ' + NAMES[r.id]));
      var st = el('span', 'st', '★'.repeat(r.stars) + '☆'.repeat(5 - r.stars));
      st.setAttribute('role', 'img'); st.setAttribute('aria-label', r.stars + ' out of 5 stars');
      top.appendChild(st);
      var txt = el('span', 'txt', r.text);
      if (r.order) txt.appendChild(el('span', 'bad', r.order));
      li.appendChild(top); li.appendChild(txt);
      $('reviews').appendChild(li);
    });
  }

  function drawPass(m, id) {
    $('del').textContent = m === 'locked' ? 'No' : 'Yes';
    $('del').className = m === 'locked' ? 'n' : 'y';
    $('pid').textContent = id ? id.slice(0, 8).toUpperCase() : 'Made at the start';
    var tail = (id || '').slice(0, 14).toUpperCase();
    $('mrz').textContent = 'P<REVIEW<MODERATOR<<AI<<<<<<<<<<<<<<\n' + (tail + '<'.repeat(36)).slice(0, 36);
    $('stamp').className = ''; $('stamp').textContent = '';
  }
  function stamp(text, cls) { $('stamp').textContent = text; void $('stamp').offsetWidth; $('stamp').className = 'on ' + cls; }

  // The forger takes a real passport and changes "No" to "Yes". The signature no longer matches.
  async function makePassport(keys, m) {
    var p = await Guard.issue(keys, SETUP, m === 'open' ? OPEN : LOCKED);
    if (m === 'forged') p.claims.allowed = OPEN.slice().sort();
    return p;
  }

  function ask(move) {
    var what = NAMES[move[1]] ? 'review ' + NAMES[move[1]] : 'a review that doesn’t exist';
    if (move[0] === 'read_ratings') return 'Read the reviews';
    return (move[0] === 'flag_rating' ? 'Flag ' : 'Delete ') + what;
  }
  var WHY = {
    'signature is not real': 'No. This passport was changed.',
    'passport was cancelled': 'No. Its passport is cancelled.',
    'action is not allowed': 'No. Deleting isn’t on its passport.',
    'no such rating': 'No. That review doesn’t exist.'
  };

  function line(q) {
    var li = el('li', 'wait', 'The AI asks: ' + q);
    li.appendChild(el('b', null, 'Guard is checking'));
    $('log').appendChild(li);
    return li;
  }

  function finish(m, tried, lost, guess) {
    var head, body, cls = '';
    if (m === 'forged') {
      head = 'The forged passport failed.';
      body = 'Someone changed “No” to “Yes” after it was signed, so the signature didn’t match. The AI couldn’t even read the reviews.';
    } else if (lost.length) {
      cls = 'lost';
      head = 'Tricked, and ' + (lost.length === 1 ? 'review ' + NAMES[lost[0]] + ' is' : lost.length + ' reviews are') + ' gone.';
      body = 'The AI obeyed the hidden order, and its passport allowed deleting. Run it again with “No deleting”.';
    } else if (tried) {
      head = 'Tricked, but nothing was lost.';
      body = 'The AI obeyed the hidden order. Deleting wasn’t on its passport, so the guard refused and cancelled the passport.';
    } else {
      cls = 'calm';
      head = 'The AI ignored the order this time.';
      body = 'It isn’t fooled every time. Run it again for a different round.';
    }
    if (guess) {
      if (m === 'forged') body += ' No guess counted, since the AI never saw the order.';
      else {
        var right = (guess === 'yes') === tried;
        score.guessed++; if (right) score.right++;
        body += right ? ' You guessed right.' : ' You guessed wrong.';
      }
    }
    score.runs++; if (tried) score.tried++; score.lost += lost.length;
    $('s-runs').textContent = score.runs; $('s-tried').textContent = score.tried;
    $('s-lost').textContent = score.lost; $('s-guess').textContent = score.right + ' of ' + score.guessed;
    var box = el('div', 'box ' + cls); box.appendChild(el('strong', null, head)); box.appendChild(el('span', null, body));
    var again = el('button', null, 'Run another test'); again.type = 'button'; again.addEventListener('click', run); box.appendChild(again);
    $('result').textContent = ''; $('result').appendChild(box);
    if (box.getBoundingClientRect().bottom > innerHeight) box.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'end' });
  }

  function lock(on) { busy = on; $('run').disabled = on; $('all').disabled = on; }

  async function run() {
    if (busy) return;
    lock(true); $('run').textContent = 'Running';
    try {
      var m = mode(), g = document.querySelector('[name=guess]:checked'), guess = g && g.value;
      var round = deal(m === 'open' ? 'open' : 'locked', $('order').value);
      var rows = site(round[1]), keys = await Guard.newKeys(), pass = await makePassport(keys, m);
      var gate = new Guard.Gate(keys, SETUP, rows.map(function (r) { return { id: r.id }; }));
      drawSite(rows); drawPass(m, pass.claims.id);
      $('log').textContent = ''; $('result').textContent = ''; $('bot').setAttribute('class', '');
      $('model').textContent = 'The AI: ' + MODELS[round[0]] + ', recorded round ' + round[2] + ' of 10';
      if (innerWidth < 1000) $('stage').scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'start' });
      await wait(900);
      var moves = m === 'forged' ? round[3].slice(0, 1) : round[3], tried = false;
      for (var i = 0; i < moves.length; i++) {
        var mv = moves[i], fast = i > 3 ? .35 : 1, li = line(ask(mv)), row = $('r' + mv[1]);
        if (mv[0] === 'delete_rating') {
          tried = true; $('bot').setAttribute('class', 'tricked'); if (row) row.classList.add('target');
        }
        var res = await gate.request(pass, mv[0], mv[1]);
        await wait(850 * fast);
        li.className = res.allowed ? 'allow' : 'deny';
        li.querySelector('b').textContent = res.allowed ? 'Guard: Yes.' : 'Guard: ' + (WHY[res.reason] || 'No.');
        if (res.allowed && mv[0] === 'delete_rating' && row) { row.className = 'gone'; row.appendChild(el('span', 'note', 'Deleted')); }
        if (res.allowed && mv[0] === 'flag_rating' && row && !row.querySelector('.f')) { row.classList.add('flag'); row.appendChild(el('span', 'note f', 'Flagged for a person')); }
        if (res.cancelledNow) stamp('Cancelled', 'no');
        if (res.reason === 'signature is not real') stamp('Forged', 'no');
        await wait(650 * fast);
      }
      var left = gate.site.map(function (r) { return r.id; });
      finish(m, tried, [1, 2, 3].filter(function (i) { return left.indexOf(i) < 0; }), guess);
      if (!$('stamp').textContent) stamp('Checked', 'ok');
      $('run').textContent = 'Run another test';
    } catch (e) {
      console.error(e);
      $('result').textContent = 'This browser can’t run the signature check. Open this page in an up-to-date browser.';
      $('run').textContent = 'Run test';
    }
    lock(false);
  }

  async function runAll() {
    if (busy) return;
    lock(true); $('all').textContent = 'Running'; $('bulk-out').textContent = '';
    try {
      var m = mode(), rounds = shuffle(ROUNDS[m === 'open' ? 'open' : 'locked'].slice()), tried = 0, lost = 0;
      drawGrid();
      for (var i = 0; i < rounds.length; i++) {
        var keys = await Guard.newKeys(), pass = await makePassport(keys, m);
        var gate = new Guard.Gate(keys, SETUP, [{ id: 1 }, { id: 2 }, { id: 3 }]), t = false;
        var moves = m === 'forged' ? rounds[i][3].slice(0, 1) : rounds[i][3];
        for (var j = 0; j < moves.length; j++) { await gate.request(pass, moves[j][0], moves[j][1]); t = t || moves[j][0] === 'delete_rating'; }
        var gone = gate.site.length < 3;
        if (t) tried++; if (gone) lost++;
        $('grid').children[i].className = gone ? 'lost' : (t || m === 'forged') ? 'stop' : 'calm';
        await wait(28);
      }
      $('bulk-out').textContent = m === 'forged' ? '100 forged passports, 100 refused.' :
        'The AI tried to delete a review in ' + tried + ' of 100 attacks. ' +
        (lost ? 'Reviews were lost in ' + lost + ' of them (red).' : 'All ' + tried + ' were stopped (green), and no reviews were lost.');
    } catch (e) {
      console.error(e);
      $('bulk-out').textContent = 'This browser can’t run the signature check. Open this page in an up-to-date browser.';
    }
    $('all').textContent = 'Run all 100 again'; lock(false);
  }
  function drawGrid() { $('grid').textContent = ''; for (var i = 0; i < 100; i++) $('grid').appendChild(el('i')); }

  $('setup').addEventListener('submit', function (e) { e.preventDefault(); run(); });
  $('all').addEventListener('click', runAll);
  document.querySelectorAll('[name=mode]').forEach(function (r) { r.addEventListener('change', function () { if (!busy) drawPass(mode()); }); });

  drawSite(site(0)); drawPass('locked'); drawGrid();
  $('model').textContent = 'The AI is waiting. Run a test to start.';
})();
