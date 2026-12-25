"""Optional local CPU inference from a mounted Transformers Qwen checkpoint."""

import time
from app.inference.conversation import ConversationalModel


class PortableModel(ConversationalModel):
    def __init__(self, path):
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM

        self.model_name = path
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model = AutoModelForCausalLM.from_pretrained(
            path, local_files_only=True, use_safetensors=True, torch_dtype=torch.float32
        ).eval()

    def complete(self, prompt, limit, instruction=None, *, emit=None):
        from transformers import TextStreamer

        start = time.perf_counter()
        messages = [{"role": "system", "content": instruction}] if instruction else []
        messages.append({"role": "user", "content": prompt})
        data = self.tokenizer.apply_chat_template(
            messages, add_generation_prompt=True, tokenize=False
        )
        tokens = self.tokenizer(data, return_tensors="pt", add_special_tokens=False)
        pieces = []
        first = None

        class Output(TextStreamer):
            def on_finalized_text(self, text, stream_end=False):
                nonlocal first
                if text:
                    if first is None:
                        first = (time.perf_counter() - start) * 1000
                    pieces.append(text)
                    if emit:
                        emit(text)

        stream = Output(self.tokenizer, skip_prompt=True, skip_special_tokens=True)
        output = self.model.generate(
            **tokens, streamer=stream, do_sample=False, max_new_tokens=limit
        )
        count = len(output[0]) - tokens["input_ids"].shape[1]
        self.last_finish_reason = "stop" if count < limit else "length"
        return "".join(pieces).strip(), first, (time.perf_counter() - start) * 1000
