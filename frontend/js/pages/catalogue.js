$(function () {
  var terme = (BiblioUI.getParam("q") || "").trim();
  var categorieId = BiblioUI.getParam("categorie") || "";
  var page = parseInt(BiblioUI.getParam("page") || "1", 10) || 1;

  $("#q").val(terme);

  function buildHref(p) {
    var sp = new URLSearchParams();
    if (terme) sp.set("q", terme);
    if (categorieId) sp.set("categorie", categorieId);
    if (p > 1) sp.set("page", String(p));
    var qs = sp.toString();
    return qs ? "index.html?" + qs : "index.html";
  }

  BiblioUI.initPage({ title: "Catalogue" }).then(function () {
    var query = new URLSearchParams();
    if (terme) query.set("q", terme);
    if (categorieId) query.set("categorie", categorieId);
    if (page > 1) query.set("page", String(page));

    $.when(
      BiblioApi.get("/api/categories"),
      BiblioApi.get("/api/catalogue?" + query.toString())
    ).then(
      function (catData, listData) {
        var $cat = $("#categorie");
        $.each(catData.categories, function (_, c) {
          var $opt = $("<option>").val(c.id).text(c.nom);
          if (String(c.id) === String(categorieId)) $opt.prop("selected", true);
          $cat.append($opt);
        });

        if (!listData.items.length) {
          $("#catalogue-results").html(
            '<div class="alert alert-info">Aucun livre ne correspond à votre recherche.</div>'
          );
          return;
        }

        var rows = $.map(listData.items, function (l) {
          var badge = l.disponible
            ? '<span class="badge text-bg-success">' + l.exemplaires_disponibles + " / " + l.exemplaires_total + "</span>"
            : '<span class="badge text-bg-danger">0 / ' + l.exemplaires_total + "</span>";
          return (
            "<tr>" +
            "<td>" + BiblioUI.escapeHtml(l.titre) + "</td>" +
            "<td>" + BiblioUI.escapeHtml(l.auteur) + "</td>" +
            "<td>" + BiblioUI.escapeHtml(l.categorie_nom || "—") + "</td>" +
            "<td>" + badge + "</td>" +
            '<td><a class="btn btn-sm btn-outline-primary" href="livre.html?id=' + l.id + '">Détails</a></td>' +
            "</tr>"
          );
        }).join("");

        $("#catalogue-results").html(
          '<div class="table-responsive"><table class="table table-striped bg-white align-middle">' +
            "<thead><tr><th>Titre</th><th>Auteur</th><th>Catégorie</th><th>Disponibles</th><th></th></tr></thead>" +
            "<tbody>" + rows + "</tbody>" +
            "</table></div>" +
            BiblioUI.renderPagination(listData, buildHref)
        );
      },
      function (err) {
        $("#catalogue-results").empty();
        BiblioUI.showAlert(err.message);
      }
    );
  });

  $("#search-form").on("submit", function (e) {
    e.preventDefault();
    var sp = new URLSearchParams();
    var qVal = ($("#q").val() || "").trim();
    var cVal = $("#categorie").val() || "";
    if (qVal) sp.set("q", qVal);
    if (cVal) sp.set("categorie", cVal);
    var qs = sp.toString();
    window.location.href = qs ? "index.html?" + qs : "index.html";
  });
});
