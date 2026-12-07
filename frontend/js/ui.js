export function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

export function link(href, text, cls) {
  const a = el("a", cls, text);
  a.href = href;
  return a;
}

export async function api(path) {
  const response = await fetch(path, { headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error(response.status === 404 ? "Título no encontrado." : "No se pudo cargar el catálogo.");
  return response.json();
}

export const titleOf = f => f.tmdb?.titulo || f.title;
export const tipo = f => f.type === "Movie" ? "Película" : "Serie";
export const fichaUrl = f => "/titulo/" + encodeURIComponent(f.id);

export function metainfo(f) {
  const row = el("div", "metainfo");
  row.append(el("strong", "", f.plataforma), el("span", "", f.release_year), el("span", "", tipo(f)));
  return row;
}
