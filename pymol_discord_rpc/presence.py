"""Turns what's on screen in PyMOL into a Discord activity."""
from pymol import cmd

MAX_NAMES = 3  # names shown before it switches to "+N more"


def visible_structures():
    names = cmd.get_names("public_nongroup_objects", enabled_only=1) or []
    return [n for n in names if cmd.get_type(n) == "object:molecule"]


def loaded_structures():
    names = cmd.get_names("public_nongroup_objects") or []
    return [n for n in names if cmd.get_type(n) == "object:molecule"]


def _plural(count, word):
    return "%d %s%s" % (count, word, "" if count == 1 else "s")


def build_activity(start):
    shown = visible_structures()

    if shown:
        details = "Viewing " + ", ".join(shown[:MAX_NAMES])
        extra = len(shown) - MAX_NAMES
        if extra > 0:
            details += " +%d more" % extra

        atoms = sum(cmd.count_atoms(name, quiet=1) for name in shown)
        state = "%s · %s atoms" % (_plural(len(shown), "structure"), "{:,}".format(atoms))
    else:
        hidden = len(loaded_structures())
        if hidden:
            details = "No structures shown"
            state = "%s, all hidden" % _plural(hidden, "structure")
        else:
            details = "Starting a session"
            state = "No structures loaded"

    return {
        "details": details,
        "state": state,
        "timestamps": {"start": start},
    }