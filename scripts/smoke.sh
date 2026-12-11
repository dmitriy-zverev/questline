#!/usr/bin/env bash
# Smoke-test the running API with curl: auth, refresh rotation, quest-templates.
#
#   ./scripts/smoke.sh
#   BASE_URL=https://questline.dvzverev.ru/api ./scripts/smoke.sh
#
# Every run registers a fresh user, so it is safe to repeat against a dev database.
set -euo pipefail

BASE_URL="${BASE_URL:-http://localhost:8000}"
EMAIL="smoke-$(date +%s)-$RANDOM@example.com"
PASSWORD="correct horse battery"
JAR="$(mktemp)"
NO_COOKIE_JAR="$(mktemp)"
BODY_FILE="$(mktemp)"
trap 'rm -f "$JAR" "$NO_COOKIE_JAR" "$BODY_FILE"' EXIT

fails=0
AUTH_HEADER=""

pass() { printf '  ok    %s\n' "$1"; }
fail() {
    printf '  FAIL  %s\n' "$1"
    [ -n "${2-}" ] && printf '        %s\n' "$2"
    fails=$((fails + 1))
}

# jar_cookie_header JAR: a Cookie header built from the jar.
# curl would only send the refresh cookie to /api/auth, which does not match an API
# mounted at the root, so the value is forwarded explicitly.
jar_cookie_header() {
    local line pair=""
    while IFS= read -r line; do
        line=${line#\#HttpOnly_}
        [ "${line:0:1}" = "#" ] && continue
        set -- $line
        [ $# -ge 7 ] || continue
        [ "$6" = "refresh_token" ] && pair="$6=$7"
    done < "$1"
    printf '%s' "$pair"
}

# request METHOD PATH [JSON_BODY] [COOKIE_JAR] -> STATUS, BODY
request() {
    local method=$1 path=$2 body=${3-} jar=${4:-$JAR}
    local args=(-sS -o "$BODY_FILE" -w '%{http_code}' -X "$method" "$BASE_URL$path" -b "$jar" -c "$jar")
    [ -n "$AUTH_HEADER" ] && args+=(-H "$AUTH_HEADER")
    local cookie
    cookie=$(jar_cookie_header "$jar")
    [ -n "$cookie" ] && args+=(-H "Cookie: $cookie")
    [ -n "$body" ] && args+=(-H 'content-type: application/json' -d "$body")
    STATUS=$(curl "${args[@]}")
    BODY=$(cat "$BODY_FILE")
}

# json_field NAME: print a top-level field of $BODY (empty when absent).
json_field() {
    printf '%s' "$BODY" | python3 -c 'import json, sys; print(json.load(sys.stdin).get(sys.argv[1], ""))' "$1"
}

list_has_id() {
    printf '%s' "$BODY" | python3 -c \
        'import json, sys; print(sys.argv[1] in [str(i["id"]) for i in json.load(sys.stdin)["items"]])' "$1"
}

expect() {
    local expected=$1 name=$2
    if [ "$STATUS" = "$expected" ]; then
        pass "$name"
    else
        fail "$name" "expected HTTP $expected, got $STATUS: $BODY"
    fi
}

printf 'API smoke test against %s\n' "$BASE_URL"

# --- auth --------------------------------------------------------------------

request POST /auth/register "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}"
expect 201 "register returns 201"
ACCESS=$(json_field access_token)
if [ -n "$ACCESS" ]; then pass "register returns an access token"; else fail "register returns an access token"; fi
if printf '%s' "$BODY" | grep -q refresh_token; then
    fail "register keeps the refresh token out of the body"
else
    pass "register keeps the refresh token out of the body"
fi

AUTH_HEADER="authorization: Bearer $ACCESS"

request GET /auth/me
expect 200 "me returns 200 with the access token"
if [ "$(json_field email)" = "$EMAIL" ]; then pass "me returns the registered email"; else fail "me returns the registered email" "got $(json_field email)"; fi

AUTH_HEADER=""
request GET /auth/me "" "$NO_COOKIE_JAR"
expect 401 "me without a token is 401"

# Refresh rotates the cookie; the new access token must work.
request POST /auth/refresh "" "$NO_COOKIE_JAR"
expect 401 "refresh without a cookie is 401"

request POST /auth/refresh
expect 200 "refresh returns 200 with the cookie"
REFRESHED=$(json_field access_token)
AUTH_HEADER="authorization: Bearer $REFRESHED"
request GET /auth/me
if [ "$STATUS" = "200" ]; then
    pass "the refreshed access token works"
else
    fail "the refreshed access token works" "$BODY"
fi

# --- quest templates ---------------------------------------------------------

request POST /quest-templates '{"title":"Read 20 pages","notes":"photo of the last page","xp_reward":20}'
expect 201 "create quest template returns 201"
TEMPLATE_ID=$(json_field id)
if [ -n "$TEMPLATE_ID" ]; then pass "create returns the template id"; else fail "create returns the template id"; fi
if [ "$(json_field title)" = "Read 20 pages" ] && [ "$(json_field xp_reward)" = "20" ]; then
    pass "create echoes title and xp_reward"
else
    fail "create echoes title and xp_reward" "$BODY"
fi

request GET "/quest-templates/$TEMPLATE_ID"
expect 200 "get quest template returns 200"
if [ "$(json_field id)" = "$TEMPLATE_ID" ]; then pass "get returns the created template"; else fail "get returns the created template"; fi

request GET "/quest-templates?limit=10&offset=0"
expect 200 "list quest templates returns 200"
if [ "$(list_has_id "$TEMPLATE_ID")" = "True" ]; then
    pass "list contains the created template"
else
    fail "list contains the created template" "$BODY"
fi

request POST /quest-templates '{"title":"   ","xp_reward":20}'
expect 422 "create rejects a blank title"

request POST /quest-templates '{"title":"Read 20 pages","xp_reward":0}'
expect 422 "create rejects xp_reward below 1"

request GET /quest-templates/00000000-0000-0000-0000-000000000000
expect 404 "get an unknown template is 404"

request GET /quest-templates/not-a-uuid
expect 422 "get a malformed id is 422"

# --- logout ------------------------------------------------------------------

request POST /auth/logout
expect 204 "logout returns 204"

request POST /auth/refresh
expect 401 "refresh after logout is 401"

printf '\n'
if [ "$fails" -eq 0 ]; then
    printf 'All checks passed.\n'
else
    printf '%d check(s) failed.\n' "$fails"
    exit 1
fi
