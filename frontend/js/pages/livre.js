$(function () {
  var id = BiblioUI.getParam("id");

  BiblioUI.initPage({ title: "Fiche livre" }).then(function () {
    if (!id) {
      $("#livre-detail").empty();
      BiblioUI.showAlert("Livre introuvable.");
      return;
    }

    BiblioApi.get("/api/livres/" + encodeURIComponent(id)).then(
      function (data) {
        var l = data.livre;
        document.title = l.titre + " — " + AppConfig.appName;
        var dispo = l.disponible
          ? '<span class="badge text-bg-success">' +
            l.exemplaires_disponibles +
            " exemplaire(s) disponible(s) sur " +
            l.exemplaires_total +
            "</span>"
          : '<span class="badge text-bg-danger">Indisponible (0 / ' + l.exemplaires_total + ")</span>";

        $("#livre-detail").html(
          '<div class="card"><div class="card-body">' +
            '<h1 class="h3">' + BiblioUI.escapeHtml(l.titre) + "</h1>" +
            '<p class="text-muted mb-2">' +
            BiblioUI.escapeHtml(l.auteur) +
            (l.annee_publication ? " — " + l.annee_publication : "") +
            "</p>" +
            '<p><span class="badge text-bg-secondary">' +
            BiblioUI.escapeHtml(l.categorie_nom || "Sans catégorie") +
            "</span> " +
            dispo +
            "</p>" +
            (l.isbn ? '<p class="small text-muted">Référence : ' + BiblioUI.escapeHtml(l.isbn) + "</p>" : "") +
            "<p>" + BiblioUI.escapeHtml(l.resume || "Pas de résumé.") + "</p>" +
            '<p class="small text-muted mb-0">Pour emprunter ce livre, présentez-vous à l\'accueil de la bibliothèque.</p>' +
            "</div></div>"
        );
      },
      function (err) {
        $("#livre-detail").empty();
        BiblioUI.showAlert(err.message);
      }
    );
  });
});
