"""Multilingual E5. Masked mean pooling and L2 normalization on CPU."""

import os
import time
import httpx

from .corpus import CACHE

MODEL = "Xenova/multilingual-e5-small"
REVISION = "761b726dd34fb83930e26aab4e9ac3899aa1fa78"
DIM = 384


def download(filename):
    path = CACHE / REVISION / filename
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    for attempt in range(3):
        try:
            with httpx.stream(
                "GET",
                f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{filename}",
                follow_redirects=True,
                timeout=90,
            ) as response:
                response.raise_for_status()
                with tmp.open("wb") as output:
                    for chunk in response.iter_bytes():
                        output.write(chunk)
            tmp.replace(path)
            return path
        except httpx.HTTPError as exc:
            if attempt == 2:
                raise RuntimeError(f"Cannot download {filename}: {type(exc).__name__}") from None
            time.sleep(2**attempt)


class Encoder:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        tokenizer = Tokenizer.from_file(str(download("tokenizer.json")))
        tokenizer.enable_padding(pad_id=tokenizer.token_to_id("<pad>"), pad_token="<pad>")
        tokenizer.enable_truncation(max_length=512)
        self.tokenizer = tokenizer
        options = ort.SessionOptions()
        options.intra_op_num_threads = min(os.cpu_count() or 1, 4)
        self.session = ort.InferenceSession(
            str(download("onnx/model_quantized.onnx")), options, providers=["CPUExecutionProvider"]
        )

    def encode(self, texts: list[str], kind: str) -> list[list[float]]:
        import numpy as np

        if kind not in {"query", "passage"}:
            raise ValueError("Invalid E5 prefix")
        vectors = []
        for start in range(0, len(texts), 16):
            batch = self.tokenizer.encode_batch([f"{kind}: {s}" for s in texts[start : start + 16]])
            ids = np.asarray([t.ids for t in batch], dtype=np.int64)
            mask = np.asarray([t.attention_mask for t in batch], dtype=np.int64)
            values = dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids))
            hidden = self.session.run(
                None, {i.name: values[i.name] for i in self.session.get_inputs()}
            )[0]
            pooled = (hidden * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
            pooled /= np.linalg.norm(pooled, axis=1, keepdims=True)
            if pooled.shape != (len(batch), DIM) or not np.isfinite(pooled).all():
                raise ValueError("Invalid embedding")
            vectors.extend(pooled.tolist())
        return vectors


if __name__ == "__main__":
    print("EMBEDDING", len(Encoder().encode(["Pourquoi ce SMS est-il filtré ?"], "query")[0]))
