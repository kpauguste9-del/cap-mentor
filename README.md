# cap-mentor

Plateforme pour l'augmentation des compétences softskills des enseignants.

## Composants

| Dossier | Contenu |
|---|---|
| [`local-llm/`](local-llm/README.md) | Palette LLM locale (Ollama + LiteLLM) : Mistral & DeepSeek tournant sur le PC, exposés via une API compatible OpenAI protégée par clés API, branchable dans **Flowise** et **n8n**. |

Démarrage rapide :

```bash
cd local-llm
./scripts/bootstrap.sh     # Ollama + LiteLLM + Postgres + modèles + clé sk-...
```
