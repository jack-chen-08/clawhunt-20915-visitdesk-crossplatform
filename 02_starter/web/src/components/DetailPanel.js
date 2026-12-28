(function () {
  var VD = window.VD;
  var h = VD.h;

  var FIELDS = [
    ["id", "编号", "detail-id"],
    ["visitor", "访客", null],
    ["company", "单位", null],
    ["host", "受访人", null],
    ["dept", "部门", null],
    ["visit_at", "来访时间", null],
    ["gate", "闸口", null],
    ["purpose", "事由", null],
    ["status", "状态", null],
  ];

  VD.DetailPanel = function (props) {
    var rec = props.record;
    if (!rec) {
      return h(
        "div",
        { className: "panel detail-panel", "data-testid": "panel-right-body" },
        h("h2", null, "预约详情"),
        h("p", { className: "muted" }, "点击列表中的一行查看详情")
      );
    }
    return h(
      "div",
      { className: "panel detail-panel", "data-testid": "panel-right-body" },
      h("h2", null, "预约详情"),
      h(
        "dl",
        null,
        FIELDS.map(function (f) {
          return h(
            "div",
            { key: f[0], style: { display: "contents" } },
            h("dt", null, f[1]),
            h("dd", { "data-testid": f[2] || "detail-" + f[0] }, String(rec[f[0]] === undefined ? "—" : rec[f[0]] || "—"))
          );
        })
      )
    );
  };
})();
