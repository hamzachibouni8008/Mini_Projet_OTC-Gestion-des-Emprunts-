$(function () {
  function charger() {
    BiblioApi.get("/api/admin/categories").then(
      function (data) {
        var rows = data.categories.length
          ? $.map(data.categories, function (c) {
              return (
                "<tr>" +
                "<td>" + BiblioUI.escapeHtml(c.nom) + "</td>" +
                "<td>" + c.nb_livres + "</td>" +
                '<td class="text-end"><button class="btn btn-sm btn-outline-danger btn-supprimer-cat" data-id="' +
                c.id +
                '" type="button">Supprimer</button></td>' +
                "</tr>"
              );
            }).join("")
          : '<tr><td colspan="3" class="text-muted text-center">Aucune catégorie.</td></tr>';
        $("#categories-tbody").html(rows);
      },
      function (err) {
        $("#categories-tbody").empty();
        BiblioUI.showAlert(err.message);
      }
    );
  }

  BiblioUI.initPage({ title: "Catégories", roles: ["BIBLIOTHECAIRE"] }).then(function () {
    charger();

    $("#cat-form").on("submit", function (e) {
      e.preventDefault();
      var $form = $(this);
      BiblioApi.post("/api/admin/categories", { nom: $("#nom").val() }).then(
        function (res) {
          $("#nom").val("").removeClass("is-invalid");
          BiblioUI.showAlert(res.message, "success");
          charger();
        },
        function (err) {
          BiblioUI.applyFormErrors($form, err.errors);
          if (!$.isEmptyObject(err.errors)) return;
          BiblioUI.showAlert(err.message);
        }
      );
    });

    $("#categories-tbody").on("click", ".btn-supprimer-cat", function () {
      if (!window.confirm("Supprimer cette catégorie ?")) return;
      var id = $(this).data("id");
      BiblioApi.del("/api/admin/categories/" + id).then(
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
