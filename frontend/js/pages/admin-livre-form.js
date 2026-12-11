$(function () {
  var id = BiblioUI.getParam("id");
  var isEdit = Boolean(id);
  var title = isEdit ? "Modifier un livre" : "Ajouter un livre";

  if (isEdit) {
    $("#form-title").text("Modifier le livre");
  }

  BiblioUI.initPage({ title: title, roles: ["BIBLIOTHECAIRE"] }).then(function () {
    var catReq = BiblioApi.get("/api/categories");
    var livreReq = isEdit ? BiblioApi.get("/api/livres/" + encodeURIComponent(id)) : $.Deferred().resolve(null).promise();

    $.when(catReq, livreReq).then(
      function (catData, livreData) {
        var livre = livreData ? livreData.livre : {};
        var $cat = $("#categorie_id");
        $.each(catData.categories, function (_, c) {
          var $opt = $("<option>").val(c.id).text(c.nom);
          if (Number(livre.categorie_id || 0) === c.id) $opt.prop("selected", true);
          $cat.append($opt);
        });

        if (isEdit) {
          $("#titre").val(livre.titre || "");
          $("#auteur").val(livre.auteur || "");
          $("#isbn").val(livre.isbn || "");
          $("#annee_publication").val(livre.annee_publication !== null ? livre.annee_publication : "");
          $("#exemplaires_total").val(livre.exemplaires_total !== null ? livre.exemplaires_total : 1);
          $("#resume").val(livre.resume || "");
        }
      },
      function (err) {
        BiblioUI.showAlert(err.message);
      }
    );

    $("#livre-form").on("submit", function (e) {
      e.preventDefault();
      var $form = $(this);
      var payload = {
        titre: $("#titre").val(),
        auteur: $("#auteur").val(),
        isbn: $("#isbn").val(),
        categorie_id: $("#categorie_id").val(),
        annee_publication: $("#annee_publication").val(),
        exemplaires_total: $("#exemplaires_total").val(),
        resume: $("#resume").val(),
      };

      var req = isEdit
        ? BiblioApi.put("/api/admin/livres/" + encodeURIComponent(id), payload)
        : BiblioApi.post("/api/admin/livres", payload);

      req.then(
        function (res) {
          BiblioUI.addFlash(res.message, "success");
          window.location.href = "admin-livres.html";
        },
        function (err) {
          BiblioUI.applyFormErrors($form, err.errors);
          if (!$.isEmptyObject(err.errors)) return;
          BiblioUI.showAlert(err.message);
        }
      );
    });
  });
});
