# Ferrium Blueprint — comandi di sviluppo e verifica
# Richiede: Python 3.10+ con markdown e PyYAML; OPA per i test delle policy;
# Docker per l'immagine; kubectl per il render Kustomize.

PYTHON ?= python
OPA ?= opa
DOCKER ?= docker
KUBECTL ?= kubectl
IMAGE ?= ferrium-blueprint:local
PORT ?= 8080
SITE_OUT ?= dist

.DEFAULT_GOAL := help
.PHONY: help install validate policy-test diagrams build-site serve docker-build docker-run docker-smoke compose-up compose-down k8s-render openshift-render ci clean

help: ## Mostra questo aiuto
	@$(PYTHON) -c "import re, pathlib; text=pathlib.Path('Makefile').read_text(encoding='utf-8'); [print(f'  {m.group(1):<18} {m.group(2)}') for m in re.finditer(r'^([a-zA-Z0-9_-]+):[^\n]*?## (.+)$$', text, re.M)]"

install: ## Installa le dipendenze Python minime (markdown, PyYAML, Pillow)
	$(PYTHON) -m pip install "markdown==3.10.1" "PyYAML>=6.0,<7" "Pillow>=10,<13"

validate: ## Valida struttura, link, CSV, XML ArchiMate, YAML, deploy e registro waiver (+ OPA se presente)
	$(PYTHON) scripts/validate_repo.py

policy-test: ## Esegue i test delle policy Rego/OPA
	$(OPA) test policies -v

diagrams: ## Rigenera modello ArchiMate nativo, SVG e PNG
	$(PYTHON) scripts/generate_archimate.py
	$(PYTHON) scripts/export_archimate_png.py

build-site: ## Genera il portale statico in dist/ (fallisce su link interni non risolti)
	$(PYTHON) scripts/build_site.py --output $(SITE_OUT) --strict

serve: build-site ## Serve il portale in locale su http://localhost:8080
	$(PYTHON) -m http.server $(PORT) --directory $(SITE_OUT)

docker-build: ## Costruisce l'immagine container hardened
	$(DOCKER) build -t $(IMAGE) .

docker-run: docker-build ## Avvia il container hardened su http://localhost:8080
	$(DOCKER) run --rm -p $(PORT):8080 --read-only --tmpfs /tmp:rw,noexec,nosuid,size=32m --cap-drop ALL --security-opt no-new-privileges:true $(IMAGE)

docker-smoke: ## Smoke test di un container già avviato su BASE_URL (default http://127.0.0.1:18080)
	bash scripts/smoke_container.sh "$${BASE_URL:-http://127.0.0.1:18080}"

compose-up: ## Avvia lo stack con Docker Compose
	$(DOCKER) compose up --build -d

compose-down: ## Ferma lo stack Docker Compose
	$(DOCKER) compose down

k8s-render: ## Render Kustomize per Kubernetes
	$(KUBECTL) kustomize deploy/kubernetes

openshift-render: ## Render Kustomize per OpenShift
	$(KUBECTL) kustomize deploy/openshift

ci: validate policy-test build-site ## Pipeline locale equivalente alla validazione CI

clean: ## Rimuove gli artefatti di build locali
	$(PYTHON) -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in (pathlib.Path('$(SITE_OUT)'), pathlib.Path('scripts/__pycache__'), pathlib.Path('__pycache__'))]"
