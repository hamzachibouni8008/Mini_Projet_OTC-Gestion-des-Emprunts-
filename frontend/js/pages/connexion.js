$(function () {
  BiblioUI.initPage({ title: "Connexion" }).then(function (user) {
    if (user) {
      window.location.href = BiblioAuth.homePage(user);
      return;
    }

    $("#login-form").on("submit", function (e) {
      e.preventDefault();
      BiblioApi.post("/api/auth/connexion", {
        email: $("#email").val(),
        mot_de_passe: $("#mot_de_passe").val(),
      }).then(
        function (data) {
          BiblioAuth.setSession(data.token, data.utilisateur);
          var next = BiblioUI.getParam("next");
          var safeNext =
            next && next.indexOf("://") === -1 && next.indexOf("//") !== 0 && next.indexOf("\\") === -1
              ? next
              : null;
          window.location.href = safeNext || BiblioAuth.homePage(data.utilisateur);
        },
        function (err) {
          BiblioUI.showAlert(err.message, err.status === 403 ? "warning" : "danger");
        }
      );
    });
  });
});
