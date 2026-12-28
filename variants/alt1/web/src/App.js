(function () {
  var VD = window.VD;
  var h = VD.h;
  var useState = React.useState;
  var useEffect = React.useEffect;

  var PAGE_SIZE = 8;
  var EMPTY_FORM = { visitor: "", company: "", host: "", visit_at: "", gate: "北门", purpose: "" };

  VD.App = function () {
    var mqState = useState(function () {
      return window.matchMedia("(max-width: 768px)").matches;
    });
    var narrow = mqState[0];
    var setNarrow = mqState[1];

    var dataState = useState({ items: [], total: 0, page: 1, page_size: PAGE_SIZE, total_pages: 1, has_next: false });
    var data = dataState[0];
    var setData = dataState[1];
    var pageState = useState(1);
    var page = pageState[0];
    var setPage = pageState[1];
    var statusState = useState("");
    var status = statusState[0];
    var setStatus = statusState[1];
    var qState = useState("");
    var query = qState[0];
    var setQuery = qState[1];
    var loadingState = useState(true);
    var loading = loadingState[0];
    var setLoading = loadingState[1];
    var errorState = useState("");
    var error = errorState[0];
    var setError = errorState[1];
    var selState = useState(null);
    var selected = selState[0];
    var setSelected = selState[1];
    var detState = useState(null);
    var detail = detState[0];
    var setDetail = detState[1];
    var formState = useState(EMPTY_FORM);
    var form = formState[0];
    var setForm = formState[1];
    var msgState = useState("");
    var message = msgState[0];
    var setMessage = msgState[1];
    var busyState = useState(false);
    var busy = busyState[0];
    var setBusy = busyState[1];
    var keyState = useState(VD.genKey);
    var submitKey = keyState[0];
    var setSubmitKey = keyState[1];

    function load(p, st, kw) {
      setLoading(true);
      VD.getVisits({ page: p, page_size: PAGE_SIZE, status: st, q: kw })
        .then(function (d) {
          setData(d);
          setLoading(false);
          setError("");
        })
        .catch(function (e) {
          setData({ items: [], total: 0, page: p, page_size: PAGE_SIZE, total_pages: 1, has_next: false });
          setLoading(false);
          setError(String(e && e.message ? e.message : e));
        });
    }

    useEffect(
      function () {
        load(page, status, query);
      },
      [page, status, query]
    );

    useEffect(function () {
      var mq = window.matchMedia("(max-width: 768px)");
      function onChange(ev) {
        setNarrow(ev.matches);
      }
      mq.addEventListener("change", onChange);
      return function () {
        mq.removeEventListener("change", onChange);
      };
    }, []);

    function selectRow(id) {
      setSelected(id);
      VD.getDetail(id)
        .then(function (rec) {
          setDetail(rec);
        })
        .catch(function () {});
    }

    function submitForm() {
      if (busy) return;
      setBusy(true);
      VD.createVisit(
        {
          visitor: form.visitor,
          company: form.company,
          host: form.host,
          visit_at: form.visit_at,
          gate: form.gate,
          purpose: form.purpose,
        },
        submitKey
      )
        .then(function (rec) {
          setMessage("已提交 " + rec.id);
          setForm(EMPTY_FORM);
          setSubmitKey(VD.genKey());
          setBusy(false);
          load(page, status, query);
        })
        .catch(function (e) {
          setMessage("提交失败：" + String(e && e.message ? e.message : e));
          setBusy(false);
        });
    }

    function exportCsv() {
      var rows = data.items || [];
      var header = "编号,访客,受访人,来访时间,状态";
      var body = rows.map(function (r) {
        return [r.id, r.visitor, r.host, r.visit_at, r.status].join(",");
      });
      var blob = new Blob([header + "\n" + body.join("\n")], { type: "text/csv;charset=utf-8" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "visits.csv";
      a.click();
      URL.revokeObjectURL(a.href);
    }

    var mainPanel = h(
      "div",
      { className: "panel", "data-testid": "panel-main" },
      h(VD.Toolbar, {
        page: data,
        onNew: function () {
          setForm(EMPTY_FORM);
          setMessage("");
        },
        onRefresh: function () {
          load(page, status, query);
        },
        onExport: exportCsv,
        onPrev: function () {
          setPage(Math.max(1, page - 1));
        },
        onNext: function () {
          if (data.has_next) setPage(page + 1);
        },
      }),
      error
        ? h(
            "div",
            { className: "error-state", "data-testid": "error-state", role: "alert" },
            h("strong", null, "列表加载失败"),
            h("p", null, error),
            h(
              "button",
              {
                type: "button",
                className: "btn",
                "data-testid": "btn-retry",
                onClick: function () {
                  setError("");
                  load(page, status, query);
                },
              },
              "重试"
            )
          )
        : h(VD.VisitTable, {
            rows: data.items || [],
            loading: loading,
            selected: selected,
            onSelect: selectRow,
          }),
      h(
        "p",
        { className: "muted", "data-testid": "main-sub" },
        "数据文件 data/visits.json，合成数据；共 " + (data.total || 0) + " 条"
      )
    );

    return h(
      "div",
      { className: "app-root", "data-testid": "app-root" },
      h(
        "header",
        { className: "topbar" },
        h("h1", null, "园区访客预约台"),
        h("span", { className: "sub" }, "visitdesk · 前台受理端")
      ),
      h(
        "div",
        { className: "app-grid" + (narrow ? " is-narrow" : ""), "data-testid": "app-grid" },
        h(VD.FilterBar, {
          status: status,
          q: query,
          onStatus: function (v) {
            setPage(1);
            setStatus(v);
          },
          onQ: function (v) {
            setQuery(v);
          },
        }),
        mainPanel,
        h(
          "div",
          { "data-testid": "panel-right" },
          h(VD.DetailPanel, { record: detail }),
          h(VD.BookingForm, {
            form: form,
            busy: busy,
            message: message,
            onField: function (name, value) {
              var next = Object.assign({}, form);
              next[name] = value;
              setForm(next);
            },
            onSubmit: submitForm,
          })
        )
      )
    );
  };
})();
