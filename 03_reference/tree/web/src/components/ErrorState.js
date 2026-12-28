(function () {
  var VD = window.VD;
  var h = VD.h;

  VD.ErrorState = function (props) {
    return h(
      "div",
      { className: "error-state", "data-testid": "error-state", role: "alert" },
      h("strong", null, "列表加载失败"),
      h("p", null, props.message || "接口请求失败，请检查服务后重试"),
      h(
        "button",
        { type: "button", className: "btn", "data-testid": "btn-retry", onClick: props.onRetry },
        "重试"
      )
    );
  };
})();
