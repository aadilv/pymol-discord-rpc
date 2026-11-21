"""Turns what's on screen in PyMOL into a Discord activity."""
from pymol import cmd

MAX_NAMES = 3  # names shown before it switches to "+N more"

# wizard module name -> show in discord
WIZARDS = {
    "mutagenesis": "Mutating residues",
    "nucmutagenesis": "Mutating nucleotides",
    "measurement": "Measuring",
    "pair_fit": "Fitting structures",
    "sculpting": "Sculpting",
    "density": "Looking at density",
}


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


def _plural(count, word):
    return "%d %s%s" % (count, word, "" if count == 1 else "s")


def build_activity(start):
    shown = visible_structures()

    if shown:
        names = ", ".join(shown[:MAX_NAMES])
        extra = len(shown) - MAX_NAMES
        if extra > 0:
            names += " +%d more" % extra

        doing = current_activity()
        details = "%s · %s" % (doing, names) if doing else "Viewing " + names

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