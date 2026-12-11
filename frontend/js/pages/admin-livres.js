$(function () {
  var terme = (BiblioUI.getParam("q") || "").trim();
  var page = parseInt(BiblioUI.getParam("page") || "1", 10) || 1;
  $("#q").val(terme);

  function buildHref(p) {
    var sp = new URLSearchParams();
    if (terme) sp.set("q", terme);
    if (p > 1) sp.set("page", String(p));
    var qs = sp.toString();
    return qs ? "admin-livres.html?" + qs : "admin-livres.html";
  }

  function charger() {
    var sp = new URLSearchParams();
    if (terme) sp.set("q", terme);
    if (page > 1) sp.set("page", String(page));

    BiblioApi.get("/api/admin/livres?" + sp.toString()).then(
      function (data) {
        var rows = data.items.length
          ? $.map(data.items, function (l) {
              return (
                "<tr>" +
                "<td>" + BiblioUI.escapeHtml(l.titre) + "</td>" +
                "<td>" + BiblioUI.escapeHtml(l.auteur) + "</td>" +
                "<td>" + BiblioUI.escapeHtml(l.categorie_nom || "—") + "</td>" +
                "<td>" + l.exemplaires_disponibles + " / " + l.exemplaires_total + "</td>" +
                '<td class="text-end">' +
                '<a class="btn btn-sm btn-outline-primary me-1" href="admin-livre-form.html?id=' +
                l.id +
                '">Modifier</a>' +
                '<button class="btn btn-sm btn-outline-danger btn-supprimer-livre" data-id="' +
                l.id +
                '" type="button">Supprimer</button>' +
                "</td></tr>"
              );
            }).join("")
          : '<tr><td colspan="5" class="text-center text-muted">Aucun livre.</td></tr>';

        $("#admin-livres-content").html(
          '<div class="table-responsive"><table class="table table-striped bg-white align-middle">' +
            "<thead><tr><th>Titre</th><th>Auteur</th><th>Catégorie</th><th>Dispo / Total</th><th></th></tr></thead>" +
            "<tbody>" + rows + "</tbody>" +
            "</table></div>" +
            BiblioUI.renderPagination(data, buildHref)
        );
      },
      function (err) {
        $("#admin-livres-content").empty();
        BiblioUI.showAlert(err.message);
      }
    );
  }

  BiblioUI.initPage({ title: "Gestion des livres", roles: ["BIBLIOTHECAIRE"] }).then(function () {
    charger();

    $("#admin-search-form").on("submit", function (e) {
      e.preventDefault();
      var qVal = ($("#q").val() || "").trim();
      window.location.href = qVal
        ? "admin-livres.html?q=" + encodeURIComponent(qVal)
        : "admin-livres.html";
    });

    $("#admin-livres-content").on("click", ".btn-supprimer-livre", function () {
      if (!window.confirm("Supprimer ce livre ?")) return;
      var id = $(this).data("id");
      BiblioApi.del("/api/admin/livres/" + id).then(
        function (res) {
          BiblioUI.showAlert(res.message, "success");
          charger();
        },
        function (err) {
          BiblioUI.showAlert(err.message);
        }
      );
    });
  });
});
