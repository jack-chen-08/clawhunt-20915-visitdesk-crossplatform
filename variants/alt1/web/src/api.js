(function () {
  var VD = (window.VD = window.VD || {});

  function req(url, opts) {
    opts = opts || {};
    return fetch(url, opts).then(function (resp) {
      if (!resp.ok) {
        return resp.text().then(function (body) {
          throw new Error("HTTP " + resp.status + " " + String(body || "").slice(0, 120));
        });
      }
      return resp.json();
    });
  }

  VD.getVisits = function (params) {
    var qs = new URLSearchParams();
    Object.keys(params || {}).forEach(function (k) {
      if (params[k] !== "" && params[k] !== null && params[k] !== undefined) qs.set(k, params[k]);
    });
    return req("/api/visits?" + qs.toString());
  };

  VD.getDetail = function (id) {
    return req("/api/visits/" + encodeURIComponent(id));
  };

  VD.getStats = function () {
    return req("/api/stats");
  };

  VD.createVisit = function (body, idemKey) {
    var headers = { "Content-Type": "application/json" };
    if (idemKey) headers["Idempotency-Key"] = idemKey;
    return req("/api/visits", {
      method: "POST",
      headers: headers,
      body: JSON.stringify(body),
    });
  };
})();
