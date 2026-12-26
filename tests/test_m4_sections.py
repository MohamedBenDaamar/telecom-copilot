from unittest.mock import Mock

import pytest

from app.generation import Evidence
from scripts.m4_legacy import GroundedAnswerGenerator
from scripts.legacy_ranking import section_rank


def test_section_ranking_keeps_fused_hits_and_balances_requested_codes():
    hits = [
        {"id": index, "payload": {"code": code, "section": section}}
        for index, (code, section) in enumerate(
            [
                ("30009", "Description"),
                ("30099", "Possible causes"),
                ("30099", "Possible solutions"),
                ("30099", "Possible solutions"),
                ("30099", "Description"),
                ("30098", "Possible solutions"),
                ("30098", "Description"),
            ]
        )
    ]

    def ids(question):
        result = section_rank(question, hits)
        assert sorted(hit["id"] for hit in result) == list(range(7))
        return [hit["id"] for hit in result]

    assert ids("Que signifie 30099 ?")[0] == 4
    assert ids("Que vérifier après 30099 ?")[:2] == [2, 3]
    assert ids("Que signifie 30099 et que vérifier ?")[:2] == [2, 4]
    assert ids("Que vérifier pour 30099 et 30098 ?")[:2] == [2, 5]
    assert ids("Que vérifier sur le mobile ?")[:2] == [0, 2]
    assert ids("Autre demande") == list(range(7))


@pytest.mark.parametrize(
    "claim",
    [
        "Le test permet de diagnostiquer un problème de segmentation",
        "Le problème est lié à la structure du message",
        "Un SMS court est plus facilement livré",
        "Le test élimine l’hypothèse d’un problème de format ou de traitement du message",
        "Ce test permet d’exclure une panne de réseau",
        "Le problème vient du traitement par le réseau",
    ],
)
def test_short_message_trial_cannot_establish_mechanism(claim):
    validator = GroundedAnswerGenerator(Mock())
    proof = [
        Evidence(
            "C1",
            "a",
            "30099",
            "url",
            "Test",
            "Possible solutions",
            "Test whether a shorter one-segment message is received.",
        ),
        Evidence(
            "C2",
            "b",
            "30099",
            "url",
            "Test",
            "Possible solutions",
            "Retry with a shorter body to help rule out segmenting or encoding issues.",
        ),
    ]
    question = "Pourquoi tester un SMS plus court ?"
    assert (
        validator.validate(question, proof, claim + " [C1].").abstention_reason
        == "unsupported_segment_diagnosis"
    )
    assert (
        validator.validate(
            question, proof, "Testez la réception d’un SMS d’un seul segment [C1]."
        ).status
        == "answered"
    )
    assert (
        validator.validate(
            question, proof, "Ce test aide à écarter un problème de segmentation [C2]."
        ).status
        == "answered"
    )


def test_additional_segments_explicit_in_cited_source_are_allowed():
    validator = GroundedAnswerGenerator(Mock())
    proof = [
        Evidence(
            "C1",
            "p",
            "30089",
            "url",
            "Price",
            "Possible solutions",
            "Unicode characters could cause the message to require additional segments.",
        )
    ]
    result = validator.validate(
        "Quel est l’effet des caractères Unicode ?",
        proof,
        "Les caractères Unicode peuvent nécessiter plusieurs segments [C1].",
    )
    assert result.status == "answered"


def test_ragas_metric_batches_use_valid_real_schemas(monkeypatch):
    monkeypatch.setenv("RAGAS_DO_NOT_TRACK", "true")
    ragas = pytest.importorskip("ragas")
    from ragas.validation import validate_required_columns, validate_supported_metrics
    from scripts import ragas_eval
    from types import SimpleNamespace

    observed = []

    def verify(dataset, metrics, **kwargs):
        validate_required_columns(dataset, metrics)
        validate_supported_metrics(dataset, metrics)
        observed.append(([m.name for m in metrics], len(dataset)))
        return SimpleNamespace(scores=[{} for _ in dataset])

    monkeypatch.setattr(ragas, "evaluate", verify)
    monkeypatch.setattr(ragas_eval, "build_local_models", lambda: (None, None, "mock", "mock"))
    row = {
        "user_input": "Où est le colis ?",
        "reference": "Paris",
        "retrieved_contexts": ["Le colis est à Paris."],
    }
    scores, _, _, _ = ragas_eval.measure_rows([row, dict(row, response="Paris")])
    assert observed == [
        (["context_precision", "context_recall"], 2),
        (["faithfulness", "answer_relevancy"], 1),
    ]
    assert set(scores[0]) == {"context_precision", "context_recall"}
    assert len(scores[1]) == 4


def test_candidate_comparison_replays_original_ranks_and_evidence():
    import json

    from scripts.m4_section_compare import BENCHMARKS, compare

    recorded = json.loads((BENCHMARKS / "m4_confirm_differences.json").read_text())
    computed = compare()
    assert len(recorded) == len(computed) == 30
    for receipt, current in zip(recorded, computed, strict=True):
        timings = receipt.pop("selection_trials")
        assert len(timings) == 3
        assert all(t["B_ns"] >= 0 and t["S_ns"] >= 0 for t in timings)
        current.pop("selection_trials")
        assert receipt == current


def test_frozen_trial_claims_and_original_failure_are_checked_without_case_ids():
    import json
    from scripts.m4_section_compare import BENCHMARKS

    validator = GroundedAnswerGenerator(Mock())
    failures = 0
    for filename in ("m4_campaign_final_C.json", "m4_audit_B.json"):
        rows = json.loads((BENCHMARKS / filename).read_text())["traces"]
        for row in rows:
            if (
                "segmentation ou de traitement" in row["answer"]
                or "hypothèse qu'un problème de format" in row["answer"]
            ):
                proof = [Evidence(**e) for e in row["evidence"]]
                decision = validator.validate(row["question"], proof, row["answer"])
                assert decision.abstention_reason == "unsupported_segment_diagnosis"
                failures += 1
    assert failures == 2


def test_encoding_limits_do_not_imply_a_segmentation_diagnosis():
    validator = GroundedAnswerGenerator(Mock())
    proof = [
        Evidence(
            "C1",
            "p",
            "30089",
            "url",
            "Limits",
            "Possible causes",
            "UCS-2 encoded messages could have different limitations than GSM encoded messages.",
        )
    ]
    question = "Quelles limites pour un SMS ?"
    supported = "Les limites peuvent varier selon l’encodage UCS-2 ou GSM [C1]."
    assert validator.validate(question, proof, supported).status == "answered"
    assert (
        validator.validate(question, proof, "La segmentation est défectueuse [C1].").status
        == "abstained"
    )


def test_hybrid_search_exposes_original_fusion_and_section_priority(monkeypatch):
    import asyncio
    from unittest.mock import AsyncMock
    from app.retrieval import hybrid

    hits = [
        {"id": str(i), "score": 1 / i, "payload": {"code": "30099", "section": section}}
        for i, section in enumerate(("Possible causes", "Description"), 1)
    ]
    monkeypatch.setattr(hybrid, "search", AsyncMock(return_value=hits))
    lexical = Mock()
    lexical.search.return_value = hits
    result = asyncio.run(
        hybrid.hybrid_search(None, [], "Que signifie le code 30099 ?", lexical, limit=1)
    )
    assert [h["id"] for h in result["rrf"]] == ["1", "2"]
    assert result["reranked"] == [result["rrf"][0]]
    assert section_rank("Que signifie le code 30099 ?", result["rrf"])[0] == result["rrf"][1]


def test_short_trial_allows_only_the_explicitly_documented_diagnostic_scope():
    validator = GroundedAnswerGenerator(Mock())
    proof = [
        Evidence(
            "C1",
            "p",
            "30088",
            "url",
            "Trial",
            "Possible solutions",
            "Try a shorter one-segment body. This can help isolate sender type or content-related delivery issues.",
        )
    ]
    question = "Pourquoi tester un message court ?"
    statement = "Ce test peut isoler les problèmes liés au type d’expéditeur ou au contenu"
    assert validator.validate(question, proof, statement + " [C1].").status == "answered"
    for addition in (" et exclure une panne réseau", " et diagnostiquer la segmentation"):
        assert (
            validator.validate(question, proof, statement + addition + " [C1].").status
            == "abstained"
        )
