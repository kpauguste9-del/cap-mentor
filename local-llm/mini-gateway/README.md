# Passerelle légère — clés API devant Ollama (PC 8 Go)

Même rôle que LiteLLM, en 200 lignes de Python :

| | LiteLLM + Postgres | cette passerelle |
|---|---|---|
| Disque | ~500 Mo | ~50 Mo |
| RAM au repos | ~400 Mo | ~80 Mo |
| Clés API `sk-...` | oui (multi-clés, quotas) | une clé, révocable en changeant `GATEWAY_API_KEY` |
| Endpoints | tout | `/v1/models`, `/v1/chat/completions` (stream + non-stream), `/v1/embeddings` |

Sur un i3 / 8 Go, l'écart de RAM et de disque est ce qui fait la différence.

## Installation

```bash
cd ~/cap-mentor/local-llm
chmod +x mini-gateway/install.sh scripts/*.sh
./scripts/disk-report.sh          # vérifie qu'il y a ~3 Go libres
./mini-gateway/install.sh
```

Le script installe Ollama si besoin, télécharge `deepseek-r1:1.5b` +
`nomic-embed-text` (~1,5 Go), crée un venv, génère la clé et installe le service
systemd utilisateur `mini-gateway` (démarre au boot).

## Sortie

```
Base URL / Base Path : http://localhost:4000/v1
API Key              : sk-local-xxxxxxxx
```

- Flowise → Credentials → OpenAI API → ces deux valeurs
- n8n → Credentials → OpenAI → ces deux valeurs

## Vérifier

```bash
systemctl --user status mini-gateway
curl -s http://localhost:4000/v1/models -H "Authorization: Bearer $(cat .last-key)" | jq -r '.data[].id'
```

## Changer les modèles exposés

Par défaut (`server.py`) :

| Alias | Modèle Ollama |
|---|---|
| `deepseek-r1` | `deepseek-r1:1.5b` |
| `deepseek-coder` | `deepseek-coder:1.3b` |
| `mistral` | `mistral:7b` |
| `embeddings` | `nomic-embed-text` |

Deux façons :

1. Éditer `MODELES_DEFAUT` dans `server.py` puis
   `systemctl --user restart mini-gateway`.
2. Sans toucher au code, dans `~/.config/mini-gateway/env` :

```bash
GATEWAY_MODELS={"rapide":"deepseek-r1:1.5b","qualite":"qwen2.5:3b","embeddings":"nomic-embed-text"}
```

## Sécurité

- Écoute uniquement sur `127.0.0.1` : rien n'est visible du réseau local.
- Clé dans `~/.config/mini-gateway/env` (chmod 600).
- Rotation : changer `GATEWAY_API_KEY` puis `systemctl --user restart mini-gateway`.
