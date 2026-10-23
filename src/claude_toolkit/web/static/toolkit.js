// Toolkit v2 — thème, cartes tactiles et bouton Copier.
(function () {
  function fermerTout(sauf) {
    document.querySelectorAll(".delete-revealed").forEach(function (c) {
      if (c !== sauf) c.classList.remove("delete-revealed");
    });
  }

  function poser(cle, valeur) {
    document.cookie = cle + "=" + valeur + ";path=/;max-age=31536000;SameSite=Lax";
  }

  document.addEventListener("click", function (e) {
    var bascule = e.target.closest("[data-bascule]");
    if (bascule) {
      var root = document.documentElement;
      if (bascule.dataset.bascule === "theme") {
        poser("tk-theme", root.dataset.theme === "light" ? "dark" : "light");
        location.reload();
      }
      return;
    }

    var deleteButton = e.target.closest(".delete-action");
    if (deleteButton) {
      e.stopPropagation();
      return;
    }

    if (document.querySelector(".delete-revealed")) {
      fermerTout(null);
      e.preventDefault();
      return;
    }

    var card = e.target.closest("[data-card-href]");
    if (card && !e.target.closest("a,button,input,form")) {
      location.href = card.dataset.cardHref;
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

  document.addEventListener("keydown", function (e) {
    var card = e.target.closest("[data-card-href]");
    if (card && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      location.href = card.dataset.cardHref;
    }
  });

  document.querySelectorAll("[data-card-href]").forEach(function (card) {
    var startX = 0;
    var startY = 0;
    card.addEventListener("touchstart", function (e) {
      var touch = e.changedTouches[0];
      startX = touch.clientX;
      startY = touch.clientY;
      card.dataset.swiping = "0";
    }, {passive: true});
    card.addEventListener("touchend", function (e) {
      var touch = e.changedTouches[0];
      var dx = touch.clientX - startX;
      var dy = touch.clientY - startY;
      if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy)) {
        fermerTout(card);
        card.classList.toggle("delete-revealed", dx < 0);
      }
    }, {passive: true});
  });
})();
