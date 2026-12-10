// Pokédex IA — lógica del navegador
// Envía la pregunta a /api/galdetu y pinta la respuesta, las tarjetas y la consulta.

const chat = document.getElementById("chat");
const form = document.getElementById("form");
const input = document.getElementById("galdera");
const btn = document.getElementById("btn");
const status = document.getElementById("status");
const welcome = document.getElementById("welcome");
const cardTpl = document.getElementById("card-tpl");

const TYPE_ES = {
  normal: "Normal", fire: "Fuego", water: "Agua", electric: "Eléctrico", grass: "Planta",
  ice: "Hielo", fighting: "Lucha", poison: "Veneno", ground: "Tierra", flying: "Volador",
  psychic: "Psíquico", bug: "Bicho", rock: "Roca", ghost: "Fantasma", dragon: "Dragón",
  dark: "Siniestro", steel: "Acero", fairy: "Hada",
};

const PASOS = [
  "Traduciendo la pregunta a MongoDB…",
  "Consultando la base de datos…",
  "Redactando la respuesta…",
];

// ---------- utilidades ----------
function el(tag, className, text) {
  const e = document.createElement(tag);
  if (className) e.className = className;
  if (text !== undefined) e.textContent = text;
  return e;
}

function scrollAbajo() {
  chat.scrollTop = chat.scrollHeight;
}

function setBusy(busy, error = false) {
  document.body.classList.toggle("busy", busy);
  status.classList.toggle("err", error);
  // El texto del estado es opcional: si se quita del HTML, solo queda el punto de color
  const statusText = status.querySelector(".status-text");
  if (statusText) statusText.textContent = busy ? "Pensando" : error ? "Error" : "Lista";
  status.title = busy ? "Pensando" : error ? "Error" : "Lista";
  input.disabled = busy;
  btn.disabled = busy;
  if (!busy) input.focus();
}

// JSON con colores (escapando el HTML primero)
function jsonBonito(obj) {
  const esc = JSON.stringify(obj, null, 2)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  return esc.replace(
    /("(\\u[a-fA-F0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)/g,
    (m) => {
      if (/^"/.test(m)) {
        if (/:$/.test(m)) {
          return /^"\$/.test(m) ? `<span class="j-op">${m}</span>` : `<span class="j-key">${m}</span>`;
        }
        return `<span class="j-str">${m}</span>`;
      }
      if (/true|false|null/.test(m)) return `<span class="j-bool">${m}</span>`;
      return `<span class="j-num">${m}</span>`;
    }
  );
}

// ---------- mensajes ----------
function mensajeUsuario(texto) {
  const msg = el("div", "msg user");
  msg.appendChild(el("div", "bubble", texto));
  chat.appendChild(msg);
  scrollAbajo();
}

function mensajeBot() {
  const msg = el("div", "msg bot");
  const avatar = el("div", "avatar");
  avatar.appendChild(el("div", "ball"));
  const answer = el("div", "answer");
  msg.append(avatar, answer);
  chat.appendChild(msg);
  return answer;
}

function mostrarCargando(answer) {
  const box = el("div", "loading");
  box.appendChild(el("div", "ball"));
  const paso = el("span", "step", PASOS[0]);
  box.appendChild(paso);
  answer.appendChild(box);
  scrollAbajo();

  let i = 0;
  const timer = setInterval(() => {
    i = Math.min(i + 1, PASOS.length - 1);
    paso.style.opacity = 0;
    setTimeout(() => { paso.textContent = PASOS[i]; paso.style.opacity = 1; }, 250);
  }, 2200);
  return () => { clearInterval(timer); box.remove(); };
}

function tarjeta(p, i) {
  const node = cardTpl.content.firstElementChild.cloneNode(true);
  const tipo1 = p.motak[0] || "normal";
  const tipo2 = p.motak[1] || tipo1;
  node.style.setProperty("--c1", `var(--t-${tipo1})`);
  node.style.setProperty("--c2", `var(--t-${tipo2})`);
  node.style.animationDelay = `${i * 45}ms`;
  node.querySelector(".poke-num").textContent = `#${String(p.pokedex_id).padStart(3, "0")}`;
  const img = node.querySelector(".poke-img");
  img.src = p.irudia;
  img.alt = p.izena;
  node.querySelector(".poke-name").textContent = p.izena.replace(/-/g, " ");
  const types = node.querySelector(".types");
  p.motak.forEach((t) => {
    const b = el("span", "type", TYPE_ES[t] || t);
    b.style.setProperty("--tc", `var(--t-${t})`);
    types.appendChild(b);
  });
  return node;
}

function detalle(titulo, etiqueta, datos) {
  const d = el("details");
  const s = el("summary", null, titulo);
  if (etiqueta) s.appendChild(el("span", "tag", etiqueta));
  const pre = el("pre");
  pre.innerHTML = jsonBonito(datos);
  d.append(s, pre);
  return d;
}

// ---------- confirmación de cambios (modificar / borrar) ----------
// El asistente NO cambia nada: la persona decide aquí (Bai / Ez).
function cajaConfirmacion(answer, data) {
  const b = data.baieztapena;
  const caja = el("div", "confirm " + (b.mota === "ezabatu" ? "danger" : ""));
  const botones = el("div", "confirm-buttons");
  const si = el("button", "btn-confirm yes", b.mota === "ezabatu" ? "Bai, ezabatu" : "Bai, aldatu");
  const no = el("button", "btn-confirm no", "Ez, utzi");
  botones.append(si, no);
  caja.appendChild(botones);
  answer.appendChild(caja);

  async function decidir(onartua) {
    si.disabled = no.disabled = true;
    try {
      const res = await fetch("/api/baieztatu", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: b.id, onartua, erregistro_id: data.erregistro_id }),
      });
      const r = await res.json();
      botones.replaceWith(el("p", "confirm-result " + (r.ondo ? "ok" : "err"), r.mezua));
    } catch (e) {
      botones.replaceWith(el("p", "confirm-result err", "No se ha podido contactar con el servidor."));
    }
    scrollAbajo();
  }
  si.addEventListener("click", () => decidir(true));
  no.addEventListener("click", () => decidir(false));
}

function pintarRespuesta(answer, data) {
  answer.appendChild(el("p", "answer-text", data.erantzuna || data.errorea || "Sin respuesta"));

  if (data.baieztapena) cajaConfirmacion(answer, data);

  if (data.pokemonak && data.pokemonak.length) {
    const cards = el("div", "cards");
    data.pokemonak.forEach((p, i) => cards.appendChild(tarjeta(p, i)));
    answer.appendChild(cards);
  }

  const det = el("div", "details");
  if (data.kontsulta) {
    det.appendChild(detalle("Consulta MongoDB generada", `db.${data.kontsulta.bilduma}.aggregate()`, data.kontsulta.pipeline));
  }
  if (data.baieztapena) {
    det.appendChild(detalle("Cambio propuesto", `${data.baieztapena.mota} · ${data.baieztapena.kopurua} doc.`, data.baieztapena));
  } else if (data.emaitza) {
    det.appendChild(detalle("Datos devueltos", `${data.emaitza.length} doc.`, data.emaitza));
  }
  if (data.errorea && data.erantzuna) {
    det.appendChild(detalle("Error", null, data.errorea));
  }
  if (det.children.length) answer.appendChild(det);
}

// ---------- enviar ----------
async function preguntar(galdera) {
  if (!galdera.trim()) return;
  if (welcome) welcome.remove();

  mensajeUsuario(galdera);
  input.value = "";
  setBusy(true);

  const answer = mensajeBot();
  const pararCarga = mostrarCargando(answer);

  try {
    const res = await fetch("/api/galdetu", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ galdera }),
    });
    const data = await res.json();
    pararCarga();
    if (!res.ok || (data.errorea && !data.erantzuna)) answer.classList.add("error");
    pintarRespuesta(answer, data);
    setBusy(false, !res.ok);
  } catch (e) {
    pararCarga();
    answer.classList.add("error");
    answer.appendChild(el("p", "answer-text", "No se ha podido conectar con el servidor. ¿Está app.py en marcha?"));
    setBusy(false, true);
  }
  scrollAbajo();
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  preguntar(input.value);
});

chat.addEventListener("click", (e) => {
  const chip = e.target.closest(".chip");
  if (chip) preguntar(chip.dataset.galdera);
});

input.focus();
