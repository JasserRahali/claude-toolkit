(function () {
  var form = document.getElementById("recherche");
  var cartes = document.getElementById("cartes");
  var champ = document.getElementById("q");
  var minuteur = null;
  var seq = 0;

  function rafraichir() {
    var qs = new URLSearchParams(new FormData(form)).toString();
    var n = ++seq;
    history.replaceState(null, "", qs ? "/?" + qs : "/");
    fetch("/cartes?" + qs, { headers: { Accept: "text/html" } })
      .then(function (r) { return r.ok ? r.text() : Promise.reject(); })
      .then(function (html) { if (n === seq) cartes.innerHTML = html; })
      .catch(function () { /* le formulaire GET reste utilisable */ });
  }

  if (form && cartes && champ) {
    champ.addEventListener("input", function () {
      clearTimeout(minuteur);
      minuteur = setTimeout(rafraichir, 150);
    });
    form.addEventListener("change", rafraichir);
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      clearTimeout(minuteur);
      rafraichir();
    });
    if (window.matchMedia("(hover: hover) and (pointer: fine)").matches) champ.focus();
  }

  document.addEventListener("keydown", function (e) {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (champ) {
        champ.focus();
        champ.select();
      } else {
        location.href = "/";
      }
    }
  });

  function copier(texte) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(texte);
    return new Promise(function (ok, ko) {
      var ta = document.createElement("textarea");
      ta.value = texte;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      var reussi = document.execCommand("copy");
      document.body.removeChild(ta);
      if (reussi) ok(); else ko();
    });
  }

  document.addEventListener("click", function (e) {
    var b = e.target.closest(".copier");
    if (!b) return;
    copier(b.dataset.copie).then(function () {
      b.textContent = "✅ copié";
      b.classList.add("ok");
      setTimeout(function () {
        b.textContent = "📋 copier";
        b.classList.remove("ok");
      }, 1500);
    }).catch(function () {});
  });
})();
