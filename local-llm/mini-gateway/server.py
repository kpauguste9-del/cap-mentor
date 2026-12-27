#!/usr/bin/env python3
"""Passerelle minimale OpenAI-compatible devant Ollama, avec clé API.

Pourquoi cette passerelle plutôt que LiteLLM ?
  LiteLLM + Prisma + Postgres  : ~500 Mo de disque, ~400 Mo de RAM
  cette passerelle             : ~50 Mo de disque,  ~80 Mo de RAM
Sur un PC 8 Go avec peu d'espace libre, elle offre l'essentiel pour
Flowise et n8n :

    GET  /v1/models
    POST /v1/chat/completions   (streaming SSE et non-streaming)
    POST /v1/embeddings
    GET  /health/liveliness

Authentification : en-tête "Authorization: Bearer sk-..."

Variables d'environnement :
    GATEWAY_API_KEY   la clé attendue (obligatoire)
    OLLAMA_URL        défaut http://127.0.0.1:11434
    GATEWAY_PORT      défaut 4000
    GATEWAY_TIMEOUT   défaut 900 s
    GATEWAY_MODELS    JSON optionnel, mapping alias -> modèle Ollama
"""

import json
import os
import sys
import time

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
API_KEY = os.environ.get("GATEWAY_API_KEY", "").strip()
PORT = int(os.environ.get("GATEWAY_PORT", "4000"))
TIMEOUT = float(os.environ.get("GATEWAY_TIMEOUT", "900"))

MODELES_DEFAUT = {
    "deepseek-r1": "deepseek-r1:1.5b",
    "deepseek-coder": "deepseek-coder:1.3b",
    "mistral": "mistral:7b",
    "embeddings": "nomic-embed-text",
}
MODELES = dict(MODELES_DEFAUT)
_env_modeles = os.environ.get("GATEWAY_MODELS", "").strip()
if _env_modeles:
    try:
        _charge = json.loads(_env_modeles)
        if not isinstance(_charge, dict) or not _charge:
            raise ValueError
        MODELES = {str(k): str(v) for k, v in _charge.items()}
    except (json.JSONDecodeError, ValueError):
        sys.exit('GATEWAY_MODELS doit être un objet JSON, ex: {"mon-alias": "mistral:7b"}')

if not API_KEY:
    sys.exit(
        "GATEWAY_API_KEY manquante.\n"
        "  export GATEWAY_API_KEY=sk-local-$(openssl rand -hex 16)\n"
        "puis relance : python server.py"
    )

app = FastAPI(title="Passerelle Ollama (clés API)", version="1.0")


@app.exception_handler(HTTPException)
async def erreur_openai(_: Request, exc: HTTPException) -> JSONResponse:
    """Rend les erreurs au format OpenAI, ce que Flowise/n8n savent lire."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"message": str(exc.detail), "type": "invalid_request_error", "code": exc.status_code}},
    )


def _verifier(authorization: str | None) -> None:
    if not authorization:
        raise HTTPException(401, "Clé API absente : ajoute l'en-tête Authorization: Bearer sk-...")
    morceaux = authorization.split(None, 1)
    if len(morceaux) != 2 or morceaux[0].lower() != "bearer" or morceaux[1].strip() != API_KEY:
        raise HTTPException(401, "Clé API invalide")


def _options(body: dict) -> dict:
    o = {}
    if body.get("temperature") is not None:
        o["temperature"] = float(body["temperature"])
    if body.get("top_p") is not None:
        o["top_p"] = float(body["top_p"])
    if body.get("max_tokens"):
        o["num_predict"] = int(body["max_tokens"])
    if body.get("num_ctx"):
        o["num_ctx"] = int(body["num_ctx"])
    return o


@app.get("/health/liveliness")
async def sante() -> dict:
    return {"status": "ok", "modeles": list(MODELES)}


@app.get("/v1/models")
async def liste_modeles(authorization: str | None = Header(default=None)) -> dict:
    _verifier(authorization)
    return {
        "object": "list",
        "data": [
            {"id": alias, "object": "model", "created": 0, "owned_by": "local"}
            for alias in MODELES
        ],
    }


async def _flux(payload: dict, alias: str):
    """Traduit le NDJSON d'Ollama en SSE OpenAI (data: {...}\\n\\n)."""
    cree = int(time.time())
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        async with client.stream("POST", f"{OLLAMA_URL}/api/chat", json=payload) as reponse:
            if reponse.status_code != 200:
                corps = (await reponse.aread()).decode(errors="replace")[:300]
                yield f'data: {json.dumps({"error": {"message": f"Ollama {reponse.status_code} : {corps}"}})}\n\n'
                yield "data: [DONE]\n\n"
                return
            async for ligne in reponse.aiter_lines():
                if not ligne.strip():
                    continue
                try:
                    data = json.loads(ligne)
                except json.JSONDecodeError:
                    continue
                morceau = data.get("message", {}).get("content", "")
                fini = bool(data.get("done"))
                delta = {"content": morceau} if morceau else {}
                if delta and not fini:
                    delta = {"role": "assistant", **delta}
                chunk = {
                    "id": f"chatcmpl-{cree}",
                    "object": "chat.completion.chunk",
                    "created": cree,
                    "model": alias,
                    "choices": [{"index": 0, "delta": delta, "finish_reason": "stop" if fini else None}],
                }
                yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                if fini:
                    break
    yield "data: [DONE]\n\n"


@app.post("/v1/chat/completions")
async def chat(request: Request, authorization: str | None = Header(default=None)):
    _verifier(authorization)
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "Corps JSON invalide")

    alias = body.get("model", "")
    cible = MODELES.get(alias)
    if not cible:
        raise HTTPException(404, f"Modèle '{alias}' inconnu. Disponibles : {', '.join(MODELES)}")

    payload = {
        "model": cible,
        "messages": body.get("messages", []),
        "options": _options(body),
        "stream": bool(body.get("stream")),
    }
    if not payload["stream"]:
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT) as client:
                reponse = await client.post(f"{OLLAMA_URL}/api/chat", json=payload)
        except httpx.ConnectError:
            raise HTTPException(502, f"Ollama injoignable sur {OLLAMA_URL} — lance 'ollama serve'")
        if reponse.status_code != 200:
            raise HTTPException(502, f"Ollama a répondu {reponse.status_code} : {reponse.text[:300]}")
        data = reponse.json()
        entree = data.get("prompt_eval_count", 0) or 0
        sortie = data.get("eval_count", 0) or 0
        return {
            "id": f"chatcmpl-{int(time.time())}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": alias,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": data.get("message", {}).get("content", "")},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": entree, "completion_tokens": sortie, "total_tokens": entree + sortie},
        }

    return StreamingResponse(_flux(payload, alias), media_type="text/event-stream")


@app.post("/v1/embeddings")
async def embeddings(request: Request, authorization: str | None = Header(default=None)):
    _verifier(authorization)
    body = await request.json()
    alias = body.get("model", "embeddings")
    cible = MODELES.get(alias, MODELES.get("embeddings", "nomic-embed-text"))

    entrees = body.get("input")
    if isinstance(entrees, str):
        entrees = [entrees]
    if not isinstance(entrees, list) or not entrees:
        raise HTTPException(400, "Le champ 'input' doit être une chaîne ou une liste de chaînes")

    vecteurs = []
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            for i, texte in enumerate(entrees):
                reponse = await client.post(
                    f"{OLLAMA_URL}/api/embeddings", json={"model": cible, "prompt": texte}
                )
                if reponse.status_code != 200:
                    raise HTTPException(502, f"Ollama a répondu {reponse.status_code} : {reponse.text[:200]}")
                vecteurs.append({"object": "embedding", "index": i, "embedding": reponse.json().get("embedding", [])})
    except httpx.ConnectError:
        raise HTTPException(502, f"Ollama injoignable sur {OLLAMA_URL}")

    caracteres = sum(len(t) for t in entrees)
    return {
        "object": "list",
        "data": vecteurs,
        "model": alias,
        "usage": {"prompt_tokens": caracteres // 4, "total_tokens": caracteres // 4},
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="info")
