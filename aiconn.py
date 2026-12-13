"""Shared connections for the flow: the Snowflake login and the AI model.

Snowflake
  Key-pair login (recommended; Snowflake blocks password logins for service users):
      SNOWFLAKE_PRIVATE_KEY_FILE=/full/path/to/keys/your_key.p8
  Password login (older accounts only): leave SNOWFLAKE_PRIVATE_KEY_FILE empty and set SNOWFLAKE_PASSWORD.

AI model (used for KPI suggestions, the dashboard summary and the `ask` chatbot)
  LLM_PROVIDER=anthropic           (default) uses LLM_API_KEY, or ANTHROPIC_API_KEY if that is the one set
  LLM_PROVIDER=openai_compatible   any provider with an OpenAI-style /chat/completions API:
      LLM_BASE_URL  e.g. https://api.openai.com/v1, https://api.groq.com/openai/v1, https://openrouter.ai/api/v1,
                    https://generativelanguage.googleapis.com/v1beta/openai, or http://localhost:11434/v1 (Ollama)
      LLM_API_KEY   that provider's key (not needed for Ollama on your own laptop)
      LLM_MODEL     the model name that provider uses
"""
import json, sys, urllib.request, urllib.error

ANTHROPIC_DEFAULT_MODEL = "claude-sonnet-5-5"


def snowflake_account(e):
    return (e["SNOWFLAKE_ACCOUNT"].strip().removeprefix("https://").removesuffix("/")
            .removesuffix(".snowflakecomputing.com"))


def snowflake_connect(e):
    """Open a Snowflake connection from the .env settings (key file if set, else password)."""
    import snowflake.connector
    key = e.get("SNOWFLAKE_PRIVATE_KEY_FILE", "").strip()
    auth = {"private_key_file": key} if key else {"password": e.get("SNOWFLAKE_PASSWORD", "")}
    return snowflake.connector.connect(
        account=snowflake_account(e), user=e["SNOWFLAKE_USER"], warehouse=e["SNOWFLAKE_WAREHOUSE"],
        role=e["SNOWFLAKE_ROLE"], database=e["SNOWFLAKE_DATABASE"], schema=e["SNOWFLAKE_SCHEMA"], **auth)


def snowflake_login_set(e):
    """True when either a key file or a password is configured."""
    return bool(e.get("SNOWFLAKE_PRIVATE_KEY_FILE", "").strip() or e.get("SNOWFLAKE_PASSWORD", "").strip())


def llm_settings(e):
    provider = (e.get("LLM_PROVIDER", "").strip() or "anthropic").lower()
    if provider == "anthropic":
        key = e.get("LLM_API_KEY", "").strip() or e.get("ANTHROPIC_API_KEY", "").strip()
        model = e.get("LLM_MODEL", "").strip() or e.get("ANTHROPIC_MODEL", "").strip() or ANTHROPIC_DEFAULT_MODEL
        return {"provider": provider, "key": key, "model": model, "base": "https://api.anthropic.com/v1"}
    if provider in ("openai_compatible", "openai"):
        return {"provider": "openai_compatible", "key": e.get("LLM_API_KEY", "").strip(),
                "model": e.get("LLM_MODEL", "").strip(), "base": e.get("LLM_BASE_URL", "").strip().rstrip("/")}
    return {"provider": provider, "key": "", "model": "", "base": ""}


def llm_problem(e):
    """None if the AI model is configured, else a plain-English reason."""
    s = llm_settings(e)
    if s["provider"] == "anthropic":
        return None if s["key"] else "No AI key: set LLM_API_KEY (or ANTHROPIC_API_KEY) in .env"
    if s["provider"] != "openai_compatible":
        return f"LLM_PROVIDER={s['provider']} is not supported; use anthropic or openai_compatible"
    if not s["base"] or not s["model"]:
        return "LLM_PROVIDER=openai_compatible needs LLM_BASE_URL and LLM_MODEL in .env"
    local = "localhost" in s["base"] or "127.0.0.1" in s["base"]
    return None if (s["key"] or local) else "LLM_PROVIDER=openai_compatible needs LLM_API_KEY (except for a local model)"


def llm_complete(e, messages, system="", max_tokens=4000, timeout=240):
    """Send a prompt (string) or chat history [{role, content}, ...]; return the reply text."""
    problem = llm_problem(e)
    if problem:
        sys.exit(problem)
    s = llm_settings(e)
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    if s["provider"] == "anthropic":
        body = {"model": s["model"], "max_tokens": max_tokens, "messages": messages}
        if system:
            body["system"] = system
        url = s["base"] + "/messages"
        headers = {"content-type": "application/json", "x-api-key": s["key"], "anthropic-version": "2023-06-01"}
    else:
        body = {"model": s["model"], "max_tokens": max_tokens,
                "messages": ([{"role": "system", "content": system}] if system else []) + messages}
        url = s["base"] + "/chat/completions"
        headers = {"content-type": "application/json"}
        if s["key"]:
            headers["authorization"] = f"Bearer {s['key']}"
    req = urllib.request.Request(url, method="POST", data=json.dumps(body).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            out = json.loads(r.read())
    except urllib.error.HTTPError as err:
        sys.exit(f"AI API ({s['provider']}) -> {err.code}: {err.read().decode()[:300]}")
    except urllib.error.URLError as err:
        sys.exit(f"AI API ({s['provider']}) could not be reached at {s['base']}: {err.reason}")
    if s["provider"] == "anthropic":
        if out.get("stop_reason") == "max_tokens":
            sys.exit("The AI response was cut off (max_tokens)")
        return "".join(b["text"] for b in out["content"] if b["type"] == "text")
    choice = out["choices"][0]
    if choice.get("finish_reason") == "length":
        sys.exit("The AI response was cut off (max_tokens)")
    return choice["message"]["content"] or ""


def metabase_db_id(databases, e):
    """The Metabase database for this project: the Snowflake one whose database name matches SNOWFLAKE_DATABASE
    (several Snowflake connections can live side by side), else the first Snowflake one."""
    snow = [d for d in databases if d["engine"] == "snowflake"]
    want = e.get("SNOWFLAKE_DATABASE", "").strip().upper()
    match = [d for d in snow if str((d.get("details") or {}).get("db", "")).upper() == want]
    if not (match or snow):
        sys.exit("No Snowflake database in Metabase yet. Run: python metabase_setup.py")
    return (match or snow)[0]["id"]


def metabase_snowflake_details(e):
    """Connection details Metabase needs for Snowflake (key pair if a key file is set, else password)."""
    import base64, os
    d = {"account": snowflake_account(e), "user": e["SNOWFLAKE_USER"], "warehouse": e["SNOWFLAKE_WAREHOUSE"],
         "db": e["SNOWFLAKE_DATABASE"], "role": e["SNOWFLAKE_ROLE"]}
    key = e.get("SNOWFLAKE_PRIVATE_KEY_FILE", "").strip()
    if key:
        pem = open(os.path.expanduser(key), "rb").read()
        d.update({"auth-mode": "key-pair", "private-key-options": "uploaded",
                  "private-key-value": "data:application/octet-stream;base64," + base64.b64encode(pem).decode()})
    else:
        d.update({"auth-mode": "password", "password": e.get("SNOWFLAKE_PASSWORD", "")})
    return d
