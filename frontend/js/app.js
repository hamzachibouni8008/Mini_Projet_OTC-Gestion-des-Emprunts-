(function (global, $) {
  var FLASH_KEY = "biblio_flash";

  function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatDateFr(isoDate) {
    if (!isoDate) return "—";
    var parts = isoDate.split("-");
    if (parts.length !== 3) return isoDate;
    return parts[2] + "/" + parts[1] + "/" + parts[0];
  }

  function addFlash(message, category) {
    var list = [];
    try {
      list = JSON.parse(sessionStorage.getItem(FLASH_KEY) || "[]");
    } catch (e) {
      list = [];
    }
    list.push({ message: message, category: category || "info" });
    sessionStorage.setItem(FLASH_KEY, JSON.stringify(list));
  }

  function consumeFlashes() {
    var list = [];
    try {
      list = JSON.parse(sessionStorage.getItem(FLASH_KEY) || "[]");
    } catch (e) {
      list = [];
    }
    sessionStorage.removeItem(FLASH_KEY);
    return list;
  }

  function showAlert(message, category) {
    var $zone = $("#flash-zone");
    if (!$zone.length) return;
    var $alert = $(
      '<div class="alert alert-' +
        escapeHtml(category || "danger") +
        ' alert-dismissible fade show" role="alert">' +
        escapeHtml(message) +
        '<button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Fermer"></button>' +
        "</div>"
    );
    $zone.prepend($alert);
  }

  function applyFormErrors($form, errors) {
    $form.find(".is-invalid").removeClass("is-invalid");
    $form.find(".invalid-feedback").text("");
    $.each(errors || {}, function (field, msg) {
      var $input = $form.find('[name="' + field + '"]');
      if ($input.length) {
        $input.addClass("is-invalid");
        $input.parent().find(".invalid-feedback").text(msg);
      }
    });
  }

  function getParam(name) {
    return new URLSearchParams(window.location.search).get(name);
  }

  function renderNavbar() {
    var user = global.BiblioAuth.getUser();
    var roleLinks = "";
    if (user && user.role === "ADHERENT") {
      roleLinks = '<li class="nav-item"><a class="nav-link" href="mes-emprunts.html">Mes emprunts</a></li>';
    } else if (user && user.role === "BIBLIOTHECAIRE") {
      roleLinks =
        '<li class="nav-item"><a class="nav-link" href="admin-livres.html">Livres</a></li>' +
        '<li class="nav-item"><a class="nav-link" href="admin-categories.html">Catégories</a></li>' +
        '<li class="nav-item"><a class="nav-link" href="admin-adherents.html">Adhérents</a></li>' +
        '<li class="nav-item"><a class="nav-link" href="emprunts.html">Emprunts</a></li>' +
        '<li class="nav-item"><a class="nav-link" href="emprunts.html?mode=retards">Retards</a></li>' +
        '<li class="nav-item"><a class="nav-link" href="admin-statistiques.html">Statistiques</a></li>';
    }

    var authLinks = user
      ? '<li class="nav-item"><a class="nav-link" href="mot-de-passe.html">' +
        escapeHtml(user.nom_complet) +
        "</a></li>" +
        '<li class="nav-item ms-lg-2"><button id="btn-deconnexion" class="btn btn-sm btn-outline-light" type="button">Déconnexion</button></li>'
      : '<li class="nav-item"><a class="nav-link" href="connexion.html">Connexion</a></li>' +
        '<li class="nav-item"><a class="nav-link" href="inscription.html">Inscription</a></li>';

    $("#navbar-container").html(
      '<nav class="navbar navbar-expand-lg navbar-dark bg-primary mb-4">' +
        '<div class="container">' +
        '<a class="navbar-brand" href="index.html">📚 Bibliothèque</a>' +
        '<button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#menu" aria-controls="menu" aria-expanded="false" aria-label="Menu">' +
        '<span class="navbar-toggler-icon"></span></button>' +
        '<div class="collapse navbar-collapse" id="menu">' +
        '<ul class="navbar-nav me-auto">' +
        '<li class="nav-item"><a class="nav-link" href="index.html">Catalogue</a></li>' +
        roleLinks +
        "</ul>" +
        '<ul class="navbar-nav align-items-lg-center">' +
        authLinks +
        "</ul>" +
        "</div></div></nav>"
    );

    $("#btn-deconnexion").on("click", function () {
      global.BiblioApi.post("/api/auth/deconnexion").always(function () {
        global.BiblioAuth.clearSession();
        addFlash("Vous êtes déconnecté.", "info");
        window.location.href = "index.html";
      });
    });
  }

  function renderPagination(pagination, buildHref) {
    if (!pagination || pagination.pages <= 1) return "";
    return (
      '<nav aria-label="Pagination" class="mt-3"><ul class="pagination justify-content-center">' +
      '<li class="page-item ' +
      (pagination.has_prev ? "" : "disabled") +
      '"><a class="page-link" href="' +
      (pagination.has_prev ? escapeHtml(buildHref(pagination.page - 1)) : "#") +
      '">Précédent</a></li>' +
      '<li class="page-item disabled"><span class="page-link">Page ' +
      pagination.page +
      " / " +
      pagination.pages +
      "</span></li>" +
      '<li class="page-item ' +
      (pagination.has_next ? "" : "disabled") +
      '"><a class="page-link" href="' +
      (pagination.has_next ? escapeHtml(buildHref(pagination.page + 1)) : "#") +
      '">Suivant</a></li>' +
      "</ul></nav>"
    );
  }

  function initPage(options) {
    var opts = options || {};
    var pageTitle = opts.title ? opts.title + " — " + global.AppConfig.appName : global.AppConfig.appName;
    document.title = pageTitle;

    function proceed() {
      var user = global.BiblioAuth.getUser();
      if (opts.roles && (!user || opts.roles.indexOf(user.role) === -1)) {
        if (!user) {
          addFlash("Veuillez vous connecter pour accéder à cette page.", "warning");
          var next = encodeURIComponent(window.location.pathname.split("/").pop() + window.location.search);
          window.location.href = "connexion.html?next=" + next;
          return $.Deferred().reject().promise();
        }
        renderNavbar();
        $("#flash-zone").empty();
        $("main").html(
          '<div class="alert alert-danger">Accès refusé : vous n\'avez pas les droits pour cette page.</div>' +
            '<a class="btn btn-outline-primary" href="index.html">Retour au catalogue</a>'
        );
        return $.Deferred().reject().promise();
      }

      renderNavbar();
      $.each(consumeFlashes(), function (_, f) {
        showAlert(f.message, f.category);
      });
      return $.Deferred().resolve(user).promise();
    }

    var token = global.BiblioAuth.getToken();
    if (token) {
      return global.BiblioApi.get("/api/auth/moi")
        .then(function (data) {
          global.BiblioAuth.setSession(token, data.utilisateur);
          return proceed();
        })
        .catch(function () {
          global.BiblioAuth.clearSession();
          return proceed();
        });
    }
    return proceed();
  }

  global.BiblioUI = {
    escapeHtml: escapeHtml,
    formatDateFr: formatDateFr,
    addFlash: addFlash,
    showAlert: showAlert,
    applyFormErrors: applyFormErrors,
    getParam: getParam,
    renderPagination: renderPagination,
    initPage: initPage,
  };
})(window, jQuery);
