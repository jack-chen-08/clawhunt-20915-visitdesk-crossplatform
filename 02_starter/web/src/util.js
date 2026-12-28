(function () {
  window.VD = window.VD || {};
  window.VD.h = window.React.createElement;
  window.VD.genKey = function () {
    return "bk-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 8);
  };
})();
