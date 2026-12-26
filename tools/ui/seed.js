/* For screenshots and tests of member pages: signs up a fresh account, casts a mood for a character of an example book,
   says how far it has read, and collects the addresses. Resolves to window.SEED {key: full address}. */
(async function () {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 40000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
    throw new Error('timed out waiting for: ' + what + ' at ' + location.hash);
  }
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  const shown = (el) => el && el.getClientRects().length > 0;
  function type(input, value) {
    input.focus(); input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true })); input.blur();
  }
  async function visit(hash) {
    if (location.hash !== hash) { window.UI_READY = false; location.hash = hash; }
    await until(() => window.UI_READY && location.hash === hash, hash); await sleep(300);
  }
  const button = (sel, re) => $$(sel).find((b) => re.test(b.textContent.trim()) && shown(b));
  try {
    await visit('#auth/signup');
    const inputs = await until(() => { const i = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]').filter(shown); return i.length >= 3 && i; }, 'sign-up');
    type(inputs[0], 'Sam Rivera'); type(inputs[1], 'shots' + Date.now() + Math.floor(Math.random() * 1e4) + '@example.com'); type(inputs[2], 'Pc-' + Math.random().toString(36).slice(2) + '-Kq7');
    const tick = $('.au-card input[type=checkbox]'); if (tick && !tick.checked) tick.click();
    button('.au-card .anvil-role-btn-block button', /Create account/).click();
    await until(() => location.hash.length > 1 && !/^#auth/.test(location.hash) && window.UI_READY, 'the first page after sign-up', 60000);
    const S = {};
    await visit('#books');
    const books = await until(() => { const l = [...new Set($$('a[href^="#book/"]').map((x) => x.getAttribute('href')))]; return l.length && l; }, 'the books');
    for (const a of books.slice(0, 14)) {
      await visit(a);
      const e = $('.pcx-ev'), who = $$('.pcx-row h3 a').find((x) => /Isolde/.test(x.textContent));
      if (e) S.event = e.getAttribute('href');
      if (who) { S.book = a; S.character = who.getAttribute('href'); }
      if (S.event && S.book) break;
    }
    if (!S.book) { S.book = books[0]; await visit(S.book); S.character = (await until(() => $('.pcx-row h3 a'), 'the cast list')).getAttribute('href'); }
    S.eventnew = S.book.replace('#book', '#eventnew'); S.mood = S.character.replace('#character', '#mood');
    S.voices = S.character.replace('#character', '#voices'); S.castedit = S.character.replace('#character', '#castedit');
    await visit(S.book);
    type($('.pcx-place input[type=number]'), '12'); button('.pcx-place button', /where I am/).click();
    await until(() => /chapter 12/.test($('.pcx-place-now').textContent), 'my chapter');
    await visit(S.mood);
    ['fur', 'embers', 'ruby', 'dagger'].forEach((v) => $('.pcx-pick-o button[data-v="' + v + '"]').click());
    type($('.pcx-words textarea'), 'She counts the exits before she counts the crowns.');
    window.UI_READY = false; button('.pcx-publish button', /Publish/).click();
    await until(() => /^#look\//.test(location.hash) && window.UI_READY, 'my cast is live'); S.look = location.hash;
    await visit(S.character);
    const cast = $('.pc-cast a[href^="#cast/"]'); if (cast) S.cast = cast.getAttribute('href');
    window.SEED = S; return S;
  } catch (e) { return { error: String(e && e.message || e) }; }
})();
