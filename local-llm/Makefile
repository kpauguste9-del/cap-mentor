# ============================================================
#  Palette LLM locale — raccourcis
#    make init      genere .env + secrets
#    make up        demarre Ollama + Postgres + LiteLLM
#    make models    telecharge les modeles (profil standard)
#    make key       cree une cle API
#    make test      teste toute la chaine
#    make ui        demarre Flowise + n8n
# ============================================================
SHELL := /bin/bash
COMPOSE := docker compose

.DEFAULT_GOAL := help

init: ## Genere .env avec des secrets aleatoires
	@test -f .env || cp .env.example .env
	@test -f .env && grep -q "a-remplacer" .env && ./scripts/bootstrap.sh || true

up: ## Demarre le moteur + la passerelle
	$(COMPOSE) up -d ollama postgres litellm

ui: ## Demarre Flowise (3000) + n8n (5678)
	$(COMPOSE) --profile ui up -d flowise n8n

models: ## Telecharge les modeles (ajoute PROFIL=light|heavy)
	./scripts/01-pull-models.sh $(or $(PROFIL),standard)

key: ## Cree une cle API (ajoute ALIAS=mon-app)
	./scripts/02-new-key.sh $(or $(ALIAS),flowise-local)

keys: ## Liste les cles existantes
	./scripts/04-list-keys.sh

hw: ## Verifie RAM/VRAM et conseille un profil
	./scripts/detect-hardware.sh

test: ## Verifie la chaine complete
	./scripts/03-test.sh

logs: ## Suit les logs de LiteLLM
	$(COMPOSE) logs -f --tail=100 litellm

ps: ## Etat des conteneurs
	$(COMPOSE) ps

shell: ## Ouvre un shell dans le conteneur Ollama
	$(COMPOSE) exec ollama sh

down: ## Arrete tout (sans supprimer les donnees)
	$(COMPOSE) --profile ui down

clean: ## ATTENTION : arrete tout et supprime modeles + cles + bases
	$(COMPOSE) --profile ui down -v

help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

.PHONY: init up ui models key keys hw test logs ps shell down clean help
