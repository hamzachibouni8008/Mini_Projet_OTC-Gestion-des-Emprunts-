$(function () {
  BiblioUI.initPage({ title: "Nouvel emprunt", roles: ["BIBLIOTHECAIRE"] }).then(function () {
    BiblioApi.get("/api/emprunts/nouveau-options").then(
      function (data) {
        var $adh = $("#utilisateur_id").empty();
        $.each(data.adherents, function (_, u) {
          $adh.append(
            $("<option>").val(u.id).text(u.nom + " " + u.prenom + " (" + u.email + ")")
          );
        });

        var $livres = $("#livre_id").empty();
        $.each(data.livres, function (_, l) {
          $livres.append(
            $("<option>")
              .val(l.id)
              .text(l.titre + " - " + l.auteur + " (" + l.exemplaires_disponibles + " disponible(s))")
          );
        });

        $("#regles-info").text(
          "Durée : " + data.loan_days + " jours ; maximum " + data.max_loans + " emprunts en cours par adhérent."
        );
      },
      function (err) {
        BiblioUI.showAlert(err.message);
      }
    );

    $("#emprunt-form").on("submit", function (e) {
      e.preventDefault();
      BiblioApi.post("/api/emprunts", {
        utilisateur_id: Number($("#utilisateur_id").val()),
        livre_id: Number($("#livre_id").val()),
      }).then(
        function (res) {
          BiblioUI.addFlash(res.message, "success");
          window.location.href = "emprunts.html";
        },
        function (err) {
          BiblioUI.showAlert(err.message);
        }
      );
    });
  });
});
