(function (global) {
  // Hardcode your Flask API URL here (e.g. "http://127.0.0.1:5000") to override env.js
  var HARDCODED_API_URL = "";

  var env = global.__ENV__ || {};
  global.AppConfig = {
    apiBaseUrl: String(HARDCODED_API_URL || env.API_BASE_URL || "http://127.0.0.1:5000").replace(
      /\/+$/,
      ""
    ),
    appName: env.APP_NAME || "Bibliothèque universitaire",
  };
})(window);
