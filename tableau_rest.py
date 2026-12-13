"""Tiny Tableau Cloud REST client (no extra packages). Signs in with a Personal Access Token from .env:
  TABLEAU_SITE_URL   e.g. https://prod-in-a.online.tableau.com/#/site/mysite/home  (server and site are read from it)
  TABLEAU_PAT_NAME, TABLEAU_PAT_SECRET
"""
import json, os, re, urllib.request, urllib.error

API = "3.24"
HERE = os.path.dirname(os.path.abspath(__file__))


def load_env():
    env = {}
    for line in open(os.path.join(HERE, ".env")):
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.rstrip("\n").split("=", 1)
            env[k] = v.strip()
    return env


def server_and_site(env):
    url = env.get("TABLEAU_SITE_URL", "")
    m = re.match(r"(https://[^/#]+)/?#?/site/([^/]+)", url)
    if not m:
        raise SystemExit("Set TABLEAU_SITE_URL in .env, e.g. https://prod-in-a.online.tableau.com/#/site/mysite/home")
    return m.group(1), m.group(2)


class Tableau:
    def __init__(self, env=None):
        env = env or load_env()
        self.server, self.site_url = server_and_site(env)
        body = {"credentials": {"personalAccessTokenName": env["TABLEAU_PAT_NAME"],
                                "personalAccessTokenSecret": env["TABLEAU_PAT_SECRET"],
                                "site": {"contentUrl": self.site_url}}}
        out = self.call("POST", "/auth/signin", body, auth=False)
        self.token = out["credentials"]["token"]
        self.site_id = out["credentials"]["site"]["id"]
        self.user_id = out["credentials"]["user"]["id"]

    def call(self, method, path, body=None, auth=True, raw=None, headers=None):
        url = f"{self.server}/api/{API}" + (path if path.startswith("/auth") or not auth else f"/sites/{self.site_id}{path}")
        h = {"Accept": "application/json"}
        if auth:
            h["X-Tableau-Auth"] = self.token
        data = raw
        if body is not None:
            data, h["Content-Type"] = json.dumps(body).encode(), "application/json"
        h.update(headers or {})
        req = urllib.request.Request(url, method=method, data=data, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                txt = r.read()
                return json.loads(txt) if txt else {}
        except urllib.error.HTTPError as e:
            raise SystemExit(f"Tableau {method} {path} -> {e.code}: {e.read().decode()[:400]}")

    def vds(self, endpoint, body):
        """VizQL Data Service (query a published data source)."""
        req = urllib.request.Request(f"{self.server}/api/v1/vizql-data-service/{endpoint}", method="POST",
                                     data=json.dumps(body).encode(),
                                     headers={"X-Tableau-Auth": self.token, "Content-Type": "application/json",
                                              "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise SystemExit(f"VizQL Data Service {endpoint} -> {e.code}: {e.read().decode()[:400]}")


def publish_workbook(t, path, name, project_name="default"):
    """Publish a .twb that uses published data sources (no credentials needed). Overwrites a workbook of that name."""
    import uuid as _uuid
    proj = next(p for p in t.call("GET", "/projects")["projects"]["project"] if p["name"] == project_name)
    b = _uuid.uuid4().hex
    payload = (f'<tsRequest><workbook name="{name}" showTabs="false"><project id="{proj["id"]}"/></workbook></tsRequest>').encode()
    body = b"".join([
        f"--{b}\r\nContent-Disposition: name=\"request_payload\"\r\nContent-Type: text/xml\r\n\r\n".encode(), payload,
        f"\r\n--{b}\r\nContent-Disposition: name=\"tableau_workbook\"; filename=\"{os.path.basename(path)}\"\r\n"
        "Content-Type: application/octet-stream\r\n\r\n".encode(), open(path, "rb").read(), f"\r\n--{b}--\r\n".encode()])
    return t.call("POST", "/workbooks?workbookType=twb&overwrite=true", raw=body,
                  headers={"Content-Type": f"multipart/mixed; boundary={b}"})["workbook"]


def view_image(t, view_id, out_path):
    req = urllib.request.Request(f"{t.server}/api/{API}/sites/{t.site_id}/views/{view_id}/image?resolution=high&maxAge=1",
                                 headers={"X-Tableau-Auth": t.token})
    with urllib.request.urlopen(req, timeout=300) as r:
        open(out_path, "wb").write(r.read())
