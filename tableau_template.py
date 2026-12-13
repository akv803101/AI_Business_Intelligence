"""Write a starting workbook (template) that points at a data source already published on Tableau Cloud,
so tableau_build.py can generate the dashboard without opening Tableau Desktop.

  FLOW_WORKSPACE=<name> python tableau_template.py "<published data source name>"

Column types come from the workspace profile (profile.json). Output: <workspace>/tableau_template.twb
"""
import json, os, re, sys, uuid
import tableau_rest
from flow import WORK, active_profile
from xml.sax.saxutils import escape

ATTR = {"'": "&apos;", '"': "&quot;"}
a = lambda s: escape(str(s), ATTR)


def tableau_type(name, sf_type):
    t = sf_type.upper()
    if t.startswith("DATE"): return "date", 133
    if t.startswith("TIMESTAMP"): return "datetime", 135
    if t.startswith(("NUMBER", "FIXED", "DECIMAL", "FLOAT", "REAL", "DOUBLE")):
        return ("real", 5) if any(w in name for w in ("AMOUNT", "RATE", "SHARE", "SCORE")) else ("integer", 20)
    return "string", 129


def main(ds_name):
    t = tableau_rest.Tableau()
    ds = next((d for d in t.call("GET", "/datasources")["datasources"].get("datasource", []) if d["name"] == ds_name), None)
    if not ds:
        sys.exit(f"No published data source named '{ds_name}'. Publish it first (tableau_publish_extract.py).")
    host = re.sub(r"^https://", "", t.server)
    proxy = "sqlproxy." + uuid.uuid4().hex[:28]
    cols = [(c["name"], *tableau_type(c["name"], c["type"])) for c in active_profile()["columns"]]
    meta = "".join(
        f"<metadata-record class='column'><remote-name>{n}</remote-name><remote-type>{rt}</remote-type>"
        f"<local-name>[{n}]</local-name><parent-name>[sqlproxy]</parent-name><remote-alias>{n}</remote-alias>"
        f"<ordinal>{i + 1}</ordinal><layered>true</layered><local-type>{lt}</local-type>"
        f"<aggregation>{'Sum' if lt in ('real', 'integer') else 'Year' if lt in ('date', 'datetime') else 'Count'}</aggregation>"
        f"<contains-null>true</contains-null></metadata-record>" for i, (n, lt, rt) in enumerate(cols))
    cmap = "".join(f"<map key='[{n}]' value='[sqlproxy].[{n}]' />" for n, _, _ in cols)
    columns = ""
    for n, lt, _ in cols:
        measure = lt in ("real", "integer")
        role, typ = ("measure", "quantitative") if measure else ("dimension", "ordinal" if lt in ("date", "datetime") else "nominal")
        agg = "Sum" if measure else "Year" if lt in ("date", "datetime") else "Count"
        columns += (f"<column aggregation='{agg}' caption='{a(n.replace('_', ' ').title())}' datatype='{lt}' "
                    f"default-type='{typ}' name='[{n}]' pivot='key' role='{role}' type='{typ}' user-datatype='{lt}' "
                    f"visual-totals='Default' />")
    # source-build is required by Tableau Desktop; 2026.2 is the oldest version this project opens in
    xml = (f"<?xml version='1.0' encoding='utf-8' ?>\n<workbook original-version='18.1' "
           f"source-build='2026.2.0 (20262.26.0603.1643)' version='18.1' "
           f"xml:base='{t.server}' xmlns:user='http://www.tableausoftware.com/xml/user'>"
           f"<preferences /><datasources><datasource caption='{a(ds_name)}' inline='true' name='{proxy}' version='18.1'>"
           f"<repository-location derived-from='{t.server}/t/{t.site_url}/datasources/{ds['contentUrl']}?rev=1.0' "
           f"id='{ds['contentUrl']}' path='/t/{t.site_url}/datasources' revision='1.0' site='{t.site_url}' />"
           f"<connection channel='https' class='sqlproxy' dbname='{ds['contentUrl']}' directory='dataserver' port='443' "
           f"server='{host}' server-ds-friendly-name='{a(ds_name)}' username=''>"
           f"<relation name='sqlproxy' table='[sqlproxy]' type='table' /><metadata-records>{meta}</metadata-records>"
           f"<cols>{cmap}</cols></connection><aliases enabled='yes' />{columns}</datasource></datasources>"
           f"<worksheets></worksheets></workbook>\n")
    import xml.dom.minidom as md
    md.parseString(xml.encode("utf-8"))
    out = os.path.join(WORK, "tableau_template.twb")
    open(out, "w", encoding="utf-8").write(xml)
    print(f"Wrote {os.path.relpath(out)}: points at published data source '{ds_name}' ({len(cols)} columns)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1])
