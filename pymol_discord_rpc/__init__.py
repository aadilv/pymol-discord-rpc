"""
pymol_discord_rpc

Shows what you're doing in PyMOL on your Discord profile.
"""
import threading
import time

from pymol import cmd

from . import ipc

__version__ = "0.0.1"

CLIENT_ID = "1567192552938012724"
UPDATE_EVERY = 15

_stop = threading.Event()
_thread = None


def _build_activity(start):
    count = len(cmd.get_object_list() or [])
    return {
        "details": "In PyMOL",
        "state": "%d object%s loaded" % (count, "" if count == 1 else "s"),
        "timestamps": {"start": start},
    }


def _run():
    start = int(time.time())
    client = None
    last = None

    while not _stop.is_set():
        try:
            if client is None:
                client = ipc.DiscordIPC(CLIENT_ID)
                client.connect()

            activity = _build_activity(start)
            if activity != last:
                client.set_activity(activity)
                last = activity
        except (OSError, RuntimeError):
            if client:
                client.close()
            client = None

        _stop.wait(UPDATE_EVERY)

    if client:
        try:
            client.set_activity(None)
        except (OSError, RuntimeError):
            pass
        client.close()


def discord_rpc(action="status"):
    """
DESCRIPTION

    Show what you're doing in PyMOL on your Discord profile.

USAGE

    discord_rpc [ on | off | status ]
    """
    global _thread
    action = str(action).strip().lower()
    running = _thread is not None and _thread.is_alive()

    if action == "on":
        if running:
            print(" discord_rpc: already running")
            return
        _stop.clear()
        _thread = threading.Thread(target=_run, name="discord_rpc", daemon=True)
        _thread.start()
        print(" discord_rpc: on")
    elif action == "off":
        if not running:
            print(" discord_rpc: already off")
            return
        _stop.set()
        print(" discord_rpc: off")
    elif action == "status":
        print(" discord_rpc: %s" % ("on" if running else "off"))
    else:
        print(" discord_rpc: unknown option '%s', use on, off or status" % action)


cmd.extend("discord_rpc", discord_rpc)


def __init_plugin__(app=None):
    discord_rpc("on")