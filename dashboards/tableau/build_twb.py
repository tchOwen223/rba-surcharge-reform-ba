"""Build the Tableau workbook (.twb) for the RBA cafe card-cost practice project.

Writes Tableau-ready CSV files to dashboards/tableau/data/ (long format where a
chart needs it) and a workbook that connects to them with Tableau's text file
connector. Open the .twb in Tableau Desktop, then File > Export Packaged Workbook
to get the self-contained .twbx.

Usage:
    python dashboards/tableau/build_twb.py --data-dir data --out dashboards/tableau/rba_cafe_card_cost.twb

--data-dir is written into each connection as is. "data" (relative) opens from this
folder; an absolute path also works.

Public RBA data only, not KPay data.
"""
import argparse
import csv
import os
import uuid
from xml.sax.saxutils import escape, quoteattr

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "data")
OUT_DATA = os.path.join(HERE, "data")

ACQ_SHORT = {
    "Square AU Pty Ltd": "Square",
    "Worldpay Pty Ltd": "Worldpay",
    "Checkout.com Australia Pty Ltd": "Checkout.com",
    "Adyen Australia Pty Limited": "Adyen",
    "Stripe Payments Australia Pty Ltd": "Stripe",
    "Tyro Payments Limited": "Tyro",
    "ANZ Worldline Australia Pty Ltd": "ANZ Worldline",
    "Windcave Pty Limited": "Windcave",
    "First Data Merchant Solutions Australia Pty Ltd (Fiserv)": "Fiserv (First Data)",
    "National Australia Bank Limited": "NAB",
    "Commonwealth Bank of Australia": "CommBank",
    "Westpac Banking Corporation": "Westpac",
}
TORNADO_SHORT = {
    "P07": "Surcharge previously charged",
    "P01": "Annual turnover",
    "P02": "Card share of sales",
}


def read(name):
    with open(os.path.join(SRC, name), newline="") as f:
        return list(csv.DictReader(f))


def write(name, header, rows):
    os.makedirs(OUT_DATA, exist_ok=True)
    with open(os.path.join(OUT_DATA, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def prepare_data():
    sc = read("scenarios.csv")
    cols = ["scenario_id", "surcharge_label", "turnover_label", "card_label", "pass_label",
            "surcharge_level", "turnover_level", "card_level", "pass_level", "turnover", "card_share",
            "pass_through", "surcharge", "card_sales", "msf_before", "msf_after", "net_card_cost_before",
            "net_card_cost_after", "net_change_annual", "price_change_required", "change_per_card_order",
            "interchange_saving_passed"]
    write("scenarios.csv", cols, [[r[c] for c in cols] for r in sc])

    ac = read("acquirers.csv")
    write("acquirers.csv", ["acquirer", "legal_name", "small_merchant_fee", "median_of_12", "plan_rate"],
          [[ACQ_SHORT[r["acquirer"]], r["acquirer"], r["msf_small_total"], r["median_small"], r["single_rate_avg_rba"]] for r in ac])

    cm = read("cardmix.csv")
    rows = []
    for r in cm:
        rows.append([r["month"], "Monthly", r["debit_share_value"]])
        rows.append([r["month"], "12-month avg", r["debit_share_value_ma12"]])
    write("cardmix_long.csv", ["month", "series", "debit_share"], rows)

    to = read("tornado.csv")
    rows = []
    for r in to:
        name = r["parameter"]
        name = TORNADO_SHORT.get(r["input_id"], name)
        name = name.replace("IF before:", "Interchange before:").replace(" of card value", "")
        name = name.replace("Average ticket (A$)", "Average ticket").replace(", card-present", "")
        name = name.replace("MSF before reform, single-rate plan", "MSF before reform")
        name = name.replace("Pass-through of IF savings to the cafe", "Pass-through of interchange saving")
        for case, col in (("Low case", "delta_low"), ("High case", "delta_high")):
            rows.append([r["swing_rank"], name, case, r[col], r["swing"], r["base_net_change"]])
    write("tornado_long.csv", ["swing_rank", "input", "case", "change_vs_base", "swing", "base_net_change"], rows)


# ---------------------------------------------------------------- XML helpers
def a(v):
    return quoteattr(str(v))


# fixed object ids so the workbook is reproducible
OBJ_IDS = {"scen": "5C3A1E0B7D2F4A6B9E1C3D5F7A9B1C01", "tor": "5C3A1E0B7D2F4A6B9E1C3D5F7A9B1C02",
           "acq": "5C3A1E0B7D2F4A6B9E1C3D5F7A9B1C03", "mix": "5C3A1E0B7D2F4A6B9E1C3D5F7A9B1C04"}


_SID = [0]


def sid():
    """Stable ids, so the same inputs always give the same workbook."""
    _SID[0] += 1
    return "{%s}" % str(uuid.uuid5(uuid.NAMESPACE_URL, "rba-cafe-card-cost/%d" % _SID[0])).upper()


AUD0 = 'c"A$"#,##0;-"A$"#,##0'
AUD2 = 'c"A$"#,##0.00;-"A$"#,##0.00'

# Datasources: (name, caption, file, [(col, datatype, role, type, caption, default_format)])
DS = {
    "scen": ("federated.0rbascenarios000000000001", "Cafe scenarios", "scenarios.csv", [
        ("scenario_id", "string", "dimension", "nominal", "Scenario", None),
        ("surcharge_label", "string", "dimension", "nominal", "Surcharge before", None),
        ("turnover_label", "string", "dimension", "nominal", "Annual turnover", None),
        ("card_label", "string", "dimension", "nominal", "Card share of sales", None),
        ("pass_label", "string", "dimension", "nominal", "Saving passed on", None),
        ("surcharge_level", "integer", "dimension", "ordinal", "Surcharge level", None),
        ("turnover_level", "integer", "dimension", "ordinal", "Turnover level", None),
        ("card_level", "integer", "dimension", "ordinal", "Card share level", None),
        ("pass_level", "integer", "dimension", "ordinal", "Pass-through level", None),
        ("turnover", "real", "measure", "quantitative", "Turnover", AUD0),
        ("card_share", "real", "measure", "quantitative", "Card share", "p0%"),
        ("pass_through", "real", "measure", "quantitative", "Pass-through", "p0%"),
        ("surcharge", "real", "measure", "quantitative", "Surcharge rate", "p0.0%"),
        ("card_sales", "real", "measure", "quantitative", "Card sales", AUD0),
        ("msf_before", "real", "measure", "quantitative", "Plan rate before", "p0.000%"),
        ("msf_after", "real", "measure", "quantitative", "Plan rate after", "p0.000%"),
        ("net_card_cost_before", "real", "measure", "quantitative", "Net card cost before", AUD0),
        ("net_card_cost_after", "real", "measure", "quantitative", "Net card cost after", AUD0),
        ("net_change_annual", "real", "measure", "quantitative", "Net annual change", AUD0),
        ("price_change_required", "real", "measure", "quantitative", "Price rise needed", "p0.00%"),
        ("change_per_card_order", "real", "measure", "quantitative", "Change per card order", AUD2),
        ("interchange_saving_passed", "real", "measure", "quantitative", "Interchange saving passed on", AUD0),
    ]),
    "acq": ("federated.0rbaacquirers000000000001", "Acquirer fees (RBA C10)", "acquirers.csv", [
        ("acquirer", "string", "dimension", "nominal", "Acquirer", None),
        ("legal_name", "string", "dimension", "nominal", "Legal name", None),
        ("small_merchant_fee", "real", "measure", "quantitative", "Small-merchant fee", "p0.00%"),
        ("median_of_12", "real", "measure", "quantitative", "Median of 12 acquirers", "p0.000%"),
        ("plan_rate", "real", "measure", "quantitative", "Model plan rate", "p0.0%"),
    ]),
    "mix": ("federated.0rbacardmix00000000000001", "Card mix (RBA C1.1, C2.1)", "cardmix_long.csv", [
        ("month", "date", "dimension", "ordinal", "Month", None),
        ("series", "string", "dimension", "nominal", "Series", None),
        ("debit_share", "real", "measure", "quantitative", "Debit share", "p0%"),
    ]),
    "tor": ("federated.0rbatornado00000000000001", "Sensitivity (base cafe)", "tornado_long.csv", [
        ("swing_rank", "integer", "dimension", "ordinal", "Swing rank", None),
        ("input", "string", "dimension", "nominal", "Input", None),
        ("case", "string", "dimension", "nominal", "Case", None),
        ("change_vs_base", "real", "measure", "quantitative", "Change vs base cafe", AUD0),
        ("swing", "real", "measure", "quantitative", "Swing", AUD0),
        ("base_net_change", "real", "measure", "quantitative", "Base net change", AUD0),
    ]),
}

PARAMS = [
    ("Parameter 1", "Surcharge before", 2, ["No surcharge", "1.0% surcharge", "1.5% surcharge"], "surcharge_level"),
    ("Parameter 2", "Annual turnover", 2, ["Small (A$250k)", "Typical (A$500k)", "Busy (A$1m)"], "turnover_level"),
    ("Parameter 3", "Card share of sales", 2, ["80% card", "90% card", "95% card"], "card_level"),
    ("Parameter 4", "Saving passed on", 2, ["0% passed on", "50% passed on", "100% passed on"], "pass_level"),
]

CALCS = {
    "scen": [
        ("Calculation_1001", "Selected cafe", "boolean", "dimension", "nominal",
         " AND ".join("[%s] = [Parameters].[%s]" % (p[4], p[0]) for p in PARAMS)),
        ("Calculation_1002", "In heatmap slice", "boolean", "dimension", "nominal",
         "[surcharge_level] = [Parameters].[Parameter 1] AND [card_level] = [Parameters].[Parameter 3]"),
    ],
    "tor": [
        ("Calculation_2001", "Has effect", "boolean", "dimension", "nominal", "[swing] > 0"),
    ],
}

COLOR_MAPS = {
    "mix": ("series", [("Monthly", "#a0cbe8"), ("12-month avg", "#4e79a7")]),
    "tor": ("case", [("Low case", "#4e79a7"), ("High case", "#f28e2b")]),
}


def param_xml(p, indent):
    name, cap, default, labels, _ = p
    s = [indent + "<column alias=%s caption=%s datatype='integer' name='[%s]' param-domain-type='list' role='measure' type='quantitative' value='%d'>" % (a(labels[default - 1]), a(cap), name, default)]
    s.append(indent + "  <calculation class='tableau' formula='%d' />" % default)
    s.append(indent + "  <aliases>")
    for i, lab in enumerate(labels, 1):
        s.append(indent + "    <alias key='%d' value=%s />" % (i, a(lab)))
    s.append(indent + "  </aliases>")
    s.append(indent + "  <members>")
    for i, lab in enumerate(labels, 1):
        s.append(indent + "    <member alias=%s value='%d' />" % (a(lab), i))
    s.append(indent + "  </members>")
    s.append(indent + "</column>")
    return "\n".join(s)


def col_xml(c, indent):
    col, dt, role, typ, cap, fmt = c
    attrs = "caption=%s datatype='%s' " % (a(cap), dt)
    if fmt:
        attrs += "default-format=%s " % a(fmt)
    return indent + "<column %sname='[%s]' role='%s' type='%s' />" % (attrs, col, role, typ)


def calc_xml(c, indent):
    name, cap, dt, role, typ, formula = c
    return (indent + "<column caption=%s datatype='%s' name='[%s]' role='%s' type='%s'>\n" % (a(cap), dt, name, role, typ)
            + indent + "  <calculation class='tableau' formula=%s />\n" % a(formula)
            + indent + "</column>")


def datasource_xml(key, data_dir):
    name, cap, fname, cols = DS[key]
    conn = "textscan.0rba" + key + "0000000000000001"
    table = "[%s#csv]" % fname[:-4]
    s = ["    <datasource caption=%s inline='true' name='%s' version='18.1'>" % (a(cap), name),
         "      <connection class='federated'>",
         "        <named-connections>",
         "          <named-connection caption=%s name='%s'>" % (a(fname[:-4]), conn),
         "            <connection class='textscan' directory=%s filename=%s password='' server='' />" % (a(data_dir), a(fname)),
         "          </named-connection>",
         "        </named-connections>",
         ]
    def relation(tag, ind):
        r = [ind + "<%s connection='%s' name=%s table=%s type='table'>" % (tag, conn, a(fname), a(table)),
             ind + "  <columns character-set='UTF-8' header='yes' locale='en_US' separator=','>"]
        for i, c in enumerate(cols):
            r.append(ind + "    <column datatype='%s' name=%s ordinal='%d' />" % (c[1], a(c[0]), i))
        r += [ind + "  </columns>", ind + "</%s>" % tag]
        return r
    s += relation("_.fcp.ObjectModelEncapsulateLegacy.false...relation", "        ")
    s += relation("_.fcp.ObjectModelEncapsulateLegacy.true...relation", "        ")
    s += ["      </connection>", "      <aliases enabled='yes' />"]
    obj_id = "%s_%s" % (fname, OBJ_IDS[key])
    for c in CALCS.get(key, []):
        s.append(calc_xml(c, "      "))
    for c in cols:
        s.append(col_xml(c, "      "))
    s.append("      <_.fcp.ObjectModelTableType.true...column caption=%s datatype='table' name='[__tableau_internal_object_id__].[%s]' role='measure' type='quantitative' />" % (a(cap), obj_id))
    if key in COLOR_MAPS:
        field, maps = COLOR_MAPS[key]
        s += ["      <style>", "        <style-rule element='mark'>",
              "          <encoding attr='color' field='[none:%s:nk]' type='palette'>" % field]
        for lab, colr in maps:
            s += ["            <map to='%s'>" % colr, "              <bucket>%s</bucket>" % escape('"%s"' % lab), "            </map>"]
        s += ["          </encoding>", "        </style-rule>", "      </style>"]
    if key == "scen":
        s.append("      <datasource-dependencies datasource='Parameters'>")
        for p in PARAMS:
            s.append(param_xml(p, "        "))
        s.append("      </datasource-dependencies>")
    s += ["      <_.fcp.ObjectModelEncapsulateLegacy.true...object-graph>", "        <objects>",
          "          <object caption=%s id='%s'>" % (a(cap), obj_id), "            <properties context=''>"]
    s += relation("relation", "              ")
    s += ["            </properties>", "          </object>", "        </objects>",
          "      </_.fcp.ObjectModelEncapsulateLegacy.true...object-graph>"]
    s.append("    </datasource>")
    return "\n".join(s)


def deriv_name(inst):
    # inst like 'sum:net_change_annual:qk'
    d, col, t = inst.split(":")
    deriv = {"none": "None", "sum": "Sum", "avg": "Avg", "min": "Min", "tmn": "Month-Trunc"}[d]
    typ = {"nk": "nominal", "qk": "quantitative", "ok": "ordinal"}[t]
    return col, deriv, typ


def ds_cols(key):
    m = {c[0]: c for c in DS[key][3]}
    for c in CALCS.get(key, []):
        m[c[0]] = c
    return m


def worksheet_xml(ws):
    key = ws["ds"]
    dsname, dscap = DS[key][0], DS[key][1]
    F = lambda inst: "[%s].[%s]" % (dsname, inst)
    allc = ds_cols(key)
    insts = ws["instances"]
    used = sorted({deriv_name(i)[0] for i in insts})
    s = ["    <worksheet name=%s>" % a(ws["name"])]
    if ws.get("title"):
        # chart sheets print landscape on one page; KPI tiles are hidden and keep the defaults
        lo = "      <layout-options>" if ws["name"].startswith("KPI") else "      <layout-options %s>" % PRINT_OPTS
        s += [lo, "        <title>", "          <formatted-text>"]
        for txt, size, color in ws["title"]:
            s.append("            <run fontcolor='%s' fontsize='%d'>%s</run>" % (color, size, escape(txt)))
        s += ["          </formatted-text>", "        </title>", "      </layout-options>"]
    s += ["      <table>", "        <view>", "          <datasources>"]
    uses_params = key == "scen"
    # the data source comes first: Tableau takes the first entry as the sheet's primary source
    s.append("            <datasource caption=%s name='%s' />" % (a(dscap), dsname))
    if uses_params:
        s.append("            <datasource name='Parameters' />")
    s.append("          </datasources>")
    if uses_params:
        s.append("          <datasource-dependencies datasource='Parameters'>")
        for p in PARAMS:
            s.append(param_xml(p, "            "))
        s.append("          </datasource-dependencies>")
    s.append("          <datasource-dependencies datasource='%s'>" % dsname)
    for col in used:
        c = allc[col]
        if col.startswith("Calculation_"):
            s.append(calc_xml(c, "            "))
        else:
            s.append(col_xml(c, "            "))
    for i in insts:
        col, deriv, typ = deriv_name(i)
        s.append("            <column-instance column='[%s]' derivation='%s' name='[%s]' pivot='key' type='%s' />" % (col, deriv, i, typ))
    s.append("          </datasource-dependencies>")
    for fi in ws.get("filters", []):
        s += ["          <filter class='categorical' column='%s'>" % F(fi),
              "            <groupfilter function='member' level='[%s]' member='true' user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' />" % fi,
              "          </filter>"]
    for col, direction, using in ws.get("sorts", []):
        s.append("          <computed-sort column='%s' direction='%s' using='%s' />" % (F(col), direction, F(using)))
    if ws.get("filters"):
        s.append("          <slices>")
        for fi in ws["filters"]:
            s.append("            <column>%s</column>" % F(fi))
        s.append("          </slices>")
    s += ["          <aggregation value='true' />", "        </view>"]
    s.append("        <style>")
    for rule in ws.get("style", []):
        s.append(rule.replace("{F}", "[%s]" % dsname))
    if ws["name"] in HEADER_W:
        s.append("          <style-rule element='header'>")
        for inst, width in HEADER_W[ws["name"]]:
            s.append("            <format attr='width' field='%s' value='%d' />" % (F(inst), width))
        s.append("          </style-rule>")
    s.append("        </style>")
    s += ["        <panes>", "          <pane selection-relaxation-option='selection-relaxation-allow'>",
          "            <view>", "              <breakdown value='auto' />", "            </view>",
          "            <mark class='%s' />" % ws["mark"], "            <encodings>"]
    for enc, inst in ws.get("encodings", []):
        s.append("              <%s column='%s' />" % (enc, F(inst)))
    s.append("            </encodings>")
    for rl in ws.get("reflines", []):
        s.append("            <reference-line axis-column='%s' enable-instant-analytics='false' formula='average' id='%s' label=%s label-type='custom' scope='per-table' value-column='%s' z-order='%d' />"
                 % (F(rl["axis"]), rl["id"], a(rl["label"]), F(rl["value"]), rl["z"]))
    if ws.get("label"):
        s += ["            <customized-label>", "              <formatted-text>"]
        for txt, size, bold in ws["label"]:
            s.append("                <run bold='%s' fontsize='%d'>%s</run>" % ("true" if bold else "false", size, escape(txt.replace("{F}", "[%s]" % dsname))))
        s += ["              </formatted-text>", "            </customized-label>"]
    s += ["            <style>", "              <style-rule element='mark'>"]
    for k, v in ws.get("mark_fmt", {}).items():
        s.append("                <format attr='%s' value='%s' />" % (k, v))
    s += ["              </style-rule>", "            </style>", "          </pane>", "        </panes>"]
    s.append("        <rows>%s</rows>" % (F(ws["rows"]) if ws.get("rows") else "") if ws.get("rows") else "        <rows />")
    s.append("        <cols>%s</cols>" % F(ws["cols"]) if ws.get("cols") else "        <cols />")
    s += ["      </table>", "      <simple-id uuid='%s' />" % sid(), "    </worksheet>"]
    return "\n".join(s)


GREY = "#555555"
SC = "scen"
SEL = "none:Calculation_1001:nk"
HEAT = "none:Calculation_1002:nk"

NO_LINES = ("          <style-rule element='table-div'>\n"
            "            <format attr='line-visibility' scope='cols' value='off' />\n"
            "            <format attr='line-visibility' scope='rows' value='off' />\n"
            "          </style-rule>")


def kpi(name, inst, title):
    return {
        "name": name, "ds": SC, "mark": "Text",
        "title": [(title, 11, GREY)],
        "instances": [SEL, inst], "filters": [SEL],
        "encodings": [("text", inst)],
        "label": [("<{F}.[%s]>" % inst, 26, True)],
        "mark_fmt": {"mark-labels-show": "true"},
        "style": [NO_LINES,
                  "          <style-rule element='cell'>\n            <format attr='text-align' value='left' />\n          </style-rule>"],
    }


def palette_rule(field, maps):
    r = ["          <style-rule element='mark'>",
         "            <encoding attr='color' field='{F}.[%s]' type='palette'>" % field]
    for lab, colr in maps:
        r += ["              <map to='%s'>" % colr, "                <bucket>%s</bucket>" % escape('"%s"' % lab), "              </map>"]
    r += ["            </encoding>", "          </style-rule>"]
    return "\n".join(r)


SERIES_COLORS = palette_rule("none:series:nk", [("Monthly", "#a0cbe8"), ("12-month avg", "#4e79a7")])
CASE_COLORS = palette_rule("none:case:nk", [("Low case", "#4e79a7"), ("High case", "#f28e2b")])

WORKSHEETS = [
    kpi("KPI net annual change", "sum:net_change_annual:qk", "Net annual change"),
    kpi("KPI price rise needed", "sum:price_change_required:qk", "Price rise needed to keep profit"),
    kpi("KPI change per card order", "sum:change_per_card_order:qk", "Change per card order (A$20 ticket)"),
    kpi("KPI saving passed on", "sum:interchange_saving_passed:qk", "Interchange saving passed on"),
    {
        "name": "Scenario heatmap", "ds": SC, "mark": "Square",
        "title": [("Net annual change by turnover and pass-through (selected surcharge and card share)", 12, "#333333")],
        "instances": [HEAT, "none:turnover_label:nk", "none:pass_label:nk", "sum:net_change_annual:qk",
                      "min:turnover_level:qk", "min:pass_level:qk"],
        "filters": [HEAT],
        "sorts": [("none:turnover_label:nk", "ASC", "min:turnover_level:qk"),
                  ("none:pass_label:nk", "ASC", "min:pass_level:qk")],
        "encodings": [("color", "sum:net_change_annual:qk"), ("text", "sum:net_change_annual:qk")],
        "mark_fmt": {"mark-labels-show": "true", "mark-labels-cull": "true", "has-stroke": "true", "stroke-color": "#ffffff"},
        "rows": "none:turnover_label:nk", "cols": "none:pass_label:nk",
        "style": [
            "          <style-rule element='mark'>\n"
            "            <encoding attr='color' center='0.0' field='{F}.[sum:net_change_annual:qk]' max='9000.0' min='-9000.0' type='custom-interpolated'>\n"
            "              <color-palette custom='true' name='' type='ordered-diverging'>\n"
            "                <color>#2a5783</color>\n                <color>#f5f5f5</color>\n                <color>#c15a0e</color>\n"
            "              </color-palette>\n"
            "            </encoding>\n"
            "          </style-rule>",
            "          <style-rule element='label'>\n            <format attr='font-size' value='12' />\n          </style-rule>",
        ],
    },
    {
        "name": "Sensitivity tornado", "ds": "tor", "mark": "Bar",
        "title": [("Sensitivity on the base café: change in A$ a year when one input moves to its low or high case", 12, "#333333")],
        "instances": ["none:Calculation_2001:nk", "none:input:nk", "none:case:nk", "sum:change_vs_base:qk", "min:swing_rank:qk"],
        "filters": ["none:Calculation_2001:nk"],
        "sorts": [("none:input:nk", "ASC", "min:swing_rank:qk")],
        "encodings": [("color", "none:case:nk")],
        "mark_fmt": {"size": "0.6"},
        "rows": "none:input:nk", "cols": "sum:change_vs_base:qk",
        "style": [CASE_COLORS],
    },
    {
        "name": "Acquirer fees", "ds": "acq", "mark": "Bar",
        "title": [("Average cost of card acceptance for small merchants, by acquirer (Sep-2026 quarter)", 12, "#333333")],
        "instances": ["none:acquirer:nk", "sum:small_merchant_fee:qk", "avg:median_of_12:qk", "avg:plan_rate:qk"],
        "sorts": [("none:acquirer:nk", "DESC", "sum:small_merchant_fee:qk")],
        "encodings": [("lod", "avg:median_of_12:qk"), ("lod", "avg:plan_rate:qk")],
        "reflines": [
            {"id": "refline0", "axis": "sum:small_merchant_fee:qk", "value": "avg:median_of_12:qk", "label": "Median <Value>", "z": 1},
            {"id": "refline1", "axis": "sum:small_merchant_fee:qk", "value": "avg:plan_rate:qk", "label": "Plan <Value>", "z": 2},
        ],
        "mark_fmt": {"mark-labels-show": "true", "size": "0.6"},
        "rows": "none:acquirer:nk", "cols": "sum:small_merchant_fee:qk",
        "style": [],
    },
    {
        "name": "Debit share trend", "ds": "mix", "mark": "Line",
        "title": [("Debit share of card purchase value, Australian-issued cards (monthly and 12-month average)", 12, "#333333")],
        "instances": ["none:month:qk", "none:series:nk", "sum:debit_share:qk"],
        "encodings": [("color", "none:series:nk")],
        "mark_fmt": {},
        "rows": "sum:debit_share:qk", "cols": "none:month:qk",
        "style": [SERIES_COLORS],
    },
]


# print / PDF: landscape, one page per sheet
PRINT_OPTS = "export-orientation='landscape' export-scale-mode-auto='false'"

# row header widths (px) so long labels are not cut
HEADER_W = {
    "Scenario heatmap": [("none:turnover_label:nk", 150)],
    "Sensitivity tornado": [("none:input:nk", 270)],
    "Acquirer fees": [("none:acquirer:nk", 150)],
}


def text_zone(zid, runs, x, y, w, h, fixed=None):
    attrs = "h='%d' id='%d' type-v2='text' w='%d' x='%d' y='%d'" % (h, zid, w, x, y)
    if fixed:
        attrs = "fixed-size='%d' is-fixed='true' " % fixed + attrs
    s = ["<zone %s>" % attrs, "  <formatted-text>"]
    for txt, size, bold, color in runs:
        s.append("    <run bold='%s' fontcolor='%s' fontsize='%d'>%s</run>" % ("true" if bold else "false", color, size, escape(txt)))
    s += ["  </formatted-text>", "  <zone-style>", "    <format attr='border-style' value='none' />",
          "    <format attr='margin' value='6' />", "  </zone-style>", "</zone>"]
    return s


def sheet_zone(zid, name, x, y, w, h, fixed=None, show_title=True, bg=None):
    attrs = "h='%d' id='%d' name=%s w='%d' x='%d' y='%d'" % (h, zid, a(name), w, x, y)
    if not show_title:
        attrs += " show-title='false'"
    if fixed:
        attrs = "fixed-size='%d' is-fixed='true' " % fixed + attrs
    s = ["<zone %s>" % attrs, "  <zone-style>", "    <format attr='border-style' value='solid' />",
         "    <format attr='border-color' value='#e6e6e6' />", "    <format attr='border-width' value='1' />",
         "    <format attr='margin' value='6' />", "    <format attr='padding' value='6' />"]
    if bg:
        s.append("    <format attr='background-color' value='%s' />" % bg)
    s += ["  </zone-style>", "</zone>"]
    return s


def param_zone(zid, pname, x, y, w, h):
    return ["<zone h='%d' id='%d' mode='compact' param='[Parameters].[%s]' type-v2='paramctrl' w='%d' x='%d' y='%d'>" % (h, zid, pname, w, x, y),
            "  <zone-style>", "    <format attr='border-style' value='none' />", "    <format attr='margin' value='6' />", "  </zone-style>",
            "</zone>"]


def legend_zone(zid, sheet, ds_key, field, x, y, w, h):
    return ["<zone fixed-size='34' friendly-name='Color Legend' h='%d' id='%d' is-fixed='true' leg-item-layout='horz' name=%s "
            "pane-specification-id='0' param='[%s].[%s]' show-title='false' type-v2='color' w='%d' x='%d' y='%d'>" % (h, zid, a(sheet), DS[ds_key][0], field, w, x, y),
            "  <zone-style>", "    <format attr='border-style' value='none' />", "    <format attr='margin' value='4' />", "  </zone-style>",
            "</zone>"]


def flow(zid, param, x, y, w, h, children, fixed=None):
    attrs = "h='%d' id='%d' param='%s' type-v2='layout-flow' w='%d' x='%d' y='%d'" % (h, zid, param, w, x, y)
    if fixed:
        attrs = "fixed-size='%d' is-fixed='true' " % fixed + attrs
    s = ["<zone %s>" % attrs]
    for c in children:
        s += ["  " + line for line in c]
    s.append("</zone>")
    return s


W, H = 1600, 900


def u(px, total):
    return int(round(px * 100000 / total))


def dash1():
    rows = []
    zid = [10]

    def nid():
        zid[0] += 1
        return zid[0]

    y = 0
    title = text_zone(nid(), [
        ("What the RBA surcharge ban costs a Sydney café\n", 20, True, "#333333"),
        ("Card surcharges ended on 1 October 2026 and interchange caps fell. Choose a café profile below. "
         "Public RBA data and labelled assumptions only, not KPay data. Analysis: Owen Tsai.", 11, False, GREY)],
        0, u(y, H), 100000, u(70, H), fixed=70)
    y += 70
    params = [param_zone(nid(), p[0], u(i * 400, W), u(y, H), 25000, u(70, H)) for i, p in enumerate(PARAMS)]
    prow = flow(nid(), "horz", 0, u(y, H), 100000, u(70, H), params, fixed=70)
    y += 70
    kpis = [sheet_zone(nid(), ws["name"], u(i * 400, W), u(y, H), 25000, u(120, H), show_title=True,
                       fixed=400 if i < 3 else None) for i, ws in enumerate(WORKSHEETS[:4])]
    krow = flow(nid(), "horz", 0, u(y, H), 100000, u(120, H), kpis, fixed=120)
    y += 120
    main_h = H - y - 95
    main = flow(nid(), "horz", 0, u(y, H), 100000, u(main_h, H), [
        sheet_zone(nid(), "Scenario heatmap", 0, u(y, H), 45000, u(main_h, H), fixed=720),
        flow(nid(), "vert", 45000, u(y, H), 55000, u(main_h, H), [
            sheet_zone(nid(), "Sensitivity tornado", 45000, u(y, H), 55000, u(main_h - 34, H)),
            legend_zone(nid(), "Sensitivity tornado", "tor", "none:case:nk", 45000, u(y + main_h - 34, H), 55000, u(34, H)),
        ]),
    ])
    y += main_h
    foot = text_zone(nid(), [
        ("How to read this page. ", 9, True, GREY),
        ("Net annual change = card cost after the reform minus the net card cost before (fees paid less surcharge collected); a positive number means the café pays more. "
         "Price rise needed keeps profit unchanged. Change per card order assumes an A$20 average ticket (labelled assumption). "
         "Interchange saving passed on: the wholesale saving on this card mix is 0.098 percentage points of card sales, times the share the payments provider passes on. "
         "Inputs with no effect on the result (plan rate before the reform, average ticket) are left out of the sensitivity chart.\n", 9, False, GREY),
        ("Sources: RBA Review of Merchant Card Payment Costs and Surcharging, Conclusions Paper (March 2026); RBA statistical tables C10 and C12. Public data only, not KPay data.", 9, False, GREY)],
        0, u(y, H), 100000, u(95, H), fixed=95)
    root = flow(nid(), "vert", 0, 0, 100000, 100000, [title, prow, krow, main, foot])
    return root


def dash2():
    zid = [100]

    def nid():
        zid[0] += 1
        return zid[0]

    y = 0
    title = text_zone(nid(), [
        ("Market context: card mix and small-merchant fees\n", 20, True, "#333333"),
        ("Left: debit share of card purchase value on Australian-issued cards, monthly from August 2002 to September 2026 (RBA tables C1.1 and C2.1). "
         "Right: average cost of card acceptance for small merchants at each of 12 large acquirers, September 2026 quarter (RBA table C10). "
         "Public RBA data only, not KPay data. Analysis: Owen Tsai.", 11, False, GREY)],
        0, 0, 100000, u(90, H), fixed=90)
    y += 90
    main_h = H - y - 80
    main = flow(nid(), "horz", 0, u(y, H), 100000, u(main_h, H), [
        flow(nid(), "vert", 0, u(y, H), 50000, u(main_h, H), [
            sheet_zone(nid(), "Debit share trend", 0, u(y, H), 50000, u(main_h - 34, H)),
            legend_zone(nid(), "Debit share trend", "mix", "none:series:nk", 0, u(y + main_h - 34, H), 50000, u(34, H)),
        ], fixed=800),
        sheet_zone(nid(), "Acquirer fees", 50000, u(y, H), 50000, u(main_h, H)),
    ])
    y += main_h
    foot = text_zone(nid(), [
        ("Why it matters for the café: ", 9, True, GREY),
        ("the reform saves about 0.098 percentage points of card sales on this card mix, while fees across acquirers differ by up to 0.68 percentage points. "
         "Choosing the provider matters more than the reform saving. Debit share rose from 30.5% in August 2002 to 59.4% in September 2026 (12-month average 59.3%). "
         "Reference lines: median of 12 acquirers (1.025%) and the model's 1.4% single-rate plan.\n", 9, False, GREY),
        ("Sources: RBA statistical tables C1.1, C2.1 and C10; RBA Review of Merchant Card Payment Costs and Surcharging, Conclusions Paper (March 2026). Public data only, not KPay data.", 9, False, GREY)],
        0, u(y, H), 100000, u(80, H), fixed=80)
    return flow(nid(), "vert", 0, 0, 100000, 100000, [title, main, foot])


def dashboard_xml(name, root):
    s = ["    <dashboard name=%s>" % a(name),
         "      <layout-options %s />" % PRINT_OPTS,
         "      <style />",
         "      <size maxheight='%d' maxwidth='%d' minheight='%d' minwidth='%d' sizing-mode='fixed' />" % (H, W, H, W),
         "      <zones>",
         "        <zone h='100000' id='%d' type-v2='layout-basic' w='100000' x='0' y='0'>" % (1 if name.startswith("Cafe") else 2)]
    s += ["          " + line for line in root]
    s += ["        </zone>", "      </zones>", "      <simple-id uuid='%s' />" % sid(), "    </dashboard>"]
    return "\n".join(s)


DASH_SHEETS = {
    "Cafe impact": ["KPI net annual change", "KPI price rise needed", "KPI change per card order",
                    "KPI saving passed on", "Scenario heatmap", "Sensitivity tornado"],
    "Market context": ["Debit share trend", "Acquirer fees"],
}


def windows_xml(dash_names):
    s = ["  <windows source-height='30'>"]
    for i, d in enumerate(dash_names):
        s += ["    <window class='dashboard'%s name=%s>" % (" maximized='true'" if i == 0 else "", a(d)),
              "      <viewpoints>"]
        for sheet in DASH_SHEETS[d]:
            s += ["        <viewpoint name=%s>" % a(sheet), "          <zoom type='entire-view' />", "        </viewpoint>"]
        s += ["      </viewpoints>", "      <active id='-1' />", "      <simple-id uuid='%s' />" % sid(), "    </window>"]
    for ws in WORKSHEETS:
        hidden = " hidden='true'" if ws["name"].startswith("KPI") else ""
        s += ["    <window class='worksheet'%s name=%s>" % (hidden, a(ws["name"])),
              "      <cards>",
              "        <edge name='left'>", "          <strip size='160'>", "            <card type='pages' />",
              "            <card type='filters' />", "            <card type='marks' />", "          </strip>", "        </edge>",
              "        <edge name='top'>", "          <strip size='2147483647'>", "            <card type='columns' />", "          </strip>",
              "          <strip size='2147483647'>", "            <card type='rows' />", "          </strip>",
              "          <strip size='31'>", "            <card type='title' />", "          </strip>", "        </edge>",
              "      </cards>", "      <viewpoint>", "        <zoom type='entire-view' />", "      </viewpoint>",
              "      <simple-id uuid='%s' />" % sid(), "    </window>"]
    s.append("  </windows>")
    return "\n".join(s)


def build(data_dir, out):
    prepare_data()
    parts = ["<?xml version='1.0' encoding='utf-8' ?>",
             "<workbook original-version='18.1' source-build='2026.3.2' source-platform='mac' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>",
             "  <document-format-change-manifest>",
             "    <_.fcp.ObjectModelEncapsulateLegacy.true...ObjectModelEncapsulateLegacy />",
             "    <_.fcp.ObjectModelTableType.true...ObjectModelTableType />",
             "    <_.fcp.SchemaViewerObjectModel.true...SchemaViewerObjectModel />",
             "    <SheetIdentifierTracking />",
             "    <SortTagCleanup />",
             "    <WindowsPersistSimpleIdentifiers />",
             "  </document-format-change-manifest>",
             "  <preferences>",
             "    <preference name='ui.encoding.shelf.height' value='24' />",
             "    <preference name='ui.shelf.height' value='26' />",
             "  </preferences>",
             "  <datasources>",
             "    <datasource hasconnection='false' inline='true' name='Parameters' version='18.1'>",
             "      <aliases enabled='yes' />"]
    parts += [param_xml(p, "      ") for p in PARAMS]
    parts.append("    </datasource>")
    parts += [datasource_xml(k, data_dir) for k in ("scen", "tor", "acq", "mix")]
    parts.append("  </datasources>")
    parts.append("  <worksheets>")
    parts += [worksheet_xml(ws) for ws in WORKSHEETS]
    parts.append("  </worksheets>")
    parts.append("  <dashboards>")
    parts.append(dashboard_xml("Cafe impact", dash1()))
    parts.append(dashboard_xml("Market context", dash2()))
    parts.append("  </dashboards>")
    parts.append(windows_xml(["Cafe impact", "Market context"]))
    parts.append("</workbook>")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(parts) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True, help="folder Tableau reads the CSV files from: absolute, or relative to the workbook (for example data)")
    ap.add_argument("--out", default=os.path.join(HERE, "rba_cafe_card_cost.twb"))
    args = ap.parse_args()
    build(args.data_dir, args.out)
    print("wrote", args.out)
