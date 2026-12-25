"""Exercise the questions shipped by the web client without running a model."""

import asyncio
import re
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from app.schemas.chat import ChatRequest
from app.generation import Evidence, relevant
from scripts.chat_worker import retrieve

SOURCE = Path(__file__).resolve().parents[1] / "frontend/app/diagnostic.tsx"


def starters():
    block = SOURCE.read_text().split("const starters = [")[1].split("] as const")[0]
    return re.findall(r"""['"]([^'"\n]+\?)['"]""", block)


def test_starters_retrieve_section_openings_before_lower_priority_chunks():
    # Emulate late chunks outranking the opening of each section.
    async def ranked(*args, code, category):
        assert code and category is None
        return {
            "rrf": [
                {
                    "id": f"{code}-{offset}-{section}",
                    "payload": {
                        "code": code,
                        "section": section,
                        "offset": offset,
                        "content": "Example.",
                        "source": f"https://www.twilio.com/docs/api/errors/{code}",
                        "title": code,
                    },
                    "score": 0.02,
                }
                for offset in (900, 600, 300, 0)
                for section in ("Possible solutions", "Description")
            ]
        }

    questions = starters()
    assert len(questions) == 4
    description = "Description"
    action = "Possible solutions"
    expected = [
        [("30003", description), ("30007", description), ("30003", action), ("30007", action)],
        [("30003", action)],
        [("30007", description), ("30007", action)],
        [("30005", description), ("30006", description)],
    ]
    for question, wanted in zip(questions, expected, strict=True):
        chat = ChatRequest(prompt=question)
        with patch("app.retrieval.hybrid.hybrid_search", ranked):
            hits = asyncio.run(retrieve(chat, None, [], None))[: chat.top_k]
        evidence = [Evidence.from_hit(hit, n) for n, hit in enumerate(hits, 1)]
        assert relevant(question, evidence)
        assert len({e.passage_id for e in evidence}) == len(evidence)
        assert [(e.code, e.section, e.offset) for e in evidence[: len(wanted)]] == [
            (code, section, 0) for code, section in wanted
        ]


@pytest.mark.parametrize(
    "options",
    [
        {"prompt": "Que signifie 30007 ?", "filters": {"code": "30003"}},
        {"prompt": "Comparer 30003 et 30007", "top_k": 1},
        {"prompt": "Comparer 30003 et 30007", "filters": {"code": "30003"}},
    ],
)
def test_incompatible_search_does_not_broaden_filters(options):
    with patch("app.retrieval.hybrid.hybrid_search", new_callable=AsyncMock) as search:
        assert asyncio.run(retrieve(ChatRequest(**options), None, [], None)) == []
        search.assert_not_awaited()


def test_missing_filtered_code_stays_empty():
    chat = ChatRequest(
        prompt="Que signifie le code 30007 ?",
        filters={"category": "destination", "code": "30007"},
    )
    with patch("app.retrieval.hybrid.hybrid_search", new_callable=AsyncMock) as search:
        search.return_value = {"rrf": []}
        assert asyncio.run(retrieve(chat, None, [], None)) == []
        assert search.await_args.kwargs == {"code": "30007", "category": "destination"}


def test_out_of_scope_prompt_keeps_filters_and_abstains():
    chat = ChatRequest(prompt="Quelle météo à Tunis ?", filters={"code": "30007"})
    with patch("app.retrieval.hybrid.hybrid_search", new_callable=AsyncMock) as search:
        search.return_value = {"rrf": []}
        assert asyncio.run(retrieve(chat, None, [], None)) == []
        assert search.await_args.kwargs == {"category": None, "code": "30007"}
        assert not relevant(chat.prompt, [])
