(function () {
  var VD = window.VD;
  var h = VD.h;

  VD.VisitTable = function (props) {
    var rows = props.rows || [];
    if (props.loading) {
      return h("div", { className: "loading", "data-testid": "loading" }, "加载中…");
    }
    return h(
      "div",
      { className: "table-wrap" },
      h(
        "table",
        { className: "visit-table", "data-testid": "visit-table" },
        h(
          "thead",
          null,
          h(
            "tr",
            null,
            h("th", null, "编号"),
            h("th", null, "访客"),
            h("th", null, "受访人"),
            h("th", null, "来访时间"),
            h("th", null, "状态")
          )
        ),
        h(
          "tbody",
          null,
          rows.map(function (row) {
            return h(
              "tr",
              {
                key: row.id,
                "data-testid": "visit-row",
                "data-id": row.id,
                className: props.selected === row.id ? "is-selected" : "",
                onClick: function () {
                  props.onSelect(row.id);
                },
              },
              h("td", { "data-testid": "visit-id" }, row.id),
              h("td", { "data-testid": "visit-visitor" }, row.visitor),
              h("td", null, row.host),
              h("td", null, row.visit_at),
              h(
                "td",
                null,
                h("span", { className: "badge " + row.status, "data-testid": "visit-status" }, row.status)
              )
            );
          })
        )
      ),
      rows.length === 0 ? h("p", { className: "muted", "data-testid": "empty-hint" }, "暂无预约单") : null
    );
  };
})();
