"""Real E5 routing and paging checks on CPU. No generated output or external calls."""

import asyncio
import json
from contextlib import redirect_stdout
import sys
from app.catalogue import catalogue
from app.schemas.chat import WorkerRequest
from app.dialogue import Memory, resolve
from scripts.navigation_baseline import navigation
from app.retrieval.encoder import CACHE, REVISION
from scripts.chat_worker import encoder, infer

REQUESTS = [
    "what r the diff codes err ?",
    "non mate code rrr twilio",
    "j e voudrere avoir tous les code erreur de twilio",
    "quelle sont les erreur et leur difnision?",
    "What are the various error codes?",
    "Liste moi les erreurs",
    "Quels sont les codes d'erreur ?",
    "list all errors",
    "J'aimerais que tu me donnes tous les codes d'erreur de Twilio",
]
CONTROLS = [
    "Liste des codes erreur Stripe",
    "Why did I get a Twilio error?",
    "Compare les deux codes",
    "Quels sont les codes de filtrage ?",
    "Liste les erreurs de carte bancaire",
    "Liste des codes erreur banque",
]


async def run():
    for name in ["tokenizer.json", "onnx/model_quantized.onnx"]:
        if not (CACHE / REVISION / name).is_file():
            raise RuntimeError("Prepare the E5 cache first")
    history = []
    rows = []
    for prompt in REQUESTS + ["Afficher la page suivante du catalogue."] * 6:
        request = WorkerRequest(prompt=prompt, history=history[-3:])
        plan = navigation(prompt, request.history, encoder)
        if not plan:
            raise ValueError(f"Missing E5 route: {prompt}")
        route = resolve(request, plan, request.history)
        offset = 0 if prompt in REQUESTS else history[-1].cursor
        expected = list(catalogue())[offset : offset + request.top_k]
        if route.tool != "catalogue" or route.codes != expected:
            raise ValueError(f"Wrong page: {prompt}")
        with redirect_stdout(sys.stderr):
            answer = await infer(request)
        if [c.code for c in answer.citations] != expected:
            raise ValueError("Citation mismatch")
        history.append(Memory(prompt=prompt, codes=route.codes, cursor=route.cursor))
        rows.append([prompt, route.codes])
    for prompt in CONTROLS:
        if navigation(prompt, [], encoder) is not None:
            raise ValueError(f"Overbroad selection: {prompt}")
    return {"encoder": REVISION, "rows": rows, "deferred_to_planner": CONTROLS}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run()), ensure_ascii=False, indent=2))
