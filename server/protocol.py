"""Small stdio JSON-RPC transport. Keep all writes on the event loop."""
import asyncio
import json
import sys

LIMIT = 4_194_304


class RpcError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


async def stream():
    reader = asyncio.StreamReader(limit=8192)
    loop = asyncio.get_running_loop()
    await loop.connect_read_pipe(lambda: asyncio.StreamReaderProtocol(reader), sys.stdin.buffer)
    while True:
        try:
            header = await reader.readuntil(b"\r\n\r\n")
        except asyncio.IncompleteReadError as exc:
            if exc.partial:
                raise ValueError("truncated header") from None
            return
        lengths = []
        for field in header[:-4].decode("ascii").split("\r\n"):
            name, value = field.split(":", 1)
            if name.lower() == "content-length":
                lengths.append(value.strip())
        if len(lengths) != 1 or not lengths[0].isdigit() or not 0 < int(lengths[0]) <= LIMIT:
            raise ValueError("invalid Content-Length")
        body = await reader.readexactly(int(lengths[0]))
        try:
            message = json.loads(body.decode("utf-8"))
        except (ValueError, RecursionError):
            send(failure(None, -32700, "invalid JSON"))
            continue
        if (not isinstance(message, dict) or message.get("jsonrpc") != "2.0"
                or type(message.get("method")) is not str
                or ("id" in message and type(message["id"]) not in (int, str))):
            send(failure(None, -32600, "invalid request"))
            continue
        yield message


def failure(request, code, message):
    return {"id": request, "error": {"code": code, "message": message}}


def send(message):
    data = json.dumps({"jsonrpc": "2.0", **message}, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")
    sys.stdout.buffer.write(f"Content-Length: {len(data)}\r\n\r\n".encode("ascii") + data)
    sys.stdout.buffer.flush()
