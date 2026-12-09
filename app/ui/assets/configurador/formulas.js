// GERADO por LE_CLAUDE\...\SIMULADOR_3D\construir_martelo.py — não editar aqui: a fonte é o simulador.
"use strict";
// Avaliador de fórmulas seguro (sem eval), com a mesma linguagem do Martelo V3:
//  - medidas: números, variáveis (H, L, P, HM, LM, PM, ESP, COMP, LARG, PAI_COMP…), + - * / // e parênteses
//  - regras de quantidade: comparações (< <= > >= == !=), and / or / not, «A if COND else B»,
//    funções CEIL, FLOOR, MIN, MAX (como em app/domain/regras_quantidade_expr.py)
// Variáveis são indiferentes a maiúsculas/minúsculas. Vírgula decimal aceite («0,5»).

const Formulas = (() => {
  const FUN = {CEIL: Math.ceil, FLOOR: Math.floor, MIN: Math.min, MAX: Math.max, ROUND: Math.round, ABS: Math.abs};

  function tokens(src) {
    const out = [], re = /\s*(?:(\d+(?:[.,]\d+)?)|([A-Za-z_]\w*)|(\/\/|<=|>=|==|!=|[-+*\/()<>,]))/y;
    let m, i = 0;
    src = String(src);
    while (i < src.length) {
      re.lastIndex = i;
      if (!(m = re.exec(src))) { if (/^\s*$/.test(src.slice(i))) break; throw new Error(`símbolo inválido perto de «${src.slice(i, i + 6)}»`); }
      i = re.lastIndex;
      if (m[1] != null) out.push({t: "num", v: parseFloat(m[1].replace(",", "."))});
      else if (m[2] != null) {
        const w = m[2].toLowerCase();
        out.push(["if", "else", "and", "or", "not"].includes(w) ? {t: "kw", v: w} : {t: "id", v: m[2].toUpperCase()});
      } else out.push({t: "op", v: m[3]});
    }
    return out;
  }

  function compile(src) {
    const tk = tokens(src); let k = 0;
    const peek = () => tk[k], next = () => tk[k++];
    const is = (t, v) => tk[k] && tk[k].t === t && (v === undefined || tk[k].v === v);
    const expect = (t, v) => { if (!is(t, v)) throw new Error(`esperava «${v || t}»`); return next(); };
    function ternary() {
      const a = orE();
      if (is("kw", "if")) { next(); const c = orE(); expect("kw", "else"); const b = ternary(); return ctx => (c(ctx) ? a(ctx) : b(ctx)); }
      return a;
    }
    function orE() { let a = andE(); while (is("kw", "or")) { next(); const l = a, r = andE(); a = ctx => (l(ctx) || r(ctx)); } return a; }
    function andE() { let a = notE(); while (is("kw", "and")) { next(); const l = a, r = notE(); a = ctx => (l(ctx) && r(ctx)); } return a; }
    function notE() { if (is("kw", "not")) { next(); const a = notE(); return ctx => !a(ctx); } return cmp(); }
    function cmp() {
      const first = sum(), rest = [];
      while (peek() && peek().t === "op" && ["<", "<=", ">", ">=", "==", "!="].includes(peek().v)) rest.push([next().v, sum()]);
      if (!rest.length) return first;
      return ctx => {
        let l = first(ctx);
        for (const [op, f] of rest) {
          const r = f(ctx);
          const ok = op === "<" ? l < r : op === "<=" ? l <= r : op === ">" ? l > r : op === ">=" ? l >= r : op === "==" ? l === r : l !== r;
          if (!ok) return false; l = r;
        }
        return true;
      };
    }
    function sum() {
      let a = term();
      while (is("op", "+") || is("op", "-")) { const op = next().v, l = a, r = term(); a = op === "+" ? ctx => l(ctx) + r(ctx) : ctx => l(ctx) - r(ctx); }
      return a;
    }
    function term() {
      let a = unary();
      while (is("op", "*") || is("op", "/") || is("op", "//")) {
        const op = next().v, l = a, r = unary();
        a = op === "*" ? ctx => l(ctx) * r(ctx) : op === "/" ? ctx => { const d = r(ctx); if (!d) throw new Error("divisão por zero"); return l(ctx) / d; }
          : ctx => { const d = r(ctx); if (!d) throw new Error("divisão por zero"); return Math.floor(l(ctx) / d); };
      }
      return a;
    }
    function unary() {
      if (is("op", "-")) { next(); const a = unary(); return ctx => -a(ctx); }
      if (is("op", "+")) { next(); return unary(); }
      return primary();
    }
    function primary() {
      const t = next(); if (!t) throw new Error("fórmula incompleta");
      if (t.t === "num") return () => t.v;
      if (t.t === "op" && t.v === "(") { const a = ternary(); expect("op", ")"); return a; }
      if (t.t === "id") {
        if (is("op", "(")) {
          const f = FUN[t.v]; if (!f) throw new Error(`função desconhecida ${t.v}`);
          next(); const args = [];
          if (!is("op", ")")) { args.push(ternary()); while (is("op", ",")) { next(); args.push(ternary()); } }
          expect("op", ")");
          return ctx => f(...args.map(a => a(ctx)));
        }
        const name = t.v;
        return ctx => { if (!(name in ctx) || ctx[name] == null || Number.isNaN(ctx[name])) throw new Error(`variável sem valor: ${name}`); return +ctx[name]; };
      }
      throw new Error(`símbolo inesperado «${t.v}»`);
    }
    const f = ternary();
    if (k < tk.length) throw new Error(`sobra «${tk[k].v}»`);
    return f;
  }

  const cache = new Map();
  // Avalia; devolve número (ou boolean nas condições). Lança Error com motivo em português.
  function evaluate(src, ctx) {
    if (typeof src === "number") return src;
    const key = String(src);
    let f = cache.get(key);
    if (!f) { f = compile(key); cache.set(key, f); }
    const up = {};
    for (const [k, v] of Object.entries(ctx || {})) up[k.toUpperCase()] = v;
    return f(up);
  }
  // Versão que nunca lança: devolve [valor, erro]
  function tryEval(src, ctx) { try { const v = evaluate(src, ctx); return [typeof v === "boolean" ? v : (Number.isFinite(v) ? v : NaN), null]; } catch (e) { return [NaN, e.message]; } }
  return {evaluate, tryEval, compile};
})();
