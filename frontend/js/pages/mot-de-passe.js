$(function () {
  BiblioUI.initPage({ title: "Mot de passe", roles: ["ADHERENT", "BIBLIOTHECAIRE"] }).then(function (user) {
    $("#pwd-form").on("submit", function (e) {
      e.preventDefault();
      var $form = $(this);
      BiblioApi.post("/api/auth/mot-de-passe", {
        ancien: $("#ancien").val(),
        nouveau: $("#nouveau").val(),
        confirmation: $("#confirmation").val(),
      }).then(
        function (data) {
          BiblioUI.addFlash(data.message, "success");
          window.location.href = BiblioAuth.homePage(user);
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
