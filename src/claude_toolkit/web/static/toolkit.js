// Toolkit v2 — bascules FR/EN et thème (cookies, path=/, 1 an, SameSite=Lax) + bouton Copier.
(function () {
  function poser(cle, valeur) {
    document.cookie = cle + "=" + valeur + ";path=/;max-age=31536000;SameSite=Lax";
  }

  document.addEventListener("click", function (e) {
    var bascule = e.target.closest("[data-bascule]");
    if (bascule) {
      var root = document.documentElement;
      if (bascule.dataset.bascule === "lang") {
        poser("tk-lang", root.lang === "en" ? "fr" : "en");
      } else {
        poser("tk-theme", root.dataset.theme === "light" ? "dark" : "light");
      }
      location.reload();
      return;
    }

    var copier = e.target.closest("[data-copier]");
    if (copier) {
      var texte = copier.dataset.copier;
      if (navigator.clipboard) navigator.clipboard.writeText(texte).catch(function () {});
      var label = copier.querySelector("b");
      if (label && !copier.classList.contains("ok")) {
        var avant = label.textContent;
        label.textContent = copier.dataset.ok || "✓";
        copier.classList.add("ok");
        setTimeout(function () {
          label.textContent = avant;
          copier.classList.remove("ok");
        }, 1500);
      }
    }
  });
})();
