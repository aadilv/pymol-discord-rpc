"""
pymol_discord_rpc

Shows what you're doing in PyMOL on your Discord profile.
"""
import threading
import time

from pymol import cmd
from pymol.plugins import addmenuitemqt, pref_get, pref_save, pref_set

from . import ipc, presence

__version__ = "0.0.1"

CLIENT_ID = "1567192552938012724"
UPDATE_EVERY = 15
PRIVACY_KEY = "DISCORD_RPC_PRIVACY"
RESEND_EVERY = 30

_stop = threading.Event()
_thread = None


def _run():
    start = int(time.time())
    client = None
    last = None
    last_sent = 0

    while not _stop.is_set():
        try:
            if client is None:
                client = ipc.DiscordIPC(CLIENT_ID)
                client.connect()

            activity = presence.build_activity(start, pref_get(PRIVACY_KEY, "pdb"))
            now = time.time()
            if activity != last or now - last_sent >= RESEND_EVERY:
                client.set_activity(activity)
                last = activity
                last_sent = now
        except (OSError, RuntimeError):
            # discord isn't open or went away, try again next tick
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


def discord_rpc(action="status", value=""):
    """
DESCRIPTION

    Show what you're doing in PyMOL on your Discord profile.

USAGE

    discord_rpc [ on | off | status ]

    discord_rpc privacy, [ full | pdb | private ]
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
        print(" discord_rpc: %s, privacy %s" % ("on" if running else "off", pref_get(PRIVACY_KEY, "pdb")))
    elif action == "privacy":
        mode = str(value).strip().lower()
        if mode not in presence.PRIVACY_MODES:
            print(" discord_rpc: privacy is %s, use full, pdb or private" % pref_get(PRIVACY_KEY, "pdb"))
            return
        pref_set(PRIVACY_KEY, mode)
        pref_save(quiet=1)
        print(" discord_rpc: privacy set to %s" % mode)
    else:
        print(" discord_rpc: unknown option '%s', use on, off, status or privacy" % action)


cmd.extend("discord_rpc", discord_rpc)


def _toggle():
    discord_rpc("off" if _thread is not None and _thread.is_alive() else "on")


def __init_plugin__(app=None):
    addmenuitemqt("Discord Presence (on/off)", _toggle)
    discord_rpc("on")