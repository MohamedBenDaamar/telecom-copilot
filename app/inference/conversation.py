"""Only the public answer call may stream. Planning and verification remain private."""

import json
from dataclasses import asdict
from app.generation import NativeInstruct
from app.prompts.conversation import DIAGNOSIS


class ConversationalModel(NativeInstruct):
    history: tuple = ()
    emit = None

    def generate_with_timings(self, question, evidence, *, repair_reason=None, guidance=""):
        data = dict(
            question=question,
            history=self.history,
            passages=[asdict(e) for e in evidence],
            previous_validation_error=repair_reason,
        )
        raw, first, ms = self.complete(
            json.dumps(data, ensure_ascii=False),
            640,
            DIAGNOSIS,
            emit=self.emit if not repair_reason else None,
        )
        return raw if self.last_finish_reason == "stop" else "[ABSTAIN]", first, ms
