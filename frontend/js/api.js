(function (global, $) {
  var TOKEN_KEY = "biblio_token";
  var USER_KEY = "biblio_user";

  function getToken() {
    return localStorage.getItem(TOKEN_KEY) || "";
  }

  function getUser() {
    try {
      var raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (e) {
      return null;
    }
  }

  function setSession(token, user) {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }

  function request(method, path, data) {
    var headers = {};
    var token = getToken();
    if (token) {
      headers.Authorization = "Bearer " + token;
    }

    var ajaxOptions = {
      url: global.AppConfig.apiBaseUrl + path,
      method: method,
      headers: headers,
      dataType: "json",
    };

    if (data !== undefined) {
      ajaxOptions.contentType = "application/json; charset=utf-8";
      ajaxOptions.data = JSON.stringify(data);
    }

    return $.ajax(ajaxOptions).then(
      function (response) {
        return response;
      },
      function (xhr) {
        var payload = xhr.responseJSON || {};
        var message = payload.error;
        if (!message) {
          message =
            xhr.status === 0
              ? "Impossible de joindre le serveur API. Vérifiez qu'il est démarré et que API_BASE_URL est correct."
              : "Une erreur est survenue.";
        }
        if (xhr.status === 401 && token) {
          clearSession();
        }
        return $.Deferred().reject({
          status: xhr.status,
          message: message,
          errors: payload.errors || {},
        });
      }
    );
  }

  global.BiblioAuth = {
    getToken: getToken,
    getUser: getUser,
    setSession: setSession,
    clearSession: clearSession,
    isAuthenticated: function () {
      return Boolean(getToken() && getUser());
    },
    homePage: function (user) {
      var u = user || getUser();
      if (!u) return "index.html";
      return u.role === "BIBLIOTHECAIRE" ? "emprunts.html" : "mes-emprunts.html";
    },
  };

  global.BiblioApi = {
    get: function (path) {
      return request("GET", path);
    },
    post: function (path, data) {
      return request("POST", path, data);
    },
    put: function (path, data) {
      return request("PUT", path, data);
    },
    del: function (path) {
      return request("DELETE", path);
    },
  };
})(window, jQuery);
