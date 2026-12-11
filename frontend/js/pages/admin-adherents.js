$(function () {
  function charger() {
    BiblioApi.get("/api/admin/adherents").then(
      function (data) {
        var adherents = data.adherents;
        var rows = adherents.length
          ? $.map(adherents, function (u) {
              var etat = u.actif
                ? '<span class="badge text-bg-success">Actif</span>'
                : '<span class="badge text-bg-secondary">Désactivé</span>';
              var btnClass = u.actif ? "btn-outline-warning" : "btn-outline-success";
              var btnText = u.actif ? "Désactiver" : "Activer";
              return (
                "<tr>" +
                "<td>" + BiblioUI.escapeHtml(u.nom_complet) + "</td>" +
                "<td>" + BiblioUI.escapeHtml(u.email) + "</td>" +
                "<td>" + BiblioUI.formatDateFr(u.date_inscription) + "</td>" +
                "<td>" + etat + "</td>" +
                '<td class="text-end"><button class="btn btn-sm ' +
                btnClass +
                ' btn-basculer" data-id="' +
                u.id +
                '" type="button">' +
                btnText +
                "</button></td></tr>"
              );
            }).join("")
          : '<tr><td colspan="5" class="text-center text-muted">Aucun adhérent.</td></tr>';

        $("#adherents-content").html(
          '<h1 class="h3 mb-3">Adhérents (' + adherents.length + ")</h1>" +
            '<div class="table-responsive"><table class="table table-striped bg-white align-middle">' +
            "<thead><tr><th>Nom</th><th>E-mail</th><th>Inscrit le</th><th>État</th><th></th></tr></thead>" +
            "<tbody>" + rows + "</tbody>" +
            "</table></div>"
        );
      },
      function (err) {
        $("#adherents-content").empty();
        BiblioUI.showAlert(err.message);
      }
    );
  }

  BiblioUI.initPage({ title: "Adhérents", roles: ["BIBLIOTHECAIRE"] }).then(function () {
    charger();

    $("#adherents-content").on("click", ".btn-basculer", function () {
      var id = $(this).data("id");
      BiblioApi.post("/api/admin/adherents/" + id + "/basculer").then(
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
