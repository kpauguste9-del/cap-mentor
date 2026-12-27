# Palette LLM locale — Mistral + DeepSeek avec clés API, pour Flowise & n8n

Ce dossier installe **tout en local sur ton PC** :

```
   Flowise (:3000)  ─┐
                     ├──►  LiteLLM (:4000/v1)  ── clés "sk-..." ──►  Ollama (:11434)
   n8n     (:5678)  ─┘        (compatible OpenAI)                     Mistral + DeepSeek
```

- **Ollama** = le moteur qui fait tourner les modèles sur ton CPU/GPU.
- **LiteLLM** = la passerelle qui expose une API **100 % compatible OpenAI**
  (`/v1/chat/completions`, `/v1/models`, `/v1/embeddings`) et qui gère de **vraies clés API**
  (`sk-...`), des quotas et la révocation. Ollama seul ne sait pas faire de clés API.
- **Postgres** = stockage des clés (nécessaire pour en créer plusieurs et les révoquer).

> ⚠️ Les modèles « API » commercialisés (Mistral Large, DeepSeek-V3 671B) ne tiennent pas
> sur un PC. On utilise les **poids ouverts** :
> Mistral Small 3.1 24B, Mistral 7B, Mistral NeMo 12B, DeepSeek-R1 distillés (8B/32B),
> DeepSeek-Coder-V2 16B. Le comportement d'appel reste identique (API OpenAI).

---

## Ubuntu (22.04 / 24.04) — la séquence exacte

### Avec Docker (recommandé)

```bash
cd local-llm
chmod +x scripts/*.sh
./scripts/detect-hardware.sh          # RAM/VRAM -> profil conseille
./scripts/ubuntu-docker.sh light      # light | standard | heavy
```

`ubuntu-docker.sh` fait : dépôt officiel Docker + `docker-compose-plugin`,
ajout de ton utilisateur au groupe `docker`, **NVIDIA Container Toolkit** si un GPU
est présent, puis `bootstrap.sh` (modèles + clé API).

Au premier lancement il s'arrête après `usermod -aG docker` :
reconnecte-toi (ou `newgrp docker`) et relance la même commande.

Ensuite :

```bash
docker compose --profile ui up -d     # Flowise :3000 + n8n :5678
./scripts/03-test.sh                  # 5 tests de la chaine
./scripts/02-new-key.sh n8n-prod      # une cle par application
```

### Sans Docker (services systemd, démarrage auto au boot)

```bash
cd local-llm
chmod +x scripts/*.sh
./scripts/ubuntu-native.sh light       # Ollama (systemd) + LiteLLM (systemd --user)
systemctl --user status litellm
journalctl --user -u litellm -f
```

### Spécificités Ubuntu à connaître

| Point | Commande / remarque |
|---|---|
| Pilote NVIDIA absent alors qu'une carte est là | `sudo ubuntu-drivers install && sudo reboot` |
| Vérifier que le GPU est vu par Docker | `docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi` |
| Ollama natif : logs | `sudo journalctl -u ollama -f` |
| Changer le port d'écoute d'Ollama | `sudo systemctl edit ollama` → `Environment="OLLAMA_HOST=127.0.0.1:11434"` |
| Pare-feu | inutile d'ouvrir quoi que ce soit : tout est sur `127.0.0.1` |
| Accès depuis un autre poste du réseau | tunnel Tailscale / Cloudflare, jamais `ufw allow 4000` |

---

## PC modeste : Core i3 / 8 Go / sans GPU

Sur 8 Go, `Docker + Postgres + Flowise + n8n + un modèle 7B` dépassent la RAM :
l'OOM killer tue le conteneur. La bonne route ici est **native + config allégée** :

```bash
cd local-llm
chmod +x scripts/*.sh
./scripts/ubuntu-8go.sh
```

Enchaînement : Ollama natif + modèles légers → swap 8 Go + réglages Ollama
(1 seul modèle chargé, cache KV quantifié) → LiteLLM en **service systemd**
avec `litellm/config.8go.yaml` → tests de bout en bout.

### Variante ultra-légère (disque/RAM très serrés) : `mini-gateway/`

LiteLLM + Postgres coûtent ~500 Mo de disque et ~400 Mo de RAM. Sur un PC où il ne
reste que quelques Go libres, utilise la passerelle maison (200 lignes de Python,
~50 Mo de disque, ~80 Mo de RAM, mêmes endpoints OpenAI + clé `sk-...`) :

```bash
./scripts/disk-report.sh      # où est passé l'espace ? (lecture seule)
./mini-gateway/install.sh     # Ollama + 2 petits modèles + clé + service systemd
```

Détails : [`mini-gateway/README.md`](mini-gateway/README.md).

Modèles de ce profil (les 24B/32B sont volontairement absents) :

| Alias | Modèle réel | Poids | Débit attendu (i3, 8 Go, CPU) |
|---|---|---|---|
| `deepseek-r1` | `deepseek-r1:1.5b` | 1,1 Go | ~10-15 tok/s |
| `deepseek-coder` | `deepseek-coder:1.3b` | 0,8 Go | ~10-15 tok/s |
| `mistral` | `mistral:7b` | 4,4 Go | ~2-4 tok/s |
| `deepseek-r1-7b` | `deepseek-r1:7b` | 4,7 Go | ~2-3 tok/s |
| `embeddings` | `nomic-embed-text` | 0,3 Go | quasi instantané |

Conséquence pratique : en 7B, une réponse de 300 mots prend **2 à 4 minutes**.
Pour un chatbot Flowise ou un workflow n8n, utilise `deepseek-r1` (1.5B) et
garde `mistral` pour les générations ponctuelles.

Interfaces, une à la fois (nœud Node = ~400-800 Mo) :

```bash
npx flowise start     # http://localhost:3000
npx n8n               # http://localhost:5678
```

Réglages appliqués par `scripts/tune-lowram.sh` :

| Réglage | Effet |
|---|---|
| swapfile 8 Go | évite le `Killed` quand le modèle + le navigateur cohabitent |
| `vm.swappiness=10` | garde le modèle en RAM au lieu de le swapper |
| `OLLAMA_MAX_LOADED_MODELS=1` | jamais deux modèles en mémoire |
| `OLLAMA_KEEP_ALIVE=5m` | libère la RAM 5 min après le dernier appel |
| `OLLAMA_KV_CACHE_TYPE=q8_0` + `OLLAMA_FLASH_ATTENTION=1` | ~30-50 % de cache KV en moins |

Vérifier l'espace disque avant : un swapfile de 8 Go + ~7 Go de modèles ≈ 15 Go.
`df -h ~` doit montrer au moins 20 Go libres.

---

## Si tu as déjà cloné cap-mentor (projet Laravel existant)

Ne re-clone pas par-dessus : récupère seulement ce dossier depuis la branche.

```bash
cd ~/cap-mentor
git fetch origin arena/69737e79-cap-mentor
mkdir -p ~/cap-mentor-llm
git archive origin/arena/69737e79-cap-mentor local-llm | tar -x -C ~/cap-mentor-llm
cd ~/cap-mentor-llm/local-llm && chmod +x scripts/*.sh
bash mini-gateway/install.sh
```

Résultat : `~/cap-mentor-llm/local-llm/` (≈100 Ko), et ton projet reste intact.

---

## Voie A — Docker (recommandée)

### 1. Une seule commande

```bash
cd local-llm
./scripts/bootstrap.sh            # profil "standard" (~20 Go de modèles)
# ou : ./scripts/bootstrap.sh light     (PC 8 Go de RAM, ~4,5 Go)
# ou : ./scripts/bootstrap.sh heavy     (24 Go de VRAM, ~35 Go)
```

Le script : génère `.env` + secrets → démarre Ollama/Postgres/LiteLLM →
télécharge les modèles → crée une clé API → teste la chaîne.

### 2. Ou étape par étape (si tu préfères voir chaque commande)

```bash
cd local-llm
cp .env.example .env                     # puis remplis LITELLM_MASTER_KEY / POSTGRES_PASSWORD
docker compose up -d                     # ollama + postgres + litellm
docker compose exec ollama ollama pull mistral-small:24b
docker compose exec ollama ollama pull deepseek-r1:8b
docker compose exec ollama ollama pull nomic-embed-text
./scripts/02-new-key.sh flowise-local    # affiche ta clé sk-...
./scripts/03-test.sh                     # 5 tests : santé, clés, chat, streaming
```

Raccourcis : `make up`, `make models`, `make key`, `make test`, `make logs`, `make ui`.

### 3. Interfaces (optionnel, même réseau Docker)

```bash
./scripts/05-start-flowise.sh    # http://localhost:3000
./scripts/06-start-n8n.sh        # http://localhost:5678
```

---

## Voie B — Sans Docker (installé directement dans le PC)

**Windows (PowerShell) :**

```powershell
cd local-llm
powershell -ExecutionPolicy Bypass -File .\scripts\native-windows.ps1
# puis, pour démarrer la passerelle :
.\scripts\start-litellm.ps1              # garde la fenêtre ouverte
```

**Linux / macOS :**

```bash
cd local-llm
./scripts/native-linux.sh                # generique
./scripts/start-litellm.sh               # garde le terminal ouvert
```

Sur Ubuntu, préfère `./scripts/ubuntu-native.sh` : il installe en plus les
**services systemd** (Ollama + LiteLLM), donc tout redémarre tout seul au boot.

Le script installe Ollama, télécharge les modèles, crée un venv Python avec
`litellm[proxy]`, génère une clé `sk-master-...` (fichier `.env.natif`) et affiche
l'URL + la clé à coller dans Flowise/n8n.

> En mode natif il n'y a **qu'une seule clé** (la clé maîtresse) : elle sert à la fois
> d'admin et d'API key. Pour plusieurs clés révocables → Voie A.

---

## Ce que tu colles dans Flowise

1. `Credentials` → `Add Credential` → **OpenAI API**
2. Remplis :

| Champ | Valeur |
|---|---|
| API Key | `sk-...` (ta clé) |
| Base Path / Base URL | `http://litellm:4000/v1` (Flowise en Docker) **ou** `http://localhost:4000/v1` (natif) |

3. Dans le canvas : nœud **ChatOpenAI**
   - `Connect Credential` → la credential créée
   - `Model Name` → `mistral-small`, `deepseek-r1`, `mistral`, `deepseek-r1-32b`…
   - Température 0.2–0.4 pour du contenu pédagogique
4. Pour le RAG : nœud **OpenAI Embeddings**, `Model Name` = `embeddings` (nomic-embed-text)

> Dans Flowise, `localhost` = le conteneur Flowise, pas ta machine.
> Si Flowise tourne à côté dans le même `docker compose`, utilise `litellm`.

## Ce que tu colles dans n8n

1. `Credentials` → **OpenAI** :
   - API Key : `sk-...`
   - Base URL : `http://litellm:4000/v1` (n8n en Docker) / `http://localhost:4000/v1` (natif)
2. Nœuds compatibles : **OpenAI Chat Model**, **AI Agent**, **OpenAI** (message a model),
   **Embeddings OpenAI** → tous pointent vers LiteLLM.
3. Ou version « à la main » : importe `n8n/workflow-litellm.json`
   (`Workflows → ⋯ → Import from File`), puis crée la credential **Header Auth** :
   - Name = `Authorization`
   - Value = `Bearer sk-...`

`n8n/workflow-litellm.json` = trigger manuel → `POST /v1/chat/completions` → extraction
de `choices[0].message.content` + tokens consommés.

---

## Appeler l'API depuis un terminal (curl)

```bash
CLE=$(cat local-llm/.last-key)

curl -s http://localhost:4000/v1/models \
  -H "Authorization: Bearer $CLE" | jq -r '.data[].id'

curl -s http://localhost:4000/v1/chat/completions \
  -H "Authorization: Bearer $CLE" \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "mistral-small",
    "messages": [{"role":"user","content":"Explique la pedagogie differenciee en 3 phrases."}],
    "temperature": 0.3
  }' | jq -r '.choices[0].message.content'
```

Réponse DeepSeek-R1 : le raisonnement arrive dans `choices[0].message.reasoning_content`,
la réponse finale dans `choices[0].message.content`.

---

## Quel modèle pour quelle machine ?

| RAM / VRAM | Profil | Modèles |
|---|---|---|
| 8 Go RAM, pas de GPU | `light` | `mistral:7b` |
| 16 Go RAM | `standard` | `mistral-small:24b` (lent mais OK) + `deepseek-r1:8b` |
| 8 Go VRAM (RTX 3060/4060) | `standard` | `deepseek-r1:8b` rapide, `mistral:7b` |
| 16 Go VRAM | `heavy` partiel | `mistral-small:24b` en Q4 |
| 24 Go VRAM (3090/4090) | `heavy` | `mistral-small:24b`, `deepseek-r1:32b` |

Pour ajouter un autre modèle : `docker compose exec ollama ollama pull <modele>`,
puis duplique un bloc dans `litellm/config.yaml` et `docker compose restart litellm`.

Contexte plus large (par défaut Ollama coupe à 2048–4096 tokens) — ajoute
`num_ctx: 8192` dans les `litellm_params` du modèle concerné :

```yaml
    litellm_params:
      model: ollama/mistral-small:24b
      api_base: http://ollama:11434
      num_ctx: 8192
```

GPU NVIDIA (Docker) : décommente la section `deploy.resources` dans
`docker-compose.yml` et installe le **NVIDIA Container Toolkit**.

---

## Dépannage express

| Symptôme | Cause / solution |
|---|---|
| `401 Invalid proxy server token` | clé fausse ou espace en trop → `./scripts/02-new-key.sh` |
| `model not found` | modèle pas téléchargé, ou alias ≠ `model_name` du config.yaml |
| `Connection refused` depuis n8n/Flowise Docker | remplace `localhost` par `litellm` |
| `OllamaException - Cannot connect to host ollama:11434` | Ollama n'est pas démarré : `docker compose ps` puis `docker compose up -d ollama` |
| `Database not connected` à la création de clé | `docker compose up -d postgres` puis relance |
| Réponses très lentes | modèle trop gros pour la machine → `light` |
| `litellm` redémarre en boucle | `docker compose logs litellm` (souvent `DATABASE_URL`) |
| Le port 4000 est pris | change `LITELLM_PORT` dans `.env` |

---

## Sécurité — 3 règles

1. Les ports sont publiés sur **`127.0.0.1`** uniquement : rien n'est visible du réseau local.
   Pour un accès depuis un autre poste, passe par un tunnel (Tailscale, Cloudflare Tunnel)
   plutôt que d'ouvrir le port.
2. `.env`, `.env.natif`, `.last-key`, `api-keys.local.txt` contiennent des secrets :
   ils sont dans `.gitignore`. Ne les commite jamais.
3. Une clé par application (`flowise-local`, `n8n-prod`…), révocation immédiate :
   `./scripts/07-revoke-key.sh <alias>` — inventaire : `./scripts/04-list-keys.sh`.

Fichiers utiles :

```
local-llm/
├── docker-compose.yml          # ollama + postgres + litellm (+ profils flowise/n8n)
├── .env.example                # modèle de configuration
├── litellm/config.yaml         # mode Docker   (api_base = http://ollama:11434)
├── litellm/config.natif.yaml   # mode natif    (api_base = http://127.0.0.1:11434)
├── litellm/config.8go.yaml     # profil 8 Go / i3 (modèles légers)
├── docker-compose.gpu.yml      # override GPU NVIDIA (auto-détecté)
├── n8n/workflow-litellm.json   # workflow importable
└── scripts/
    ├── ubuntu-8go.sh           # PC 8 Go / i3 : install native + réglages RAM
    ├── tune-lowram.sh          # swap, cache KV, 1 seul modèle chargé
    ├── ubuntu-docker.sh        # Ubuntu : Docker + toolkit NVIDIA + bootstrap
    ├── ubuntu-native.sh        # Ubuntu : sans Docker, services systemd
    ├── detect-hardware.sh      # RAM/VRAM -> profil conseille
    ├── native-windows.ps1      # Windows sans Docker
    ├── bootstrap.sh            # tout installer (Docker)
    └── 01..07                  # modèles, clés, tests, révocation
```
