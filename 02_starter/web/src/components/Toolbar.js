(function () {
  var VD = window.VD;
  var h = VD.h;

  VD.Toolbar = function (props) {
    var d = props.page || {};
    var page = d.page || 1;
    var totalPages = d.total_pages || 1;

    function btn(tid, label, fn, disabled) {
      return h(
        "button",
        { type: "button", className: "btn", "data-testid": tid, onClick: fn, disabled: !!disabled },
        label
      );
    }

    return h(
      "div",
      { className: "toolbar", "data-testid": "toolbar" },
      btn("btn-new", "新建预约", props.onNew),
      btn("btn-refresh", "刷新", props.onRefresh),
      btn("btn-export", "导出 CSV", props.onExport),
      btn("btn-prev", "上一页", props.onPrev, page <= 1),
      btn("btn-next", "下一页", props.onNext, !d.has_next),
      h(
        "span",
        { className: "page-info", "data-testid": "page-info" },
        "第 " + page + " / " + totalPages + " 页 · 共 " + (d.total || 0) + " 条"
      )
    );
  };
})();
