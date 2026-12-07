import { api, el, fichaUrl, link, metainfo, titleOf } from "./ui.js";
import { grilla } from "./tarjetas.js";

function seccion(titulo, titulos) {
  const area = el("section", "coleccion");
  area.append(el("h2", "", titulo), grilla(titulos));
  return area;
}

function cabecera(f, portada) {
  const hero = el("section", "hero" + (portada ? "" : " detalle"));
  const imagen = f.tmdb?.fondo_local || f.tmdb?.fondo || f.tmdb?.poster_local || f.tmdb?.poster;
  if (imagen) {
    const fondo = el("img", "fondo");
    fondo.src = imagen;
    fondo.alt = "";
    fondo.fetchPriority = "high";
    hero.append(fondo);
  }
  const cuerpo = el("div", "hero-texto");
  cuerpo.append(metainfo(f), el("h1", "", titleOf(f)));
  if (f.title !== titleOf(f)) cuerpo.append(el("p", "original", f.title));
  if (portada) cuerpo.append(link(fichaUrl(f), "Ver recomendaciones  →", "accion"));
  else {
    const sinopsis = f.tmdb?.sinopsis || f.description;
    if (sinopsis) cuerpo.append(el("p", "sinopsis", sinopsis));
    const datos = [f.duracion_valor != null ? f.duracion_valor + " " + f.duracion_unidad : null,
      f.score != null ? f.score.toLocaleString("es-AR", {maximumFractionDigits: 2}) + "/5 · " + f.votos + " votos" : null];
    cuerpo.append(el("p", "datos", datos.filter(Boolean).join("   /   ")));
  }
  hero.append(cuerpo);
  return hero;
}

export async function inicio() {
  const p = await api("/api/portada");
  return [cabecera(p.destacado, true), seccion("Explorar el catálogo", p.seleccion)];
}

export async function detalle(id) {
  const f = await api("/api/titulos/" + encodeURIComponent(id));
  document.title = titleOf(f) + " · Fotograma";
  return [cabecera(f, false), seccion("Recomendaciones", f.recomendaciones)];
}

export async function buscar(params) {
  const q = (params.get("q") || "").trim();
  const pagina = Math.max(1, Number.parseInt(params.get("pagina"), 10) || 1);
  document.querySelector("input[name=q]").value = q;
  const area = el("section", "coleccion busqueda");
  area.append(el("h1", "", "Búsqueda"));
  if (!q) return [area];
  const res = await api("/api/buscar?" + new URLSearchParams({ q, pagina }));
  area.append(el("p", "cuenta", res.total + (res.total === 1 ? " resultado" : " resultados") + " para «" + q + "»"));
  if (res.resultados.length) area.append(grilla(res.resultados));
  const nav = el("nav", "paginas");
  nav.setAttribute("aria-label", "Páginas de resultados");
  const url = n => "/buscar?" + new URLSearchParams({ q, pagina: n });
  if (pagina > 1) nav.append(link(url(pagina - 1), "← Anterior"));
  if (pagina * 12 < res.total) nav.append(link(url(pagina + 1), "Siguiente →"));
  if (nav.children.length) area.append(nav);
  return [area];
}
