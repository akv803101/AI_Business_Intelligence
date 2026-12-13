#!/bin/sh
# Starts Tableau's official connector (MCP server) for Claude Code, using the Tableau settings in .env.
# The token stays in .env only; this script passes it to the connector as environment variables.
cd "$(dirname "$0")"
get() { grep "^$1=" .env | head -1 | cut -d= -f2-; }
URL="$(get TABLEAU_SITE_URL)"
export SERVER="$(printf '%s' "$URL" | sed -E 's#^(https://[^/#]+).*#\1#')"
export SITE_NAME="$(printf '%s' "$URL" | sed -E 's#.*/site/([^/]+).*#\1#')"
export PAT_NAME="$(get TABLEAU_PAT_NAME)"
export PAT_VALUE="$(get TABLEAU_PAT_SECRET)"
export TRANSPORT=stdio
exec npx -y @tableau/mcp-server@latest
