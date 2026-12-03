/* Desenho 3D dos roupeiros. Cada peça é uma caixa; as quantidades e os materiais
   vêm das linhas de custeio, as medidas vêm do que se escolheu nos passos. */
'use strict';
let gl, pf, bf, bl, nF, nL, cv, M4, cen = [0, 1.2, 0], raio = 1;
let cam = {y: -.5, p: .22, z: 1}, alvo = 0, aberta = 0;

const mul = (a, b) => {
  const r = new Float32Array(16);
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) r[j * 4 + i] += a[k * 4 + i] * b[j * 4 + k];
  return r;
};

function initGL(c) {
  cv = c;
  gl = c.getContext('webgl', {antialias: true, preserveDrawingBuffer: true});
  if (!gl) {
    c.parentNode.insertAdjacentHTML('beforeend', '<p class="q" style="position:absolute;top:60px;left:20px">Este computador não mostra o 3D. O resto funciona na mesma.</p>');
    return;
  }
  const s = (t, x) => { const h = gl.createShader(t); gl.shaderSource(h, x); gl.compileShader(h); return h; };
  pf = gl.createProgram();
  gl.attachShader(pf, s(gl.VERTEX_SHADER, 'attribute vec3 p,n;attribute vec4 c;uniform mat4 m;varying vec4 k;void main(){gl_Position=m*vec4(p,1.);if(length(n)<.1)gl_Position.z-=.00025*gl_Position.w;float l=length(n)<.1?1.:.7+.32*abs(dot(n,normalize(vec3(.35,.75,.9))));k=vec4(c.rgb*l,c.a);}'));
  gl.attachShader(pf, s(gl.FRAGMENT_SHADER, 'precision mediump float;varying vec4 k;void main(){gl_FragColor=k;}'));
  gl.linkProgram(pf); gl.useProgram(pf);
  bf = gl.createBuffer(); bl = gl.createBuffer();
  gl.enable(gl.DEPTH_TEST); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1, 1);
  gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
}

function malha(b) {
  const f = [], l = [];
  const F = [[0, 0, 1, [0, 1, 3, 2]], [0, 0, -1, [4, 5, 7, 6]], [1, 0, 0, [1, 5, 7, 3]], [-1, 0, 0, [0, 4, 6, 2]], [0, 1, 0, [2, 3, 7, 6]], [0, -1, 0, [0, 1, 5, 4]]];
  const E = [0, 1, 1, 3, 3, 2, 2, 0, 4, 5, 5, 7, 7, 6, 6, 4, 0, 4, 1, 5, 2, 6, 3, 7];
  for (const [x, y, z, w, h, d, c, r, o] of b) {
    const s = r ? Math.sin(r[2]) : 0, k = r ? Math.cos(r[2]) : 1, v = [];
    const R = (X, Z) => r ? [r[0] + (X - r[0]) * k - (Z - r[1]) * s, r[1] + (X - r[0]) * s + (Z - r[1]) * k] : [X, Z];
    for (let i = 0; i < 8; i++) {
      const q = R(x + (i & 1 ? w : 0), z + (i & 4 ? 0 : d));
      v.push([q[0] / 1e3, (y + (i & 2 ? h : 0)) / 1e3, q[1] / 1e3]);
    }
    if (o !== 1) for (const [nx, ny, nz, q] of F) {
      const n = [nx * k - nz * s, ny, nx * s + nz * k];
      for (const i of [0, 1, 2, 0, 2, 3]) f.push(...v[q[i]], ...n, ...c, 1);
    }
    if (o !== 2) for (const i of E) l.push(...v[i], 0, 0, 0, .25, .18, .12, o ? 1 : .75);
  }
  return [new Float32Array(f), new Float32Array(l)];
}

function cena(b, centra) {
  if (!gl) return;
  const [f, l] = malha(b);
  nF = f.length / 10; nL = l.length / 10;
  gl.bindBuffer(gl.ARRAY_BUFFER, bf); gl.bufferData(gl.ARRAY_BUFFER, f, gl.DYNAMIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, bl); gl.bufferData(gl.ARRAY_BUFFER, l, gl.DYNAMIC_DRAW);
  if (centra) {
    const um = centra[3];
    cen = [centra[0] / 2e3, centra[1] / 2e3 - (um ? centra[1] * .00007 : 0), centra[2] / 2e3];
    raio = centra[1] / 2e3 * (um ? 1.16 : 1);
  }
  pinta();
}

function pinta() {
  if (!gl || !cv.isConnected) return;
  const w = cv.clientWidth, h = cv.clientHeight, q = Math.min(devicePixelRatio || 1, 2);
  if (cv.width !== (w * q | 0) || cv.height !== (h * q | 0)) { cv.width = w * q; cv.height = h * q; }
  gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0, 0, 0, 0); gl.clear(16640);
  const as = w / h, t = Math.tan(.33), D = (Math.max(raio / t, cen[0] / t / as) * 1.22 + cen[2] * 2) * cam.z;
  const n = Math.max(.05, D * .15), fa = D * 4;
  const pr = new Float32Array([1 / t / as, 0, 0, 0, 0, 1 / t, 0, 0, 0, 0, -(fa + n) / (fa - n), -1, 0, 0, -2 * fa * n / (fa - n), 0]);
  const cy = Math.cos(cam.y), sy = Math.sin(cam.y), cp = Math.cos(cam.p), sp = Math.sin(cam.p);
  const vw = new Float32Array([cy, sp * sy, -cp * sy, 0, 0, cp, sp, 0, sy, -sp * cy, cp * cy, 0, 0, 0, 0, 1]);
  const tr = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -cen[0], -cen[1], -cen[2], 1]);
  const re = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, -D, 1]);
  M4 = mul(pr, mul(re, mul(vw, tr)));
  gl.uniformMatrix4fv(gl.getUniformLocation(pf, 'm'), false, M4);
  for (const [b, c, m] of [[bf, nF, gl.TRIANGLES], [bl, nL, gl.LINES]]) {
    gl.bindBuffer(gl.ARRAY_BUFFER, b);
    [['p', 3, 0], ['n', 3, 12], ['c', 4, 24]].forEach(([k, s, o]) => {
      const i = gl.getAttribLocation(pf, k);
      gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, s, gl.FLOAT, false, 40, o);
    });
    gl.drawArrays(m, 0, c);
  }
  etiquetas();
}

const proj = (x, y, z) => {
  const v = [x / 1e3, y / 1e3, z / 1e3, 1], r = [0, 0, 0, 0];
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) r[i] += M4[j * 4 + i] * v[j];
  return [(r[0] / r[3] + 1) / 2 * cv.clientWidth, (1 - r[1] / r[3]) / 2 * cv.clientHeight];
};

/* ---------- cores ---------- */
const FERRO = [.55, .55, .56], PAREDE = [.86, .85, .83], LUZ = [1, .88, .35], ACESO = [.95, .68, .25];
const CORES = [[/LINHO/, .9, .86, .77], [/CARV|ROBLE|OAK/, .78, .62, .43], [/ANTRAC|PRET|BLACK/, .27, .28, .29], [/BRANC|WHITE|SUPERPAN/, 1, 1, .99], [/CINZ|GREY/, .66, .66, .66], [/NOGUEIRA|WENG/, .46, .32, .22], [/BEGE|NUDE|CASH/, .86, .78, .68], [/EGGER|FOL |FAIA|PINHO|MAPLE|B[ÉE]TULA/, .83, .72, .56], [/./, .8, .76, .7]];
const cor = nome => CORES.find(c => c[0].test((nome || '-').toUpperCase())).slice(1);

/* ---------- o que leva cada módulo, contado nas linhas de custeio ---------- */
const doModulo = (a, m) => linhasDe(a).filter(l => l.u === m.u || a.px.some(p => p.u === l.u && p.mod === m.u));
const EXTRAIVEL = /TROMBONE|EXTRAIVEL|EXTRAÍVEL/i;

/* As quantidades são as do custeio, para UM módulo: o que se desenha é o que se paga. */
function conta(a, m, ls = doModulo(a, m)) {
  const cat = D.modulos.find(x => x.id === m.id) || {portas: 0, gavetas: 0, prateleiras: 0, varoes: 0};
  if (!ls.length) {
    const c = Math.min(cat.varoes, cat.prateleiras);
    return {ls, np: cat.portas, g: cat.gavetas, c, p: cat.prateleiras - c, v: cat.varoes - c, dob: cat.portas * 5, pux: cat.portas, pes: 4, sup: 4 * cat.prateleiras, sv: 0, ext: 0, outros: 0};
  }
  const soma = (re, f = () => true) => Math.round(ls.filter(l => l.tipo !== 'PECA_COMPOSTA' && re.test(l.cod) && f(l)).reduce((s, l) => s + (l.qt || 0), 0));
  const metro = l => !EXTRAIVEL.test(l.mat), prat = soma(/^PRAT_/), var1 = soma(/^VARAO$/, l => metro(l) && /PRAT/.test(l.pai || ''));
  const c = Math.min(prat, var1);
  return {
    ls, np: soma(/^PORTA_/), g: soma(/^FRENTE_GAVETA/), c, p: prat - c,
    v: soma(/^VARAO$/, metro) - var1 + soma(/^FER/, l => /VARAO/i.test(l.mat) && metro(l) && /^ML/i.test(l.un)),
    dob: soma(/^DOBRADICA/), pux: soma(/^PUXADOR/), pes: soma(/^PES/), sup: soma(/^SUPORTE_PRATELEIRA/, metro), sv: soma(/^SUPORTE_(CENTRAL|LATERAL)_VARAO/, metro),
    ext: soma(/./, l => EXTRAIVEL.test(l.mat)),
    outros: soma(/^ACESSORIOS_ROUPEIRO|^FER/, l => !l.pai && l.tipo === 'FERRAGEM' && !/VARAO|VARÃO|LED|SENSOR|TRANSF|CABO|FUNDO|SUPORTE|GRAMPA/i.test(l.mat || ''))
  };
}

/* Corpos de um módulo, de cima para baixo (um só, ou empilhados com nicho). */
function corpos(a, m) {
  const ls = doModulo(a, m), ds = ls.filter(l => l.tipo === 'DIVISAO_INDEPENDENTE'), t = alt(a, m);
  if (ds.length < 2) return [{y: 0, t, um: true, n: conta(a, m, ls)}];
  let y = Math.min(a.H, ds.reduce((s, d) => s + (d.c || 0), 0));
  return ds.map(d => { const topo = y; y = Math.max(0, y - (d.c || 0)); return {y, t: topo, n: conta(a, m, ls.filter(l => l.div === d.k))}; });
}

/* Total de cada ferragem no artigo, para se comparar com o desenho. */
function ferragens(a) {
  const T = [['dobradiça', 'dobradiças', 'dob'], ['puxador ou fechadura', 'puxadores ou fechaduras', 'pux'], ['pé', 'pés', 'pes'], ['suporte de prateleira', 'suportes de prateleira', 'sup'], ['varão', 'varões', 'var'], ['suporte de varão', 'suportes de varão', 'sv'], ['varão extraível', 'varões extraíveis', 'ext']], s = {};
  a.m.forEach(m => { const n = conta(a, m); n.var = n.c + n.v; T.forEach(t => s[t[2]] = (s[t[2]] || 0) + n[t[2]] * (m.q || 1)); });
  return T.filter(t => s[t[2]]).map(t => `${s[t[2]]} ${s[t[2]] === 1 ? t[0] : t[1]}`).join(' · ');
}

/* ---------- caixas de um roupeiro ---------- */
function caixas(a, ate, x0 = 0) {
  const b = [], H = a.H, L = LD(a), P = a.P, um = !x0;
  const A = (x, y, z, w, h, d, c, r, o) => b.push([x0 + x, y, z, w, h, d, c, r && [x0 + r[0], r[1], r[2]], o]);
  const hi = um && S.f === 1 ? linhasDe(a).find(l => l.k === S.hi) : null;
  /* cor da peça: a do material da linha; a linha escolhida acende */
  const K = (ls, u, re, chave) => {
    if (hi && re.test(hi.cod) && hi.u === u) return ACESO;
    const l = ls.find(x => re.test(x.cod) && x.mat && x.tipo !== 'PECA_COMPOSTA');
    return cor(l ? l.mat : nomeVS(a, chave));
  };
  if (ate < 3) A(0, 0, 0, L, H, P, [.4, .3, .2], null, 1);
  const rem = linhasDe(a).filter(l => l.u === 'rem'), G = 'MATERIAL_';
  /* num item já criado só se desenham os remates que ele tem */
  const tem = re => !a.item || rem.some(l => re.test(l.cod) && l.qt);
  if (ate >= 2) {
    a.s.forEach((s, i) => {
      const x = i ? L : 0;
      if (s === 'p') { if (um) A(i ? L + 4 : -64, 0, -20, 60, H + 90, P + 260, PAREDE); }
      else A(i ? L + 1 : -20, 0, 0, 19, H, P + 19, K(rem, 'rem', /^LATERAL_ACAB/, G + 'LATERAL_ACABAMENTO'));
      if (tem(/^REMATE_V/)) A(i ? L - 20 : 0, 0, P - 60, 20, H, 79, K(rem, 'rem', /^REMATE_V/, G + 'REMATES_VERTICAIS'));
    });
    /* JF_VIVA: o rodapé e o remate de teto ficam atrás da porta */
    if (tem(/^RODAPE/)) A(20, 0, P - 70, L - 40, 70, 19, K(rem, 'rem', /^RODAPE/, G + 'RODAPES'));
    if (tem(/^RODATETO/)) A(20, H - 60, P - 20, L - 40, 60, 19, K(rem, 'rem', /^RODATETO/, G + 'RODATETOS'));
  }
  if (ate < 3) return b;
  const W = larguras(a), e = 19, esc = (L - 40) / L;
  let x = 20, i = 0;
  a.m.forEach((m, im) => {
    const w = W[im].w * esc, p = pro(a, m), z = P - p, cs = corpos(a, m);
    const marca = im === sel && um && S.f === 1 && S.v === 'p' && (a.st === 2 || a.st === 3);
    for (let q = 0; q < W[im].q; q++, i++, x += w) cs.forEach((c, j) => {
      const n = c.n, T = c.um || !j ? c.t - 60 : c.t, base = j === cs.length - 1, Y = base ? c.y + 70 : c.y;
      const k = (re, v) => marca ? [.93, .82, .58] : K(n.ls, m.u, re, G + v);
      const la = k(/^LATERAL_(?!0000|2100)/, 'LATERAIS');
      const fe = (re, c = FERRO) => hi && hi.u === m.u && re.test(hi.cod) ? ACESO : c;
      A(x, Y, z, w, T - Y, 10, k(/^COSTA/, 'COSTAS'));
      A(x, Y, z + 10, e, T - Y, p - 30, la); A(x + w - e, Y, z + 10, e, T - Y, p - 30, la);
      A(x + e, Y, z + 10, w - 2 * e, e, p - 30, k(/^FUNDO_2(0|2)/, 'FUNDOS'));
      A(x + e, T - e, z + 10, w - 2 * e, e, p - 30, k(/^(TETO_2(0|10)|TAMPO)/, 'TETOS'));
      /* pés: duas filas, tantos quantos estão no custeio */
      if (base) for (let f = 0; f < n.pes; f++) {
        const atras = f % 2, nf = Math.ceil((n.pes - atras) / 2), g = f >> 1;
        A(x + (nf < 2 ? w / 2 - 20 : 30 + (w - 100) * g / (nf - 1)), c.y, atras ? z + 60 : P - 120, 40, 70, 40, fe(/^PES|FUNDO\[/, [.2, .2, .2]));
      }
      const f = {x, w, z, p, T, Y, e, K, fe, G, P, H, i, y0: base ? c.y + 10 : Y + 2, y1: j ? T - 2 : c.t - 10};
      if (ate >= 4) interior(A, a, m, n, f);
      if (ate >= 5) portas(A, a, m, n, f);
    });
  });
  if (ate >= 4) luzes(A, a, {W, esc, P, e});
  return b;
}

function interior(A, a, m, n, {x, w, z, p, T, Y, e, K, fe, G}) {
  const ix = x + e, iw = w - 2 * e, d = p - 50;
  const cp = K(n.ls, m.u, /^PRAT/, G + 'PRATELEIRAS_AMOVIVEIS'), cv2 = fe(/VARAO/), cs = fe(/^SUPORTE_PRAT/, [.3, .3, .3]);
  const nprat = n.c + n.p, sp = nprat ? Math.round(n.sup / nprat) : 0, nv = n.c + n.v, sv = nv ? Math.round(n.sv / nv) : 0;
  const pr = (y, c = cp) => {
    A(ix, y, z + 10, iw, e, d, c);
    /* suportes: pinos por baixo da prateleira, metade de cada lado */
    for (let s = 0; s < sp; s++) { const l = s % 2, k = Math.ceil((sp - l) / 2), g = s >> 1; A(l ? ix + iw - 12 : ix, y - 10, z + 10 + (k < 2 ? d / 2 : 40 + (d - 90) * g / (k - 1)), 12, 10, 10, cs); }
  };
  const va = y => {
    A(ix, y, z + p / 2 - 12, iw, 25, 25, cv2);
    for (let s = 0; s < sv; s++) A(sv < 2 ? ix + iw / 2 - 8 : ix + (iw - 16) * s / (sv - 1), y - 6, z + p / 2 - 18, 16, 56, 37, fe(/SUPORTE.*VARAO/, [.42, .42, .44]));
  };
  let gt = Y + e;
  if (n.g) {
    const gh = Math.min(185, (T - Y - 60) / n.g), fr = K(n.ls, m.u, /^(FRENTE_GAVETA|GAVETA)/, G + 'FRENTES_GAVETA').map(v => v * .95), ld = K(n.ls, m.u, /^LADO_GAVETA/, G + 'LADOS_GAVETA');
    gt += gh * n.g + 20;
    if (gt < T - 80) pr(gt, K(n.ls, m.u, /^TETO_2111/, G + 'TETOS'));
    for (let j = 0; j < n.g; j++) {
      const y = Y + e + 12 + j * gh;
      A(ix + 35, y, z + d - 25, iw - 70, gh - 14, e, fr);
      A(ix + 35, y, z + 60, iw - 70, gh - 60, d - 90, ld);
      for (const cx of [ix + 20, ix + iw - 33]) A(cx, y + 8, z + 60, 13, 40, d - 90, fe(/^CORREDICA/, [.72, .73, .75]));
    }
  }
  const alto = Math.min(360, (T - gt) * .3);
  for (let j = 0; j < n.c; j++) { const y = T - alto - (T - alto - gt) * j / n.c; pr(y); va(y - 70); }
  const t1 = n.c ? Math.min(Y + 900, T - 500) : T;
  for (let j = 1; j <= n.p; j++) { const y = gt + (t1 - gt) * j / (n.p + (n.c ? 0 : 1)); if (y < T - 60) pr(y); }
  for (let j = 0; j < n.v; j++) va(T - (T - gt) / (n.p + 1) - 75 - j * 900);
  /* varão extraível: da frente para trás, por baixo da prateleira de cima */
  const ye = (n.c ? T - alto : n.p ? T - (T - gt) / (n.p + 1) : T - e) - 45;
  for (let j = 0; j < n.ext; j++) { const cx = ix + iw * (j + 1) / (n.ext + 1); A(cx - 10, ye, z + 60, 20, 22, d - 110, cv2); A(cx - 16, ye + 22, z + 70, 32, 20, 40, cv2); A(cx - 16, ye + 22, z + d - 110, 32, 20, 40, cv2); }
  for (let j = 0; j < n.outros; j++) A(ix + iw * .15, gt + 260 + j * 170, z + 60, iw * .7, 60, d - 100, [.45, .56, .63]);
}

/* Portas a toda a altura do corpo, com 10 mm de folga em baixo e em cima. */
function portas(A, a, m, n, {x, w, i, P, K, fe, G, y0, y1}) {
  const pux = n.ls.find(l => /^PUXADOR/.test(l.cod)), np = (pux ? pux.mat || '' : n.ls.length ? '' : nomeVS(a, 'FERRAGEM_PUXADOR')).toUpperCase(), ah = y1 - y0;
  for (let j = 0; j < n.np; j++) {
    const dw = w / n.np - 3, dx = x + j * w / n.np + 1.5, esq = n.np >= 2 ? j % 2 === 0 : i % 2 === 0;
    const r = [esq ? dx : dx + dw, P, aberta * 1.75 * (esq ? 1 : -1)];
    A(dx, y0, P, dw, ah, 19, K(n.ls, m.u, /^PORTA_/, G + 'PORTAS'), r);
    /* as dobradiças e os puxadores repartem-se pelas portas, sem inventar nenhum */
    const meu = t => Math.floor(t / n.np) + (j < t % n.np ? 1 : 0), nd = meu(n.dob);
    for (let q = 0; q < nd; q++) A(esq ? dx + 4 : dx + dw - 56, nd < 2 ? y0 + ah / 2 : y0 + Math.min(90, ah * .12) + (ah - Math.min(250, ah * .3)) * q / (nd - 1), P - 14, 52, 50, 14, fe(/^DOBRADICA/, [.7, .71, .73]), r);
    const hx = esq ? dx + dw - 30 : dx + 5, hy = y0 + Math.min(ah * .36, 1000), c = fe(/^PUXADOR/, /PRET|BLACK|ANTRAC/.test(np) ? [.12, .12, .12] : /FRESADO/.test(np) ? [.62, .58, .52] : [.35, .35, .36]);
    for (let q = 0; q < meu(n.pux); q++) {
      if (/FRESADO/.test(np)) A(hx, hy + q * 500, P + 19, 25, ah * .16, 3, c, r);
      else if (/FECHADURA/.test(np)) { A(hx - 4, hy + 100 + q * 200, P + 19, 30, 30, 6, [.75, .76, .78], r); A(hx + 8, hy + 107 + q * 200, P + 25, 6, 16, 2, [.1, .1, .1], r); A(hx - 12, hy + 85 + q * 200, P - 18, 46, 60, 18, [.6, .61, .63], r); }
      else if (/TIC|PUSH/.test(np)) A(esq ? dx + dw - 30 : dx + 10, y1 - 50 - q * 200, P - 40, 20, 16, 40, c);
      else if (/CILINDRO|BOTAO|BOTÃO/.test(np)) A(hx, hy + 150 + q * 200, P + 19, 20, 20, 24, c, r);
      else A(hx, hy + 80 + q * 300, P + 19, 14, Math.min(160, ah * .5), 28, c, r);
    }
  }
}

/* Calhas LED: ao alto nas laterais quando o comprimento usa H, senão no teto. */
function luzes(A, a, {W, esc, P, e}) {
  const ls = linhasDe(a).filter(l => /^CALHA_LED|^FITA_LED/.test(l.cod)), xs = [];
  let x = 20, ho = 0, ve = 0;
  a.m.forEach((m, i) => { for (let q = 0; q < W[i].q; q++) { xs.push([x, W[i].w * esc, alt(a, m) - 60]); x += W[i].w * esc; } });
  if (!xs.length) return;
  ls.forEach(l => {
    const c = S.hi === l.k ? ACESO : LUZ;
    for (let j = 0; j < Math.round(l.qt || 0); j++) {
      if (/H/i.test(l.comp || '')) {
        const k = ve++, q = xs[(k >> 1) % xs.length];
        A(k % 2 ? q[0] + q[1] - e - 16 : q[0] + e, 95, P - 60, 16, Math.min(l.c || 2000, q[2] - 120), 20, c, null, 2);
      } else {
        const q = xs[ho++ % xs.length];
        A(q[0] + e, q[2] - e - 18, P - 70, Math.min(l.c || q[1], q[1] - 2 * e), 16, 20, c, null, 2);
      }
    }
  });
}

/* ---------- rato ---------- */
function pico(ev, a) {
  const r = cv.getBoundingClientRect(), mx = ev.clientX - r.left, my = ev.clientY - r.top;
  let x = LD(a) / 2, y = a.H / 2;
  for (let i = 0; i < 25; i++) {
    const p = proj(x, y, a.P), u = proj(x + 10, y, a.P), v = proj(x, y + 10, a.P);
    const A = (u[0] - p[0]) / 10, B = (v[0] - p[0]) / 10, C = (u[1] - p[1]) / 10, E = (v[1] - p[1]) / 10, k = A * E - B * C;
    if (Math.abs(k) < 1e-9) return null;
    const ex = mx - p[0], ey = my - p[1];
    x += (ex * E - ey * B) / k; y += (ey * A - ex * C) / k;
  }
  return [x, y];
}

function rato(a) {
  let o = null;
  const div = ev => {
    if (!a || a.st !== 2 || S.v !== 'p') return -1;
    const p = pico(ev, a);
    if (!p || p[1] < -50 || p[1] > a.H + 50) return -1;
    let x = 0; const W = larguras(a);
    for (let i = 0; i < W.length - 1; i++) { x += W[i].w * W[i].q; if (W[i].q + W[i + 1].q === 2 && Math.abs(p[0] - x) < 45) return i; }
    return -1;
  };
  cv.onpointerdown = e => { cv.setPointerCapture(e.pointerId); o = {x: e.clientX, y: e.clientY, cy: cam.y, cp: cam.p, d: div(e), mv: 0, w: a && larguras(a).map(w => w.w * w.q)}; };
  cv.onpointermove = e => {
    if (!o) { cv.style.cursor = div(e) >= 0 ? 'ew-resize' : 'grab'; return; }
    if (Math.abs(e.clientX - o.x) + Math.abs(e.clientY - o.y) > 4) o.mv = 1;
    if (!o.mv) return;
    if (o.d >= 0) {
      const p = pico(e, a); if (!p) return;
      const i = o.d, x = o.w.slice(0, i).reduce((s, w) => s + w, 0), t = o.w[i] + o.w[i + 1], n = Math.round((p[0] - x) / 5) * 5;
      if (n < 200 || t - n < 200) return;
      a.m[i].fx = n; a.m[i + 1].fx = t - n; delete a.m[i].lf; delete a.m[i + 1].lf;
      if (!a.item && !a.m.some(m => !m.fx)) a.m[i + 1].fx = null;
      cena(caixas(a, nivel(a))); return;
    }
    cam.y = o.cy + (e.clientX - o.x) * .008; cam.p = Math.max(-.1, Math.min(1.4, o.cp + (e.clientY - o.y) * .006)); pinta();
  };
  cv.onpointerup = e => {
    if (!o) return;
    const q = o; o = null;
    if (q.d >= 0 && q.mv) { mexe(a); return; }
    if (!q.mv && a && a.st >= 2 && S.v === 'p') {
      const p = pico(e, a);
      if (p) { let x = 0; larguras(a).forEach((w, i) => { if (p[0] >= x && p[0] < x + w.w * w.q) sel = i; x += w.w * w.q; }); tela(); }
    }
  };
  cv.onpointercancel = () => o = null;
  cv.onwheel = e => { e.preventDefault(); cam.z = Math.max(.4, Math.min(2.5, cam.z * (e.deltaY > 0 ? 1.08 : .925))); pinta(); };
}

const roupeiros = () => S.a.filter(a => !a.man && a.L && a.m.length);
function todos() {
  let x = 0; const b = [];
  roupeiros().forEach(a => { b.push(...caixas(a, 5, x || .001)); x += LD(a) + 450; });
  return b;
}
function anima() {
  const d = alvo - aberta;
  if (Math.abs(d) < .01) aberta = alvo; else aberta += d * .16;
  cena(S.f === 2 ? todos() : caixas(S.a[S.i], nivel(S.a[S.i])));
  if (aberta !== alvo) requestAnimationFrame(anima);
}
const nivel = a => S.v !== 'p' ? 5 : a.st <= 3 ? a.st + 1 : 5;
