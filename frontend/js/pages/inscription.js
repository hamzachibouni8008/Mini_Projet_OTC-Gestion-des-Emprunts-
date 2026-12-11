$(function () {
  BiblioUI.initPage({ title: "Inscription" }).then(function (user) {
    if (user) {
      window.location.href = BiblioAuth.homePage(user);
      return;
    }

    $("#register-form").on("submit", function (e) {
      e.preventDefault();
      var $form = $(this);
      BiblioApi.post("/api/auth/inscription", {
        nom: $("#nom").val(),
        prenom: $("#prenom").val(),
        email: $("#email").val(),
        mot_de_passe: $("#mot_de_passe").val(),
        confirmation: $("#confirmation").val(),
      }).then(
        function (data) {
          BiblioUI.addFlash(data.message, "success");
          window.location.href = "connexion.html";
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
