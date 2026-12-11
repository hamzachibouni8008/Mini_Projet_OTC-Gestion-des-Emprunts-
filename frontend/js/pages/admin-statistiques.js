$(function () {
  BiblioUI.initPage({ title: "Statistiques", roles: ["BIBLIOTHECAIRE"] }).then(function () {
    BiblioApi.get("/api/admin/statistiques").then(
      function (data) {
        var s = data.stats;
        var items = [
          ["Livres au catalogue", s.nb_livres],
          ["Adhérents", s.nb_adherents],
          ["Emprunts en cours", s.nb_en_cours],
          ["Emprunts en retard", s.nb_retards],
        ];
        var cards = $.map(items, function (item) {
          return (
            '<div class="col-6 col-lg-3"><div class="card text-center"><div class="card-body">' +
            '<div class="display-6">' + item[1] + "</div>" +
            '<div class="text-muted">' + item[0] + "</div>" +
            "</div></div></div>"
          );
        }).join("");

        var topHtml = data.top.length
          ? '<table class="table bg-white"><thead><tr><th>Titre</th><th>Auteur</th><th>Emprunts</th></tr></thead><tbody>' +
            $.map(data.top, function (t) {
              return (
                "<tr><td>" + BiblioUI.escapeHtml(t.titre) + "</td>" +
                "<td>" + BiblioUI.escapeHtml(t.auteur) + "</td>" +
                "<td>" + t.nb + "</td></tr>"
              );
            }).join("") +
            "</tbody></table>"
          : '<p class="text-muted">Aucun emprunt enregistré.</p>';

        $("#stats-content").html(
          '<h1 class="h3 mb-3">Statistiques</h1>' +
            '<div class="row g-3 mb-4">' + cards + "</div>" +
            '<h2 class="h5">Livres les plus empruntés</h2>' +
            topHtml
        );
      },
      function (err) {
        $("#stats-content").empty();
        BiblioUI.showAlert(err.message);
      }
    );
  });
});
