$(function () {
  var isRetards = BiblioUI.getParam("mode") === "retards";
  var titre = isRetards ? "Emprunts en retard" : "Emprunts en cours";
  var endpoint = isRetards ? "/api/emprunts/retards" : "/api/emprunts";

  function charger() {
    BiblioApi.get(endpoint).then(
      function (data) {
        var emprunts = data.emprunts;
        var body = emprunts.length
          ? '<div class="table-responsive"><table class="table table-striped bg-white align-middle">' +
            "<thead><tr><th>Adhérent</th><th>Livre</th><th>Emprunté le</th><th>Retour prévu</th><th>État</th><th></th></tr></thead><tbody>" +
            $.map(emprunts, function (e) {
              var badge = e.en_retard
                ? '<span class="badge text-bg-danger">EN RETARD</span>'
                : '<span class="badge text-bg-success">OK</span>';
              return (
                "<tr>" +
                "<td>" + BiblioUI.escapeHtml(e.utilisateur_nom) + "</td>" +
                "<td>" + BiblioUI.escapeHtml(e.livre_titre) + "</td>" +
                "<td>" + BiblioUI.formatDateFr(e.date_emprunt) + "</td>" +
                "<td>" + BiblioUI.formatDateFr(e.date_retour_prevue) + "</td>" +
                "<td>" + badge + "</td>" +
                '<td><button class="btn btn-sm btn-outline-success btn-retour" data-id="' +
                e.id +
                '" type="button">Enregistrer le retour</button></td>' +
                "</tr>"
              );
            }).join("") +
            "</tbody></table></div>"
          : '<div class="alert alert-info">Aucun emprunt à afficher.</div>';

        $("#emprunts-content").html(
          '<div class="d-flex justify-content-between align-items-center mb-3">' +
            '<h1 class="h3 mb-0">' + BiblioUI.escapeHtml(titre) + " (" + emprunts.length + ")</h1>" +
            '<a class="btn btn-primary" href="nouvel-emprunt.html">Nouvel emprunt</a>' +
            "</div>" +
            body
        );
      },
      function (err) {
        $("#emprunts-content").empty();
        BiblioUI.showAlert(err.message);
      }
    );
  }

  BiblioUI.initPage({ title: titre, roles: ["BIBLIOTHECAIRE"] }).then(function () {
    charger();

    $("#emprunts-content").on("click", ".btn-retour", function () {
      var id = $(this).data("id");
      BiblioApi.post("/api/emprunts/" + id + "/retour").then(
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
