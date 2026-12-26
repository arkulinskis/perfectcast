/* pcx-stage.js: the open book with a cloaked figure on it (window.PCXS), built on the kit's ND.stage.
   PCXS.mount(el, look, opts) -> {set(look), dispose()}   opts.onPick(part): a tap on the coat, sky, light or weapon
   The figure is nobody: a hood, a coat and what the fan chose. The still version is the SVG scene from pcx.js, so without
   WebGL, or before the first frame, the same choices show. Colours come from PCX.LIGHT / PCX.COAT. */
(function () {
  'use strict';
  var PCXS = window.PCXS = window.PCXS || {};
  var COUNT = { small: 70, large: 130 };

  function build(ctx, state) {
    var T = ctx.THREE, scene = ctx.scene, small = ctx.small, root = new T.Group(), figure = new T.Group(), prop = new T.Group(), back = new T.Group();
    ctx.renderer.outputColorSpace = T.SRGBColorSpace; ctx.renderer.toneMapping = T.ACESFilmicToneMapping; ctx.renderer.toneMappingExposure = 1.15;
    scene.add(root); root.add(back, figure, prop);
    var c = function (h) { return new T.Color(h); };
    function mat(o) { return new T.MeshStandardMaterial(Object.assign({ roughness: 0.8, metalness: 0 }, o)); }
    function mesh(g, m, x, y, z, parent, part) { var k = new T.Mesh(g, m); k.position.set(x || 0, y || 0, z || 0); (parent || root).add(k); if (part) { k.userData.part = part; ctx.pickables.push(k); } return k; }

    /* light: a warm or cold rim from the disc behind, a soft key from the front, a fill */
    var amb = new T.HemisphereLight('#cbb7ff', '#2a1020', 0.9), key = new T.DirectionalLight('#fff', 1.5), rim = new T.DirectionalLight('#fff', 3), lamp = new T.PointLight('#fff', 8, 9, 1.8);
    key.position.set(-3, 4, 5); rim.position.set(2.6, 4.2, -4); lamp.position.set(1.2, 2.1, 1.4); scene.add(amb, key, rim, lamp);

    /* the open book: two page blocks that curve up from the spine, a cover, lines of text that are only strokes */
    function pageShape(side) {
      var s = new T.Shape(); s.moveTo(0, 0); s.lineTo(0, 0.1); s.bezierCurveTo(0.35, 0.42, 0.9, 0.34, 2.15, 0.2); s.lineTo(2.15, 0); s.lineTo(0, 0);
      var g = new T.ExtrudeGeometry(s, { depth: 2.9, bevelEnabled: true, bevelSize: 0.02, bevelThickness: 0.02, bevelSegments: 2, curveSegments: 18 }); g.translate(0, 0, -1.45); if (side < 0) g.scale(-1, 1, 1);
      if (side < 0) { var ix = g.index; if (!ix) { var p = g.attributes.position, n = p.count; for (var i = 0; i < n; i += 3) { for (var k = 0; k < 3; k++) { var a = p.getComponent(i + 1, k), b = p.getComponent(i + 2, k); p.setComponent(i + 1, k, b); p.setComponent(i + 2, k, a); } } g.computeVertexNormals(); } }
      return g;
    }
    var paper = mat({ color: '#f1e3cd', roughness: 0.92 }), leather = mat({ color: '#571030', roughness: 0.55 }), gold = mat({ color: '#d9ad58', roughness: 0.32, metalness: 0.85 });
    var book = new T.Group(); root.add(book);
    mesh(pageShape(1), paper, 0, 0, 0, book); mesh(pageShape(-1), paper, 0, 0, 0, book);
    var cover = new T.Shape(), cw = 2.34, ch = 1.62, cr = 0.12; cover.moveTo(-cw + cr, -ch); cover.lineTo(cw - cr, -ch); cover.quadraticCurveTo(cw, -ch, cw, -ch + cr); cover.lineTo(cw, ch - cr); cover.quadraticCurveTo(cw, ch, cw - cr, ch); cover.lineTo(-cw + cr, ch); cover.quadraticCurveTo(-cw, ch, -cw, ch - cr); cover.lineTo(-cw, -ch + cr); cover.quadraticCurveTo(-cw, -ch, -cw + cr, -ch);
    var cg = new T.ExtrudeGeometry(cover, { depth: 0.09, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 3 }); cg.rotateX(-Math.PI / 2); mesh(cg, leather, 0, -0.14, 0, book);
    var ink = mat({ color: '#8b6a58', roughness: 1 }), lines = new T.InstancedMesh(new T.BoxGeometry(1, 0.004, 0.026), ink, 40), o = new T.Object3D(), li = 0;
    function pageY(x) { x = Math.abs(x); return x < 0.35 ? 0.24 + x * 0.3 : 0.345 - (x - 0.35) * 0.078; }
    for (var side = -1; side <= 1; side += 2) for (var row = 0; row < 20; row++) {
      var z = -1.25 + row * 0.132, w = 1.1 - ((row * 7) % 5) * 0.07; o.position.set(side * (0.92 + w / 2 - 0.05), pageY(0.92 + w / 2) + 0.012, z); o.rotation.set(0, 0, -side * 0.078); o.scale.set(w * 0.82, 1, 1); o.updateMatrix(); lines.setMatrixAt(li++, o.matrix);
    }
    book.add(lines);
    var ribbon = mesh(new T.BoxGeometry(0.1, 0.012, 1.1), mat({ color: '#c2185b', roughness: 0.5 }), 0.05, 0.06, 1.95, book); ribbon.rotation.x = 0.16;
    // a painted soft shadow under the figure
    var sc = document.createElement('canvas'); sc.width = sc.height = 128; var sg = sc.getContext('2d'), gr = sg.createRadialGradient(64, 64, 6, 64, 64, 62); gr.addColorStop(0, 'rgba(24,6,18,.75)'); gr.addColorStop(1, 'rgba(24,6,18,0)'); sg.fillStyle = gr; sg.fillRect(0, 0, 128, 128);
    var blob = mesh(new T.PlaneGeometry(2.6, 2), new T.MeshBasicMaterial({ map: new T.CanvasTexture(sc), transparent: true, depthWrite: false }), 0.08, 0.375, 0.05); blob.rotation.x = -Math.PI / 2; blob.renderOrder = 1;

    /* the disc behind the figure: moon, rising sun, window or circle of witchlight */
    var disc = new T.Group(); back.add(disc);
    var sky = mesh(new T.PlaneGeometry(9, 6), new T.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false }), 0, 2.4, -2.6, back, 'weather'); // an invisible sheet that catches taps on the sky

    /* cloth: folds pressed into a lathe, so it reads as fabric and not as a cone */
    function cloth(profile, folds, depth, segs) {
      var g = new T.LatheGeometry(profile.map(function (p) { return new T.Vector2(p[0], p[1]); }), segs || 72), p = g.attributes.position, top = profile[profile.length - 1][1], low = profile[0][1];
      for (var i = 0; i < p.count; i++) { var x = p.getX(i), y = p.getY(i), z = p.getZ(i), a = Math.atan2(z, x), t = 1 - (y - low) / (top - low), k = 1 + depth * t * (Math.sin(a * folds) * 0.6 + Math.sin(a * (folds * 0.5) + 1.7) * 0.4); p.setXYZ(i, x * k, y, z * k * 0.82); }
      g.computeVertexNormals(); return g;
    }
    var BODY = [[0.98, 0], [0.95, 0.1], [0.86, 0.45], [0.74, 0.95], [0.63, 1.4], [0.55, 1.72], [0.5, 1.9], [0.38, 2.04], [0.2, 2.12]];
    function hood(m, trimMat) { // a sphere with its pole turned to the front and cut open there, so the rim is one clean line
      var g = new T.SphereGeometry(0.38, 44, 26, 0, Math.PI * 2, 0.76, Math.PI - 0.76); g.rotateX(Math.PI / 2); var p = g.attributes.position;
      for (var i = 0; i < p.count; i++) { var x = p.getX(i), y = p.getY(i), z = p.getZ(i); if (z < 0.1) { if (y > 0.05) z -= (y - 0.05) * 0.4; if (y < -0.2) { x *= 1.14; z *= 1.06; } } p.setXYZ(i, x, y * 1.18, z); }
      g.computeVertexNormals();
      var h = mesh(g, m, 0, 2.38, 0.03, figure, 'coat'), r = mesh(new T.TorusGeometry(0.266, 0.036, 12, 56), trimMat || m, 0, 2.38, 0.3, figure, 'coat'); r.scale.set(1, 1.18, 1);
      return h;
    }
    function clear(gp) { while (gp.children.length) { var k = gp.children[0]; gp.remove(k); k.traverse(function (q) { var i = ctx.pickables.indexOf(q); if (i >= 0) ctx.pickables.splice(i, 1); if (q.geometry) q.geometry.dispose(); [].concat(q.material || []).forEach(function (m) { if (m !== gold && m !== paper && m !== leather) m.dispose(); }); }); } }

    var hem = null, eyes = [];
    function drawCoat(kind) {
      clear(figure); eyes = [];
      var C = PCX.COAT[kind] || PCX.COAT.cloak, i, a, k, g;
      var props = { cloak: { roughness: 0.92 }, fur: { roughness: 1 }, armour: { roughness: 0.7 }, leather: { roughness: 0.48 }, silk: { roughness: 0.28, metalness: 0.12 }, feather: { roughness: 0.75 } }[kind] || {};
      var m = mat(Object.assign({ color: C.a, side: T.DoubleSide }, props)), dark = mat({ color: C.b, roughness: 0.9 }), trim = mat({ color: C.trim, roughness: 0.6 });
      hem = mesh(cloth(BODY, kind === 'silk' ? 14 : kind === 'leather' ? 7 : 10, kind === 'leather' ? 0.05 : 0.085), m, 0, 0, 0, figure, 'coat');
      hood(m, kind === 'fur' ? trim : kind === 'silk' ? trim : dark);
      k = mesh(new T.CircleGeometry(0.29, 40), new T.MeshBasicMaterial({ color: '#070208' }), 0, 2.38, 0.2, figure); k.scale.y = 1.16;
      for (i = -1; i <= 1; i += 2) { k = mesh(new T.SphereGeometry(0.018, 10, 8), new T.MeshBasicMaterial({ color: PCX.LIGHT[state.look.light].rim }), i * 0.075, 2.39, 0.24, figure); k.scale.set(1.7, 0.55, 1); eyes.push(k); }
      if (kind === 'cloak') { for (i = -1; i <= 1; i += 2) mesh(new T.SphereGeometry(0.05, 16, 12), gold, i * 0.12, 1.96, 0.36, figure, 'coat'); k = mesh(new T.TorusGeometry(0.12, 0.012, 8, 20, Math.PI), gold, 0, 1.955, 0.38, figure, 'coat'); k.rotation.z = Math.PI; }
      if (kind === 'fur') { g = new T.IcosahedronGeometry(0.105, 1); var tufts = new T.InstancedMesh(g, trim, 72), q = 0; for (var ring = 0; ring < 3; ring++) for (i = 0; i < 24; i++) { a = i / 24 * Math.PI * 2 + ring * 0.13; var R = 0.4 + ring * 0.085; o.position.set(Math.cos(a) * R, 2.04 - ring * 0.085 + ((i * 7) % 5) * 0.012, Math.sin(a) * R * 0.84); o.rotation.set(i, ring, i * 2); var sz = 0.85 + ((i * 5) % 4) * 0.12; o.scale.set(sz, sz * 1.25, sz); o.updateMatrix(); tufts.setMatrixAt(q++, o.matrix); } tufts.userData.part = 'coat'; ctx.pickables.push(tufts); figure.add(tufts); }
      if (kind === 'armour') {
        var steel = mat({ color: '#a7b1c8', roughness: 0.3, metalness: 0.9 });
        g = new T.SphereGeometry(0.47, 36, 20, 0, Math.PI, 0.5, 1.5); k = mesh(g, steel, 0, 1.62, 0.02, figure, 'coat'); k.rotation.y = 0; k.scale.set(1.02, 1.05, 0.98);
        for (i = -1; i <= 1; i += 2) for (var pl = 0; pl < 3; pl++) { k = mesh(new T.SphereGeometry(0.26 - pl * 0.02, 24, 12, 0, Math.PI * 2, 0, 1.25), steel, i * (0.47 + pl * 0.075), 1.83 - pl * 0.13, 0.02, figure, 'coat'); k.rotation.z = -i * (0.5 + pl * 0.2); k.scale.set(1, 0.72, 1.08); }
        k = mesh(new T.TorusGeometry(0.43, 0.03, 10, 48), gold, 0, 1.24, 0, figure, 'coat'); k.rotation.x = Math.PI / 2; k.scale.set(1.45, 1.25, 1);
      }
      if (kind === 'leather') {
        k = mesh(new T.TorusGeometry(0.6, 0.05, 10, 56), trim, 0, 1.36, 0, figure, 'coat'); k.rotation.x = Math.PI / 2; k.scale.set(1.06, 0.9, 1.3); mesh(new T.TorusGeometry(0.075, 0.018, 8, 4), gold, 0, 1.36, 0.565, figure, 'coat').rotation.z = Math.PI / 4;
        k = mesh(new T.TorusGeometry(0.62, 0.035, 8, 56), trim, 0, 1.63, 0.02, figure, 'coat'); k.rotation.set(Math.PI / 2, 0.75, 0); k.scale.set(1, 0.8, 1.2);
      }
      if (kind === 'silk') { var sash = mat({ color: C.trim, roughness: 0.25, metalness: 0.1 }); k = mesh(new T.TorusGeometry(0.585, 0.07, 14, 56), sash, 0, 1.45, 0, figure, 'coat'); k.rotation.x = Math.PI / 2; k.scale.set(1.02, 0.87, 1.4); for (i = -1; i <= 1; i += 2) { k = mesh(new T.CapsuleGeometry(0.055, 0.85, 6, 12), sash, i * 0.08, 0.96, 0.62, figure, 'coat'); k.rotation.set(-0.2, 0, i * 0.07); k.scale.z = 0.35; } mesh(new T.SphereGeometry(0.07, 16, 12), gold, 0, 1.45, 0.57, figure, 'coat'); }
      if (kind === 'feather') {
        var fs = new T.Shape(); fs.moveTo(0, 0.05); fs.quadraticCurveTo(0.1, -0.08, 0, -0.32); fs.quadraticCurveTo(-0.1, -0.08, 0, 0.05); g = new T.ShapeGeometry(fs, 8);
        var fm = mat({ color: '#3a4470', roughness: 0.45, metalness: 0.25, side: T.DoubleSide }), F = new T.InstancedMesh(g, fm, 160), n = 0, col = new T.Color();
        for (ring = 0; ring < 5; ring++) for (i = 0; i < 32; i++) { a = (i + (ring % 2) * 0.5) / 32 * Math.PI * 2; R = 0.36 + ring * 0.09; o.position.set(Math.cos(a) * R, 2.06 - ring * 0.14, Math.sin(a) * R * 0.86); o.rotation.set(0, -a + Math.PI / 2, 0, 'YXZ'); o.rotateX(-0.42 + ring * 0.05); o.scale.setScalar(0.95 + (i % 3) * 0.1); o.updateMatrix(); F.setMatrixAt(n, o.matrix); F.setColorAt(n++, col.set(i % 4 === 0 ? '#5a6bb0' : ring % 2 ? '#2b3358' : '#1c2240')); }
        fm.color.set('#ffffff'); F.userData.part = 'coat'; ctx.pickables.push(F); figure.add(F);
      }
      // sleeve and glove on the side that carries something
      k = mesh(new T.CapsuleGeometry(0.15, 0.62, 8, 18), m, 0.56, 1.46, 0.28, figure, 'coat'); k.rotation.set(-0.5, 0, 0.22); mesh(new T.SphereGeometry(0.095, 18, 14), dark, 0.68, 1.22, 0.5, figure, 'coat');
    }

    function drawWeapon(w) {
      clear(prop); prop.position.set(0.7, 1.22, 0.53); prop.rotation.set(0, 0, 0);
      var steel = mat({ color: '#dfe6f4', roughness: 0.18, metalness: 0.95 }), wood = mat({ color: '#6d432a', roughness: 0.7 }), k, i;
      function blade(len, wd) { var s = new T.Shape(); s.moveTo(-wd, 0); s.lineTo(-wd, len - wd * 2.4); s.lineTo(0, len); s.lineTo(wd, len - wd * 2.4); s.lineTo(wd, 0); s.lineTo(-wd, 0); var g = new T.ExtrudeGeometry(s, { depth: 0.012, bevelEnabled: true, bevelSize: 0.012, bevelThickness: 0.014, bevelSegments: 1 }); g.translate(0, 0, -0.006); return g; }
      if (w === 'sword' || w === 'dagger') { var sw = w === 'sword', L = sw ? 1.45 : 0.62; mesh(blade(L, sw ? 0.045 : 0.05), steel, 0, 0.12, 0, prop, 'weapon'); k = mesh(new T.CapsuleGeometry(0.026, sw ? 0.36 : 0.22, 6, 12), gold, 0, 0.11, 0, prop, 'weapon'); k.rotation.z = Math.PI / 2; mesh(new T.CylinderGeometry(0.03, 0.034, 0.28, 14), wood, 0, -0.04, 0, prop, 'weapon'); mesh(new T.SphereGeometry(0.052, 16, 12), sw ? gold : mat({ color: '#c2185b', roughness: 0.2, metalness: 0.3 }), 0, -0.21, 0, prop, 'weapon'); prop.rotation.z = -0.14; prop.rotation.x = 0.12; }
      if (w === 'bow') { var pts = []; for (i = 0; i <= 20; i++) { var t = i / 20 * 2 - 1; pts.push(new T.Vector3(0.36 * (1 - t * t) - 0.3 + 0.1 * Math.pow(Math.abs(t), 6), t * 1.02, 0)); } mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts), 40, 0.028, 10), wood, 0, 0.1, 0, prop, 'weapon'); mesh(new T.CylinderGeometry(0.005, 0.005, 2.02, 6), mat({ color: '#f3eadb' }), -0.21, 0.1, 0, prop, 'weapon'); for (i = -1; i <= 1; i += 2) mesh(new T.TorusGeometry(0.034, 0.01, 8, 18), gold, 0.055, 0.1 + i * 0.12, 0, prop, 'weapon').rotation.x = Math.PI / 2; }
      if (w === 'staff') { mesh(new T.CylinderGeometry(0.03, 0.036, 2.2, 14), wood, 0, 0.22, 0, prop, 'weapon'); k = mesh(new T.TorusGeometry(0.14, 0.026, 10, 32, Math.PI * 1.55), wood, 0, 1.46, 0, prop, 'weapon'); k.rotation.z = Math.PI * 1.72; k = mesh(new T.IcosahedronGeometry(0.085, 2), new T.MeshStandardMaterial({ color: '#fff', emissive: c(PCX.LIGHT[state.look.light].disc), emissiveIntensity: 1.8, roughness: 0.3 }), 0, 1.46, 0, prop, 'weapon'); k.userData.glow = true; }
      if (w === 'book') { prop.position.set(0.18, 1.18, 0.78); prop.rotation.set(-0.95, -0.12, 0); for (i = -1; i <= 1; i += 2) { k = mesh(new T.BoxGeometry(0.34, 0.05, 0.46), paper, i * 0.17, 0.03, 0, prop, 'weapon'); k.rotation.z = i * 0.14; k = mesh(new T.BoxGeometry(0.37, 0.02, 0.5), leather, i * 0.18, -0.01, 0, prop, 'weapon'); k.rotation.z = i * 0.14; } k = mesh(new T.PlaneGeometry(0.16, 0.16), new T.MeshBasicMaterial({ color: PCX.LIGHT[state.look.light].disc, transparent: true, opacity: 0.9 }), 0.17, 0.09, 0, prop, 'weapon'); k.rotation.x = -Math.PI / 2; k.rotation.z = Math.PI / 4; }
      if (w === 'rose') { var green = mat({ color: '#3f7a45', roughness: 0.7 }), red = mat({ color: '#b30f3a', roughness: 0.55, side: T.DoubleSide }); mesh(new T.CylinderGeometry(0.013, 0.016, 0.86, 10), green, 0, 0.18, 0, prop, 'weapon'); for (i = 0; i < 5; i++) { k = mesh(new T.ConeGeometry(0.014, 0.05, 6), green, (i % 2 ? 1 : -1) * 0.022, -0.05 + i * 0.12, 0, prop, 'weapon'); k.rotation.z = (i % 2 ? -1 : 1) * 1.2; } k = mesh(new T.SphereGeometry(0.075, 14, 8), green, 0.1, 0.34, 0, prop, 'weapon'); k.scale.set(1.2, 0.18, 0.6); for (i = 0; i < 13; i++) { var a2 = i * 2.4, r2 = 0.018 + i * 0.0072; k = mesh(new T.SphereGeometry(0.074, 14, 10, 0, Math.PI, 0.25, 1.7), red, Math.cos(a2) * r2, 0.67 - i * 0.004, Math.sin(a2) * r2, prop, 'weapon'); k.rotation.set(0.25 + i * 0.035, -a2 + Math.PI / 2, 0, 'YXZ'); k.scale.setScalar(0.62 + i * 0.045); } prop.rotation.z = -0.12; }
    }

    function drawLight(l) {
      var L = PCX.LIGHT[l] || PCX.LIGHT.candle, k, i; clear(disc);
      amb.color.set(L.rim); amb.groundColor.set(L.ground); key.color.set(L.disc).lerp(c('#ffffff'), 0.55); rim.color.set(L.rim); lamp.color.set(L.disc);
      amb.intensity = l === 'dawn' ? 1.2 : 0.95; rim.intensity = l === 'candle' ? 2.2 : 3.6; lamp.intensity = l === 'candle' ? 16 : 5;
      var glow = new T.MeshBasicMaterial({ color: L.disc });
      if (l === 'candle') {
        // seven candles on the pages instead of a disc, and a warm pointed window
        var win = new T.Shape(); win.moveTo(-0.95, 0); win.lineTo(-0.95, 1.7); win.quadraticCurveTo(-0.8, 2.75, 0, 3.15); win.quadraticCurveTo(0.8, 2.75, 0.95, 1.7); win.lineTo(0.95, 0); mesh(new T.ShapeGeometry(win, 24), new T.MeshBasicMaterial({ color: c(L.disc).lerp(c(L.low), 0.55) }), 0, 0.5, -1.7, disc, 'light');
        for (i = -1; i <= 1; i++) mesh(new T.BoxGeometry(0.035, i ? 2.45 : 3.1, 0.03), mat({ color: '#2a0c1c' }), i * 0.47, i ? 1.7 : 2.05, -1.68, disc); for (i = 0; i < 3; i++) mesh(new T.BoxGeometry(1.88, 0.03, 0.03), mat({ color: '#2a0c1c' }), 0, 1.1 + i * 0.6, -1.68, disc);
        [[-1.5, 0.7, 0.34], [-1.22, 1.0, 0.22], [-1.72, 0.25, 0.46], [1.62, 0.62, 0.28], [1.38, 0.98, 0.18], [1.78, 0.12, 0.42]].forEach(function (p) {
          mesh(new T.CylinderGeometry(0.075, 0.085, p[2], 16), mat({ color: '#f5e7d2', roughness: 0.6, emissive: '#ff9b45', emissiveIntensity: 0.22 }), p[0], 0.24 + p[2] / 2, p[1], disc, 'light'); k = mesh(new T.SphereGeometry(0.042, 12, 10), new T.MeshBasicMaterial({ color: '#ffd27a' }), p[0], 0.24 + p[2] + 0.07, p[1], disc, 'light'); k.scale.set(0.8, 1.9, 0.8); k.userData.flame = Math.random() * 9;
        });
      } else if (l === 'witch') {
        for (i = 0; i < 2; i++) { k = mesh(new T.TorusGeometry(1.42 - i * 0.24, 0.018 - i * 0.006, 8, 80), glow, 0, 2.15, -1.6, disc, 'light'); } for (i = 0; i < 3; i++) { k = mesh(new T.CylinderGeometry(0.009, 0.009, 2.46, 6), glow, Math.cos(i * 2.094 + Math.PI / 6) * 0.71, 2.15 + Math.sin(i * 2.094 + Math.PI / 6) * 0.71, -1.6, disc, 'light'); k.rotation.z = i * 2.094 + Math.PI / 6; }
        for (i = 0; i < 8; i++) { k = mesh(new T.OctahedronGeometry(0.05), glow, Math.cos(i * Math.PI / 4) * 1.42, 2.15 + Math.sin(i * Math.PI / 4) * 1.42, -1.58, disc, 'light'); } disc.userData.spin = true;
        mesh(new T.CircleGeometry(1.4, 48), new T.MeshBasicMaterial({ color: L.low, transparent: true, opacity: 0.45, depthWrite: false }), 0, 2.15, -1.65, disc, 'light');
      } else {
        var low = l === 'dawn', cv = document.createElement('canvas'), q; cv.width = cv.height = 256; q = cv.getContext('2d'); q.fillStyle = L.disc; q.fillRect(0, 0, 256, 256);
        if (!low) { q.fillStyle = L.mid; q.globalAlpha = 0.16; [[70, 80, 26], [160, 150, 36], [150, 60, 16], [80, 170, 20], [200, 100, 13], [115, 118, 11]].forEach(function (p) { q.beginPath(); q.arc(p[0], p[1], p[2], 0, 7); q.fill(); }); }
        var tex = new T.CanvasTexture(cv); tex.colorSpace = T.SRGBColorSpace; mesh(new T.CircleGeometry(low ? 1.5 : 1.28, 64), new T.MeshBasicMaterial({ map: tex, toneMapped: false }), 0, low ? 1.25 : 2.3, -1.9, disc, 'light');
        mesh(new T.RingGeometry(low ? 1.6 : 1.38, low ? 1.63 : 1.4, 72), new T.MeshBasicMaterial({ color: L.rim, transparent: true, opacity: 0.6 }), 0, low ? 1.25 : 2.3, -1.9, disc);
      }
      eyes.forEach(function (e) { e.material.color.set(L.rim); }); prop.traverse(function (p) { if (p.userData.glow) p.material.emissive.set(L.disc); });
      back.position.y = 0; disc.rotation.z = 0; if (l !== 'witch') disc.userData.spin = false;
    }

    /* weather: one instanced shape, moved in place */
    var W = null, N = small ? COUNT.small : COUNT.large, P = [], bolt = null, flash = 0;
    function drawWeather(w) {
      if (W) { root.remove(W); W.geometry.dispose(); W.material.dispose(); W = null; } if (bolt) { root.remove(bolt); bolt.geometry.dispose(); bolt.material.dispose(); bolt = null; }
      var g, m, n = N;
      if (w === 'snow') { g = new T.IcosahedronGeometry(0.026, 1); m = new T.MeshBasicMaterial({ color: '#ffffff' }); }
      else if (w === 'rain' || w === 'storm') { g = new T.CylinderGeometry(0.004, 0.004, 0.3, 4); m = new T.MeshBasicMaterial({ color: '#c9d6ff', transparent: true, opacity: 0.6 }); }
      else if (w === 'embers') { g = new T.OctahedronGeometry(0.024); m = new T.MeshBasicMaterial({ color: '#ff9440' }); }
      else if (w === 'petals') { var s = new T.Shape(); s.moveTo(0, -0.07); s.quadraticCurveTo(0.075, 0, 0, 0.07); s.quadraticCurveTo(-0.075, 0, 0, -0.07); g = new T.ShapeGeometry(s, 6); m = mat({ color: '#ffb3cd', side: T.DoubleSide, roughness: 0.6, emissive: '#8c2f52', emissiveIntensity: 0.4 }); n = Math.round(N * 0.6); }
      else { g = new T.IcosahedronGeometry(0.014, 0); m = new T.MeshBasicMaterial({ color: '#fff7e0' }); }
      W = new T.InstancedMesh(g, m, n); W.frustumCulled = false; root.add(W); P = [];
      for (var i = 0; i < n; i++) P.push({ x: (Math.random() - 0.5) * 6, y: 0.4 + Math.random() * 4, z: w === 'stars' ? -2.2 - Math.random() * 0.3 : -1.5 + Math.random() * 3.4, s: 0.6 + Math.random() * 0.9, p: Math.random() * 6.28 });
      if (w === 'stars') P.forEach(function (p) { p.x *= 1.25; p.y = 1 + Math.random() * 3.6; });
      if (w === 'storm') { var bs = new T.Shape(); [[0, 0], [-0.24, -0.75], [-0.02, -0.7], [-0.36, -1.6], [0.12, -0.92], [-0.08, -0.96], [0.2, 0]].forEach(function (p, j) { bs[j ? 'lineTo' : 'moveTo'](p[0], p[1]); }); bolt = new T.Mesh(new T.ShapeGeometry(bs), new T.MeshBasicMaterial({ color: '#fff4cf', transparent: true })); bolt.position.set(1.7, 4.1, -1.5); root.add(bolt); }
      move(0, 0);
    }
    function move(t, dt) {
      if (!W) return; var w = state.look.weather;
      for (var i = 0; i < P.length; i++) {
        var p = P[i];
        if (w === 'snow') { p.y -= dt * 0.45 * p.s; p.x += Math.sin(t * 0.8 + p.p) * dt * 0.16; }
        else if (w === 'rain' || w === 'storm') { p.y -= dt * 4.6 * p.s; p.x -= dt * 0.7; }
        else if (w === 'embers') { p.y -= dt * 0.3 * p.s; p.x += Math.sin(t * 1.4 + p.p) * dt * 0.3; }
        else if (w === 'petals') { p.y -= dt * 0.4 * p.s; p.x += dt * (0.35 + 0.25 * Math.sin(t + p.p)); }
        if (p.y < 0.3) p.y += 4.1; if (p.x > 3.1) p.x -= 6.2; if (p.x < -3.1 && w !== 'stars') p.x += 6.2;
        o.position.set(p.x, p.y, p.z); o.scale.setScalar(w === 'stars' ? p.s * (0.75 + 0.35 * Math.sin(t * 1.6 + p.p)) : w === 'embers' ? p.s * (0.8 + 0.3 * Math.sin(t * 5 + p.p)) : p.s);
        if (w === 'petals') o.rotation.set(t * p.s + p.p, t * 0.7 + p.p, p.p); else if (w === 'rain' || w === 'storm') o.rotation.set(0, 0, -0.15); else o.rotation.set(0, 0, 0);
        o.updateMatrix(); W.setMatrixAt(i, o.matrix);
      }
      W.instanceMatrix.needsUpdate = true;
    }

    var shown = {}, pop = 0;
    function apply(look) {
      state.look = look;
      if (shown.coat !== look.coat) drawCoat(look.coat);
      if (shown.weapon !== look.weapon) drawWeapon(look.weapon);
      if (shown.light !== look.light) drawLight(look.light);
      if (shown.weather !== look.weather) drawWeather(look.weather);
      if (shown.coat && (shown.coat !== look.coat || shown.weapon !== look.weapon)) pop = 1;
      shown = { coat: look.coat, weapon: look.weapon, light: look.light, weather: look.weather };
    }
    figure.position.y = prop.position.y = 0; root.position.y = -0.1;
    var fg = new T.Group(); root.add(fg); fg.add(figure, prop); fg.position.set(0, 0.33, 0); // on the pages
    state.apply = apply; apply(state.look);
    var px = 0, tx = 0;
    ctx.el.addEventListener('pointermove', function (e) { var b = ctx.el.getBoundingClientRect(); tx = ((e.clientX - b.left) / b.width - 0.5) * 0.5; });
    ctx.el.addEventListener('pointerleave', function () { tx = 0; });
    return {
      resize: function (w, h) { var a = w / h; ctx.camera.position.set(0, 2.5, a < 0.8 ? 9.4 : a < 1.05 ? 8 : 7.4); ctx.camera.lookAt(0, 1.62, 0); },
      frame: function (t, dt) {
        if (ctx.still) { move(0, 0); return; }
        px += (tx - px) * Math.min(1, dt * 4); root.rotation.y = px + Math.sin(t * 0.35) * 0.05; pop = Math.max(0, pop - dt * 3);
        var br = 1 + Math.sin(t * 1.5) * 0.006 + pop * pop * 0.05; fg.scale.set(br, 1 + Math.sin(t * 1.5) * 0.009, br); if (hem) hem.rotation.y = Math.sin(t * 0.6) * 0.05;
        if (disc.userData.spin) disc.children.forEach(function (k, i) { if (k.geometry.type === 'OctahedronGeometry') { var a = t * 0.12 + i; k.position.x = Math.cos(a) * 1.42; k.position.y = 2.15 + Math.sin(a) * 1.42; } });
        if (state.look.light === 'candle') { lamp.intensity = 15 + Math.sin(t * 9) * 1.2 + Math.sin(t * 23) * 0.8; disc.children.forEach(function (k) { if (k.userData.flame) k.scale.y = 1.9 + Math.sin(t * 11 + k.userData.flame) * 0.25; }); }
        if (bolt) { var ph = (t * 0.22) % 1; bolt.material.opacity = ph < 0.035 ? 1 : Math.max(0, 0.95 - (ph - 0.035) * 9); } // one soft flash in about 4.5 seconds, well under 3 a second
        move(t, dt);
      },
      pick: function (ob) { var part = ob.userData.part; if (part && state.onPick) state.onPick(part); }
    };
  }

  PCXS.mount = function (el, look, opts) {
    if (!el || !window.ND || !window.PCX) return null;
    opts = opts || {};
    var state = { look: look, onPick: opts.onPick || null }, still = el.querySelector('.nd-still');
    if (!still) { still = document.createElement('div'); still.className = 'nd-still'; el.appendChild(still); }
    PCX.draw(still, look, { fit: 'meet' });
    var tint = function (l) { el.setAttribute('data-light', l.light); };
    tint(look);
    var h = ND.stage(el, { fov: 36, camera: [0, 2.5, 7.4], look: [0, 1.62, 0], build: function (ctx) { return build(ctx, state); } });
    return {
      set: function (l) { state.look = l; PCX.draw(still, l, { fit: 'meet' }); tint(l); if (state.apply) { state.apply(l); if (h) h.redraw(); } },
      dispose: function () { if (h) h.dispose(); }
    };
  };
})();
