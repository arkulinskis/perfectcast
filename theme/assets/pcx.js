/* pcx.js: PerfectCast's own drawings (window.PCX). No photos: a character is a coat, the weather, the light and what they
   carry, and if the fan likes, a face made of simple parts. The keys are the ones in server_code/Looks.py.
   - PCX.look(look, opts)     the scene as SVG (4:5), used for every thumbnail and as the still version of the 3D stage
   - PCX.board(look)          the moodboard: colours, textures and small drawn objects
   - PCX.chart(el, data)      how the fans' choice changed: lines, crosshair, table (Moods.get_history)
   - PCX.record(max)          the microphone recorder for Voices: {start, stop, cancel}
   - PCX.programme(data)      the whole cast of a book as a 1080x1350 picture (drawings and names, never photos)
   The 3D stage is pcx-stage.js. */
(function () {
  'use strict';
  var PCX = window.PCX = window.PCX || {}, uid = 0;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }

  /* ------------------------------------------------------------ palettes (shared with the 3D stage) */
  PCX.LIGHT = {
    candle: { top: '#1d0a1a', mid: '#4a1626', low: '#8c3a24', disc: '#ffcf7a', rim: '#ffb35c', ground: '#1a0812' },
    moon: { top: '#0b0f2b', mid: '#23265c', low: '#4b4a8c', disc: '#eef0ff', rim: '#bcc6ff', ground: '#0a0c22' },
    dawn: { top: '#33194a', mid: '#8f3f63', low: '#f0a07c', disc: '#ffe2b0', rim: '#ffc79a', ground: '#2a1230' },
    witch: { top: '#04161a', mid: '#0d3b3c', low: '#1f7a62', disc: '#9ff5cf', rim: '#6fe8b8', ground: '#041214' },
    ruby: { top: '#17030d', mid: '#4d0a1e', low: '#96182c', disc: '#ff5a5f', rim: '#ff7b74', ground: '#140209' }
  };
  PCX.COAT = {
    cloak: { a: '#6d1637', b: '#38091f', trim: '#c9a25f' }, fur: { a: '#4a3b46', b: '#241a24', trim: '#e6dbd0' },
    armour: { a: '#5b6377', b: '#262b3a', trim: '#c9a25f' }, leather: { a: '#6b412a', b: '#2f1a11', trim: '#a9764b' },
    silk: { a: '#5b2a86', b: '#2a1145', trim: '#e7b7d8' }, feather: { a: '#232740', b: '#0d0f1c', trim: '#6f7fb8' }
  };
  PCX.SKIN = ['#fbe3d3', '#f3cfb6', '#e9b995', '#dba276', '#c98a5c', '#b07247', '#935a36', '#754429', '#58311f', '#3d2116'];
  PCX.HAIR = { black: '#17131c', brown: '#4a2d1e', auburn: '#7a2f1f', copper: '#b8562a', honey: '#c99a4e', silver: '#b9bdc9', white: '#ece9ee', violet: '#5f3b8f' };
  PCX.EYES = { brown: '#5b3a22', amber: '#b8741d', green: '#3f7a4d', blue: '#3b6ea8', grey: '#7b8594', violet: '#7a4fb3', gold: '#d6a419' };
  PCX.COLOURS = { wine: '#6d1637', plum: '#55306b', midnight: '#1f2757', ember: '#c4502a', gold: '#b8903f', frost: '#a9c4d6', moss: '#5d7146', bone: '#e2d6c3' };

  function rnd(seed) { var s = seed; return function () { s = (s * 16807) % 2147483647; return s / 2147483647; }; }
  function fx(n) { return Math.round(n * 10) / 10; }

  /* ------------------------------------------------------------ the scene */
  function sky(look, L, id) {
    var s = '<rect width="400" height="500" fill="url(#g' + id + ')"/>', r = rnd(77), i;
    if (look.weather === 'stars' || look.light === 'moon') for (i = 0; i < (look.weather === 'stars' ? 60 : 18); i++) s += '<circle cx="' + fx(r() * 400) + '" cy="' + fx(r() * 260) + '" r="' + fx(0.6 + r() * 1.5) + '" fill="#fff" opacity="' + fx(0.35 + r() * 0.6) + '"/>';
    if (look.light === 'dawn') s += '<circle cx="200" cy="330" r="150" fill="' + L.disc + '" opacity=".28"/><circle cx="200" cy="330" r="96" fill="' + L.disc + '" opacity=".85"/>';
    else if (look.light === 'candle') s += '<path d="M92 420V150a108 108 0 0 1 216 0v270z" fill="' + L.disc + '" opacity=".16"/><path d="M118 420V156a82 82 0 0 1 164 0v264z" fill="' + L.disc + '" opacity=".2"/>';
    else if (look.light === 'witch') s += '<g fill="none" stroke="' + L.disc + '"><circle cx="200" cy="170" r="128" stroke-width="2" opacity=".7"/><circle cx="200" cy="170" r="104" stroke-width="1" opacity=".5"/><path d="M200 42 311 234H89z" stroke-width="1" opacity=".45"/></g><circle cx="200" cy="170" r="100" fill="' + L.disc + '" opacity=".14"/>';
    else s += '<circle cx="200" cy="160" r="132" fill="' + L.disc + '" opacity=".14"/><circle cx="200" cy="160" r="106" fill="' + L.disc + '" opacity=".92"/><g fill="' + L.mid + '" opacity=".13"><circle cx="160" cy="120" r="19"/><circle cx="246" cy="190" r="25"/><circle cx="238" cy="104" r="11"/><circle cx="150" cy="205" r="13"/></g>';
    s += '<path d="M0 420q50-46 104-30t96-14 104 12 96-24v136H0z" fill="' + L.ground + '" opacity=".75"/><path d="M0 460q110-34 210-14t190-12v66H0z" fill="' + L.ground + '"/>';
    return s;
  }
  function weather(w, L, front) {
    var r = rnd(front ? 41 : 13), s = '', i, n, x, y;
    if (w === 'snow') for (i = 0, n = front ? 26 : 40; i < n; i++) s += '<circle cx="' + fx(r() * 400) + '" cy="' + fx(r() * 500) + '" r="' + fx(front ? 2 + r() * 3 : 1 + r() * 1.6) + '" fill="#fff" opacity="' + fx(0.55 + r() * 0.4) + '"/>';
    if (w === 'rain' || w === 'storm') { for (i = 0, n = front ? 26 : 34; i < n; i++) { x = r() * 420; y = r() * 480; s += '<path d="M' + fx(x) + ' ' + fx(y) + 'l-9 30" stroke="#cfd8ff" stroke-width="' + (front ? 1.8 : 1) + '" opacity="' + fx(0.25 + r() * 0.35) + '"/>'; } }
    if (w === 'storm' && !front) s += '<path d="M318 0l-26 74 24-6-40 92 14-62-24 6 22-104z" fill="#fff6d6"/>';
    if (w === 'embers') for (i = 0, n = front ? 20 : 34; i < n; i++) s += '<circle cx="' + fx(r() * 400) + '" cy="' + fx(r() * 500) + '" r="' + fx(1 + r() * (front ? 3 : 1.8)) + '" fill="' + (r() > 0.5 ? '#ffb14a' : '#ff6a3c') + '" opacity="' + fx(0.5 + r() * 0.5) + '"/>';
    if (w === 'petals') for (i = 0, n = front ? 14 : 20; i < n; i++) { x = r() * 400; y = r() * 500; s += '<path d="M0 0c7-7 15-4 16 3-6 6-13 5-16-3z" fill="' + (r() > 0.4 ? '#f7a8c4' : '#ffd6e2') + '" opacity=".9" transform="translate(' + fx(x) + ' ' + fx(y) + ') rotate(' + fx(r() * 360) + ') scale(' + fx(front ? 0.9 + r() * 0.6 : 0.6) + ')"/>'; }
    return s;
  }
  function coat(kind, L, hood, id) {
    var c = PCX.COAT[kind] || PCX.COAT.cloak, i, s = '', r = rnd(5);
    // the body: shoulders into a long fall of cloth
    s += '<path d="M200 214c-34 0-66 16-80 46-18 46-34 130-44 250h248c-10-120-26-204-44-250-14-30-46-46-80-46z" fill="url(#c' + id + ')"/>';
    s += '<g fill="none" stroke="' + c.b + '" stroke-width="3" opacity=".7" stroke-linecap="round"><path d="M150 282c-12 70-22 140-26 228M250 282c12 70 22 140 26 228M178 300c-4 70-8 140-8 210M222 300c4 70 8 140 8 210"/></g>';
    s += '<path d="M280 260c18 46 34 130 44 250" fill="none" stroke="' + L.rim + '" stroke-width="3" opacity=".75"/><path d="M120 260c-18 46-34 130-44 250" fill="none" stroke="' + L.rim + '" stroke-width="2" opacity=".35"/>';
    if (kind === 'fur') { s += '<g fill="' + c.trim + '">'; for (i = 0; i < 26; i++) { var a = Math.PI * (0.02 + 0.96 * i / 25); s += '<ellipse cx="' + fx(200 - Math.cos(a) * 88) + '" cy="' + fx(238 + Math.sin(a) * 34 - 6) + '" rx="13" ry="17" opacity="' + fx(0.8 + r() * 0.2) + '" transform="rotate(' + fx(r() * 40 - 20) + ' ' + fx(200 - Math.cos(a) * 88) + ' ' + fx(238 + Math.sin(a) * 34) + ')"/>'; } s += '</g>'; }
    if (kind === 'armour') s += '<path d="M152 262q48 26 96 0l8 92q-56 34-112 0z" fill="#8f9ab3"/><path d="M200 274v98M150 306q50 24 100 0M147 334q53 26 106 0" stroke="#3b4256" stroke-width="3" fill="none"/><path d="M118 270c-6-34 24-50 52-46-4 26-18 48-52 46zM282 270c6-34-24-50-52-46 4 26 18 48 52 46z" fill="#a9b4cd" stroke="' + c.trim + '" stroke-width="3"/>';
    if (kind === 'leather') s += '<path d="M200 240 168 300l32 60 32-60z" fill="' + c.b + '"/><path d="M130 330h140" stroke="' + c.trim + '" stroke-width="12"/><rect x="188" y="320" width="24" height="20" rx="3" fill="none" stroke="#d8b46a" stroke-width="4"/><path d="M150 250l70 130" stroke="' + c.trim + '" stroke-width="7"/>';
    if (kind === 'silk') s += '<path d="M200 226c-10 40-34 60-60 70 34 6 50 60 54 214h12c4-154 20-208 54-214-26-10-50-30-60-70z" fill="' + c.trim + '" opacity=".28"/><path d="M150 300q50 22 100 0" stroke="' + c.trim + '" stroke-width="4" fill="none"/>';
    if (kind === 'feather') { s += '<g>'; for (var row = 0; row < 5; row++) for (i = 0; i < 9 + row; i++) { var w = 74 + row * 12, px = 200 - w + (2 * w) * i / (8 + row), py = 242 + row * 26 + Math.abs(i - (8 + row) / 2) * 3; s += '<path d="M0-6c10 8 11 26 0 40-11-14-10-32 0-40z" fill="' + (row % 2 ? '#2c3252' : '#1a1e33') + '" stroke="' + c.trim + '" stroke-opacity=".5" transform="translate(' + fx(px) + ' ' + fx(py) + ')"/>'; } s += '</g>'; }
    if (kind === 'cloak') s += '<path d="M184 246h32" stroke="' + c.trim + '" stroke-width="5" stroke-linecap="round"/><circle cx="184" cy="246" r="8" fill="' + c.trim + '"/><circle cx="216" cy="246" r="8" fill="' + c.trim + '"/>';
    if (hood) {
      s += '<path d="M200 82c-44 0-72 40-72 88 0 34 10 58 32 74 24 14 56 14 80 0 22-16 32-40 32-74 0-48-28-88-72-88z" fill="url(#c' + id + ')"/>';
      s += '<path d="M200 110c-30 0-46 28-46 62 0 32 16 58 46 66 30-8 46-34 46-66 0-34-16-62-46-62z" fill="#08030a"/>';
      s += '<path d="M200 110c-30 0-46 28-46 62 0 32 16 58 46 66 30-8 46-34 46-66 0-34-16-62-46-62z" fill="none" stroke="' + (kind === 'fur' ? c.trim : c.b) + '" stroke-width="' + (kind === 'fur' ? 13 : 4) + '"' + (kind === 'fur' ? ' stroke-dasharray="2 9" stroke-linecap="round"' : '') + '/>';
      s += '<path d="M248 104c18 20 24 42 24 66 0 30-8 52-26 68" fill="none" stroke="' + L.rim + '" stroke-width="4" opacity=".8" stroke-linecap="round"/>';
      s += '<path d="M182 176q8-5 14 0M206 176q8-5 14 0" stroke="' + L.rim + '" stroke-width="2.6" fill="none" stroke-linecap="round" opacity=".85"/>';
    }
    return s;
  }
  function face(f) {
    var skin = PCX.SKIN[+f.skin] || PCX.SKIN[3], hair = PCX.HAIR[f.hair_colour] || '#222', eye = PCX.EYES[f.eyes] || '#555', dark = +f.skin > 6, s = '';
    var line = dark ? '#1d0f0a' : '#6b3a2a', st = f.hair;
    var back = { long: 'M200 88c-52 0-66 44-64 92 2 40-10 70-14 96h156c-4-26-16-56-14-96 2-48-12-92-64-92z', waves: 'M200 86c-56 0-72 42-68 88-14 18-4 34-10 50-4 16 8 26 4 44h148c-4-18 8-28 4-44-6-16 4-32-10-50 4-46-12-88-68-88z',
      braid: 'M200 88c-48 0-62 38-60 84 2 26 6 44 14 56h92c8-12 12-30 14-56 2-46-12-84-60-84z', curls: '', coils: '', short: 'M200 88c-46 0-58 34-56 74l12 26h88l12-26c2-40-10-74-56-74z', tied: 'M200 90c-46 0-58 34-54 76l8 20h92l8-20c4-42-8-76-54-76zM236 82a22 22 0 1 1-44 0 22 22 0 0 1 44 0z', shaved: '' }[st] || '';
    if (back) s += '<path d="' + back + '" fill="' + hair + '"/>';
    if (st === 'curls' || st === 'coils') { var r = rnd(9), n = st === 'curls' ? 26 : 40, R = st === 'curls' ? 17 : 12; for (var i = 0; i < n; i++) { var a = Math.PI * (0.9 + 1.2 * i / (n - 1)), k = st === 'curls' ? 58 : 60; s += '<circle cx="' + fx(200 + Math.cos(a) * (k + r() * 6)) + '" cy="' + fx(158 + Math.sin(a) * (k + 6) + (i % 2) * 6) + '" r="' + R + '" fill="' + hair + '"/>'; } if (st === 'curls') for (i = 0; i < 8; i++) s += '<circle cx="' + (i % 2 ? 140 : 260) + '" cy="' + (170 + i * 9) + '" r="15" fill="' + hair + '"/>'; }
    // ears, neck, head
    if (f.ears === 'round') s += '<ellipse cx="156" cy="176" rx="8" ry="12" fill="' + skin + '"/><ellipse cx="244" cy="176" rx="8" ry="12" fill="' + skin + '"/>';
    else { var L2 = f.ears === 'long' ? 34 : 17; s += '<path d="M160 188c-10-2-16-12-' + (10 + L2 / 2) + '-' + (L2 + 12) + ' 14 0 24 8 ' + (12 + L2 / 2) + ' 16z" fill="' + skin + '"/><path d="M240 188c10-2 16-12 ' + (10 + L2 / 2) + '-' + (L2 + 12) + '-14 0-24 8-' + (12 + L2 / 2) + ' 16z" fill="' + skin + '"/>'; }
    s += '<path d="M180 214h40v32q-20 16-40 0z" fill="' + skin + '"/><path d="M180 222q20 14 40 0v10q-20 12-40 0z" fill="#000" opacity=".16"/>';
    s += '<path d="M200 112c-32 0-46 26-44 58 2 30 20 60 44 60s42-30 44-60c2-32-12-58-44-58z" fill="' + skin + '"/>';
    // features
    s += '<g fill="#fff"><path d="M169 174q11-10 22 0-11 8-22 0zM209 174q11-10 22 0-11 8-22 0z"/></g><circle cx="180" cy="173.500" r="5" fill="' + eye + '"/><circle cx="220" cy="173.500" r="5" fill="' + eye + '"/><circle cx="180" cy="173.500" r="2.200" fill="#120608"/><circle cx="220" cy="173.500" r="2.200" fill="#120608"/>';
    s += '<path d="M168 174q12-11 24 0M208 174q12-11 24 0" stroke="' + (dark ? '#0f0705' : '#3a1c18') + '" stroke-width="2.600" fill="none" stroke-linecap="round"/>';
    var brow = f.hair_colour === 'white' || f.hair_colour === 'silver' ? '#8b8792' : f.hair_colour === 'violet' ? '#3d2560' : hair;
    s += '<path d="' + ({ soft: 'M166 161q13-9 25-3M209 158q12-6 25 3', straight: 'M166 160l25-1M209 159l25 1', raised: 'M166 161q13-8 25-3M209 153q12-9 25 2' }[f.brow] || '') + '" stroke="' + brow + '" stroke-width="4" fill="none" stroke-linecap="round"/>';
    s += '<path d="M200 176c-2 9-6 15-5 18q5 4 10 0" stroke="' + line + '" stroke-width="2" fill="none" stroke-linecap="round" opacity=".7"/>';
    s += '<path d="' + ({ calm: 'M188 208q12 5 24 0', smile: 'M187 207q14 9 26-3', stern: 'M188 210q12-4 24 0' }[f.mouth] || '') + '" stroke="' + (dark ? '#6d2f2c' : '#a8433f') + '" stroke-width="3.600" fill="none" stroke-linecap="round"/>';
    if (f.marks === 'freckles') s += '<g fill="' + (dark ? '#26120b' : '#a5623d') + '" opacity=".65"><circle cx="174" cy="190" r="1.500"/><circle cx="181" cy="193" r="1.300"/><circle cx="188" cy="189" r="1.400"/><circle cx="213" cy="190" r="1.500"/><circle cx="220" cy="193" r="1.300"/><circle cx="227" cy="189" r="1.500"/><circle cx="178" cy="186" r="1.200"/><circle cx="223" cy="186" r="1.200"/></g>';
    if (f.marks === 'rune') s += '<path d="M200 130v18M200 136l-7-5M200 136l7-5M200 144l-7 5M200 144l7 5" stroke="#8fe9c8" stroke-width="2.600" fill="none" stroke-linecap="round"/>';
    if (f.marks === 'gold') s += '<g fill="#f3c65d"><circle cx="170" cy="186" r="2"/><circle cx="176" cy="191" r="1.500"/><circle cx="183" cy="187" r="1.800"/><circle cx="230" cy="186" r="2"/><circle cx="224" cy="191" r="1.500"/><circle cx="217" cy="187" r="1.800"/></g>';
    var scar = { brow: 'M224 146l-7 34', cheek: 'M168 186l20 14', lip: 'M209 200l4 16' }[f.scar];
    if (scar) s += '<path d="' + scar + '" stroke="' + (dark ? '#a9705a' : '#d98a80') + '" stroke-width="3" stroke-linecap="round"/>';
    // the hair in front
    var fr = { long: 'M200 106c-30 0-46 20-46 56 14-14 34-22 44-46 8 22 34 30 48 46 0-36-16-56-46-56z', waves: 'M204 104c-34-2-52 22-52 60 10-6 14-22 26-28 14-6 24-10 30-20 6 16 32 20 40 48 2-36-14-58-44-60z', braid: 'M200 106c-30 0-44 20-44 48 16-8 32-18 44-38 12 20 28 30 44 38 0-28-14-48-44-48z',
      short: 'M196 100c-32 0-44 24-42 54 8-12 18-16 40-20 22-2 38 4 52 20 2-34-16-54-50-54z', tied: 'M200 104c-30 0-44 22-44 46 14-18 28-24 44-24s30 6 44 24c0-24-14-46-44-46z', curls: 'M158 142a14 14 0 0 1 22-18 15 15 0 0 1 28-4 14 14 0 0 1 26 8 13 13 0 0 1 8 18c-10-10-22-14-42-14s-32 2-42 10z', coils: 'M156 148c2-28 20-44 44-44s42 16 44 44c-12-14-26-18-44-18s-32 4-44 18z', shaved: 'M157 150c4-30 20-42 43-42s39 12 43 42c-14-16-28-20-43-20s-29 4-43 20z' }[st] || '';
    s += '<path d="' + fr + '" fill="' + hair + '"' + (st === 'shaved' ? ' opacity=".35"' : '') + '/>';
    if (st === 'braid') { s += '<g fill="' + hair + '" stroke="#000" stroke-opacity=".25">'; for (var b = 0; b < 6; b++) s += '<ellipse cx="' + (250 + b * 2) + '" cy="' + (214 + b * 19) + '" rx="' + (13 - b) + '" ry="13"/>'; s += '</g><path d="M255 322l12 0" stroke="#c9a25f" stroke-width="5"/>'; }
    return s;
  }
  function weapon(w, L) {
    var m = '#d9deea', g = '#c9a25f', h = '<path d="M286 344c10-8 24-6 28 6-2 12-18 16-28 8z" fill="#1a0a12"/>';
    if (w === 'sword') return '<g transform="rotate(8 300 350)"><path d="M294 128l6-18 6 18v206h-12z" fill="' + m + '"/><path d="M300 116v218" stroke="#8d96ab" stroke-width="2"/><rect x="272" y="334" width="56" height="9" rx="4" fill="' + g + '"/><rect x="295" y="343" width="10" height="40" fill="#3a1b14"/><circle cx="300" cy="388" r="8" fill="' + g + '"/></g>' + h;
    if (w === 'dagger') return '<g transform="rotate(14 300 350)"><path d="M293 262l7-18 7 18v72h-14z" fill="' + m + '"/><path d="M300 250v84" stroke="#8d96ab" stroke-width="2"/><rect x="280" y="334" width="40" height="8" rx="4" fill="' + g + '"/><rect x="295" y="342" width="10" height="30" fill="#3a1b14"/><circle cx="300" cy="376" r="7" fill="#c2185b"/></g>' + h;
    if (w === 'bow') return '<g fill="none"><path d="M296 176c52 60 52 250 0 316" stroke="#7a4a2a" stroke-width="9" stroke-linecap="round"/><path d="M296 176v316" stroke="#efe6d8" stroke-width="1.600"/><path d="M318 330h28M318 340h28" stroke="' + g + '" stroke-width="3"/></g>' + '<path d="M322 330c10-8 22-6 26 6-2 12-16 14-26 8z" fill="#1a0a12"/>';
    if (w === 'staff') return '<path d="M304 170v330" stroke="#5a3a26" stroke-width="10" stroke-linecap="round"/><path d="M304 176c-26-8-26-46 0-54 26 8 26 46 0 54z" fill="none" stroke="#7a5136" stroke-width="7"/><circle cx="304" cy="148" r="26" fill="' + L.disc + '" opacity=".25"/><circle cx="304" cy="148" r="12" fill="' + L.disc + '"/>' + h;
    if (w === 'book') return '<g transform="translate(200 352)"><path d="M0 10C-24-6-54-6-74 4v54c20-10 50-10 74 6 24-16 54-16 74-6V4C54-6 24-6 0 10z" fill="#efe2cc"/><path d="M0 10v54" stroke="#8a6a4c" stroke-width="3"/><path d="M-62 16q26-8 50 4M-62 28q26-8 50 4M-62 40q26-8 50 4M62 16q-26-8-50 4M62 28q-26-8-50 4M62 40q-26-8-50 4" stroke="#8a6a4c" stroke-width="2" fill="none" opacity=".7"/><path d="M-78 2v62l78 10 78-10V2" fill="none" stroke="#5a0f22" stroke-width="7" stroke-linejoin="round"/><circle cy="-14" r="20" fill="' + L.disc + '" opacity=".25"/></g>';
    if (w === 'rose') return '<g><path d="M300 372c4-40-4-70 2-100" stroke="#3c6b3d" stroke-width="6" fill="none"/><path d="M301 330l14-8M300 308l-13-8M302 350l-12-6" stroke="#3c6b3d" stroke-width="4" stroke-linecap="round"/><path d="M302 316c18-14 32-6 34 6-14 6-26 4-34-6z" fill="#4c8350"/><circle cx="302" cy="256" r="24" fill="#a30f36"/><path d="M302 238c14 2 18 14 10 22s-22 4-20-6 14-10 16 0M282 262c4 14 32 18 42-2" fill="none" stroke="#f0587c" stroke-width="3" stroke-linecap="round"/></g>' + h;
    return '<g fill="#e9c9b0" opacity=".0"></g>';
  }
  PCX.look = function (look, opts) {
    look = look || {}; opts = opts || {};
    var id = 'x' + (++uid), L = PCX.LIGHT[look.light] || PCX.LIGHT.candle, C = PCX.COAT[look.coat] || PCX.COAT.cloak, f = look.face;
    return '<svg class="pcx-look" viewBox="0 0 400 500" preserveAspectRatio="' + (opts.fit === 'meet' ? 'xMidYMid meet' : 'xMidYMid slice') + '" ' + (opts.alt ? 'role="img" aria-label="' + esc(opts.alt) + '"' : 'aria-hidden="true"') + '>' +
      '<defs><linearGradient id="g' + id + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + L.top + '"/><stop offset=".55" stop-color="' + L.mid + '"/><stop offset="1" stop-color="' + L.low + '"/></linearGradient>' +
      '<linearGradient id="c' + id + '" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="' + C.b + '"/><stop offset=".6" stop-color="' + C.a + '"/><stop offset="1" stop-color="' + C.a + '"/></linearGradient></defs>' +
      sky(look, L, id) + weather(look.weather, L, false) + coat(look.coat, L, !f, id) + (f ? face(f) : '') + weapon(look.weapon, L) + weather(look.weather, L, true) + '</svg>';
  };
  PCX.draw = function (el, look, opts) { if (el) el.innerHTML = look ? PCX.look(look, opts) : ''; };

  /* ------------------------------------------------------------ the moodboard */
  var TEX = {
    velvet: '<rect width="60" height="60" fill="#5a1233"/><path d="M-6 60C8 30 6 20 14-4M18 64c14-30 8-40 20-68M44 64c10-26 8-40 18-60" stroke="#8c2350" stroke-width="7" fill="none" opacity=".7"/>',
    fur: '<rect width="60" height="60" fill="#6f5a52"/><path d="M4 6l5 14M16 2l4 16M29 7l5 14M43 3l4 15M54 8l4 13M8 26l5 14M22 23l4 15M36 27l5 13M49 25l4 15M3 45l5 13M16 43l4 14M30 46l5 12M44 44l4 14" stroke="#d8c7b8" stroke-width="2.400" stroke-linecap="round"/>',
    iron: '<rect width="60" height="60" fill="#4c5364"/><g fill="none" stroke="#99a3b9" stroke-width="2.400"><circle cx="15" cy="15" r="9"/><circle cx="33" cy="15" r="9"/><circle cx="51" cy="15" r="9"/><circle cx="6" cy="30" r="9"/><circle cx="24" cy="30" r="9"/><circle cx="42" cy="30" r="9"/><circle cx="60" cy="30" r="9"/><circle cx="15" cy="45" r="9"/><circle cx="33" cy="45" r="9"/><circle cx="51" cy="45" r="9"/></g>',
    silk: '<rect width="60" height="60" fill="#c79bc4"/><path d="M-4 14c20 12 40-12 68 4M-4 34c20 12 40-12 68 4M-4 54c20 12 40-12 68 4" stroke="#f4dcef" stroke-width="6" fill="none" opacity=".8"/>',
    leather: '<rect width="60" height="60" fill="#5f3823"/><path d="M0 20q14-6 22 6t38 0M8 0q4 14-4 20M30 26q-4 18 8 34M60 40q-14-2-22 6M0 44q10 2 30-2" stroke="#8b5a3b" stroke-width="2" fill="none"/>',
    parchment: '<rect width="60" height="60" fill="#e8d8b8"/><path d="M8 14h40M8 24h44M8 34h34M8 44h42" stroke="#8d7348" stroke-width="2" stroke-dasharray="7 3 11 4"/>'
  };
  var OBJ = {
    crown: '<path d="M8 44 4 16l15 12L30 8l11 20 15-12-4 28z" fill="#d8ae55"/><path d="M8 48h44" stroke="#d8ae55" stroke-width="5"/><circle cx="30" cy="36" r="4" fill="#c2185b"/>',
    key: '<circle cx="20" cy="20" r="11" fill="none" stroke="#d8ae55" stroke-width="5"/><path d="M28 28l24 24M42 42l8-8M36 36l6-6" stroke="#d8ae55" stroke-width="5" stroke-linecap="round"/>',
    candle: '<path d="M22 30h16v26H22z" fill="#f2e4cf"/><path d="M30 8c8 8 7 16 0 18-7-2-8-10 0-18z" fill="#ffb347"/><path d="M14 56h32" stroke="#a97a3c" stroke-width="5" stroke-linecap="round"/>',
    feather: '<path d="M12 52C10 26 28 8 50 8c2 22-14 40-34 36z" fill="#7f8fc4"/><path d="M10 56 40 20" stroke="#e9ecfa" stroke-width="2.400" stroke-linecap="round"/>',
    ring: '<circle cx="30" cy="38" r="16" fill="none" stroke="#d8ae55" stroke-width="5"/><path d="M22 14h16l5 7-13 12-13-12z" fill="#e0457b"/>',
    mirror: '<ellipse cx="30" cy="22" rx="16" ry="19" fill="#bcd6e6" stroke="#b98d46" stroke-width="5"/><path d="M30 42v15" stroke="#b98d46" stroke-width="6" stroke-linecap="round"/><path d="M22 22l9-10" stroke="#fff" stroke-width="3" stroke-linecap="round"/>',
    map: '<path d="M6 14l16-5 16 5 16-5v37l-16 5-16-5-16 5z" fill="#e8d8b8"/><path d="M22 9v37M38 14v37" stroke="#b39a6b" stroke-width="2"/><path d="M12 38c8-14 14 4 20-8s8-8 14-4" stroke="#c2185b" stroke-width="2.600" stroke-dasharray="4 3" fill="none"/>',
    cup: '<path d="M14 8h32c0 18-6 26-16 26S14 26 14 8z" fill="#cfa14c"/><path d="M30 34v14M20 52h20" stroke="#cfa14c" stroke-width="5" stroke-linecap="round"/><path d="M18 14h24" stroke="#7d1026" stroke-width="5"/>'
  };
  PCX.icon = function (part, key) {
    if (part === 'colours') return '<i class="pcx-sw" style="background:' + (PCX.COLOURS[key] || '#888') + '"></i>';
    if (part === 'skin') return '<i class="pcx-sw" style="background:' + PCX.SKIN[+key] + '"></i>';
    if (part === 'hair_colour') return '<i class="pcx-sw" style="background:' + PCX.HAIR[key] + '"></i>';
    if (part === 'eyes') return '<i class="pcx-sw" style="background:' + PCX.EYES[key] + '"></i>';
    var d = part === 'textures' ? TEX[key] : part === 'objects' ? OBJ[key] : '';
    return d ? '<svg viewBox="0 0 60 60" class="pcx-ic" aria-hidden="true">' + d + '</svg>' : '';
  };
  PCX.board = function (look) {
    var out = (look.colours || []).map(function (k) { return '<span class="pcx-bd-c" style="background:' + PCX.COLOURS[k] + '"></span>'; });
    (look.textures || []).forEach(function (k) { out.push('<span class="pcx-bd-t"><svg viewBox="0 0 60 60" preserveAspectRatio="xMidYMid slice">' + TEX[k] + '</svg></span>'); });
    (look.objects || []).forEach(function (k) { out.push('<span class="pcx-bd-o"><svg viewBox="0 0 60 60">' + OBJ[k] + '</svg></span>'); });
    return out.join('');
  };

  /* ------------------------------------------------------------ how the choice changed */
  function day(iso) { return new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short' }); }
  PCX.chart = function (el, d) {
    if (!el || !d || !d.series) return;
    var W = Math.max(300, Math.min(720, el.clientWidth || 600)), H = 230, l = 40, r = 14, t = 14, b = 30, n = d.points.length, cls = ['a', 'b', 'c'];
    function x(i) { return l + (W - l - r) * i / Math.max(1, n - 1); }
    var top = 0; d.series.forEach(function (s) { s.pct.forEach(function (v) { top = Math.max(top, v); }); }); top = Math.min(100, Math.max(20, Math.ceil(top / 20) * 20));
    function y(v) { return t + (H - t - b) * (1 - v / top); }
    var s = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc('Share of votes over time. Now: ' + d.series.map(function (q) { return q.name + ' ' + q.pct[n - 1] + '%'; }).join(', ')) + '">';
    [0, top / 2, top].forEach(function (v) { s += '<path class="pcx-ch-g" d="M' + l + ' ' + y(v) + 'H' + (W - r) + '"/><text x="' + (l - 8) + '" y="' + (y(v) + 4) + '" text-anchor="end">' + v + '%</text>'; });
    [0, Math.floor((n - 1) / 2), n - 1].forEach(function (i, k) { s += '<text x="' + x(i) + '" y="' + (H - 8) + '" text-anchor="' + ['start', 'middle', 'end'][k] + '">' + esc(day(d.points[i].at)) + '</text>'; });
    d.series.forEach(function (q, k) {
      s += '<path class="pcx-ch-l ' + cls[k] + '" d="' + q.pct.map(function (v, i) { return (i ? 'L' : 'M') + fx(x(i)) + ' ' + fx(y(v)); }).join('') + '"/><circle class="pcx-ch-d ' + cls[k] + '" cx="' + fx(x(n - 1)) + '" cy="' + fx(y(q.pct[n - 1])) + '" r="4.500"/>';
    });
    s += '<path class="pcx-ch-x" d="M0 0" /></svg><div class="pcx-ch-tip" hidden></div>';
    var legend = '<ul class="pcx-ch-key">' + d.series.map(function (q, k) { return '<li><i class="' + cls[k] + '"></i>' + esc(q.name) + ' <b>' + q.pct[n - 1] + '%</b></li>'; }).join('') + '</ul>';
    var table = '<details class="pcx-ch-table"><summary>The numbers as a table</summary><div><table><thead><tr><th scope="col">Date</th><th scope="col">Votes</th>' + d.series.map(function (q) { return '<th scope="col">' + esc(q.name) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      d.points.map(function (p, i) { return '<tr><th scope="row">' + esc(day(p.at)) + '</th><td>' + p.votes + '</td>' + d.series.map(function (q) { return '<td>' + q.pct[i] + '%</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table></div></details>';
    el.innerHTML = legend + '<div class="pcx-ch-box">' + s + '</div>' + table;
    var box = el.querySelector('.pcx-ch-box'), tip = el.querySelector('.pcx-ch-tip'), cross = el.querySelector('.pcx-ch-x');
    box.addEventListener('pointermove', function (e) {
      var q = box.getBoundingClientRect(), i = Math.max(0, Math.min(n - 1, Math.round(((e.clientX - q.left) / q.width * W - l) / (W - l - r) * (n - 1)))), p = d.points[i];
      cross.setAttribute('d', 'M' + x(i) + ' ' + t + 'V' + (H - b));
      tip.hidden = false; tip.innerHTML = '<b>' + esc(day(p.at)) + '</b> · ' + p.votes + (p.votes === 1 ? ' vote' : ' votes') + d.series.map(function (z, k) { return '<br><i class="' + cls[k] + '"></i>' + esc(z.name) + ' ' + z.pct[i] + '%'; }).join('');
      var px = x(i) / W * q.width; tip.style.left = Math.max(0, Math.min(q.width - tip.offsetWidth, px > q.width / 2 ? px - tip.offsetWidth - 10 : px + 10)) + 'px';
    });
    box.addEventListener('pointerleave', function () { tip.hidden = true; cross.setAttribute('d', 'M0 0'); });
  };

  /* ------------------------------------------------------------ the reader's own time zone */
  PCX.when = function (iso) { return new Date(iso).toLocaleString(undefined, { weekday: 'short', day: 'numeric', month: 'long', hour: 'numeric', minute: '2-digit' }); };
  PCX.zone = function () { try { return Intl.DateTimeFormat().resolvedOptions().timeZone.replace(/_/g, ' '); } catch (e) { return ''; } };
  PCX.left = function (iso) {
    var m = Math.floor((new Date(iso) - Date.now()) / 60000), d = Math.floor(m / 1440), h = Math.floor(m / 60) % 24;
    return m <= 0 ? '' : d > 1 ? d + ' days left' : d === 1 ? '1 day and ' + h + (h === 1 ? ' hour left' : ' hours left') : h > 0 ? h + (h === 1 ? ' hour left' : ' hours left') : m + (m === 1 ? ' minute left' : ' minutes left');
  };
  /* a date from now as the value of <input type=datetime-local>, and that value back as an ISO time in UTC */
  PCX.localIn = function (days, iso) { var d = iso ? new Date(iso) : new Date(Date.now() + days * 864e5); if (!iso) d.setMinutes(0, 0, 0); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16); };
  PCX.toUtc = function (local) { var d = new Date(local); return isNaN(d) ? '' : d.toISOString(); };
  PCX.country = function () { var m = /-([A-Z]{2})$/.exec(navigator.language || ''); return m ? m[1] : ''; };

  /* ------------------------------------------------------------ voices: record and play */
  PCX.canRecord = function () { return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder); };
  var rec = null;
  function release() { if (rec) { clearTimeout(rec.timer); rec.stream.getTracks().forEach(function (t) { t.stop(); }); rec = null; } }
  /* Starts the microphone; resolves true once it records. onStop() is called when the time is up. */
  PCX.recStart = function (max, onStop) {
    release();
    return navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 } }).then(function (stream) {
      var type = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg;codecs=opus'].filter(function (m) { return MediaRecorder.isTypeSupported(m); })[0], chunks = [];
      var m = new MediaRecorder(stream, type ? { mimeType: type, audioBitsPerSecond: 48000 } : {});
      m.ondataavailable = function (e) { if (e.data.size) chunks.push(e.data); };
      rec = { m: m, stream: stream, chunks: chunks, t0: Date.now(), timer: setTimeout(function () { if (rec) onStop(); }, max * 1000) };
      m.start(); return true;
    });
  };
  /* Stops; resolves {sound: data URL, seconds}. */
  PCX.recStop = function () {
    if (!rec) return Promise.resolve(null);
    var r = rec;
    return new Promise(function (ok) {
      r.m.onstop = function () {
        var blob = new Blob(r.chunks, { type: (r.m.mimeType || 'audio/webm') }), f = new FileReader(), s = Math.max(1, Math.round((Date.now() - r.t0) / 1000));
        release();
        f.onload = function () { ok({ sound: f.result, seconds: s }); };
        f.readAsDataURL(blob);
      };
      if (r.m.state === 'inactive') r.m.onstop(); else r.m.stop();
    });
  };
  PCX.recCancel = release;
  var audio = null;
  PCX.play = function (sound, onEnd) { PCX.hush(); audio = new Audio(sound); audio.onended = function () { audio = null; if (onEnd) onEnd(); }; return audio.play().then(function () { return true; }); };
  PCX.hush = function () { if (audio) { audio.pause(); audio = null; } };

  /* ------------------------------------------------------------ the whole cast as one picture */
  function svgImage(look) {
    return new Promise(function (ok) {
      var img = new Image(); img.onload = function () { ok(img); }; img.onerror = function () { ok(null); };
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(PCX.look(look).replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="500" '));
    });
  }
  /* data: {title, author, example, rows: [{name, role, look | null, line, star}]} -> downloads a PNG */
  PCX.programme = function (d) {
    var rows = d.rows.slice(0, 6);
    return (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(function () { return Promise.all(rows.map(function (r) { return r.look ? svgImage(r.look) : null; })); }).then(function (imgs) {
      var cv = document.createElement('canvas'), g = cv.getContext('2d'), serif = '"Cormorant Garamond", Georgia, serif', sans = 'Manrope, sans-serif'; cv.width = 1080; cv.height = 1350;
      var bg = g.createLinearGradient(0, 0, 0, 1350); bg.addColorStop(0, '#2a0b26'); bg.addColorStop(1, '#13081a'); g.fillStyle = bg; g.fillRect(0, 0, 1080, 1350);
      g.strokeStyle = '#c9a25f'; g.lineWidth = 2; g.strokeRect(36, 36, 1008, 1278); g.strokeRect(46, 46, 988, 1258);
      g.textAlign = 'center'; g.fillStyle = '#f3c98b'; g.font = '600 26px ' + sans; g.fillText('The cast, as the fans see it', 540, 108);
      g.fillStyle = '#fdeaf4'; g.font = 'italic 700 76px ' + serif; g.fillText(d.title, 540, 190, 940);
      g.fillStyle = '#d9b3cb'; g.font = '500 28px ' + sans; g.fillText(d.author ? 'by ' + d.author + (d.example ? ' (an example book)' : '') : '', 540, 236, 900);
      var n = rows.length, cols = n <= 3 ? n : n === 4 ? 2 : 3, rw = Math.ceil(n / cols), gw = 940 / cols, gh = 980 / rw;
      rows.forEach(function (r, i) {
        var inRow = Math.min(cols, n - Math.floor(i / cols) * cols), cx = 540 + ((i % cols) - (inRow - 1) / 2) * gw, y = 280 + Math.floor(i / cols) * gh, h = gh - 118, w = Math.min(gw - 28, h * 0.8); h = Math.min(h, w * 1.25);
        g.save(); g.beginPath(); g.moveTo(cx - w / 2, y + h); g.lineTo(cx - w / 2, y + w / 2); g.arc(cx, y + w / 2, w / 2, Math.PI, 0); g.lineTo(cx + w / 2, y + h); g.closePath(); g.fillStyle = '#3a1035'; g.fill(); g.clip();
        if (imgs[i]) { var s = Math.max(w / 400, h / 500); g.drawImage(imgs[i], cx - 200 * s, y + h / 2 - 250 * s, 400 * s, 500 * s); } else { g.fillStyle = '#f3c98b'; g.font = 'italic 700 90px ' + serif; g.fillText(r.name.charAt(0), cx, y + h * 0.62); }
        g.restore(); g.fillStyle = '#fdeaf4'; g.font = '700 38px ' + serif; g.fillText(r.name, cx, y + h + 42, gw - 20);
        g.fillStyle = '#d9b3cb'; g.font = '500 20px ' + sans; g.fillText(r.star ? 'Fans name ' + r.star : (r.line || 'Nobody yet'), cx, y + h + 72, gw - 24);
      });
      g.fillStyle = '#f3c98b'; g.font = '600 24px ' + sans; g.fillText('PerfectCast · perfectcast.arvifun.com', 540, 1284);
      return new Promise(function (ok, no) { cv.toBlob(function (blob) {
        if (!blob) return no(new Error('The picture couldn\'t be made.'));
        var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'cast-' + d.title.toLowerCase().replace(/[^a-z0-9]+/g, '-') + '.png'; document.body.appendChild(a); a.click();
        setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1500); ok(true); }, 'image/png'); });
    });
  };
  /* scroll to something without fighting reduced motion */
  PCX.reveal = function (el) { if (el) el.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' }); };
})();
