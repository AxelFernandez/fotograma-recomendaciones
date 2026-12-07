import { buscar, detalle, inicio } from "./paginas.js";
import { el, link } from "./ui.js";

const main = document.querySelector("#app");
const path = window.location.pathname;
try {
  const nodes = path.startsWith("/titulo/") ? await detalle(decodeURIComponent(path.slice(8)))
    : path === "/buscar" ? await buscar(new URLSearchParams(location.search)) : await inicio();
  main.replaceChildren(...nodes);
} catch (error) {
  const estado = el("section", "estado");
  estado.setAttribute("role", "alert");
  estado.append(el("h1", "", error.message), link("/", "Volver al catálogo"));
  main.replaceChildren(estado);
} finally {
  main.setAttribute("aria-busy", "false");
}
