"""Turns what's on screen in PyMOL into a Discord activity."""
import os
import re

from pymol import cmd

MAX_NAMES = 3  # names shown before it switches to "+N more"
FIELD_MAX = 128
ICON_URL = "https://raw.githubusercontent.com/aadilv/pymol-discord-rpc/main/pymol_discord_rpc/icon.svg.png"

# wizard module name -> show in discord
WIZARDS = {
    "mutagenesis": "Mutating residues",
    "nucmutagenesis": "Mutating nucleotides",
    "measurement": "Measuring",
    "pair_fit": "Fitting structures",
    "sculpting": "Sculpting",
    "density": "Looking at density",
}

PRIVACY_MODES = ("full", "pdb", "private")
PDB_ID = re.compile(r"\d[a-z0-9]{3}|pdb_[a-z0-9]{8}", re.I)


def visible_structures():
    # enabled objects only (maps, cgos and distance objects aren't structures)
    names = cmd.get_names("public_nongroup_objects", enabled_only=1) or []
    return [n for n in names if cmd.get_type(n) == "object:molecule"]


def loaded_structures():
    names = cmd.get_names("public_nongroup_objects") or []
    return [n for n in names if cmd.get_type(n) == "object:molecule"]


def current_activity():
    wizard = cmd.get_wizard()
    if wizard is not None:
        # class names vary between pymol versions, the module name doesn't
        module = type(wizard).__module__.rsplit(".", 1)[-1]
        return WIZARDS.get(module, "Using a wizard")
    if cmd.get_movie_playing():
        return "Playing a movie"
    return None


def _fit(text):
    return text if len(text) <= FIELD_MAX else text[:FIELD_MAX - 3] + "..."


def _plural(count, word):
    return "%d %s%s" % (count, word, "" if count == 1 else "s")


def is_pdb_id(name):
    return PDB_ID.match(name) is not None


def _names_line(names, privacy):
    public = names if privacy == "full" else [n for n in names if is_pdb_id(n)]
    local = len(names) - len(public)

    line = ", ".join(public[:MAX_NAMES])
    extra = len(public) - MAX_NAMES
    if extra > 0:
        line += " +%d more" % extra
    if local:
        local_text = _plural(local, "local structure")
        line = "%s + %s" % (line, local_text) if line else local_text
    return line


def build_activity(start, privacy="pdb"):
    shown = visible_structures()

    if shown and privacy == "private":
        details = current_activity() or "Working on a structure"
        state = "Private session"
    elif shown:
        names = _names_line(shown, privacy)
        doing = current_activity()
        details = "%s \u00b7 %s" % (doing, names) if doing else "Viewing " + names

        atoms = sum(cmd.count_atoms(name, quiet=1) for name in shown)
        state = "%s \u00b7 %s atoms" % (_plural(len(shown), "structure"), "{:,}".format(atoms))

        session = cmd.get("session_file")
        if privacy == "full" and session:
            state = "%s \u00b7 %s" % (os.path.basename(session), state)
    else:
        hidden = len(loaded_structures())
        if hidden:
            details = "No structures shown"
            state = "%s, all hidden" % _plural(hidden, "structure")
        else:
            details = "Starting a session"
            state = "No structures loaded"

    return {
        "details": _fit(details),
        "state": _fit(state),
        "timestamps": {"start": start},
        "assets": {"large_image": ICON_URL, "large_text": "PyMOL"},
    }