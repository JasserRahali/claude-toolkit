// Toolkit — interactions : thème, cartes (clic, glisser pour supprimer), copier, recherche en direct, formulaires.
(function () {
  var OUVERT = 104;
  var SEUIL = 45;
  var root = document.documentElement;
  var reduit = window.matchMedia("(prefers-reduced-motion: reduce)");

  function annoncer(texte) {
    var zone = document.getElementById("annonce");
    if (!zone) return;
    zone.textContent = "";
    setTimeout(function () { zone.textContent = texte; }, 30);
  }

  function poser(cle, valeur) {
    document.cookie = cle + "=" + valeur + ";path=/;max-age=31536000;SameSite=Lax";
  }

  function avecTransition(fn) {
    if (document.startViewTransition && !reduit.matches) document.startViewTransition(fn);
    else fn();
  }

  // ── Cartes : panneau Supprimer ──
  function basculer(card, ouvert) {
    card.classList.toggle("delete-revealed", ouvert);
    var more = card.querySelector(".c-more");
    if (more) more.setAttribute("aria-expanded", ouvert ? "true" : "false");
  }

  function fermerTout(sauf) {
    document.querySelectorAll(".delete-revealed").forEach(function (c) {
      if (c !== sauf) basculer(c, false);
    });
  }

  // ── Clics ──
  document.addEventListener("click", function (e) {
    var bascule = e.target.closest("[data-bascule]");
    if (bascule) {
      if (bascule.dataset.bascule === "theme") {
        var suivant = root.dataset.theme === "light" ? "dark" : "light";
        poser("tk-theme", suivant);
        avecTransition(function () {
          root.dataset.theme = suivant;
          var meta = document.querySelector('meta[name="theme-color"]');
          if (meta) meta.content = suivant === "light" ? "#fbf8f4" : "#14121a";
          var scheme = document.querySelector('meta[name="color-scheme"]');
          if (scheme) scheme.content = suivant;
        });
      }
      return;
    }

    if (e.target.closest(".delete-action")) {
      e.stopPropagation();
      return;
    }

    var more = e.target.closest(".c-more");
    if (more) {
      var cible = more.closest("[data-card-href]");
      var ouvrir = !cible.classList.contains("delete-revealed");
      fermerTout(cible);
      basculer(cible, ouvrir);
      if (ouvrir) cible.querySelector(".delete-action").focus({preventScroll: true});
      return;
    }

    var card = e.target.closest("[data-card-href]");
    if (card && card.dataset.swiped === "1") {
      card.dataset.swiped = "0";
      return;
    }

    if (document.querySelector(".delete-revealed")) {
      fermerTout(null);
      e.preventDefault();
      return;
    }

    var copier = e.target.closest("[data-copier]");
    if (copier) {
      copierTexte(copier);
      return;
    }

    if (card && modeSelection() && !e.target.closest(".carte-del,.fav-f,.copy,.copy-all,.c-cmds")) {
      var boite = card.querySelector(".c-sel input");
      if (boite && !e.target.closest(".c-sel")) {
        e.preventDefault();
        boite.checked = !boite.checked;
        boite.dispatchEvent(new Event("change", {bubbles: true}));
      }
      return;
    }

    if (card && !e.target.closest("a,button,input,form,label,textarea,summary")) {
      var lien = card.querySelector(".c-nom");
      if (e.metaKey || e.ctrlKey) window.open(card.dataset.cardHref, "_blank");
      else if (lien) lien.click();
      else location.href = card.dataset.cardHref;
    }
  });

  function copierTexte(bouton) {
    var texte = bouton.dataset.copier;
    var fini = function () {
      var label = bouton.querySelector("b") || bouton.querySelector("span");
      if (!label || bouton.classList.contains("ok")) return;
      var avant = label.textContent;
      label.textContent = bouton.dataset.ok || "✓";
      bouton.classList.add("ok");
      annoncer(bouton.dataset.ok || "Copié");
      if (navigator.vibrate) navigator.vibrate(8);
      setTimeout(function () {
        label.textContent = avant;
        bouton.classList.remove("ok");
      }, 1500);
    };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(texte).then(fini, function () { secours(texte); fini(); });
    } else {
      secours(texte);
      fini();
    }
  }

  function secours(texte) {
    var zone = document.createElement("textarea");
    zone.value = texte;
    zone.setAttribute("readonly", "");
    zone.style.cssText = "position:fixed;opacity:0;top:0;left:0";
    document.body.appendChild(zone);
    zone.select();
    try { document.execCommand("copy"); } catch (err) { /* rien */ }
    document.body.removeChild(zone);
  }

  // ── Formulaires : état « occupé », favoris sans rechargement ──
  document.addEventListener("submit", function (e) {
    var form = e.target;
    if (form.matches("[data-fav]")) {
      e.preventDefault();
      basculerFavori(form);
      return;
    }
    if (form.dataset.busy !== undefined) {
      var bouton = (e.submitter && e.submitter.matches(".btn")) ? e.submitter : form.querySelector("[data-principal]") || form.querySelector('button[type="submit"]');
      if (bouton && !bouton.classList.contains("busy")) {
        var label = bouton.querySelector("span");
        bouton.classList.add("busy");
        bouton.setAttribute("aria-busy", "true");
        if (label && form.dataset.busy) label.textContent = form.dataset.busy;
        setTimeout(function () { bouton.disabled = true; }, 0);
      }
    }
  });

  // Retour arrière depuis le cache (bfcache) : réactiver les boutons.
  window.addEventListener("pageshow", function (e) {
    if (!e.persisted) return;
    document.querySelectorAll("button.busy").forEach(function (b) {
      b.classList.remove("busy");
      b.disabled = false;
      b.removeAttribute("aria-busy");
    });
    fermerTout(null);
  });

  // ── Clavier ──
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      var ouverte = document.querySelector(".delete-revealed");
      if (ouverte) {
        basculer(ouverte, false);
        var more = ouverte.querySelector(".c-more");
        if (more) more.focus();
      }
      return;
    }
    if ((e.metaKey || e.ctrlKey) && (e.key === "k" || e.key === "K")) {
      e.preventDefault();
      ouvrirPalette();
      return;
    }
    var champ = e.target.closest("input,textarea,select,[contenteditable]");
    if (e.key === "?" && !champ && !e.metaKey && !e.ctrlKey && !document.querySelector("dialog[open]")) {
      if (ouvrirAide()) e.preventDefault();
      return;
    }
    if (e.key === "/" && !champ && !e.metaKey && !e.ctrlKey && !document.querySelector("dialog[open]")) {
      var recherche = document.querySelector(".search input");
      if (recherche) {
        e.preventDefault();
        recherche.focus();
        recherche.select();
      } else {
        location.href = "/chercher";
      }
    }
  });

  // ── Glisser pour supprimer (délégué : marche aussi après la recherche en direct) ──
  var geste = null;

  document.addEventListener("touchstart", function (e) {
    var card = e.target.closest("[data-card-href]");
    if (!card || e.touches.length > 1 || modeSelection()) { geste = null; return; }
    var t = e.touches[0];
    geste = {
      card: card,
      face: card.querySelector(".carte-face"),
      x0: t.clientX,
      y0: t.clientY,
      dx: 0,
      sens: null,
      base: card.classList.contains("delete-revealed") ? -OUVERT : 0
    };
  }, {passive: true});

  document.addEventListener("touchmove", function (e) {
    if (!geste || !geste.face) return;
    var t = e.touches[0];
    geste.dx = t.clientX - geste.x0;
    var dy = t.clientY - geste.y0;
    if (geste.sens === null && (Math.abs(geste.dx) > 8 || Math.abs(dy) > 8)) {
      geste.sens = Math.abs(geste.dx) > Math.abs(dy) * 1.2 ? "h" : "v";
      if (geste.sens === "h") {
        fermerTout(geste.card);
        geste.card.classList.add("dragging");
      }
    }
    if (geste.sens !== "h") return;
    var pos = geste.base + geste.dx;
    if (pos > 0) pos = pos / 4;
    if (pos < -OUVERT) pos = -OUVERT + (pos + OUVERT) / 4;
    geste.face.style.transform = "translateX(" + pos + "px)";
  }, {passive: true});

  function finirGeste() {
    if (!geste) return;
    var g = geste;
    geste = null;
    if (g.sens !== "h") return;
    g.card.classList.remove("dragging");
    g.face.style.transform = "";
    var ouvert = g.base + g.dx < -SEUIL;
    if (ouvert && !g.card.classList.contains("delete-revealed") && navigator.vibrate) navigator.vibrate(10);
    basculer(g.card, ouvert);
    g.card.dataset.swiped = "1";
    setTimeout(function () { g.card.dataset.swiped = "0"; }, 400);
  }
  document.addEventListener("touchend", finirGeste, {passive: true});
  document.addEventListener("touchcancel", finirGeste, {passive: true});

  // ── Recherche en direct ──
  var live = document.querySelector("form[data-live]");
  if (live) {
    var entree = live.querySelector("input[name=q]");
    var cible = document.getElementById("resultats");
    var minuteur = null;
    var requete = null;
    var derniere = entree.value;

    if (entree.value) {
      var fin = entree.value.length;
      entree.setSelectionRange(fin, fin);
    }

    var chercher = function () {
      var q = entree.value.trim();
      if (q === derniere.trim()) return;
      derniere = entree.value;
      if (requete) requete.abort();
      requete = new AbortController();
      live.classList.add("busy");
      cible.setAttribute("aria-busy", "true");
      var dom = live.querySelector('input[name="domaine"]');
      var url = "/chercher?q=" + encodeURIComponent(q) + (dom && dom.value ? "&domaine=" + encodeURIComponent(dom.value) : "");
      fetch(url, {signal: requete.signal, headers: {"Accept": "text/html"}})
        .then(function (r) { return r.text(); })
        .then(function (html) {
          var doc = new DOMParser().parseFromString(html, "text/html");
          var neuf = doc.getElementById("resultats");
          if (!neuf) return;
          cible.innerHTML = neuf.innerHTML;
          history.replaceState(null, "", q || (dom && dom.value) ? url : "/chercher");
          var compte = cible.querySelector(".count");
          if (compte) annoncer(compte.textContent);
        })
        .catch(function () { /* requête annulée ou hors ligne : on garde l'affichage */ })
        .finally(function () {
          live.classList.remove("busy");
          cible.setAttribute("aria-busy", "false");
        });
    };

    entree.addEventListener("input", function () {
      clearTimeout(minuteur);
      minuteur = setTimeout(chercher, 220);
    });
    live.addEventListener("submit", function (e) {
      e.preventDefault();
      clearTimeout(minuteur);
      chercher();
      entree.blur();
    });
  }

  // ── Ajouter : coller depuis le presse-papiers, nom du fichier choisi ──
  var coller = document.querySelector("[data-coller]");
  if (coller && navigator.clipboard && navigator.clipboard.readText && window.isSecureContext) {
    coller.hidden = false;
    coller.addEventListener("click", function () {
      var zone = coller.closest("form").querySelector("textarea");
      navigator.clipboard.readText().then(function (texte) {
        if (!texte) return;
        zone.value = zone.value ? zone.value + "\n" + texte : texte;
        zone.focus();
      }).catch(function () { zone.focus(); });
    });
  }

  document.querySelectorAll('.fichier input[type="file"]').forEach(function (input) {
    var nom = input.closest(".fichier").querySelector("[data-fichier-nom]");
    var defaut = nom ? nom.textContent : "";
    input.addEventListener("change", function () {
      var f = input.files && input.files[0];
      if (nom) nom.textContent = f ? f.name : defaut;
      input.closest(".fichier").classList.toggle("on", !!f);
    });
  });

  // ── Mode sélection (déplacer plusieurs outils) ──
  function modeSelection() {
    var m = document.getElementById("sel-mode");
    return !!(m && m.checked);
  }

  var barre = document.querySelector("[data-sel-bar]");
  if (barre) {
    var nbSel = barre.querySelector("[data-sel-nb]");
    var go = barre.querySelector("[data-sel-go]");
    var vers = barre.querySelector("select");
    var majSelection = function () {
      var n = document.querySelectorAll('.c-sel input:checked').length;
      nbSel.textContent = n;
      go.disabled = !(n > 0 && vers.value);
      document.querySelectorAll(".carte").forEach(function (c) {
        var b = c.querySelector(".c-sel input");
        c.classList.toggle("choisie", !!(b && b.checked));
      });
    };
    document.addEventListener("change", function (e) {
      if (e.target.matches("[data-sel-mode]")) {
        fermerTout(null);
        if (!e.target.checked) document.querySelectorAll(".c-sel input").forEach(function (b) { b.checked = false; });
        if (navigator.vibrate) navigator.vibrate(6);
        majSelection();
      } else if (e.target.closest(".c-sel") || e.target === vers) {
        majSelection();
      }
    });
    majSelection();
  }

  // ── Favoris ──
  function basculerFavori(form) {
    var bouton = form.querySelector("button");
    var avant = bouton.getAttribute("aria-pressed") === "true";
    var appliquer = function (on) {
      bouton.setAttribute("aria-pressed", on ? "true" : "false");
      bouton.setAttribute("aria-label", on ? bouton.dataset.on : bouton.dataset.off);
    };
    appliquer(!avant);
    bouton.classList.remove("pop");
    void bouton.offsetWidth;
    bouton.classList.add("pop");
    if (navigator.vibrate) navigator.vibrate(8);
    fetch(form.action, {method: "POST", headers: {"Accept": "application/json"}, credentials: "same-origin"})
      .then(function (r) { if (!r.ok) throw new Error(); return r.json(); })
      .then(function (d) { appliquer(d.favori); annoncer(d.favori ? bouton.dataset.on : bouton.dataset.off); })
      .catch(function () { appliquer(avant); });
  }

  // ── Toast « Annuler » ──
  var toast = document.querySelector("[data-toast]");
  if (toast) {
    var url = new URL(location.href);
    if (url.searchParams.has("annule")) {
      url.searchParams.delete("annule");
      history.replaceState(null, "", url.pathname + (url.search || "") + url.hash);
    }
    var restant = 6000;
    var debut = Date.now();
    var minuterie = null;
    var cacher = function () {
      toast.classList.add("sortie");
      setTimeout(function () { toast.remove(); }, 260);
    };
    var lancer = function () { debut = Date.now(); minuterie = setTimeout(cacher, restant); toast.classList.remove("pause"); };
    var pause = function () { clearTimeout(minuterie); restant -= Date.now() - debut; toast.classList.add("pause"); };
    toast.style.setProperty("--duree", restant + "ms");
    toast.addEventListener("mouseenter", pause);
    toast.addEventListener("mouseleave", lancer);
    toast.addEventListener("focusin", pause);
    toast.addEventListener("focusout", lancer);
    toast.querySelector("[data-toast-fermer]").addEventListener("click", cacher);
    if (navigator.vibrate) navigator.vibrate(12);
    lancer();
  }

  // ── Récents (stockés sur l'appareil) ──
  var CLE_RECENTS = "tk-recents";
  function lireRecents() {
    try { return JSON.parse(localStorage.getItem(CLE_RECENTS) || "[]"); } catch (err) { return []; }
  }
  var vu = location.pathname.match(/^\/(?:r|apprendre)\/([a-z0-9][a-z0-9-]*)$/);
  if (vu && document.querySelector(".fiche, .pas")) {
    try {
      var liste = lireRecents().filter(function (id) { return id !== vu[1]; });
      liste.unshift(vu[1]);
      localStorage.setItem(CLE_RECENTS, JSON.stringify(liste.slice(0, 8)));
    } catch (err) { /* stockage indisponible */ }
  }
  var recents = document.querySelector("[data-recents]");
  if (recents) {
    var ids = lireRecents();
    if (ids.length) {
      fetch("/fragments/recents?ids=" + encodeURIComponent(ids.join(",")), {credentials: "same-origin"})
        .then(function (r) { return r.ok ? r.text() : ""; })
        .then(function (html) {
          if (!html.trim()) return;
          recents.querySelector("[data-recents-rail]").innerHTML = html;
          recents.hidden = false;
        })
        .catch(function () {});
    }
  }

  // ── Partager un kit ──
  document.addEventListener("click", function (e) {
    var p = e.target.closest("[data-partager]");
    if (!p) return;
    var titre = p.dataset.titre || document.title;
    var texte = p.dataset.texte || "";
    if (navigator.share) {
      navigator.share({title: titre, text: texte}).catch(function () {});
      return;
    }
    var fini = function () {
      var label = p.querySelector("span");
      var avant = label.textContent;
      label.textContent = p.dataset.ok;
      p.classList.add("ok");
      annoncer(p.dataset.ok);
      setTimeout(function () { label.textContent = avant; p.classList.remove("ok"); }, 1600);
    };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(texte).then(fini, function () { secours(texte); fini(); });
    else { secours(texte); fini(); }
  });

  // ── Réorganiser les situations ──
  var ordre = document.querySelector("[data-ordre]");
  if (ordre) {
    var deplacerIt = function (li, sens) {
      var voisin = sens < 0 ? li.previousElementSibling : li.nextElementSibling;
      if (!voisin) return;
      avecTransition(function () {
        if (sens < 0) ordre.insertBefore(li, voisin);
        else ordre.insertBefore(voisin, li);
      });
      annoncer(li.querySelector("b").textContent + " · " + (Array.prototype.indexOf.call(ordre.children, li) + 1) + "/" + ordre.children.length);
    };
    ordre.addEventListener("click", function (e) {
      var b = e.target.closest("[data-monter],[data-descendre]");
      if (!b) return;
      var li = b.closest("li");
      deplacerIt(li, b.hasAttribute("data-monter") ? -1 : 1);
      b.focus();
    });
    var tire = null;
    ordre.addEventListener("pointerdown", function (e) {
      var poignee = e.target.closest("[data-poignee]");
      if (!poignee) return;
      e.preventDefault();
      var li = poignee.closest("li");
      tire = {li: li, y: e.clientY};
      li.classList.add("tire");
      poignee.setPointerCapture(e.pointerId);
      if (navigator.vibrate) navigator.vibrate(8);
    });
    ordre.addEventListener("pointermove", function (e) {
      if (!tire) return;
      var dy = e.clientY - tire.y;
      tire.li.style.transform = "translateY(" + dy + "px)";
      var h = tire.li.offsetHeight + 8;
      if (dy < -h / 2 && tire.li.previousElementSibling) {
        ordre.insertBefore(tire.li, tire.li.previousElementSibling);
        tire.y -= h;
        tire.li.style.transform = "translateY(" + (e.clientY - tire.y) + "px)";
      } else if (dy > h / 2 && tire.li.nextElementSibling) {
        ordre.insertBefore(tire.li.nextElementSibling, tire.li);
        tire.y += h;
        tire.li.style.transform = "translateY(" + (e.clientY - tire.y) + "px)";
      }
    });
    var lacher = function () {
      if (!tire) return;
      tire.li.classList.remove("tire");
      tire.li.style.transform = "";
      tire = null;
    };
    ordre.addEventListener("pointerup", lacher);
    ordre.addEventListener("pointercancel", lacher);
  }

  // ── Dialogues : aide et palette ──
  function fermerDialogue(d) {
    if (!d || !d.open) return;
    d.classList.add("sortie");
    setTimeout(function () { d.classList.remove("sortie"); d.close(); }, reduit.matches ? 0 : 180);
  }

  document.querySelectorAll("dialog").forEach(function (d) {
    d.addEventListener("click", function (e) {
      if (e.target === d || e.target.closest("[data-fermer]")) fermerDialogue(d);
    });
    d.addEventListener("cancel", function (e) { e.preventDefault(); fermerDialogue(d); });
  });

  var aide = document.getElementById("aide-dialog");
  function ouvrirAide() {
    if (!aide || aide.open) return false;
    aide.showModal();
    aide.scrollTop = 0;
    try { localStorage.setItem("tk-aide-vu", "1"); } catch (err) { /* rien */ }
    return true;
  }
  document.addEventListener("click", function (e) {
    var lien = e.target.closest("[data-aide]");
    if (lien && ouvrirAide()) e.preventDefault();
  });
  if (aide && location.pathname === "/") {
    var dejaVu = "1";
    try { dejaVu = localStorage.getItem("tk-aide-vu"); } catch (err) { /* rien */ }
    if (!dejaVu) setTimeout(ouvrirAide, 700);
  }

  // Glisser vers le bas pour fermer la feuille (mobile).
  if (aide) {
    var tirage = null;
    aide.addEventListener("touchstart", function (e) {
      if (aide.scrollTop > 0 || !e.target.closest(".sheet-grip, .aide-hero")) return;
      tirage = {y: e.touches[0].clientY, dy: 0};
    }, {passive: true});
    aide.addEventListener("touchmove", function (e) {
      if (!tirage) return;
      tirage.dy = Math.max(0, e.touches[0].clientY - tirage.y);
      aide.style.transform = "translateY(" + tirage.dy + "px)";
    }, {passive: true});
    aide.addEventListener("touchend", function () {
      if (!tirage) return;
      var loin = tirage.dy > 110;
      tirage = null;
      aide.style.transform = "";
      if (loin) fermerDialogue(aide);
    });
  }

  // Palette de commandes (⌘K).
  var palette = document.getElementById("palette");
  var donnees = null;
  var options = [];
  var actif = 0;

  function sansAccents(s) {
    return (s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  }

  function icone(nom) {
    var tpl = document.getElementById("pal-ico");
    var el = tpl && tpl.content.querySelector('[data-i="' + nom + '"]');
    return el ? el.innerHTML : "";
  }

  function rendrePalette() {
    var entree = palette.querySelector("input");
    var liste = palette.querySelector(".pal-liste");
    var q = sansAccents(entree.value.trim());
    var mots = q.split(/\s+/).filter(Boolean);
    var score = function (it) {
      var titre = sansAccents(it.t);
      var tout = titre + " " + sansAccents(it.s || "");
      if (!mots.every(function (m) { return tout.indexOf(m) !== -1; })) return -1;
      if (!mots.length) return 1;
      if (titre.indexOf(q) === 0) return 4;
      if (titre.indexOf(q) !== -1) return 3;
      return mots.every(function (m) { return titre.indexOf(m) !== -1; }) ? 2 : 1;
    };
    var groupes = [
      ["situations", donnees.situations, q ? 8 : 8],
      ["fiches", donnees.fiches, q ? 8 : 4],
      ["actions", donnees.actions, q ? 6 : 11]
    ];
    var html = "";
    options = [];
    groupes.forEach(function (g) {
      var items = g[1].map(function (it) { return [score(it), it]; })
        .filter(function (p) { return p[0] >= 0; })
        .sort(function (a, b) { return b[0] - a[0]; })
        .slice(0, g[2]);
      if (!items.length) return;
      html += '<li class="pal-g" role="presentation">' + palette.dataset["g" + g[0].charAt(0).toUpperCase() + g[0].slice(1)] + "</li>";
      items.forEach(function (p) {
        var it = p[1];
        var n = options.length;
        options.push(it);
        var tuile = g[0] === "situations" ? '<span class="pal-e">' + echapper(it.e) + "</span>"
          : '<span class="pal-i">' + icone(it.i || it.y || "outil") + "</span>";
        html += '<li class="pal-o" role="option" id="pal-o-' + n + '" data-n="' + n + '" aria-selected="false">' + tuile +
          '<span class="pal-t"><b>' + echapper(it.t) + "</b>" + (it.s ? "<small>" + echapper(it.s) + "</small>" : "") + "</span>" +
          (it.y ? '<span class="pal-y">' + echapper(it.y) + "</span>" : "") + "</li>";
      });
    });
    liste.innerHTML = html || '<li class="pal-vide" role="presentation">' + echapper(palette.dataset.vide) + "</li>";
    activer(0);
  }

  function echapper(s) {
    return String(s || "").replace(/[&<>"']/g, function (c) {
      return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c];
    });
  }

  function activer(n) {
    var entree = palette.querySelector("input");
    if (!options.length) { entree.removeAttribute("aria-activedescendant"); return; }
    actif = (n + options.length) % options.length;
    palette.querySelectorAll(".pal-o").forEach(function (o) {
      var on = Number(o.dataset.n) === actif;
      o.setAttribute("aria-selected", on ? "true" : "false");
      if (on) o.scrollIntoView({block: "nearest"});
    });
    entree.setAttribute("aria-activedescendant", "pal-o-" + actif);
  }

  function allerA(it) {
    if (!it) return;
    if (it.u === "#theme") {
      fermerDialogue(palette);
      var b = document.querySelector("[data-bascule=theme]");
      if (b) b.click();
      return;
    }
    location.href = it.u;
  }

  function ouvrirPalette() {
    if (!palette || palette.open) return;
    var entree = palette.querySelector("input");
    entree.value = "";
    palette.showModal();
    entree.focus();
    if (donnees) { rendrePalette(); return; }
    fetch("/api/palette", {credentials: "same-origin"})
      .then(function (r) { return r.json(); })
      .then(function (d) { donnees = d; rendrePalette(); })
      .catch(function () { fermerDialogue(palette); location.href = "/chercher"; });
  }

  if (palette) {
    var entreeP = palette.querySelector("input");
    entreeP.addEventListener("input", function () { if (donnees) rendrePalette(); });
    entreeP.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { e.preventDefault(); activer(actif + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); activer(actif - 1); }
      else if (e.key === "Enter") { e.preventDefault(); allerA(options[actif]); }
    });
    palette.addEventListener("click", function (e) {
      var o = e.target.closest(".pal-o");
      if (o) allerA(options[Number(o.dataset.n)]);
    });
    palette.addEventListener("pointermove", function (e) {
      var o = e.target.closest(".pal-o");
      if (o && Number(o.dataset.n) !== actif) activer(Number(o.dataset.n));
    });
  }
  document.addEventListener("click", function (e) {
    if (e.target.closest("[data-palette]")) ouvrirPalette();
  });

  // ── Fiche : documentation longue repliée ; formulaire : compteur de caractères ──
  document.querySelectorAll("[data-repli]").forEach(function (panel) {
    var corps = panel.querySelector(".corps");
    var bouton = panel.querySelector(".doc-plus");
    if (!corps || !bouton || corps.scrollHeight < 640) return;
    panel.classList.add("replie");
    bouton.hidden = false;
    bouton.addEventListener("click", function () {
      var ouvert = !panel.classList.toggle("replie");
      bouton.setAttribute("aria-expanded", String(ouvert));
      bouton.querySelector("span").textContent = ouvert ? bouton.dataset.moins : bouton.dataset.plus;
      if (!ouvert) panel.scrollIntoView({ block: "start", behavior: reduit.matches ? "auto" : "smooth" });
    });
  });
  document.querySelectorAll("[data-compteur]").forEach(function (zone) {
    var sortie = zone.parentNode.querySelector("[data-compteur-sortie]");
    var max = Number(zone.getAttribute("maxlength"));
    if (!sortie || !max) return;
    function maj() { sortie.textContent = zone.value.length + " / " + max; }
    zone.addEventListener("input", maj);
    maj();
  });

  // ── Formulaire de rangement ──
  var formRanger = document.querySelector("form.ranger");
  if (formRanger) {
    // Points de « Ce que ça fait » : compteur et limite avant l'envoi.
    formRanger.querySelectorAll("[data-lignes-max]").forEach(function (zone) {
      var max = Number(zone.dataset.lignesMax);
      var sortie = zone.parentNode.querySelector("[data-lignes-sortie]");
      function maj() {
        var n = zone.value.split("\n").filter(function (l) { return l.trim(); }).length;
        if (sortie) { sortie.textContent = n + " / " + max; sortie.classList.toggle("trop", n > max); }
        zone.setCustomValidity(n > max ? zone.dataset.lignesMsg : "");
        zone.setAttribute("aria-invalid", n > max ? "true" : "false");
      }
      zone.addEventListener("input", maj);
      maj();
    });

    // « Le meilleur pour … » nomme la première situation cochée.
    var meilleur = formRanger.querySelector("[data-meilleur-sit]");
    var majMeilleur = function () {
      if (!meilleur) return;
      var premiere = formRanger.querySelector('input[name="situations"]:checked');
      meilleur.textContent = premiere ? premiere.dataset.titre : meilleur.dataset.vide;
    };
    formRanger.addEventListener("change", function (e) {
      if (e.target.name === "situations") majMeilleur();
    });

    // Nom modifié : on revérifie les doublons sans recharger la page.
    var champNom = formRanger.querySelector("[data-doublon-nom]");
    var zoneDoublons = formRanger.querySelector("[data-doublons]");
    var idExistant = formRanger.querySelector('input[name="id_existant"]');
    var champUrl = formRanger.querySelector("[data-doublon-url]");
    var apercuNom = formRanger.querySelector("[data-apercu-nom]");
    if (champNom && zoneDoublons) {
      var minuteurDoublon = null;
      var requeteDoublon = null;
      champNom.addEventListener("input", function () {
        if (apercuNom) apercuNom.textContent = champNom.value.trim() || "—";
        clearTimeout(minuteurDoublon);
        minuteurDoublon = setTimeout(function () {
          if (requeteDoublon) requeteDoublon.abort();
          requeteDoublon = new AbortController();
          var params = new URLSearchParams({nom: champNom.value, url: champUrl ? champUrl.value : "", id: idExistant ? idExistant.value : ""});
          fetch(formRanger.dataset.doublonsUrl + "?" + params, {signal: requeteDoublon.signal})
            .then(function (r) { return r.text(); })
            .then(function (html) { zoneDoublons.innerHTML = html; })
            .catch(function () {});
        }, 350);
      });
    }

    // Documentation : onglets Écrire / Aperçu (rendu par le serveur, sans HTML brut).
    formRanger.querySelectorAll("[data-apercu]").forEach(function (bloc) {
      var zone = bloc.querySelector("textarea");
      var panneau = bloc.querySelector("[data-panneau-ecrire]") || zone;
      var rendu = bloc.querySelector(".apercu-md");
      bloc.querySelectorAll("[data-onglet]").forEach(function (onglet) {
        onglet.addEventListener("click", function () {
          var voir = onglet.dataset.onglet === "apercu";
          bloc.querySelectorAll("[data-onglet]").forEach(function (o) { o.setAttribute("aria-selected", String(o === onglet)); });
          panneau.hidden = voir;
          rendu.hidden = !voir;
          if (!voir) { zone.focus(); return; }
          if (!zone.value.trim()) { rendu.innerHTML = "<p class=\"muted\">" + bloc.dataset.apercuVide + "</p>"; return; }
          rendu.setAttribute("aria-busy", "true");
          var corps = new FormData();
          corps.append("corps", zone.value);
          fetch(bloc.dataset.apercuUrl, {method: "POST", body: corps})
            .then(function (r) { return r.text(); })
            .then(function (html) { rendu.innerHTML = html; })
            .catch(function () {})
            .finally(function () { rendu.setAttribute("aria-busy", "false"); });
        });
      });
    });

    // Changements non enregistrés : on prévient avant de quitter la page.
    var modifie = false;
    var envoi = false;
    formRanger.addEventListener("input", function () { modifie = true; });
    formRanger.addEventListener("submit", function (e) {
      var invalide = formRanger.querySelector("[data-lignes-max]:invalid");
      if (invalide && !(e.submitter && e.submitter.name === "fusionner")) {
        e.preventDefault();
        e.stopImmediatePropagation();
        var details = invalide.closest("details");
        if (details) details.open = true;
        invalide.focus();
        invalide.reportValidity();
        return;
      }
      envoi = true;
    }, true);
    window.addEventListener("beforeunload", function (e) {
      if (modifie && !envoi) { e.preventDefault(); e.returnValue = formRanger.dataset.garde; }
    });

    // Erreurs du serveur : on amène le regard sur le résumé.
    var resume = formRanger.querySelector("[data-erreurs]");
    if (resume) resume.focus({preventScroll: false});
  }

  // ── Ajouter : aperçu « squelette » pendant l'analyse du lien ──
  var formAjout = document.querySelector("form.add");
  if (formAjout) {
    formAjout.addEventListener("submit", function () {
      if (formAjout.querySelector(".squelette")) return;
      var sq = document.createElement("div");
      sq.className = "squelette";
      sq.setAttribute("aria-hidden", "true");
      sq.innerHTML = '<span class="sq-tile"></span><span class="sq-txt"><span class="sq-l l1"></span><span class="sq-l l2"></span><span class="sq-l l3"></span></span>';
      formAjout.appendChild(sq);
      annoncer(formAjout.dataset.analyse || formAjout.dataset.busy || "");
    });
  }

  // ── Hors ligne : réessayer ; application installable ──
  document.addEventListener("click", function (e) {
    if (e.target.closest("[data-recharger]")) { e.preventDefault(); location.reload(); }
  });
  if ("serviceWorker" in navigator && window.isSecureContext) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/sw.js").catch(function () {});
    });
  }
})();
