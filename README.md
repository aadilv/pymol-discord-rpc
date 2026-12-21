# pymol-discord-rpc

<img width="840" height="630" alt="pymol-discord-preview-readme" src="https://github.com/user-attachments/assets/00801e4f-1ef4-4ce2-b422-eaa30ebcba55" />

Discord Rich Presence for PyMOL which shows what you're working on in your Discord profile including structures on screen, atom count, what you're doing (mutating, measuring, playing a movie etc.) and how long your session has been open.

Works on Windows, macOS and Linux, including flatpak and snap Discord. No dependencies.

## Install

1. Download the zip from the [latest release](../../releases/latest)
2. In PyMOL, open **Plugin > Plugin Manager > Install New Plugin**, click **Choose file...** and pick the zip
3. Restart PyMOL with the Discord desktop app open

It starts on its own when PyMOL opens.

## Commands

| Command | Function |
| --- | --- |
| `discord_rpc` | Shows whether it's on and the current privacy mode |
| `discord_rpc on` / `discord_rpc off` | Turns the presence on or off |
| `discord_rpc privacy, full\|pdb\|private` | Sets how much is shown and is saved between sessions |

You can also toggle it from **Plugin > Discord Presence (on/off)**.

## Privacy Options

- `full`: every object name and the session file name
- `pdb` (default): only object names that are PDB IDs (ex. 1iep). Other objects show as a count
- `private`: no names or counts, just "Working on a structure"

## License

BSD 2-Clause. Not affiliated with Schrödinger or Discord.
