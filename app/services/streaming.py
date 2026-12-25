"""Line-framed provisional answer deltas. Nothing else from the model is public."""

import json
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

PREFIX = b"delta "


class Delta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=4096)
    kind: Literal["draft"] = "draft"


def publish(text: str):
    print("delta " + json.dumps({"text": text}, ensure_ascii=False), flush=True)
