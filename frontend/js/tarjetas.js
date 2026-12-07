import { api, el, fichaUrl, link, titleOf } from "./ui.js";

function aplicar(card, f, meta) {
  const soporte = card.querySelector(".afiche");
  if (meta?.poster) {
    const imagen = el("img");
    imagen.alt = "";
    imagen.loading = "lazy";
    imagen.addEventListener("error", () => imagen.remove(), {once: true});
    imagen.src = meta.poster_local || meta.poster;
    soporte.append(imagen);
  }
  card.querySelector("h3").textContent = meta?.titulo || f.title;
}

const visibles = new IntersectionObserver(entries => {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;
    const card = entry.target;
    visibles.unobserve(card);
    const f = card.ficha;
    api("/api/titulos/" + encodeURIComponent(f.id) + "/tmdb")
      .then(data => aplicar(card, f, data.tmdb)).catch(() => {});
  }
}, { rootMargin: "150px" });

export function grilla(titulos) {
  const grid = el("div", "grilla");
  for (const f of titulos) {
    const card = link(fichaUrl(f), "", "tarjeta");
    const poster = el("div", "afiche");
    poster.dataset.tono = String(Number(f.id.slice(2)) % 4);
    poster.append(el("span", "sin-afiche", f.title));
    const pie = el("div", "tarjeta-pie");
    pie.append(el("span", "", f.plataforma), el("span", "", f.release_year));
    card.append(poster, el("h3", "", titleOf(f)), pie);
    grid.append(card);
    if (f.tmdb) aplicar(card, f, f.tmdb);
    else {
      card.ficha = f;
      visibles.observe(card);
    }
  }
  return grid;
}
