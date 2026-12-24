PARRY VISUALIZER for bbport (Bloodborne on PC)   v1.0.1 beta
============================================================

Lock on to an enemy and a small gem floats over its head:

  * ORANGE-RED: a shot would not parry it now.
  * BLUE-GREEN: shoot now, the attack can be parried.

It shows the game's own parry window, so it works on everything that can be parried by a shot. It is silent, it changes
nothing about the fight, and it goes on and off with one tick on bbport's own Cheats page.


NEEDS
-----
  * bbport for Windows by SuperMedo, with your own Bloodborne game files, version 1.09. Made for bbport 1.9.9.
  * Nothing else. You do NOT need ReShade: the part that draws the gem is included. It is used for this game only, and
    nothing is installed into Windows.


INSTALL
-------
  1. Close the game and bbport.
  2. Unpack the "Parry Visualizer" folder, best into your bbport folder (the one with Bloodborne.exe). Elsewhere works too:
     Install.cmd then looks for bbport by itself and shows you what it found. Press Enter, or copy and paste the right
     folder's address, or drag and drop the folder onto the window.
  3. Double-click Install.cmd in it. It takes a few seconds and tells you when it is done.
     Windows may say "Windows protected your PC", as it does for any small downloaded tool: "More info", "Run anyway".
  4. Open Bloodborne.exe, switch on "Expert view" at the bottom of the side bar, and open "Cheats".
  5. Tick "Parry Visualizer (silent gem over the enemy)" and press PLAY.

AFTER A BBPORT UPDATE the line is gone from the Cheats page: run Install.cmd again.

REMOVE: close the game and double-click Uninstall.cmd.

THIS MOD WAS CALLED "PARRY TRAINER" until December 2026. Do you have that one? Just run Install.cmd: the line on the
Cheats page gets the new name, your tick and your gem size stay. The files keep the old name, so updating just works.


GEM TOO BIG, TOO HIGH, TOO LOW?
-------------------------------
Close the game and open parry_trainer\ParryTrainer.ini in your bbport folder with Notepad:
  GemSize=90      its size
  GemHeight=0.75  metres above the lock-on point
(The Home key opens ReShade's own menu in the game, where the same two can be moved while you look at them.)


WHAT IT CHANGES (please read)
-----------------------------
bbport has no way to add a line to its Cheats page, so the installer edits your copy of bbport:
  * one entry is added to the Cheats list inside Bloodborne.exe (bbport's launcher);
  * one marked block is added to run.py and one to scripts\patches.py;
  * one small script is copied into scripts\, and the folder parry_trainer is added;
  * those two files' entries in bbport's own file list are updated to match.
The originals are kept in "parry-trainer-backup", and Uninstall.cmd takes everything out again. The edited launcher is
test-started before it replaces the old one. If your bbport version looks different from what the installer expects, it
stops and changes nothing. Your game files are never changed.

No game files and no part of bbport are in this download. To find bbport, the installer looks at folder names on your
drives, for about 20 seconds. Nothing is opened, kept or sent.


PLEASE NOTE
-----------
  * Offline only. It stays off when you play online or in Seamless co-op.
  * The gem only shows while you are locked on.
  * If another mod already loads ReShade for this game, only one of them can: the visualizer then steps aside.
  * It gets along with the Practice Dummy for bbport.
  * bbport checks its own files at every start. The installer enters its two changed files in that list
    (bbport-files.json), so you get no warning about them; bbport's log names this mod at every start instead. Please
    uninstall it before you ask the bbport team for help with a problem.
  * An antivirus may look twice at an edited program or at ReShade64.dll.


HOW IT WAS MADE
---------------
Idea, design and play-testing: Carver. The code was written by an AI (Claude, by Anthropic) at Carver's direction.
The source of everything we made is in the "files" folder, the add-on's in "files\source".
ReShade: Patrick Mours (crosire), https://reshade.me (LICENSE-ReShade.txt); its ReShade64.dll is included unchanged.
bbport: SuperMedo and contributors (GPL), https://github.com/Supermedo/bloodborne_pc
Bloodborne: FromSoftware / Sony. Not affiliated with any of them.

LICENCE: GPL-2.0-or-later (LICENSE-GPL-2.0.txt); ReShade BSD 3-Clause.
