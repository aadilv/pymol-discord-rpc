import json
import os
import socket
import struct
import sys

HEADER = ">II"


class DiscordIPC:
    def __init__(self, client_id):
        self.client_id = str(client_id)
        self._sock = None
        self._pipe = None

    def _candidate_paths(self):
        if sys.platform == "win32":
            return [r"\\?\pipe\discord-ipc-%d" % i for i in range(10)]
        base = (os.environ.get("XDG_RUNTIME_DIR") or os.environ.get("TMPDIR")
                or os.environ.get("TMP") or os.environ.get("TEMP") or "/tmp")
        return [os.path.join(base, "discord-ipc-%d" % i) for i in range(10)]

    def connect(self):
        for path in self._candidate_paths():
            try:
                if sys.platform == "win32":
                    self._pipe = open(path, "r+b", buffering=0)
                else:
                    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    try:
                        sock.connect(path)
                    except OSError:
                        sock.close()
                        raise
                    self._sock = sock
                break
            except OSError:
                continue
        else:
            raise ConnectionError("couldn't find Discord, is it running?")

        # handshake is opcode 0
        self.send(0, {"v": 1, "client_id": self.client_id})
        return self.recv()

    def send(self, op, payload):
        data = json.dumps(payload).encode("utf-8")
        frame = struct.pack(HEADER, op, len(data)) + data
        if self._pipe:
            self._pipe.write(frame)
        else:
            self._sock.sendall(frame)

    def _read_exact(self, n):
        buf = b""
        while len(buf) < n:
            if self._pipe:
                chunk = self._pipe.read(n - len(buf))
            else:
                chunk = self._sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("Discord closed the connection")
            buf += chunk
        return buf

    def recv(self):
        op, length = struct.unpack(HEADER, self._read_exact(8))
        return op, json.loads(self._read_exact(length).decode("utf-8"))

    def close(self):
        for handle in (self._pipe, self._sock):
            if handle:
                try:
                    handle.close()
                except OSError:
                    pass
        self._pipe = self._sock = None


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python ipc.py <client_id>")

    ipc = DiscordIPC(sys.argv[1])
    try:
        op, reply = ipc.connect()
        print("op", op)
        print(json.dumps(reply, indent=2))
    finally:
        ipc.close()