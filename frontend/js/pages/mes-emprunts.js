$(function () {
  function charger(user) {
    BiblioApi.get("/api/mes-emprunts").then(
      function (data) {
        var alerte = data.nb_retards
          ? '<div class="alert alert-danger">⚠ Vous avez ' +
            data.nb_retards +
            " emprunt(s) en retard. Merci de rapporter le(s) livre(s) à la bibliothèque.</div>"
          : "";

        var enCoursHtml = data.en_cours.length
          ? '<div class="table-responsive"><table class="table bg-white align-middle">' +
            "<thead><tr><th>Titre</th><th>Emprunté le</th><th>Retour prévu</th><th>État</th><th></th></tr></thead><tbody>" +
            $.map(data.en_cours, function (e) {
              var etat = e.en_retard
                ? '<span class="badge text-bg-danger">EN RETARD</span>'
                : '<span class="badge text-bg-success">OK</span>';
              if (e.prolonge) etat += ' <span class="badge text-bg-secondary">Prolongé</span>';
              var btn =
                !e.prolonge && !e.en_retard
                  ? '<button class="btn btn-sm btn-outline-primary btn-prolonger" data-id="' +
                    e.id +
                    '" type="button">Prolonger</button>'
                  : "";
              return (
                "<tr>" +
                "<td>" + BiblioUI.escapeHtml(e.livre_titre) + "</td>" +
                "<td>" + BiblioUI.formatDateFr(e.date_emprunt) + "</td>" +
                "<td>" + BiblioUI.formatDateFr(e.date_retour_prevue) + "</td>" +
                "<td>" + etat + "</td>" +
                "<td>" + btn + "</td>" +
                "</tr>"
              );
            }).join("") +
            "</tbody></table></div>"
          : '<p class="text-muted">Aucun emprunt en cours.</p>';

        var histHtml = data.historique.length
          ? '<div class="table-responsive"><table class="table table-sm bg-white">' +
            "<thead><tr><th>Titre</th><th>Emprunté le</th><th>Rendu le</th></tr></thead><tbody>" +
            $.map(data.historique, function (e) {
              return (
                "<tr>" +
                "<td>" + BiblioUI.escapeHtml(e.livre_titre) + "</td>" +
                "<td>" + BiblioUI.formatDateFr(e.date_emprunt) + "</td>" +
                "<td>" + BiblioUI.formatDateFr(e.date_retour_effective) + "</td>" +
                "</tr>"
              );
            }).join("") +
            "</tbody></table></div>"
          : '<p class="text-muted">Aucun emprunt terminé.</p>';

        $("#mes-emprunts-content").html(
          '<h1 class="h3 mb-3">Bonjour, ' + BiblioUI.escapeHtml(user.prenom) + "</h1>" +
            alerte +
            '<h2 class="h5">Emprunts en cours (' + data.en_cours.length + " / " + data.max_loans + ")</h2>" +
            enCoursHtml +
            '<h2 class="h5 mt-4">Historique</h2>' +
            histHtml
        );
      },
      function (err) {
        $("#mes-emprunts-content").empty();
        BiblioUI.showAlert(err.message);
      }
    );
  }

  BiblioUI.initPage({ title: "Mes emprunts", roles: ["ADHERENT"] }).then(function (user) {
    charger(user);

    $("#mes-emprunts-content").on("click", ".btn-prolonger", function () {
      var id = $(this).data("id");
      BiblioApi.post("/api/emprunts/" + id + "/prolonger").then(
        function (res) {
          BiblioUI.showAlert(res.message, "success");
          charger(user);
        },
        function (err) {
          BiblioUI.showAlert(err.message);
        }
      );
    });
  });
});
