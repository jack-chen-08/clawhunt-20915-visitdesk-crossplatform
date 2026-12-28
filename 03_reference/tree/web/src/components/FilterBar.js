(function () {
  var VD = window.VD;
  var h = VD.h;

  var OPTIONS = [
    ["", "全部"],
    ["pending", "待审批"],
    ["approved", "已通过"],
    ["rejected", "已驳回"],
    ["done", "已到访"],
  ];

  VD.FilterBar = function (props) {
    return h(
      "div",
      { className: "panel", "data-testid": "panel-left" },
      h("h2", null, "筛选"),
      h("input", {
        className: "search",
        type: "search",
        placeholder: "访客 / 单位 / 受访人",
        "data-testid": "filter-q",
        value: props.q || "",
        onChange: function (e) {
          props.onQ(e.target.value);
        },
      }),
      h(
        "div",
        { className: "chips" },
        OPTIONS.map(function (opt) {
          return h(
            "button",
            {
              key: opt[0] || "all",
              type: "button",
              className: "chip" + (props.status === opt[0] ? " is-active" : ""),
              "data-testid": "filter-" + (opt[0] || "all"),
              onClick: function () {
                props.onStatus(opt[0]);
              },
            },
            opt[1]
          );
        })
      )
    );
  };
})();
