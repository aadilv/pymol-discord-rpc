import json
import os
import socket
import struct
import sys
import time
import uuid

HEADER = "<II"

OP_HANDSHAKE = 0
OP_FRAME = 1
OP_CLOSE = 2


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
        folders = [
            base,
            os.path.join(base, "app", "com.discordapp.Discord"),
            os.path.join(base, "snap.discord"),
        ]
        return [os.path.join(f, "discord-ipc-%d" % i) for f in folders for i in range(10)]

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

        self.send(OP_HANDSHAKE, {"v": 1, "client_id": self.client_id})
        op, reply = self.recv()
        if op == OP_CLOSE:
            raise ConnectionError("Discord rejected the handshake: %s" % reply.get("message"))
        return reply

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

    def command(self, cmd, args):
        self.send(OP_FRAME, {"cmd": cmd, "args": args, "nonce": str(uuid.uuid4())})
        op, reply = self.recv()
        if op == OP_CLOSE:
            raise ConnectionError("Discord closed the connection: %s" % reply.get("message"))
        if reply.get("evt") == "ERROR":
            raise RuntimeError("Discord rejected %s: %s" % (cmd, reply.get("data", {}).get("message")))
        return reply

    def set_activity(self, activity):
        return self.command("SET_ACTIVITY", {"pid": os.getpid(), "activity": activity})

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
        ready = ipc.connect()
        print("connected as", ready["data"]["user"]["username"])

        reply = ipc.set_activity({
            "details": "Testing the IPC client",
            "state": "Hello from plain Python",
            "timestamps": {"start": int(time.time())},
        })
        print(json.dumps(reply, indent=2))

        input("presence is live, press enter to quit ")
    finally:
        ipc.close()