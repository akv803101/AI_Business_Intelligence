"""Copy a Snowflake view into a Tableau extract (.hyper) and publish it to Tableau Cloud as a data source.

  python tableau_publish_extract.py VW_CLAIMS_BAS "Lakeside Health claims" [project]

Reads Snowflake with the read-only login from .env (key file), writes <view>.hyper in the workspace, and publishes
it with the Tableau token from .env (TABLEAU_SITE_URL, TABLEAU_PAT_NAME, TABLEAU_PAT_SECRET). Safe to run again:
it overwrites the data source. Run it again whenever the Snowflake data changes (that is the "refresh").
"""
import os, sys, uuid, warnings
warnings.filterwarnings("ignore")
from tableauhyperapi import (HyperProcess, Telemetry, Connection, CreateMode, TableDefinition, TableName,
                             SqlType, Inserter, NOT_NULLABLE, NULLABLE)
import aiconn, tableau_rest

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "workspaces", os.environ["FLOW_WORKSPACE"]) if os.environ.get("FLOW_WORKSPACE") else HERE


def hyper_type(t, scale):
    t = t.upper()
    if t in ("DATE",): return SqlType.date()
    if t.startswith("TIMESTAMP"): return SqlType.timestamp()
    if t in ("FIXED", "NUMBER", "DECIMAL"):
        return SqlType.big_int() if not scale else SqlType.numeric(18, scale)
    if t in ("REAL", "FLOAT", "DOUBLE"): return SqlType.double()
    if t == "BOOLEAN": return SqlType.bool()
    return SqlType.text()


def build_extract(view, path):
    env = tableau_rest.load_env()
    conn = aiconn.snowflake_connect(env)
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM {view}")
    desc = cur.description            # name, type_code, display_size, internal_size, precision, scale, null_ok
    from snowflake.connector.constants import FIELD_ID_TO_NAME
    cols = [(d[0], hyper_type(FIELD_ID_TO_NAME[d[1]], d[5] or 0)) for d in desc]
    rows = cur.fetchall()
    conn.close()
    table = TableDefinition(TableName("Extract", "Extract"),
                            [TableDefinition.Column(n, t, NULLABLE) for n, t in cols])
    with HyperProcess(telemetry=Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp:
        with Connection(hp.endpoint, path, CreateMode.CREATE_AND_REPLACE) as hc:
            hc.catalog.create_schema("Extract")
            hc.catalog.create_table(table)
            with Inserter(hc, table) as ins:
                ins.add_rows(rows)
                ins.execute()
    return len(rows), [n for n, _ in cols]


def publish(path, name, project_name="default"):
    t = tableau_rest.Tableau()
    projects = t.call("GET", "/projects")["projects"].get("project", [])
    proj = next((p for p in projects if p["name"] == project_name), None)
    if not proj:
        sys.exit(f"No project named {project_name} on the site")
    boundary = uuid.uuid4().hex
    payload = (f'<tsRequest><datasource name="{name}"><project id="{proj["id"]}"/></datasource></tsRequest>').encode()
    data = open(path, "rb").read()
    body = b"".join([
        f"--{boundary}\r\nContent-Disposition: name=\"request_payload\"\r\nContent-Type: text/xml\r\n\r\n".encode(), payload,
        f"\r\n--{boundary}\r\nContent-Disposition: name=\"tableau_datasource\"; filename=\"{os.path.basename(path)}\"\r\n"
        f"Content-Type: application/octet-stream\r\n\r\n".encode(), data, f"\r\n--{boundary}--\r\n".encode()])
    out = t.call("POST", "/datasources?datasourceType=hyper&overwrite=true", raw=body,
                 headers={"Content-Type": f"multipart/mixed; boundary={boundary}"})
    return out["datasource"]


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    view, name = sys.argv[1], sys.argv[2]
    project = sys.argv[3] if len(sys.argv) > 3 else "default"
    path = os.path.join(WORK, f"{view.lower()}.hyper")
    n, cols = build_extract(view, path)
    print(f"Extract: {n:,} rows, {len(cols)} columns -> {os.path.relpath(path, HERE)}")
    ds = publish(path, name, project)
    print(f"Published data source '{ds['name']}' (id {ds['id']}) to project {project}")
