// Andén · lo poco que hace falta en el navegador. Sin esto, todo sigue funcionando: la cantidad se teclea.
// Va en un archivo aparte, y no dentro del HTML, porque la política de seguridad (CSP) no deja código suelto.

// Botones − y + junto a cada cantidad: suman o restan uno, sin bajar de cero
document.addEventListener("click", (evento) => {
  const boton = evento.target.closest("button[data-paso]");
  if (!boton) return;
  const campo = boton.parentElement.querySelector("input");
  const actual = Number.parseInt(campo.value, 10) || 0;
  campo.value = Math.max(0, actual + Number(boton.dataset.paso));
});

// Botón de imprimir de la hoja de bajada
document.addEventListener("click", (evento) => {
  if (evento.target.closest("[data-imprimir]")) window.print();
});

// Si el servidor falla (500), HTMX no cambia la página: al menos, que se sepa
document.addEventListener("htmx:responseError", (evento) => {
  if (evento.detail.xhr.status >= 500) window.alert("No se ha podido guardar: el servidor ha dado un error.");
});
