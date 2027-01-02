// El antiguo editor /admin/ (retirado) guardaba su sesión en el navegador. Antes de cargar los comentarios
// (código de otra empresa) se borra, para que ese código nunca pueda leerla. A los visitantes no les afecta.
(function () {
  ["sveltia-cms.user", "decap-cms-user", "netlify-cms-user"].forEach(function (k) {
    try { localStorage.removeItem(k); } catch (e) {}
  });
})();
