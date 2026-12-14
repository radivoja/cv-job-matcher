import asyncio
import logging
from collections import deque


class BufferHandler(logging.Handler):
    def __init__(self, maxlen: int = 500):
        super().__init__()
        self.records: deque[dict] = deque(maxlen=maxlen)
        self._listeners: list[asyncio.Queue] = []

    def emit(self, record: logging.LogRecord) -> None:
        entry = {
            "timestamp": self.format(record).split(" | ")[0] if " | " in self.format(record) else "",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        self.records.append(entry)
        for queue in self._listeners:
            try:
                queue.put_nowait(entry)
            except asyncio.QueueFull:
                pass

    def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=50)
        self._listeners.append(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._listeners.remove(queue)


log_buffer = BufferHandler(maxlen=500)
