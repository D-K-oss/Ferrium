#!/usr/bin/env bash
# Smoke test del portale Ferrium Blueprint in esecuzione (container hardened o server locale).
# Uso: bash scripts/smoke_container.sh [base-url]   (default: http://127.0.0.1:18080)
# Richiede: curl. Non richiede rete esterna: verifica solo contenuti del portale.
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:18080}"
BASE_URL="${BASE_URL%/}"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

BODY="$TMP_DIR/body"
HEADERS="$TMP_DIR/headers"
FAILURES=0

fail() {
  echo "FAIL: $*" >&2
  FAILURES=$((FAILURES + 1))
}

pass() {
  echo "ok  - $*"
}

# fetch <path> <expected-status> [label]
fetch() {
  local path="$1"
  local expected="$2"
  local label="${3:-$1}"
  local status
  status="$(curl -sS -o "$BODY" -D "$HEADERS" -w '%{http_code}' "${BASE_URL}${path}")"
  if [ "$status" != "$expected" ]; then
    fail "${label}: atteso HTTP ${expected}, ricevuto ${status}"
    return 1
  fi
  return 0
}

header_value() {
  # header_value <nome-header> (case-insensitive, restituisce l'ultimo valore)
  tr -d '\r' < "$HEADERS" | awk -v name="$1" 'BEGIN{IGNORECASE=1} index(tolower($0), tolower(name) ":")==1 { $1=""; sub(/^ /,""); value=$0 } END { print value }'
}

assert_header_contains() {
  local name="$1" needle="$2" value value_lc needle_lc
  value="$(header_value "$name")"
  value_lc="$(tr '[:upper:]' '[:lower:]' <<< "$value")"
  needle_lc="$(tr '[:upper:]' '[:lower:]' <<< "$needle")"
  if [[ "$value_lc" == *"$needle_lc"* ]]; then
    pass "header ${name} contiene '${needle}'"
  else
    fail "header ${name}: atteso '${needle}', trovato '${value}'"
  fi
}

assert_body_contains() {
  local needle="$1" label="$2"
  if grep -Fq -- "$needle" "$BODY"; then
    pass "contenuto: ${label}"
  else
    fail "contenuto mancante (${label}): '${needle}'"
  fi
}

echo "Smoke test Ferrium Blueprint su ${BASE_URL}"

# 1. Healthcheck
if fetch /healthz 200 "healthz"; then
  assert_body_contains "ok" "/healthz risponde ok"
  assert_header_contains "Content-Type" "text/plain"
  assert_header_contains "Cache-Control" "no-store"
fi

# 2. Home page e header di sicurezza
if fetch / 200 "home"; then
  assert_body_contains "Ferrium Blueprint" "home: brand del portale"
  assert_body_contains "Strategic Modernization" "home: titolo blueprint"
  assert_body_contains "20 capacità" "home: sintesi capacità"
  assert_body_contains "rel=\"stylesheet\" href=\"assets/styles.css\"" "home: CSS locale (nessuna risorsa esterna)"
  assert_body_contains "assets/logo-mark.png" "home: logo Ferrium nell'header"
  assert_body_contains "class=\"hero-logo\" src=\"Logo.jpeg\"" "home: logo Ferrium nella hero"
  assert_body_contains "assets/favicon.png" "home: favicon locale"
  assert_body_contains "assets/vendor/mermaid.min.js" "home: Mermaid locale"
  # Nessuno script inline o risorsa esterna caricata dalla home (CSP-friendly).
  # I link ipertestuali al repository GitHub sono consentiti: non sono subresource.
  if grep -Eq '<script[^>]*>[^<]+' "$BODY" || grep -Eqi '<(script|img|iframe|source|video|audio)[^>]+src="https?://|<link[^>]+href="https?://' "$BODY"; then
    fail "home: trovati script inline o risorse esterne"
  else
    pass "home: nessuno script inline né risorse esterne"
  fi

  assert_header_contains "Content-Security-Policy" "default-src 'self'"
  assert_header_contains "Content-Security-Policy" "script-src 'self'"
  assert_header_contains "Content-Security-Policy" "object-src 'none'"
  assert_header_contains "Content-Security-Policy" "frame-ancestors 'none'"
  assert_header_contains "Content-Security-Policy" "base-uri 'self'"
  assert_header_contains "X-Content-Type-Options" "nosniff"
  assert_header_contains "X-Frame-Options" "DENY"
  assert_header_contains "Referrer-Policy" "strict-origin-when-cross-origin"
  assert_header_contains "Permissions-Policy" "camera=()"
  assert_header_contains "Cross-Origin-Opener-Policy" "same-origin"
  assert_header_contains "Strict-Transport-Security" "max-age=31536000"
  server_header="$(header_value "Server")"
  if [[ "$server_header" =~ nginx/[0-9] ]]; then
    fail "header Server espone la versione di nginx: ${server_header}"
  else
    pass "header Server senza versione"
  fi
fi

# 3. Asset statici
if fetch /assets/styles.css 200 "css"; then
  assert_header_contains "Content-Type" "text/css"
  assert_body_contains "--brand" "CSS del tema servito"
  assert_header_contains "Cache-Control" "max-age"
fi

if fetch /assets/app.js 200 "app.js"; then
  assert_header_contains "Content-Type" "javascript"
  assert_body_contains "renderMermaid" "JS del portale servito"
fi

if fetch /assets/vendor/mermaid.min.js 200 "mermaid"; then
  size="$(wc -c < "$BODY" | tr -d ' ')"
  if [ "${size}" -gt 1000000 ]; then
    pass "libreria Mermaid locale presente (${size} byte)"
  else
    fail "libreria Mermaid troppo piccola (${size} byte)"
  fi
fi

if fetch /assets/vendor/mermaid.LICENSE.txt 200 "mermaid-license"; then
  assert_body_contains "MIT License" "licenza Mermaid inclusa"
fi

if fetch /Logo.jpeg 200 "logo"; then
  assert_header_contains "Content-Type" "image/jpeg"
  size="$(wc -c < "$BODY" | tr -d ' ')"
  if [ "${size}" -gt 50000 ]; then
    pass "logo Ferrium servito (${size} byte)"
  else
    fail "logo Ferrium troppo piccolo (${size} byte)"
  fi
fi

if fetch /assets/logo-mark.png 200 "logo-mark"; then
  assert_header_contains "Content-Type" "image/png"
  size="$(wc -c < "$BODY" | tr -d ' ')"
  if [ "${size}" -gt 1000 ]; then
    pass "logo mark del portale servito (${size} byte)"
  else
    fail "logo mark del portale troppo piccolo (${size} byte)"
  fi
fi

if fetch /assets/favicon.png 200 "favicon"; then
  assert_header_contains "Content-Type" "image/png"
  pass "favicon locale servita"
fi

# 4. Documenti, diagrammi, dataset e ricerca
if fetch /docs/02-apm-model.html 200 "apm"; then
  assert_body_contains "19,82" "documento APM: risparmio run-rate €19,82M"
  assert_header_contains "Cache-Control" "no-cache"
fi

if fetch /docs/02-apm-rationalization.csv 200 "csv"; then
  assert_body_contains "A01,FREIGHT-ONE TMS Core" "dataset APM scaricabile"
fi

if fetch /diagrams/index.html 200 "galleria"; then
  assert_body_contains "archimate-model.png" "galleria: modello ArchiMate"
  assert_body_contains "Modello ArchiMate 3.2" "galleria: card ArchiMate"
  assert_body_contains "Diagrammi C4" "galleria: diagrammi C4 Mermaid"
  assert_body_contains "c4-context.mmd" "galleria: sorgente Mermaid scaricabile"
fi

if fetch /diagrams/archimate-model.png 200 "png"; then
  assert_header_contains "Content-Type" "image/png"
  size="$(wc -c < "$BODY" | tr -d ' ')"
  if [ "${size}" -gt 100000 ]; then
    pass "export PNG ArchiMate servito (${size} byte)"
  else
    fail "export PNG ArchiMate troppo piccolo (${size} byte)"
  fi
fi

if fetch /diagrams/archimate-model.archimate 200 "archimate"; then
  assert_body_contains "archimate:model" "modello ArchiMate nativo scaricabile"
fi

if fetch /adr/0004-ai-token-guardrails.html 200 "adr"; then
  assert_body_contains "ADR-0004" "ADR AI guardrail navigabile"
fi

if fetch /search-index.json 200 "search-index"; then
  assert_body_contains '"pages"' "indice di ricerca JSON"
  assert_body_contains '"url":"index.html"' "indice include la home"
fi

if fetch /docs/runbooks/kill-switch-docsai.html 200 "runbook"; then
  assert_body_contains "Runbook" "runbook kill switch DocsAI pubblicato"
fi

# 5. 404 per risorse inesistenti
if fetch /questa-pagina-non-esiste-smoke 404 "404"; then
  pass "404 restituito per risorsa inesistente"
fi

echo
if [ "$FAILURES" -gt 0 ]; then
  echo "Smoke test FALLITO: ${FAILURES} controlli non superati." >&2
  exit 1
fi
echo "Smoke test superato: tutti i controlli sono verdi."
