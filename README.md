# Parry Visualizer for bbport

Lock on to an enemy and a small gem floats over its head. **Orange-red:** a shot would not parry it now. **Blue-green:** shoot now, the attack can be parried. For [bbport](https://github.com/Supermedo/bloodborne_pc) (Bloodborne on PC), with a switch on bbport's own Cheats page.

**[Download the zip (v1.0.1 beta)](https://github.com/Encryptedprinter/bbport-parry-visualizer/releases/download/v1.0.1-beta/Parry-Visualizer-for-bbport-v1.0.1-beta.zip)**

- Shows the game's own parry window, so it works on everything that can be parried by a shot
- Silent, and it changes nothing about the fight
- You do **not** need ReShade: the part that draws the gem is included, is used for this game only, and installs nothing into Windows

This is a **beta**: the same visualizer has been in use for weeks in our own setup, but this stand-alone package is new. If something looks wrong, please open an issue.

## Install

1. Close the game and bbport.
2. Unpack the `Parry Visualizer` folder into your bbport folder (the one with `Bloodborne.exe`). Anywhere else works too: the installer then looks for bbport by itself and shows you what it found. Press Enter, or copy and paste the right folder's address, or drag and drop the folder onto the window.
3. Run `Install.cmd` in that folder.
4. Open `Bloodborne.exe`, switch on **Expert view**, open **Cheats** and tick **Parry Visualizer (silent gem over the enemy)**.

After a bbport update, run `Install.cmd` again. To remove the mod, close the game and run `Uninstall.cmd`.

This mod was called **Parry Trainer** until December 2026. If you have that one, just run the new `Install.cmd`: the line on the Cheats page gets the new name, and your tick and gem size stay. The files keep the old name, so updating just works.

Gem too big or too high? Change `GemSize` and `GemHeight` in `parry_trainer\ParryTrainer.ini` in your bbport folder.

## What it changes

bbport has no way to add a line to its Cheats page, so the installer edits your copy of bbport: one entry in the Cheats list inside `Bloodborne.exe` (the launcher), one marked block each in `run.py` and `scripts\patches.py`, one small script, and the folder `parry_trainer`. It keeps the originals, and `Uninstall.cmd` takes everything out again. If your bbport version looks different from what it expects, it stops and changes nothing.

Your game files are never changed. This repository contains no game files and no part of bbport. You need your own Bloodborne 1.09 game files. Made for bbport 1.9.9.

## Good to know

- Offline only: it stays off online and in Seamless co-op.
- The gem only shows while you are locked on.
- Not tested yet: bbport's frame generation, and PCs where ReShade is already installed for Vulkan games. If another mod already loads ReShade for this game, the visualizer steps aside.
- It gets along with the [Practice Dummy for bbport](https://github.com/Encryptedprinter/bbport-practice-dummy).
- bbport's log names this mod at every start, and the installer updates bbport's file list so its own check does not warn about the change. Please uninstall this mod before asking the bbport team for help.
- Windows may say "Windows protected your PC" for a small downloaded tool: "More info", "Run anyway". An antivirus may look twice at an edited program or at `ReShade64.dll`.
- To find bbport, the installer looks at folder names on your drives, for about 20 seconds. Nothing is opened, kept or sent.

## How it was made

Idea, design and play-testing: Carver. The code, the installer and this page were written by an AI (Claude, by Anthropic) at Carver's direction. The source of everything we made is in `Parry Visualizer/files`.

[ReShade](https://reshade.me) is by Patrick Mours (crosire), BSD 3-Clause; its `ReShade64.dll` (6.8.0) is included unchanged, see `LICENSE-ReShade.txt`.

Not affiliated with bbport, ReShade, FromSoftware or Sony. Licence: GPL-2.0-or-later (ReShade: BSD 3-Clause).
