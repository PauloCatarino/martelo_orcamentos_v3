// GERADO por LE_CLAUDE\...\SIMULADOR_3D\construir_martelo.py — não editar aqui: a fonte é o simulador.
"use strict";
// Vista 3D: constrói as malhas a partir do layout do modelo, câmara (3D / frente / planta), escolha com o rato,
// portas e gavetas animadas, realces, «fantasma» ao largar peças e cotas em HTML por cima do 3D.

class View3D {
  constructor(el) {
    const S = this.S = 0.001;
    this.el = el;
    this.renderer = new THREE.WebGLRenderer({antialias: true, alpha: true, preserveDrawingBuffer: true});
    this.renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.15;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    el.prepend(this.renderer.domElement);
    this.scene = new THREE.Scene();
    this.persp = new THREE.PerspectiveCamera(32, 1, 0.05, 200);
    this.ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, -50, 200);
    this.cam = this.persp;
    this.mode = "orbit"; this.theta = -0.42; this.phi = 0.2; this.dist = 7; this.target = new THREE.Vector3(1.6, 1.25, 0.3); this.oz = 1;
    const hemi = new THREE.HemisphereLight(0xfffaf2, 0xa89886, 2.1); this.scene.add(hemi);
    const sun = this.sun = new THREE.DirectionalLight(0xfff1de, 2.2);
    sun.position.set(-3, 6, 6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
    Object.assign(sun.shadow.camera, {left: -6, right: 6, top: 6, bottom: -6, near: 0.5, far: 25}); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02;
    this.scene.add(sun, sun.target);
    const fill = new THREE.DirectionalLight(0xdfe8ff, 0.7); fill.position.set(5, 3, 4); this.scene.add(fill);
    const front = new THREE.DirectionalLight(0xffffff, 0.6); front.position.set(0, 1.5, 8); this.scene.add(front);
    this.room = new THREE.Group(); this.model = new THREE.Group(); this.over = new THREE.Group(); this.dims = new THREE.Group();
    this.scene.add(this.room, this.model, this.over, this.dims);
    this.mats = new Map(); this.tex = new Map(); this.anim = new Map();
    this.pickables = []; this.volumes = []; this.labelEls = []; this.labels = [];
    this.ray = new THREE.Raycaster();
    this.doorMode = "open"; this.hoverKey = null;
    this.labelLayer = document.createElement("div"); this.labelLayer.className = "labels"; el.appendChild(this.labelLayer);
    new ResizeObserver(() => this.resize()).observe(el);
    this.resize();
    const loop = () => { this.tick(); requestAnimationFrame(loop); };
    requestAnimationFrame(loop);
  }

  resize() {
    const w = this.el.clientWidth || 1, h = this.el.clientHeight || 1;
    this.renderer.setSize(w, h, false);
    this.persp.aspect = w / h; this.persp.updateProjectionMatrix();
    this.aspect = w / h;
  }

  // ---------- Texturas ----------
  texture(kind) {
    if (!kind || kind === "plain") return null;
    if (this.tex.has(kind)) return this.tex.get(kind);
    const c = document.createElement("canvas"); c.width = 256; c.height = 512;
    const g = c.getContext("2d"); g.fillStyle = "#e2ddd5"; g.fillRect(0, 0, 256, 512);
    let seed = 77; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    if (kind === "wood") {
      for (let i = 0; i < 380; i++) {
        const x = rnd() * 270, wv = rnd() * 14, a = 0.03 + rnd() * 0.14;
        g.strokeStyle = `rgba(${i % 4 ? "92,66,44" : "255,250,235"},${a})`; g.lineWidth = 0.4 + rnd() * 1.6;
        g.beginPath(); g.moveTo(x, 0); g.bezierCurveTo(x - wv, 170, x + wv, 340, x + wv * 0.4, 512); g.stroke();
      }
    } else {
      for (let i = 0; i < 1500; i++) { g.fillStyle = i % 2 ? "rgba(140,128,110,.18)" : "rgba(255,255,255,.25)"; g.fillRect(rnd() * 256, rnd() * 512, 0.7, 2 + rnd() * 10); }
      for (let i = 0; i < 600; i++) { g.fillStyle = "rgba(140,128,110,.12)"; g.fillRect(rnd() * 256, rnd() * 512, 3 + rnd() * 16, 0.6); }
    }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4;
    this.tex.set(kind, t); return t;
  }
  material(ref, variant = "", descricao = "") {
    const k = JSON.stringify([ref,variant,descricao]);
    if (this.mats.has(k)) return this.mats.get(k);
    const D = ref ? Model.decor(ref) : {c: "#cfc8bc", g: "plain"};
    let m;
    const mp=Model.MP[ref];
    if (!variant && mp?.tipo==="VIDRO" && /^M[2²]$/i.test(mp.un) && !/ESPELHO|OPACO|LACADO/i.test(mp.d)) {
      const bronze=/BRONZE|FUM[EÉ]/i.test(mp.d);
      m=new THREE.MeshStandardMaterial({color:bronze?0x98725d:0x9edce4,roughness:0.14,
        transparent:true,opacity:bronze?0.36:0.19,depthWrite:false,side:THREE.DoubleSide});
    }
    else if (variant === "rail") m = new THREE.MeshStandardMaterial({color: 0xb9bcc0, metalness: 0.85, roughness: 0.28});
    else if (variant === "led") m = new THREE.MeshStandardMaterial({color: 0xfff3d6, emissive: 0xffe2a8, emissiveIntensity: 1.6});
    else if (variant === "wire") m = new THREE.MeshStandardMaterial({color: 0x8d9094, metalness: 0.7, roughness: 0.35});
    else if (variant === "dark") m = new THREE.MeshStandardMaterial({color: 0x3a3836, metalness: 0.2, roughness: 0.6});
    else if (variant === "lacquer") m = new THREE.MeshStandardMaterial({color: 0xf6f4ef, roughness: 0.55});
    else {
      m = new THREE.MeshStandardMaterial({color: new THREE.Color(D.c), roughness: D.g === "wood" ? 0.62 : 0.78, map: this.texture(D.g)});
      if ((Model.MP[ref]?.textura || descricao) && window.MARTELO_CFG?.textura) {
        window.MARTELO_CFG.textura(ref,descricao).then(tex => {
          if (tex) { m.map = tex; m.color.set(0xffffff); m.needsUpdate = true; }
        });
      }
      if (variant === "ghost" || variant === "xray") { m.transparent = true; m.opacity = variant === "xray" ? 0.1 : 0.16; m.depthWrite = false; }
    }
    this.mats.set(k, m); return m;
  }
  hl(base, kind) {
    const m = base.clone();
    if (m.transparent && m.opacity < 0.2) m.opacity = 0.45;
    if (kind === "sel") { m.emissive = new THREE.Color(0xc0392b); m.emissiveIntensity = 0.32; }
    else { m.emissive = new THREE.Color(0xe08a3c); m.emissiveIntensity = 0.18; }
    return m;
  }

  // ---------- Construção da cena ----------
  build(project, layouts, ui) {
    const S = this.S;
    this.project = project; this.ui = ui;
    for (const g of [this.model, this.over, this.room, this.dims]) { g.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material && o.material._tmp) o.material.dispose(); }); g.clear(); }
    this.pickables = []; this.volumes = []; this.doorObjs = []; this.slideObjs = [];
    const dm = this.mode !== "orbit" && this.doorMode === "open" ? "hidden" : this.doorMode;
    const selKey = ui.selKeys || new Set(), hovKey = ui.hoverKeys || new Set();
    // sala
    if (project.wall.show && !ui.hideWall) {
      const L = project.wall.len * S, H = project.wall.h * S;
      const wall = new THREE.Mesh(new THREE.BoxGeometry(L + 0.6, H, 0.06), new THREE.MeshStandardMaterial({color: 0xf3efe8, roughness: 0.95}));
      wall.position.set(L / 2, H / 2, -0.031); wall.receiveShadow = true; this.room.add(wall);
      const edge = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(L, H, 0.001)), new THREE.LineBasicMaterial({color: 0xc8b9a3, transparent: true, opacity: 0.9}));
      edge.position.set(L / 2, H / 2, 0.001); this.room.add(edge);
    }
    // chão só à frente da parede (z ≥ 0), para não haver sombras atrás
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 12), new THREE.ShadowMaterial({opacity: 0.18}));
    floor.rotation.x = -Math.PI / 2; floor.position.z = 6; floor.receiveShadow = true; this.room.add(floor);
    const grid = new THREE.GridHelper(40, 80, 0xd6ccbd, 0xe3dbcf); grid.position.y = -0.001; grid.material.transparent = true; grid.material.opacity = 0.5; this.room.add(grid);
    grid.material.clippingPlanes = [new THREE.Plane(new THREE.Vector3(0, 0, 1), 0)]; this.renderer.localClippingEnabled = true;

    const edgeMat = new THREE.LineBasicMaterial({color: 0x5b4a3a, transparent: true, opacity: ui.wire ? 0.95 : 0.28});
    // cada artigo do projeto tem o seu grupo: posição no chão (x, z) e rotação (0 / 90 / 180 / 270)
    this.gm = new Map(); this.go = new Map(); this.topOf = new Map(); this.mw = new Map(); this.inv = new Map();
    const mkGroup = (top, parent) => {
      const f = Model.foot(top), G = new THREE.Group(), I = new THREE.Group();
      G.position.set((f.x + f.w / 2) * S, 0, (f.z + f.d / 2) * S); G.rotation.y = (top.rot || 0) * Math.PI / 180;
      I.position.set(-(top.x + top.w / 2) * S, 0, -top.d / 2 * S); G.add(I); parent.add(G); return I;
    };
    for (const {m, top} of layouts) { this.topOf.set(m.id, top.id); if (!this.gm.has(top.id)) { this.gm.set(top.id, mkGroup(top, this.model)); this.go.set(top.id, mkGroup(top, this.over)); } }
    // Grupos locais para desenhar e selecionar os retornos sem alterar as medidas de custeio.
    for(const {m,top,parent} of layouts) {
      if(!parent) continue;
      for(const mapa of [this.gm,this.go]) {
        const pai=mapa.get(parent.id)||mapa.get(top.id);
        if(Math.abs(m.retorno)===90) {
          const g=new THREE.Group(), origem=new THREE.Group();
          g.position.set((m.x+m.d/2)*S,0,(m.zin+m.w/2)*S);
          g.rotation.y=m.retorno*Math.PI/180;
          origem.position.set(-(m.x+m.w/2)*S,0,-(m.zin+m.d/2)*S);
          g.add(origem);pai.add(g);mapa.set(m.id,origem);
        } else if(pai!==mapa.get(top.id)) mapa.set(m.id,pai);
      }
    }
    const pecasDoTopo = new Map(); // todas as peças de cada artigo (o próprio e os blocos lá dentro)
    for (const {L, top} of layouts) pecasDoTopo.set(top.id, (pecasDoTopo.get(top.id) || []).concat(L.parts));
    for (const [id,partes] of pecasDoTopo) {
      const top=layouts.find(l=>l.top.id===id).top;
      if (ui.isolate && id!==ui.isolate || (top.luz ? top.luz.tipo!=="S41" : !partes.some(p=>p.tipo==="led")) || !window.MARTELO_CFG?.gruposLed) continue;
      const grupos=window.MARTELO_CFG.gruposLed(partes);
      for (const {x,apoio} of grupos.slice(0,+top.luz?.quantidade || grupos.length)) {
        if (!apoio || ui.hide?.(apoio)) continue;
        const y=apoio.y+apoio.h/2, z=apoio.z+apoio.d;
        const r=Math.min(8,apoio.h/2,x-apoio.x,apoio.x+apoio.w-x);
        if(r<=0) continue;
        for (const [raio,prof,mat] of [[r,-0.9,"rail"],[r*0.69,-0.7,"dark"]]) {
          const sensor=new THREE.Mesh(new THREE.CylinderGeometry(raio*S,raio*S,2*S,24),this.material("",mat));
          sensor.name="S41"; sensor.rotation.x=Math.PI/2;
          sensor.position.set(x*S,y*S,(z+prof)*S); this.gm.get(id).add(sensor);
        }
      }
    }
    for (const {m, L, top} of layouts) {
      if (ui.isolate && top.id !== ui.isolate) continue; // artigo isolado: os outros não se desenham
      const GM = this.gm.get(m.id)||this.gm.get(top.id);
      if(L.maquina) {
        // Máquina de lavar ilustrativa (só desenho): corpo, painel de comandos, porta redonda e gaveta do detergente.
        const q=L.maquina, mw=Math.min(600,q.w-10), mh=Math.min(850,q.h-10), md=Math.min(580,q.d-10);
        if(mw>300 && mh>400 && md>300) {
          const x0=q.x+(q.w-mw)/2, y0=q.y+(L.tanque?4:0), z1=q.z+q.d-5, z0=z1-md;
          const branco=new THREE.MeshStandardMaterial({color:0xf3f3f1,roughness:.35}), cinza=new THREE.MeshStandardMaterial({color:0x8d9399,roughness:.3,metalness:.5});
          const escuro=new THREE.MeshStandardMaterial({color:0x26303a,roughness:.15,metalness:.3});
          const poe=(obj,nome)=>{obj.name=nome;obj.castShadow=true;GM.add(obj);return obj;};
          const caixaM=(nome,mat,X,Y,Z,W,H,D)=>{const o=poe(new THREE.Mesh(new THREE.BoxGeometry(W*S,H*S,D*S),mat),nome);o.position.set((X+W/2)*S,(Y+H/2)*S,(Z+D/2)*S);return o;};
          caixaM("Máquina de lavar",branco,x0,y0+10,z0,mw,mh-10,md);
          for(const xx of [x0+30,x0+mw-70]) caixaM("Pé da máquina",cinza,xx,y0,z0+md-80,40,10,40);
          caixaM("Painel de comandos",cinza,x0+mw*.32,y0+mh-95,z1,mw*.66,70,3);
          caixaM("Gaveta do detergente",cinza,x0+12,y0+mh-95,z1,mw*.28,70,4);
          const r=Math.min(mw*.34,(mh-170)*.42), cy=y0+10+(mh-115)/2;
          const disco=(nome,mat,raio,esp,zz)=>{const o=poe(new THREE.Mesh(new THREE.CylinderGeometry(raio*S,raio*S,esp*S,40),mat),nome);o.rotation.x=Math.PI/2;o.position.set((x0+mw/2)*S,cy*S,(zz+esp/2)*S);return o;};
          disco("Aro da porta",cinza,r,14,z1);
          disco("Vidro da porta",escuro,r*.72,18,z1);
          const botao=poe(new THREE.Mesh(new THREE.CylinderGeometry(22*S,22*S,14*S,24),branco),"Seletor");
          botao.rotation.x=Math.PI/2;botao.position.set((x0+mw*.86)*S,(y0+mh-60)*S,(z1+9)*S);
        }
      }
      if(L.tanque?.partes) {
        // Caixote da máquina: só o fundo de alumínio de proteção.
        const {x,z,base,w,d}=L.tanque;
        const chapa=new THREE.Mesh(new THREE.BoxGeometry(w*S,2*S,Math.max(1,d-26)*S),this.material("","rail"));
        chapa.name="Fundo de alumínio";chapa.position.set((x+w/2)*S,(base+1)*S,(z+24+(d-26)/2)*S);chapa.receiveShadow=true;GM.add(chapa);
      }
      else if(L.tanque) {
        const {x,y,z,base,w,d}=L.tanque;
        // Coordenadas em mm. A cuba é ilustrativa, sem gerar peças de placa.
        if(w>160 && d>200 && y-base>300) {
          const metal=this.material("","rail"), louca=new THREE.MeshStandardMaterial({color:0xfff9df,roughness:.27});
          const bloco=(nome,mat,X,Y,Z,W,H,D)=>{
            const obj=new THREE.Mesh(new THREE.BoxGeometry(W*S,H*S,D*S),mat);
            obj.name=nome;obj.position.set((x+X+W/2)*S,(Y+H/2)*S,(z+Z+D/2)*S);
            obj.castShadow=true;obj.receiveShadow=true;GM.add(obj);
          };
          bloco("Resguardo",metal,0,base,24,w,2,d-26);
          for(const pos of [0,d-20]) {
            bloco("Albeam",metal,0,y-18,pos,w,18,20);
            for(const xx of [0,w-12]) bloco("Suporte Albeam",metal,xx,y-45,pos,12,27,20);
          }
          const largura=Math.min(440,w-60), a=(w-largura)/2;
          const cuba=(X,Y,Z,W,H,D)=>bloco("Tanque Sanidusa",louca,a+X,y+Y,Z,W,H,D);
          cuba(0,-270,32,largura,16,d-64);
          for(const xx of [0,largura-14]) {
            cuba(xx,-254,32,14,254,d-64);
            cuba(xx-4,0,0,22,22,d);
          }
          for(const zz of [32,d-46]) cuba(14,-254,zz,largura-28,254,14);
          for(const zz of [0,d-44]) cuba(18,0,zz,largura-36,22,44);
          const tabua=new THREE.Group();
          tabua.position.set((x+w/2)*S,(y-98)*S,(z+d-111)*S);
          tabua.rotation.x=-.96;
          for(let i=0;i<=14;i++){
            const rib=new THREE.Mesh(new THREE.BoxGeometry((largura-32)*S,(i?6:10)*S,(i?5:218)*S),louca);
            rib.position.set(0,i?7*S:0,i?(i-7.5)*15*S:0);tabua.add(rib);
          }
          GM.add(tabua);
        }
      }
      for (const p of L.parts) {
        if (!p.w || p.kind === "none" || (ui.hide && ui.hide(p))) continue;
        if (ui.hideFronts && (p.role === "front" || (p.tipo === "gaveta_int" && p.role === "item"))) continue;
        let mesh;
        const W = p.w * S, H = p.h * S, D = p.d * S;
        let base;
        if(p.kind==="varao_extraivel"){
          base=this.material("","rail");
          mesh=new THREE.Mesh(new THREE.CylinderGeometry(.009,.009,D,16),base);
          mesh.rotation.x=Math.PI/2;
          mesh.position.set((p.x+12)*S,(p.y+9)*S,(p.z+p.d/2)*S);
          const calha=new THREE.Mesh(new THREE.BoxGeometry(W,.022,D),base);
          calha.position.copy(mesh.position);calha.position.y+=.020;
          calha.userData={part:p};GM.add(calha);this.pickables.push(calha);
        } else if (p.kind === "varao") {
          mesh = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, W, 20), this.material("", "rail"));
          mesh.rotation.z = Math.PI / 2; mesh.position.set((p.x + p.w / 2) * S, (p.y + 15) * S, (p.z + 15) * S);
          base = mesh.material;
          // suportes do varão: laterais nas pontas e central pendurado de cima (os que a regra der)
          const sup = (g, x) => { const b = new THREE.Mesh(new THREE.BoxGeometry(0.012, g === "c" ? 0.07 : 0.045, g === "c" ? 0.02 : 0.05), this.material("", "rail")); b.position.set(x * S, (p.y + (g === "c" ? 45 : 15)) * S, (p.z + 15) * S); b.userData = {part: p}; GM.add(b); };
          if ((p.hw || []).some(x => x.grupo === "suporte_varao")) { sup("l", p.x + 6); sup("l", p.x + p.w - 6); }
          if ((p.hw || []).some(x => x.grupo === "suporte_central")) sup("c", p.x + p.w / 2);
        } else if (p.kind === "led") {
          mesh = new THREE.Mesh(new THREE.BoxGeometry(W, H, D), this.material("", "led"));
          mesh.position.set((p.x + p.w / 2) * S, (p.y + p.h / 2) * S, (p.z + p.d / 2) * S);
          base = mesh.material;
          const glow = new THREE.PointLight(0xffd9a0, 0.35, 1.4, 2); glow.position.copy(mesh.position); glow.position.y -= 0.05; GM.add(glow);
        } else if (p.kind === "pe" || p.kind === "barra_escura") {
          mesh = p.kind === "pe" ? new THREE.Mesh(new THREE.CylinderGeometry(W / 2, W / 2.4, H, 16), this.material("", "dark")) : new THREE.Mesh(new THREE.BoxGeometry(W, H, D), this.material("", "dark"));
          mesh.position.set((p.x + p.w / 2) * S, (p.y + p.h / 2) * S, (p.z + p.d / 2) * S); mesh.castShadow = true;
          base = mesh.material;
        } else if (p.kind === "rail") {
          // corrediça ou lateral metálica da gaveta
          mesh = new THREE.Mesh(new THREE.BoxGeometry(W, H, D), this.material("", "rail"));
          mesh.position.set((p.x + p.w / 2) * S, (p.y + p.h / 2) * S, (p.z + p.d / 2) * S); mesh.castShadow = true;
          base = mesh.material;
        } else if (p.kind === "acess") {
          // acessório dentro da gaveta: grelha (quadrículas), porta-talheres (divisórias) ou tabuleiro simples
          const am = Object.assign(new THREE.MeshStandardMaterial({color: p.forma === "grelha" ? 0x5a2f45 : p.forma === "talheres" ? 0xd8d5cd : 0xa9a49a, roughness: 0.92}), {_tmp: true});
          mesh = new THREE.Mesh(new THREE.BoxGeometry(W, 0.004, D), am);
          const nx = p.forma === "grelha" ? Math.max(2, Math.round(p.w / 90)) : p.forma === "talheres" ? Math.max(3, Math.round(p.w / 110)) : 1;
          const nz = p.forma === "grelha" ? Math.max(2, Math.round(p.d / 90)) : 1;
          const parede = (w, d, x, z) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, H, d), am); b.position.set(x, H / 2, z); b.userData = {part: p}; mesh.add(b); };
          for (let i = 0; i <= nx; i++) parede(0.004, D, -W / 2 + i * W / nx, 0);
          for (let j = 0; j <= nz; j++) parede(W, 0.004, 0, -D / 2 + j * D / nz);
          if (p.forma === "talheres") parede(W * (1 - 1 / nx), 0.004, W / nx / 2, D * 0.18);
          mesh.position.set((p.x + p.w / 2) * S, p.y * S + 0.002, (p.z + p.d / 2) * S);
          base = am;
        } else if (p.kind === "pilar") {
          // pilar ou viga da casa (recorte): volume cinzento meio transparente
          mesh = new THREE.Mesh(new THREE.BoxGeometry(W, H, D), Object.assign(new THREE.MeshStandardMaterial({color: 0x8f8f8f, roughness: 0.95, transparent: true, opacity: 0.6}), {_tmp: true}));
          mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry), edgeMat));
          mesh.position.set((p.x + p.w / 2) * S, (p.y + p.h / 2) * S, (p.z + p.d / 2) * S);
        } else if (p.kind === "cesto" || p.kind === "calceiro") {
          mesh = new THREE.Group();
          const wm = this.material("", "wire");
          const frame = new THREE.Mesh(new THREE.BoxGeometry(W, 0.012, D), wm); frame.position.y = -H / 2 + 0.006; mesh.add(frame);
          const n = p.kind === "cesto" ? Math.max(3, Math.round(p.w / 40)) : Math.max(4, Math.round(p.w / 60));
          for (let i = 0; i <= n; i++) {
            const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.003, 0.003, p.kind === "cesto" ? D : 0.006, 6), wm);
            if (p.kind === "cesto") { bar.rotation.x = Math.PI / 2; bar.position.set(-W / 2 + i * W / n, -H / 2 + 0.01, 0); }
            else { bar.geometry = new THREE.CylinderGeometry(0.006, 0.006, D, 8); bar.rotation.x = Math.PI / 2; bar.position.set(-W / 2 + i * W / n, H / 2 - 0.02, 0); }
            mesh.add(bar);
          }
          if (p.kind === "cesto") for (const sx of [-1, 1]) { const side = new THREE.Mesh(new THREE.BoxGeometry(0.004, H * 0.7, D), wm); side.position.set(sx * W / 2, -H * 0.15, 0); mesh.add(side); }
          mesh.position.set((p.x + p.w / 2) * S, (p.y + p.h / 2) * S, (p.z + p.d / 2) * S);
          mesh.traverse(o => { if (o.isMesh) { o.userData = {part: p}; this.pickables.push(o); } });
        } else if (p.kind === "sapateira") {
          mesh = new THREE.Group();
          // Origem comum na aresta inferior da frente. O batente cresce para cima a partir daí.
          const angulo=0.28, prof=(p.profundidadePrat||p.d)*S;
          const altura=p.cut.T*S, espessura=p.batente?D:prof;
          const painel=new THREE.Mesh(new THREE.BoxGeometry(W,p.batente?H:altura,espessura),
            this.material(p.mat,ui.wire?"xray":"",p.nomeLocal));
          painel.position.set(0,(p.batente?H:altura)/2,p.batente?D/2:-prof/2);
          mesh.add(painel);
          mesh.rotation.x=angulo;
          mesh.position.set((p.x+p.w/2)*S,p.y*S,p.z*S+prof*Math.cos(angulo));
          mesh.traverse(o => { if (o.isMesh) { o.castShadow = true; o.userData = {part: p}; this.pickables.push(o); } });
        } else {
          let m0 = this.material(p.mat, ui.wire ? "xray" : p.lacquer ? "lacquer" : "",p.nomeLocal);
          if (p.role === "door" && dm === "ghost") m0 = this.material(p.mat, "ghost");
          if(p.aro && !ui.wire && dm!=="ghost") {
            const espelho=p.aro.vidro==="Espelho", fumado=p.aro.vidro==="Fume";
            m0=Object.assign(new THREE.MeshStandardMaterial({color:espelho?0xb3bfcc:fumado?0x515966:0xa2dce4,
              roughness:0.14,metalness:espelho?0.35:0,transparent:!espelho,opacity:espelho?1:fumado ? .46 : .18,
              depthWrite:espelho,side:THREE.DoubleSide}),{_tmp:true});
          }
          const ng = p.holes && p.holes.length ? this.notched(p) : null; // placa atravessada por um pilar / viga
          if (ng && !ng.geo) continue;
          mesh = new THREE.Mesh(ng ? ng.geo : p.poly ? this.sutada(p) : new THREE.BoxGeometry(W, H, D), m0);
          // A textura IVIS tem o veio no eixo V. Projetar pelas medidas de corte.
          if(p.cut && p.eixos && !p.aro && !ui.wire) {
            const {position,uv}=mesh.geometry.attributes;
            const eixo={x:0,y:1,z:2}, dims=[W,H,D], l=eixo[p.eixos[0]], w=eixo[p.eixos[1]];
            if(dims[l]>0 && dims[w]>0) for(let i=0;i<uv.count;i++)
              uv.setXY(i,0.5+position.array[3*i+w]/dims[w],0.5+position.array[3*i+l]/dims[l]);
          }
          base = m0;
          mesh.castShadow = p.role !== "back" && !ui.wire && !m0.transparent; mesh.receiveShadow = !ui.wire && !m0.transparent;
          const e = new THREE.LineSegments(ng ? ng.lines : new THREE.EdgesGeometry(mesh.geometry), edgeMat);
          mesh.add(e);
          if(p.aro) {
            const f=Math.min((p.aro.perfil==="V07"?20:51.8)*S,W/2,H/2);
            const cor={Natural:0xc2c5c6,Preto:0x242526,Branco:0xf4f3ef}[p.aro.cor];
            const perfil=Object.assign(new THREE.MeshStandardMaterial({color:cor,metalness:.28,roughness:.48,
              transparent:dm==="ghost",opacity:dm==="ghost" ? .25 : 1}),{_tmp:true});
            const barra=(w,h,x,y,d,z)=>{
              if(w<=0 || h<=0) return;
              const b=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),perfil);
              b.position.set(x,y,z); b.userData={part:p}; mesh.add(b);
            };
            const frente=p.aro.perfil==="V07"?f:Math.min(f,7.7*S);
            const moldura=(largura,prof,z)=>{
              for(const sinal of [-1,1]) {
                barra(largura,H,sinal*(W-largura)/2,0,prof,z);
                barra(W-2*largura,largura,0,sinal*(H-largura)/2,prof,z);
              }
            };
            moldura(f,D-4*S,-2*S);
            moldura(frente,4*S,D/2-2*S);
            mesh.geometry.scale(Math.max(.001,1-2*frente/W),Math.max(.001,1-2*frente/H),4*S/D);
            mesh.geometry.translate(0,0,D/2-2*S);
          }
          mesh.position.set((p.x + p.w / 2) * S, (p.y + p.h / 2) * S, (p.z + p.d / 2) * S);
          // puxador
          const isPux = x => x.grupo === "puxador" || x.tipo_mp === "PUXADOR" || (Model.MP[x.ref] || {}).tipo === "PUXADOR";
          const frontal = p.role === "door" || (p.slide && (p.role === "front" || p.tipo === "gaveta_int"));
          const pux = (p.hw || []).find(isPux);
          const ticTacPorta = !!pux && p.role === "door" && !p.door.sliding && (/FER0105/i.test(pux.ref || "") || Model.ePuxadorTicTac(pux.ref));
          if (ticTacPorta) {
            // fecho tic-tac: não se vê por fora. Fica dentro do móvel, atrás da porta, do lado oposto às dobradiças,
            // preso à peça mais próxima da altura dos puxadores (não roda com a porta)
            const tt = Model.ticTac(p, pecasDoTopo.get(top.id), top.elev);
            if (tt) {
              const g = new THREE.Group(), corpo = Object.assign(new THREE.MeshStandardMaterial({color: 0x4f5aa8, roughness: 0.55}), {_tmp: true}), chapa = Object.assign(new THREE.MeshStandardMaterial({color: 0xe4dca6, roughness: 0.7}), {_tmp: true});
              const base = new THREE.Mesh(new THREE.BoxGeometry(tt.eixo === "y" ? 0.02 : 0.003, tt.eixo === "y" ? 0.003 : 0.02, 0.055), chapa);
              const cil = new THREE.Mesh(new THREE.CylinderGeometry(0.0065, 0.0065, 0.046, 14), corpo); cil.rotation.x = Math.PI / 2;
              const ponta = new THREE.Mesh(new THREE.CylinderGeometry(0.0038, 0.0038, 0.008, 12), chapa); ponta.rotation.x = Math.PI / 2; ponta.position.z = 0.027;
              const fora = tt.lado * 0.0095; // o corpo fica afastado da peça meio diâmetro (mais a chapa)
              if (tt.eixo === "y") { base.position.y = tt.lado * 0.0015; cil.position.y = fora; ponta.position.y = fora; }
              else { base.position.x = tt.lado * 0.0015; cil.position.x = fora; ponta.position.x = fora; }
              g.add(base, cil, ponta);
              g.position.set(tt.x * S, tt.y * S, (Math.min(tt.z, p.z) - 33) * S);
              g.traverse(o => { if (o.isMesh) o.userData = {part: p}; });
              GM.add(g);
            } else { // sem peça por perto: uma marca na face de TRÁS da porta
              const marca = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.004, 12), this.material("", "dark")); marca.rotation.x = Math.PI / 2;
              marca.position.set((p.door.hinge === "L" ? 1 : -1) * (W / 2 - 0.04), H > 1.2 ? 1.05 - (p.y * S + H / 2) : 0, -D / 2 - 0.003); mesh.add(marca);
            }
          }
          // puxador «J» fresado: um rasgo na aresta livre da porta (lado oposto às dobradiças), com o comprimento e a altura pedidos
          const jPorta = !!pux && !ticTacPorta && p.role === "door" && !p.door.sliding && Model.ePuxadorJ(pux.ref);
          if (jPorta) {
            const pj = Model.puxadorJ(p, p.door.pj), lar = 0.018;
            const rasgo = new THREE.Mesh(new THREE.BoxGeometry(lar, pj.len * S, D + 0.003), Object.assign(new THREE.MeshStandardMaterial({color: 0x8a8a86, roughness: 0.85}), {_tmp: true}));
            rasgo.position.set((p.door.hinge === "L" ? 1 : -1) * (W / 2 - lar / 2 + 0.0008), (pj.y + pj.len / 2 - (p.y + p.h / 2)) * S, 0);
            rasgo.add(new THREE.LineSegments(new THREE.EdgesGeometry(rasgo.geometry), edgeMat));
            mesh.add(rasgo);
          }
          // nas frentes de gaveta o «J» é um rasgo deitado, na aresta de cima
          const jGaveta = !!pux && frontal && p.role !== "door" && Model.ePuxadorJ(pux.ref);
          if (jGaveta) {
            const alt = 0.018, rasgo = new THREE.Mesh(new THREE.BoxGeometry(Model.puxadorJGaveta(p, p.pj) * S, alt, D + 0.003), Object.assign(new THREE.MeshStandardMaterial({color: 0x8a8a86, roughness: 0.85}), {_tmp: true}));
            rasgo.position.set(0, H / 2 - alt / 2 + 0.0008, 0);
            rasgo.add(new THREE.LineSegments(new THREE.EdgesGeometry(rasgo.geometry), edgeMat));
            mesh.add(rasgo);
          }
          if (frontal && pux && !ticTacPorta && !jPorta && !jGaveta) {
            const hm = this.material("", "rail"), knobT = /FER0105|TIC/i.test(pux.ref || "") ? "push" : /FER0130|CONCHA/i.test(pux.ref || "") ? "knob" : "bar";
            const knob = knobT === "knob"
              ? new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.016, 0.012, 16), hm)
              : knobT === "push" ? new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.004, 12), this.material("", "dark"))
              : new THREE.Mesh(new THREE.BoxGeometry(p.role === "door" ? 0.012 : Math.min(W * 0.4, 0.3), p.role === "door" ? Math.min(H * 0.4, 0.4) : 0.012, 0.02), hm);
            if (knobT !== "bar") knob.rotation.x = Math.PI / 2;
            if (p.role === "door") knob.position.set((p.door.hinge === "L" ? 1 : -1) * (W / 2 - 0.04), H > 1.2 ? 1.05 - (p.y * S + H / 2) : 0, D / 2 + 0.012);
            else knob.position.set(0, H / 2 - 0.035, D / 2 + 0.012);
            mesh.add(knob);
          }
          // porta de correr: carros em cima e em baixo e o puxador escolhido (de embutir ou calha Wave / Style)
          if (p.role === "door" && p.door.sliding) {
            const hm = this.material("", "rail"), lado = p.door.i < (p.door.n || 2) / 2 ? -1 : 1, yPux = H > 1.2 ? 1.05 - (p.y * S + H / 2) : 0;
            for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
              const carro = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.006, D - 0.004), hm); // na folga por cima e por baixo da porta: a face da porta fica limpa
              carro.position.set(sx * (W / 2 - 0.07), sy * (H / 2 + 0.003), 0); carro.userData = {part: p}; mesh.add(carro);
              // o corpo do rodízio fica na face de trás da porta: vê-se por dentro do roupeiro
              const corpo = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.05, 0.008), this.material("", "dark"));
              corpo.position.set(sx * (W / 2 - 0.07), sy * (H / 2 - 0.025), -(D / 2 + 0.004)); corpo.userData = {part: p}; mesh.add(corpo);
            }
            // esticadores (os que vão para o custeio): 1 ao centro ou 2 a 200 mm de cada lado, na face de trás
            const nEst = p.door.est != null ? p.door.est : (p.door.pux !== "C" ? 2 : 0);
            for (let e = 0; e < nEst; e++) {
              const est = new THREE.Mesh(new THREE.BoxGeometry(0.018, Math.max(0.1, Math.min(H - 0.1, p.door.estL ? p.door.estL / 1000 : H - 0.3)), 0.004), hm);
              est.position.set(nEst === 1 ? 0 : (e ? 1 : -1) * Math.max(0.05, W / 2 - 0.2), 0, -(D / 2 + 0.002)); est.userData = {part: p}; mesh.add(est);
            }
            // calha U de reforço no topo de cima e / ou de baixo da porta
            for (const [liga, sy] of [[p.door.cuS, 1], [p.door.cuI, -1]]) if (liga) {
              const cu = new THREE.Mesh(new THREE.BoxGeometry(W + 0.002, 0.014, D + 0.004), hm);
              cu.position.set(0, sy * (H / 2 - 0.007), 0); cu.userData = {part: p}; mesh.add(cu);
            }
            if (p.door.pux === "C") for (const sx of [-1, 1]) { // calha puxador nas 2 verticais da porta
              const calha = new THREE.Mesh(new THREE.BoxGeometry(0.022, H, D + 0.014), hm);
              calha.position.set(sx * (W / 2 - 0.011), 0, 0); calha.userData = {part: p}; mesh.add(calha);
            } else if (p.door.pux === "E") for (const face of [-1, 1]) {
              // puxador redondo (Viefe TAP) = disco com o diâmetro da matéria-prima; os outros de embutir = retângulo ao alto
              const raio = Math.min(0.06, Math.max(0.015, (p.door.puxD || 60) / 2000));
              const emb = new THREE.Mesh(p.door.puxR ? new THREE.CylinderGeometry(raio, raio, 0.003, 32) : new THREE.BoxGeometry(0.04, 0.16, 0.003), this.material("", "dark"));
              if (p.door.puxR) emb.rotation.x = Math.PI / 2;
              emb.position.set(lado * (W / 2 - 0.07), yPux, face * (D / 2 + 0.001)); emb.userData = {part: p}; mesh.add(emb);
            }
          }
          // dobradiças: discos cinzentos do lado das dobradiças (quantidade da regra)
          const dob = p.role === "door" && p.door && !p.door.sliding && (p.hw || []).find(x => x.grupo === "dobradica");
          // porta sutada: as dobradiças repartem-se pela altura do lado delas
          const hx0 = p.door && p.door.hinge === "L" ? p.x : p.x + p.w, Hd = dob && p.poly ? (Math.max(...p.poly.filter(v => Math.abs(v[0] - hx0) < 1).map(v => v[1])) - p.y) * S : H;
          if (dob) for (let i = 0; i < Math.round(dob.q); i++) {
            const c = new THREE.Mesh(new THREE.CylinderGeometry(0.0175, 0.0175, 0.004, 18), this.material("", "rail"));
            c.rotation.x = Math.PI / 2; const n = Math.round(dob.q);
            c.position.set((p.door.hinge === "L" ? -1 : 1) * (W / 2 - 0.03), -H / 2 + 0.1 + i * (Hd - 0.2) / Math.max(1, n - 1), -D / 2 - 0.002);
            mesh.add(c);
          }
          // Distribuição indicativa por lado, com a quantidade da peça.
          const suportes=(p.hw||[]).filter(x=>x.grupo==="suporte" || x.tipo_mp==="SUPORTE PRATELEIRA");
          const nPinos=Math.round(suportes.reduce((n,x)=>n+x.q,0));
          if(p.h<60) for(let i=0;i<nPinos;i++) {
            const sx=i%2?1:-1, lado=Math.ceil((nPinos-i%2)/2);
            const sz=lado===1?0:2*Math.floor(i/2)/(lado-1)-1;
            const pin = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.012, 8), this.material("", "rail"));
            pin.rotation.z = Math.PI / 2; pin.position.set(sx * (W / 2 + 0.002), -H / 2 - 0.004, sz * Math.max(0,D / 2 - 0.05)); mesh.add(pin);
          }
        }
        // uniões juntas à mão (pés no fundo, fechadura, ligadores, pendurais…): ficam à vista no 3D
        if (p.kind === "board") for (const u of (p.hw || []).filter(x => x.un)) {
          const tp = u.tipo_mp || (Model.MP[u.ref] || {}).tipo || "", n = Math.max(1, Math.min(tp==="PES"?100:8, Math.round(u.q)));
          // placa recortada por um pilar / viga: so os pes do fundo se desenham (os que caem no pilar passam para junto dele)
          const furos = p.holes && p.holes.length ? p.holes : null;
          if (furos && !(tp === "PES" && H <= W && H <= D)) continue;
          if (tp === "SUPORTE PRATELEIRA" && p.h<60) continue;
          if (tp === "PUXADOR" && (p.role === "door" || (p.slide && (p.role === "front" || p.tipo === "gaveta_int")))) continue; // já desenhado como puxador
          const thin = W <= H && W <= D ? "x" : H <= D ? "y" : "z";
          if (tp === "PES" && thin === "y") {
            const gap = Math.max(0, p.y - m.elev) * S, half = Math.ceil(n / 2); if (gap < 0.005) continue;
            for (let i = 0; i < n; i++) {
              const k = i % half, c = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.017, gap, 16), this.material("", "dark"));
              let px = half > 1 ? -W / 2 + 0.05 + k * (W - 0.1) / (half - 1) : 0; const pz = (i < half ? 1 : -1) * Math.max(0, D / 2 - 0.06);
              if (furos) { // pe dentro do pilar: encosta-se ao pilar, do lado de dentro do movel
                const ax = p.x + p.w / 2 + px / S, az = p.z + p.d / 2 + pz / S, f = furos.find(v => ax > v.x - 20 && ax < v.x + v.w + 20 && az > v.z - 20 && az < v.z + v.d + 20);
                if (f) px = ((f.x + f.w / 2 < p.x + p.w / 2 ? Math.min(f.x + f.w + 50, p.x + p.w - 30) : Math.max(f.x - 50, p.x + 30)) - p.x - p.w / 2) * S;
              }
              c.position.set(px, -H / 2 - gap / 2, pz); c.castShadow = true; mesh.add(c);
            }
            continue;
          }
          const mat = this.material("", tp === "FECHADURAS" || tp === "PUXADOR" ? "dark" : "rail"), side = (p.x + p.w / 2) < (m.x + m.w / 2) ? 1 : -1;
          for (let i = 0; i < n; i++) {
            const c = new THREE.Mesh(new THREE.CylinderGeometry(0.013, 0.013, 0.006, 16), mat), t = (i + 0.5) / n - 0.5;
            if (thin === "x") { c.rotation.z = Math.PI / 2; c.position.set(side * (W / 2 + 0.003), H >= D ? t * (H - 0.1) : 0, H >= D ? D / 2 - 0.05 : t * (D - 0.1)); }
            else if (thin === "y") c.position.set(W >= D ? t * (W - 0.1) : 0, H / 2 + 0.003, W >= D ? D / 2 - 0.05 : t * (D - 0.1));
            else { c.rotation.x = Math.PI / 2; c.position.set(W >= H ? t * (W - 0.1) : (p.door && p.door.hinge === "R" ? -1 : 1) * (W / 2 - 0.05), W >= H ? H / 2 - 0.05 : t * (H - 0.1), D / 2 + 0.003); }
            mesh.add(c);
          }
        }
        mesh.userData = {part: p};
        if (base) {
          const keys = [p.key, p.sel && JSON.stringify(p.sel)];
          if (keys.some(k => selKey.has(k))) mesh.material = Object.assign(this.hl(base, "sel"), {_tmp: true});
          else if (keys.some(k => hovKey.has(k))) mesh.material = Object.assign(this.hl(base, "hov"), {_tmp: true});
        }
        if (p.role === "door") {
          if (dm === "hidden") continue;
          // pivô na dobradiça
          const pivot = new THREE.Group();
          const hx = p.door.hinge === "L" ? p.x : p.x + p.w;
          pivot.position.set(hx * S, 0, (p.z + p.d) * S);
          mesh.position.x -= hx * S; mesh.position.z -= (p.z + p.d) * S;
          pivot.add(mesh); GM.add(pivot);
          this.doorObjs.push({pivot, p});
          if (dm !== "ghost") this.pickables.push(mesh,...(p.aro?mesh.children.filter(x=>x.isMesh):[]));
          continue;
        }
        if (p.slide) {
          const g = new THREE.Group(); g.add(mesh); GM.add(g);
          this.slideObjs.push({g, p});
        } else GM.add(mesh);
        if (p.kind !== "cesto" && p.kind !== "sapateira" && p.kind !== "calceiro") this.pickables.push(mesh);
        // peças finas: caixa invisível maior para ser fácil agarrar com o rato
        if ((p.role === "item" || p.role === "divider" || p.role === "fixshelf") && (p.h < 44 || p.w < 44)) {
          const px = new THREE.Mesh(new THREE.BoxGeometry(Math.max(p.w, 44) * S, Math.max(p.h, 44) * S, p.d * S), new THREE.MeshBasicMaterial({visible: false}));
          px.position.set((p.x + p.w / 2) * S, (p.y + p.h / 2) * S, (p.z + p.d / 2) * S); px.userData = {part: p};
          (p.slide ? this.slideObjs[this.slideObjs.length - 1].g : GM).add(px); this.pickables.push(px);
        }
      }
      // volumes (vãos) invisíveis para largar peças e escolher vãos vazios
      for (const lf of L.leaves) {
        const v = new THREE.Mesh(new THREE.BoxGeometry(lf.w * S, lf.h * S, lf.d * S), new THREE.MeshBasicMaterial({visible: false}));
        v.position.set((lf.x + lf.w / 2) * S, (lf.y + lf.h / 2) * S, (lf.z + lf.d / 2) * S);
        v.userData = {vol: lf}; GM.add(v); this.volumes.push(v);
      }
    }
    this.drawOverlay(layouts, ui);
    this.scene.updateMatrixWorld(true);
    for (const [id, g] of this.gm) { this.mw.set(id, g.matrixWorld.clone()); this.inv.set(id, g.matrixWorld.clone().invert()); }
    this.labels = ui.labels || [];
    this.syncLabels();
  }

  drawOverlay(layouts, ui) {
    const S = this.S, red = 0xc0392b;
    // roupeiro sutado: as caixas do volume e das zonas mostram a forma real (cortadas pelo contorno do artigo)
    let corta = null;
    const caixa = (x, y, z, w, h, d) => {
      const c = corta && Model.caixaSutada(corta.top, {x, y, z, w, h, d}, corta.k) || {x, y, z, w, h, d};
      return {geo: c.poly ? this.sutada(c) : new THREE.BoxGeometry(w * S, h * S, d * S), pos: [(c.x + c.w / 2) * S, (c.y + c.h / 2) * S, (c.z + c.d / 2) * S]};
    };
    const boxLines = (G, x, y, z, w, h, d, color, op = 1) => {
      const c = caixa(x, y, z, w, h, d);
      const g = new THREE.LineSegments(new THREE.EdgesGeometry(c.geo), new THREE.LineBasicMaterial({color, transparent: true, opacity: op, depthTest: false}));
      g.renderOrder = 10; g.position.set(...c.pos); G.add(g); return g;
    };
    const fillBox = (G, x, y, z, w, h, d, color, op) => {
      const c = caixa(x, y, z, w, h, d);
      const b = new THREE.Mesh(c.geo, new THREE.MeshBasicMaterial({color, transparent: true, opacity: op, depthWrite: false}));
      b.position.set(...c.pos); b.renderOrder = 9; G.add(b); return b;
    };
    const sutados = new Map(layouts.filter(l => l.L.sutado).map(l => [l.m.id, l.L.sutado.k]));
    const groupOf = modId => this.go.get(modId)||this.go.get(this.topOf.get(modId) || modId) || this.over;
    this.handles = [];
    for (const {m, L, top} of layouts) {
      if (ui.isolate && top.id !== ui.isolate) continue;
      const G = this.go.get(m.id)||this.go.get(top.id), sub = top !== m, z0 = sub ? (m.zin || 0) : 0;
      corta = sutados.has(top.id) ? {top, k: sutados.get(top.id)} : null;
      if (ui.sel && ui.sel.mod === m.id && ui.sel.type === "module") {
        boxLines(G, m.x - 4, m.elev - 4, z0 - 4, m.w + 8, m.h + 8, m.d + 8, red);
        // pegas do volume nos 6 lados (esquerda, direita, cima, baixo, frente, trás) e pega de mover
        const mk = (kind, x, y, z, color = red) => {
          const h = new THREE.Mesh(new THREE.SphereGeometry(kind === "x" ? 0.042 : 0.032, 20, 14), new THREE.MeshBasicMaterial({color, depthTest: false}));
          h.renderOrder = 12; h.position.set(x * S, y * S, z * S); h.userData = {handle: kind, mod: m.id}; G.add(h); this.handles.push(h);
          const ring = new THREE.Mesh(new THREE.RingGeometry(kind === "x" ? 0.048 : 0.037, kind === "x" ? 0.058 : 0.046, 24), new THREE.MeshBasicMaterial({color: 0xffffff, depthTest: false, side: THREE.DoubleSide}));
          ring.renderOrder = 11; h.add(ring);
        };
        if (!sub) {
          const cx = m.x + m.w / 2, cy = m.elev + m.h / 2, cz = m.d / 2;
          mk("w", m.x + m.w, cy, cz); mk("wl", m.x, cy, cz);
          mk("h", cx, m.elev + m.h, cz); mk("hb", cx, m.elev, cz);
          mk("d", cx, cy, m.d); mk("db", cx, cy, 0);
          mk("x", cx, m.elev, m.d + 90, 0x2f6fb0);
          mk("y", cx, m.elev + m.h + 130, cz, 0x2f6fb0); // subir / descer (íman em altura)
        }
      }
      // volume geral do artigo (tracejado) quando escolhido ou ainda sem estrutura
      if ((!sub && ((ui.sel && this.topOf.get(ui.sel.mod) === m.id) || !m.estrutura.length))) {
        const c = caixa(m.x, m.elev, 0, m.w, m.h, m.d);
        const g = new THREE.LineSegments(new THREE.EdgesGeometry(c.geo), new THREE.LineDashedMaterial({color: 0x8a6d55, dashSize: 0.03, gapSize: 0.02, transparent: true, opacity: 0.8}));
        g.computeLineDistances(); g.position.set(...c.pos); G.add(g);
      }
      // grupo de zonas escolhido (um nível da árvore): o contorno do grupo todo
      if (ui.sel && ui.sel.type === "grupo" && ui.sel.mod === m.id && L.nodes[ui.sel.node]) {
        const r = L.nodes[ui.sel.node].r, z0 = m.dentro ? (m.zin || 0) : 0;
        boxLines(G, m.x + r.x, m.elev + r.y, z0 + r.z, r.w, r.h, r.d, red, 0.9);
        fillBox(G, m.x + r.x, m.elev + r.y, z0 + r.z + r.d - 2, r.w, r.h, 2, red, 0.06);
      }
      for (const lf of L.leaves) {
        const isSel = ui.sel && ui.sel.type === "leaf" && ui.sel.leaf === lf.id;
        const isDrop = ui.dropLeaf === lf.id;
        const isHov = ui.hoverLeaf === lf.id;
        if (isSel || isDrop) {
          fillBox(G, lf.x, lf.y, lf.z + lf.d - 2, lf.w, lf.h, 2, isDrop ? 0x2e8b57 : red, 0.12);
          boxLines(G, lf.x, lf.y, lf.z, lf.w, lf.h, lf.d, isDrop ? 0x2e8b57 : red, 0.9);
        } else if (isHov) boxLines(G, lf.x, lf.y, lf.z, lf.w, lf.h, lf.d, 0xe08a3c, 0.6);
        if (ui.highlightLeaves && ui.highlightLeaves.has(lf.id)) fillBox(G, lf.x, lf.y, lf.z + lf.d - 2, lf.w, lf.h, 2, ui.highlightLeaves.get(lf.id) ? 0x2e8b57 : 0x999999, ui.highlightLeaves.get(lf.id) ? 0.08 : 0.18);
      }
    }
    // pegas nas 4 arestas da peça escolhida: arrastar = recuar (−) ou aumentar (+); duplo clique = escrever mm
    if (ui.edgePart) {
      const p = ui.edgePart, ax = p.eixos || "xzy", face = ax[2], G = groupOf(p.mod);
      const c = {x: p.x + p.w / 2, y: p.y + p.h / 2, z: p.z + p.d / 2}, size = {x: p.w, y: p.h, z: p.d};
      for (const a of [ax[0], ax[1]].filter(a => !p.arestas || p.arestas.includes(a))) for (const end of [0, 1]) {
        const pos = {...c}; pos[a] = c[a] + (end ? 1 : -1) * size[a] / 2;
        if (face === "z" || (a !== "z" && face !== "z")) pos.z = p.z + p.d + 6; // à frente da peça
        if (face === "y" && a === "z") pos.y = p.y + p.h + 6;
        // azul = por mexer; verde = com folga (dentro da zona); amarelo = ancorada; vermelho = passa da zona ou entra noutra peça
        const cor = {dentro: 0x2e9b57, fora: 0xd0342c, ancorado: 0xf2b900}[(ui.edgeCor || {})[a + end]] || 0x2f6fb0;
        const hm = new THREE.Mesh(new THREE.SphereGeometry(0.022, 16, 12), new THREE.MeshBasicMaterial({color: cor, depthTest: false}));
        hm.renderOrder = 13; hm.position.set(pos.x * S, pos.y * S, pos.z * S); hm.userData = {handle: "edge", axis: a, end, part: p, cor}; G.add(hm); this.handles.push(hm);
        const ring = new THREE.Mesh(new THREE.RingGeometry(0.026, 0.033, 24), new THREE.MeshBasicMaterial({color: 0xffffff, depthTest: false, side: THREE.DoubleSide}));
        ring.renderOrder = 12; hm.add(ring);
      }
    }
    if (ui.ghost) {
      const g = ui.ghost, G = g.mod ? groupOf(g.mod) : this.over;
      fillBox(G, g.x, g.y, g.z, g.w, g.h, g.d, g.ok ? 0x2e8b57 : 0xc0392b, 0.35);
      boxLines(G, g.x, g.y, g.z, g.w, g.h, g.d, g.ok ? 0x2e8b57 : 0xc0392b);
    }
    // linhas de cota no chão (larguras) e altura
    for(const j of ui.juntas||[]){
      const largura=j.eixo==="x"?8:j.f-j.i, prof=j.eixo==="x"?j.f-j.i:8;
      const mat=new THREE.MeshBasicMaterial({color:0x00846d,depthTest:false,depthWrite:false});
      mat._tmp=true;
      const marca=new THREE.Mesh(new THREE.BoxGeometry(largura*S,S,prof*S),mat);
      const centro=(j.i+j.f)/2;
      marca.name="Encosto"; marca.renderOrder=12;
      marca.position.set((j.eixo==="x"?j.valor:centro)*S,j.altura*S,(j.eixo==="x"?centro:j.valor)*S);
      this.dims.add(marca);
    }
    if (ui.dimLines) {
      const mat = new THREE.LineBasicMaterial({color: 0x8a6d55});
      for (const l of ui.dimLines) {
        const G = l.mod ? groupOf(l.mod) : this.dims;
        const seg = (a, b) => { const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(...a.map(v => v * S)), new THREE.Vector3(...b.map(v => v * S))]); G.add(new THREE.Line(g, mat)); };
        seg(l.a, l.b);
        if (l.ticks) for (const p of [l.a, l.b]) seg([p[0] + l.ticks[0], p[1] + l.ticks[1], p[2] + l.ticks[2]], [p[0] - l.ticks[0], p[1] - l.ticks[1], p[2] - l.ticks[2]]);
      }
    }
  }

  // peça recortada pelo contorno do volume (roupeiro sutado): o polígono [u, y] esticado no outro eixo.
  // Sutado de frente: u = x, esticado na profundidade. Sutado de lado (polyEixo "z"): u = z, esticado na largura.
  sutada(p) {
    if (p.polyEixo === "y") { // visto de cima (parede em ângulo): polígono [x, z] esticado na altura
      const S = this.S, cx = p.x + p.w / 2, cz = p.z + p.d / 2, e = p.h * S;
      const forma = new THREE.Shape(p.poly.map(([x, z]) => new THREE.Vector2((x - cx) * S, (cz - z) * S)));
      return new THREE.ExtrudeGeometry(forma, {depth: e, bevelEnabled: false}).rotateX(-Math.PI / 2).translate(0, -e / 2, 0);
    }
    const S = this.S, lado = p.polyEixo === "z", cu = lado ? p.z + p.d / 2 : p.x + p.w / 2, cy = p.y + p.h / 2, e = (lado ? p.w : p.d) * S;
    const forma = new THREE.Shape(p.poly.map(([u, y]) => new THREE.Vector2((u - cu) * S, (y - cy) * S)));
    const geo = new THREE.ExtrudeGeometry(forma, {depth: e, bevelEnabled: false});
    return lado ? geo.rotateY(-Math.PI / 2).translate(e / 2, 0, 0) : geo.translate(0, 0, -e / 2);
  }

  // placa com recorte (pilar / viga): a placa menos os buracos, só para o desenho. Devolve a malha e as linhas do contorno
  notched(p) {
    const S = this.S, SZ = {x: "w", y: "h", z: "d"}, ax = ["x", "y", "z"];
    const t = ax.reduce((m, k) => p[SZ[k]] < p[SZ[m]] ? k : m, "x"), [a, b] = ax.filter(k => k !== t);
    const lim = k => { const lo = p[k], hi = lo + p[SZ[k]], s = [lo, hi]; for (const h of p.holes) for (const v of [h[k], h[k] + h[SZ[k]]]) if (v > lo + 0.5 && v < hi - 0.5) s.push(v); return [...new Set(s)].sort((u, v) => u - v); };
    const A = lim(a), B = lim(b);
    const solid = (i, j) => {
      if (i < 0 || j < 0 || i >= A.length - 1 || j >= B.length - 1) return false;
      const ca = (A[i] + A[i + 1]) / 2, cb = (B[j] + B[j + 1]) / 2;
      return !p.holes.some(h => ca > h[a] && ca < h[a] + h[SZ[a]] && cb > h[b] && cb < h[b] + h[SZ[b]]);
    };
    const c = {x: p.x + p.w / 2, y: p.y + p.h / 2, z: p.z + p.d / 2}, T = p[SZ[t]];
    const pos = [], nor = [], uv = [], idx = [], pts = [], corner = new Map();
    const P3 = (va, vb, vt) => { const o = {}; o[a] = (va - c[a]) * S; o[b] = (vb - c[b]) * S; o[t] = vt * S; return [o.x, o.y, o.z]; };
    const seg = (a0, b0, a1, b1, dir) => {
      for (const vt of [-T / 2, T / 2]) pts.push(...P3(a0, b0, vt), ...P3(a1, b1, vt));
      for (const k of [a0 + "," + b0, a1 + "," + b1]) corner.set(k, (corner.get(k) || "") + dir);
    };
    let off = 0;
    for (let i = 0; i < A.length - 1; i++) for (let j = 0; j < B.length - 1; j++) {
      if (!solid(i, j)) continue;
      const sz = {}; sz[a] = (A[i + 1] - A[i]) * S; sz[b] = (B[j + 1] - B[j]) * S; sz[t] = T * S;
      const g = new THREE.BoxGeometry(sz.x, sz.y, sz.z), ce = P3((A[i] + A[i + 1]) / 2, (B[j] + B[j + 1]) / 2, 0);
      g.translate(ce[0], ce[1], ce[2]);
      pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array); uv.push(...g.attributes.uv.array);
      for (const k of g.index.array) idx.push(k + off);
      off += g.attributes.position.count; g.dispose();
      if (!solid(i - 1, j)) seg(A[i], B[j], A[i], B[j + 1], "b");
      if (!solid(i + 1, j)) seg(A[i + 1], B[j], A[i + 1], B[j + 1], "b");
      if (!solid(i, j - 1)) seg(A[i], B[j], A[i + 1], B[j], "a");
      if (!solid(i, j + 1)) seg(A[i], B[j + 1], A[i + 1], B[j + 1], "a");
    }
    if (!off) return {geo: null};
    for (const [k, d] of corner) if (d.includes("a") && d.includes("b")) { const [va, vb] = k.split(",").map(Number); pts.push(...P3(va, vb, -T / 2), ...P3(va, vb, T / 2)); }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
    geo.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); geo.setIndex(idx);
    const lines = new THREE.BufferGeometry(); lines.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    return {geo, lines};
  }

  // ---------- Câmara ----------
  setView(mode) { this.mode = mode; this.cam = mode === "orbit" ? this.persp : this.ortho; this.fit(); }
  fit(box) {
    const p = this.project; if (!p) return;
    let x0 = 0, x1 = 1000, y1 = 2600, d = 600;
    if (p.modules.length) { const fs = p.modules.map(m => Model.foot(m)); x0 = Math.min(...fs.map(f => f.x)); x1 = Math.max(...fs.map(f => f.x + f.w)); y1 = Math.max(...p.modules.map(m => m.elev + m.h)); d = Math.max(...fs.map(f => f.z + f.d)); }
    if (p.wall.show) { x0 = Math.min(x0, 0); x1 = Math.max(x1, p.wall.len); y1 = Math.max(y1, p.wall.h); }
    if (box) ({x0, x1, y1, d} = box);
    const S = this.S, cx = (x0 + x1) / 2 * S, w = (x1 - x0) * S;
    this.target.set(cx, y1 * S / 2, d * S / 2);
    this.dist = Math.max(w * 1.2 / this.aspect, y1 * S * 1.25, d * S * 3) / (2 * Math.tan(THREE.MathUtils.degToRad(16))) * 1.08;
    this.oz = Math.max(w / this.aspect, y1 * S) * 0.62;
    if (this.mode === "plan") this.oz = Math.max(w / this.aspect, d * S * 3) * 0.62;
  }
  updateCam() {
    if (this.mode === "orbit") {
      const t = this.target, r = this.dist;
      this.persp.position.set(t.x + r * Math.sin(this.theta) * Math.cos(this.phi), t.y + r * Math.sin(this.phi), t.z + r * Math.cos(this.theta) * Math.cos(this.phi));
      this.persp.lookAt(t);
    } else {
      const o = this.ortho, z = this.oz;
      o.left = -z * this.aspect; o.right = z * this.aspect; o.top = z; o.bottom = -z; o.updateProjectionMatrix();
      if (this.mode === "front") { o.position.set(this.target.x, this.target.y, 20); o.up.set(0, 1, 0); o.lookAt(this.target.x, this.target.y, 0); }
      else { o.position.set(this.target.x, 20, this.target.z); o.up.set(0, 0, -1); o.lookAt(this.target.x, 0, this.target.z); }
    }
  }
  orbit(dx, dy) {
    if (this.mode !== "orbit") { this.panBy(dx, dy); return; }
    this.theta -= dx * 0.006; this.phi = THREE.MathUtils.clamp(this.phi + dy * 0.005, -0.1, 1.45);
  }
  panBy(dx, dy) {
    const h = this.el.clientHeight;
    const scale = this.mode === "orbit" ? this.dist * 2 * Math.tan(THREE.MathUtils.degToRad(16)) / h : 2 * this.oz / h;
    const cam = this.cam; cam.updateMatrixWorld();
    const right = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0), up = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
    this.target.addScaledVector(right, -dx * scale).addScaledVector(up, dy * scale);
  }
  zoom(f) { if (this.mode === "orbit") this.dist = THREE.MathUtils.clamp(this.dist * f, 0.6, 40); else this.oz = THREE.MathUtils.clamp(this.oz * f, 0.2, 20); }

  // ---------- Escolha com o rato ----------
  ndc(cx, cy) { const r = this.el.getBoundingClientRect(); return new THREE.Vector2((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1); }
  setRay(cx, cy) { this.updateCam(); this.cam.updateMatrixWorld(); this.ray.setFromCamera(this.ndc(cx, cy), this.cam); }
  // ponto do mundo (metros) → mm nas coordenadas locais do artigo (antes de rodar)
  local(pt, modId) { const inv = (this.inv.get(modId)||this.inv.get(this.topOf.get(modId))); const v = pt.clone(); if (inv) v.applyMatrix4(inv); return v.multiplyScalar(1 / this.S); }
  pick(cx, cy) {
    this.setRay(cx, cy);
    const h = this.ray.intersectObjects(this.handles || [], false);
    if (h.length) return {handle: h[0].object.userData};
    const hits = this.ray.intersectObjects(this.pickables, false);
    const vols = this.ray.intersectObjects(this.volumes, false);
    const first = hits[0];
    const percurso=[...hits.map(h=>({dist:h.distance,part:h.object.userData.part})),
      ...vols.map(v=>({dist:v.distance,leaf:v.object.userData.vol}))].sort((a,b)=>a.dist-b.dist);
    const vol = vols[0], leaves = vols.map(v => v.object.userData.vol); // todas as zonas que o raio atravessa, da frente para trás
    if (first) {
      const p = first.object.userData.part;
      // atrás da peça, um vão vazio mais próximo? (ex.: clicou nas costas através do vão)
      if (vol && vol.distance < first.distance && ["estrutura", "back", "carcass"].includes(p.role)) return {leaf: vol.object.userData.vol, point: vol.point, leaves, percurso};
      return {part: p, percurso, point: first.point, leafHit: vol && vol.object.userData.vol, leaves};
    }
    if (vol) return {leaf: vol.object.userData.vol, point: vol.point, leaves};
    return null;
  }
  pickLeaf(cx, cy) {
    this.setRay(cx, cy);
    const v = this.ray.intersectObjects(this.volumes, false)[0];
    return v ? {leaf: v.object.userData.vol, point: v.point, lp: this.local(v.point, v.object.userData.vol.mod)} : null;
  }
  // ponto (mm) no plano z = const (vertical, paralelo à parede) ou y = const (chão)
  // com modId, o plano e o resultado ficam nas coordenadas locais desse artigo (conta com a posição e a rotação)
  localRay(cx, cy, modId) {
    this.setRay(cx, cy);
    const r = this.ray.ray.clone(), inv = modId && (this.inv.get(modId)||this.inv.get(this.topOf.get(modId)));
    if (inv) r.applyMatrix4(inv);
    return r;
  }
  planeZ(cx, cy, zmm, modId) {
    const pt = new THREE.Vector3();
    if (!this.localRay(cx, cy, modId).intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), -zmm * this.S), pt)) return null;
    return pt.multiplyScalar(1 / this.S);
  }
  planeY(cx, cy, ymm = 0, modId) {
    const pt = new THREE.Vector3();
    if (!this.localRay(cx, cy, modId).intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), -ymm * this.S), pt)) return null;
    return pt.multiplyScalar(1 / this.S);
  }

  // ---------- Cotas (etiquetas HTML) ----------
  syncLabels() {
    while (this.labelEls.length < this.labels.length) {
      const e = document.createElement("div"); e.className = "dim"; this.labelLayer.appendChild(e); this.labelEls.push(e);
      e.addEventListener("dblclick", ev => { ev.stopPropagation(); const l = e._l; if (l && l.edit) this.editLabel(e, l); });
      e.addEventListener("pointerdown", ev => ev.stopPropagation());
    }
    this.labelEls.forEach((e, i) => {
      const l = this.labels[i];
      e.style.display = l ? "" : "none";
      if (!l) return;
      e._l = l; e.textContent = l.text; e.className = "dim " + (l.cls || "") + (l.edit ? " editable" : "");
      e.title = l.edit ? "Duplo clique para escrever a medida" : "";
    });
  }
  editLabel(e, l) {
    const inp = document.createElement("input");
    inp.value = l.value != null ? l.value : parseInt(l.text, 10) || ""; inp.className = "dim-input";
    e.textContent = ""; e.appendChild(inp); inp.focus(); inp.select();
    const done = ok => { if (ok && inp.value !== "") l.edit(+String(inp.value).replace(",", ".")); else this.syncLabels(); };
    inp.addEventListener("keydown", k => { if (k.key === "Enter") done(true); if (k.key === "Escape") done(false); k.stopPropagation(); });
    inp.addEventListener("blur", () => done(true), {once: true});
  }
  placeLabels() {
    const r = this.el.getBoundingClientRect(), v = new THREE.Vector3();
    this.labels.forEach((l, i) => {
      const e = this.labelEls[i]; if (!e || e.querySelector("input")) return;
      v.set(l.p[0] * this.S, l.p[1] * this.S, l.p[2] * this.S);
      const mw = l.mod && (this.mw.get(l.mod)||this.mw.get(this.topOf.get(l.mod))); if (mw) v.applyMatrix4(mw);
      v.project(this.cam);
      const vis = v.z < 1 && Math.abs(v.x) < 1.1 && Math.abs(v.y) < 1.1;
      e.style.visibility = vis ? "visible" : "hidden";
      e.style.transform = `translate(${(v.x + 1) / 2 * r.width}px,${(1 - v.y) / 2 * r.height}px) translate(-50%,-50%)`;
    });
  }

  // ---------- Animação ----------
  tick() {
    this.updateCam();
    const k = 0.18;
    for (const {pivot, p} of this.doorObjs || []) {
      const tgt = this.doorMode === "open" ? (p.door.sliding ? 1 : 1) : 0;
      const cur = this.anim.has(p.key) ? this.anim.get(p.key) : tgt;
      const nv = cur + (tgt - cur) * k; this.anim.set(p.key, nv);
      if (p.door.sliding) pivot.position.x = ((p.door.hinge === "L" ? p.x : p.x + p.w) + (p.door.i % 2 || (p.door.n > 1 && p.door.i === p.door.n - 1) ? -1 : 1) * nv * p.w * 0.45) * this.S;
      else pivot.rotation.y = (p.door.hinge === "L" ? -1 : 1) * nv * 1.85;
    }
    for (const {g, p} of this.slideObjs || []) {
      const want = (this.ui && this.ui.openSlides && this.ui.openSlides.has(p.slide)) ? 1 : 0;
      const cur = this.anim.has("s" + p.slide) ? this.anim.get("s" + p.slide) : want;
      const nv = cur + (want - cur) * k; this.anim.set("s" + p.slide, nv);
      g.position.z = nv * 0.32;
    }
    const t = this.target; this.sun.target.position.copy(t); this.sun.position.set(t.x - 3, 6, t.z + 6);
    this.renderer.render(this.scene, this.cam);
    this.placeLabels();
  }
  snapshot() { this.renderer.render(this.scene, this.cam); return this.renderer.domElement.toDataURL("image/png"); }
}
