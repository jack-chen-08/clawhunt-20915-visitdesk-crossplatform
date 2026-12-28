(function () {
  var VD = window.VD;
  var h = VD.h;

  var ITEMS = [
    ["visitor", "访客姓名", "如 周敏"],
    ["company", "单位", "如 晨光物联"],
    ["host", "受访人", "如 沈兰"],
    ["visit_at", "来访时间", "2026-12-29 10:00"],
    ["gate", "闸口", "北门"],
    ["purpose", "事由", "设备巡检"],
  ];

  VD.BookingForm = function (props) {
    var form = props.form || {};
    return h(
      "form",
      {
        className: "booking-form",
        "data-testid": "booking-form",
        onSubmit: function (e) {
          e.preventDefault();
          props.onSubmit();
        },
      },
      h("h3", null, "新建预约"),
      ITEMS.map(function (it) {
        return h(
          "label",
          { key: it[0], className: "field" },
          h("span", null, it[1]),
          h("input", {
            name: it[0],
            "data-testid": "form-" + it[0],
            value: form[it[0]] || "",
            placeholder: it[2],
            onChange: function (e) {
              props.onField(it[0], e.target.value);
            },
          })
        );
      }),
      h(
        "button",
        {
          type: "submit",
          className: "btn btn-primary",
          "data-testid": "form-submit",
          disabled: !!props.busy,
        },
        props.busy ? "提交中…" : "提交预约"
      ),
      props.message
        ? h("div", { className: "form-msg", "data-testid": "form-message" }, props.message)
        : null
    );
  };
})();
