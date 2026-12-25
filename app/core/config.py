import os


def worker_address() -> tuple[str, int]:
    return os.getenv("CHAT_WORKER_HOST", "127.0.0.1"), int(os.getenv("CHAT_WORKER_PORT", "8768"))
