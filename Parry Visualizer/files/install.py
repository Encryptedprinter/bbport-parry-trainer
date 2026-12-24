# SPDX-License-Identifier: GPL-2.0-or-later
"""Parry Visualizer for bbport: installer. Run by Install.cmd / Uninstall.cmd through bbport's own Bloodborne.exe:
    Bloodborne.exe --script install.py install|uninstall|check BBPORT_FOLDER LOG_FILE
install: copies one script into scripts\\ and the folder parry_trainer, adds a marked block to run.py and to
scripts\\patches.py, and adds one line to the launcher's Cheats list (inside Bloodborne.exe, edited here on this PC;
nothing of bbport is shipped). Originals are kept in BACKUP.
Every edit is looked up by its surroundings and checked; if bbport has changed too much, nothing is written."""
import ast
import hashlib
import json
import marshal
import os
import shutil
import struct
import subprocess
import sys
import traceback
import zlib
from pathlib import Path

KEY = 'cheat_parry_trainer'
LABEL = ('Parry Visualizer (silent gem over the enemy)', 'Визуализатор парирования (беззвучный кристалл над врагом)')
BACKUP = 'parry-trainer-backup'
SCRIPTS = ('parry_trainer.py',)
FOLDER = 'parry_trainer'                       # ReShade, our add-on and the shader; used by this game only
LISTED = ('run.py', 'scripts/patches.py')      # bbport's files that get a marked block
# Until 2026-12-24 this mod was called Parry Trainer. File, setting and marker names stay, so updating just works.
BEGIN, END = '# >>> Parry Trainer mod >>>', '# <<< Parry Trainer mod <<<'
PATCHES_BLOCK = f'''    {BEGIN}
    # The launcher's Cheats toggle "{LABEL[0]}" (bbport.ini {KEY}): the game notes when an attack can be parried.
    if whole and read_settings(a.settings).get('{KEY}')=='1':
        if online():
            print('Patches: online play: the Parry Visualizer stays off (offline only)')
        else:
            sys.path.insert(0,str(Path(__file__).resolve().parent))
            elf=(a.out/'eboot.elf').read_bytes()
            try:
                import parry_trainer
                parry_trainer.check_original(lambda start,end: eboot_bytes(elf,start,end),writes)
                writes+=parry_trainer.code_writes()
                names.append('Parry Visualizer')
            except (ImportError,ValueError) as error:
                print(f'Patches: {{error}}; the Parry Visualizer stays off')
    {END}
'''
RUN_BLOCK = f'''        {BEGIN}
        # Its gem is drawn by ReShade, loaded for this game only, and only when patches.py put the hook in.
        print('Mod: run.py carries the Parry Visualizer mod (its Uninstall.cmd takes it out again)')
        trainer_dir = PORT / '{FOLDER}'
        trainer_lists = {{'VK_INSTANCE_LAYERS': [n for n in env.get('VK_INSTANCE_LAYERS', '').split(os.pathsep) if n],
                         'VK_ADD_LAYER_PATH': [n for n in env.get('VK_ADD_LAYER_PATH', '').split(os.pathsep) if n]}}
        if env.get('RESHADE_BASE_PATH_OVERRIDE') == str(trainer_dir):    # left by the in-game restart
            env.pop('RESHADE_BASE_PATH_OVERRIDE')
            trainer_lists['VK_INSTANCE_LAYERS'] = [n for n in trainer_lists['VK_INSTANCE_LAYERS'] if n != 'VK_LAYER_reshade']
            trainer_lists['VK_ADD_LAYER_PATH'] = [n for n in trainer_lists['VK_ADD_LAYER_PATH'] if n != str(trainer_dir)]
        if b'BBPORT-PARRY-01' in (out / 'patches.bin').read_bytes():
            if 'VK_LAYER_reshade' in trainer_lists['VK_INSTANCE_LAYERS']:
                print('Parry Visualizer: another mod already loads ReShade; the gem stays off')
            elif not (trainer_dir / 'ReShade64.dll').is_file() or not (trainer_dir / 'parry_trainer.addon64').is_file():
                print('Parry Visualizer: files are missing from the {FOLDER} folder (an antivirus?); run Install.cmd again')
            else:
                env['RESHADE_BASE_PATH_OVERRIDE'] = str(trainer_dir)
                trainer_lists['VK_INSTANCE_LAYERS'].insert(0, 'VK_LAYER_reshade')
                trainer_lists['VK_ADD_LAYER_PATH'].insert(0, str(trainer_dir))
                print('Parry Visualizer: on')
        for key, values in trainer_lists.items():
            if values:
                env[key] = os.pathsep.join(values)
            else:
                env.pop(key, None)
        {END}
'''
PLACES = {'run.py': (RUN_BLOCK, "        command = [str(probe), str(out / 'boot-linked.bin')"),
          'scripts/patches.py': (PATCHES_BLOCK, '    if a.patches_dir and whole:\n        # After the built-in ones')}
MAGIC = b'MEI\x0c\x0b\x0a\x0b\x0e'
ENTRY = b'bbport_launcher_win'


class Stop(Exception):
    """A reason to stop that is told to the player as it is."""


def sha(data):
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------- the launcher (a PyInstaller program)
def read_exe(exe):
    c = exe.rfind(MAGIC)
    if c < 0 or c + 88 != len(exe):
        raise Stop('This Bloodborne.exe is not laid out as expected (a signed or different build?).')
    pkglen, tocoff, toclen, pyver = struct.unpack_from('!IIII', exe, c + 8)
    start = c + 88 - pkglen
    p, entries = start + tocoff, []
    while p < start + tocoff + toclen:
        el, pos, clen, ulen, flag, typ = struct.unpack_from('!IIIIBc', exe, p)
        entries.append((exe[p + 18:p + el], pos, clen, ulen, flag, typ, el))
        p += el
    return start, entries, pyver, exe[c + 24:c + 88]


def launcher_code(exe):
    start, entries, _v, _l = read_exe(exe)
    for name, pos, clen, _u, flag, _t, _e in entries:
        if name.rstrip(b'\0') == ENTRY:
            data = exe[start + pos:start + pos + clen]
            return marshal.loads(zlib.decompress(data) if flag else data)
    raise Stop('The launcher\'s code was not found in Bloodborne.exe.')


def is_cheats(k):
    return (isinstance(k, tuple) and k and isinstance(k[0], tuple) and len(k[0]) == 3
            and k[0][0] == 'cheat_no_death')


def cheats(code):
    for k in code.co_consts:
        if is_cheats(k):
            return k
        if hasattr(k, 'co_consts'):
            found = cheats(k)
            if found:
                return found
    return None


def with_cheats(code, new, count):
    consts = []
    for k in code.co_consts:
        if is_cheats(k):
            consts.append(new)
            count.append(1)
        else:
            consts.append(with_cheats(k, new, count) if hasattr(k, 'co_consts') else k)
    return code.replace(co_consts=tuple(consts))


def patched_exe(exe, add=True):
    """Bloodborne.exe with our line at the end of the Cheats list (add=False: without it); None when nothing changes."""
    code = launcher_code(exe)
    old = cheats(code)
    if not old:
        raise Stop('The Cheats list was not found in this version of the launcher.')
    has = any(c[0] == KEY for c in old)
    if has == add and not (add and any(c[0] == KEY and c[1] != LABEL for c in old)):
        return None
    if not all(len(c) == 3 and isinstance(c[1], tuple) and len(c[1]) == 2 and isinstance(c[2], bool) for c in old):
        raise Stop('The Cheats list of this launcher version has a new layout.')
    count = []
    if add and has:                            # an older version of this mod: its line gets today's name
        wanted = tuple((KEY, LABEL, c[2]) if c[0] == KEY else c for c in old)
    else:
        wanted = old + ((KEY, LABEL, False),) if add else tuple(c for c in old if c[0] != KEY)
    blob = marshal.dumps(with_cheats(code, wanted, count))
    if len(count) != 1:
        raise Stop('The Cheats list was found more than once.')
    start, entries, pyver, pylib = read_exe(exe)
    body, places = bytearray(), {}
    for i in sorted(range(len(entries)), key=lambda n: entries[n][1]):
        name, pos, clen, ulen, flag, _t, _e = entries[i]
        data = exe[start + pos:start + pos + clen]
        if name.rstrip(b'\0') == ENTRY:
            data, ulen = (zlib.compress(blob, 9) if flag else blob), len(blob)
        places[i] = (len(body), len(data), ulen)
        body += data
    toc = b''.join(struct.pack('!IIIIBc', e[6], *places[i], e[4], e[5]) + e[0] for i, e in enumerate(entries))
    out = (exe[:start] + bytes(body) + toc + MAGIC
           + struct.pack('!IIII', len(body) + len(toc) + 88, len(body), len(toc), pyver) + pylib)
    if cheats(launcher_code(out)) != wanted:
        raise Stop('The edited launcher did not read back correctly.')
    return out


# ---------------------------------------------------------------- run.py and scripts/patches.py
def strip_block(text):
    """The file without our block; the block's lines are whole lines, so the rest comes back byte for byte."""
    if BEGIN in text and END in text:
        a = text.rindex('\n', 0, text.index(BEGIN)) + 1
        text = text[:a] + text[text.index('\n', text.index(END)) + 1:]
    return text


def with_block(name, text):
    block, before = PLACES[name]
    text = strip_block(text)
    if KEY in text:
        raise Stop(f'{name} already has a Parry Visualizer of its own.')
    if text.count(before) != 1:
        raise Stop('this bbport version is not one this mod knows (it was made for 1.9.9). Is bbport up to date?')
    text = text.replace(before, block + before)
    ast.parse(text)
    return text


def read_text(path):
    raw = path.read_bytes().decode('utf-8')
    return raw.replace('\r\n', '\n'), '\r\n' in raw


def write_text(path, text, crlf):
    part = path.with_name(path.name + '.new')
    part.write_bytes((text.replace('\n', '\r\n') if crlf else text).encode('utf-8'))
    os.replace(part, path)


def relist(port, name, before, after):
    """bbport-files.json lists the SHA-256 of bbport's program files; the launcher warns at every start when one differs
    (a half-copied update). Our changed file goes into the list ONLY when the listed one is exactly the file we changed,
    so files that really are mixed up are still reported. The log names the mod at every start."""
    path = port / 'bbport-files.json'
    try:
        raw = path.read_bytes()
        listed = json.loads(raw)['files'].get(name)
    except (OSError, ValueError, KeyError, AttributeError):
        return
    if listed and listed == before and listed != after and raw.count(listed.encode()) == 1:
        part = path.with_name(path.name + '.new')
        part.write_bytes(raw.replace(listed.encode(), after.encode()))
        os.replace(part, path)


# ---------------------------------------------------------------- steps
def starts(exe_path, folder, log):
    """The edited program runs a small script of ours: it starts and its Python works."""
    test, proof = folder / 'selftest.py', folder / 'selftest.txt'
    proof.unlink(missing_ok=True)
    test.write_text('import sys, pathlib\npathlib.Path(sys.argv[1]).write_text("ok")\n', encoding='utf-8')
    try:
        subprocess.run([str(exe_path), '--script', str(test), str(proof)], stdin=subprocess.DEVNULL, timeout=90)
        return proof.is_file() and proof.read_text() == 'ok'
    finally:
        test.unlink(missing_ok=True)
        proof.unlink(missing_ok=True)


def swap(new, exe, folder):
    """A running program cannot be overwritten on Windows, but it can be renamed."""
    old = folder / 'Bloodborne.replaced.exe'
    n = 1
    while old.exists():
        try:
            old.unlink()
        except OSError:
            old = folder / f'Bloodborne.replaced{n}.exe'
            n += 1
    os.replace(exe, old)
    try:
        os.replace(new, exe)
    except OSError:
        os.replace(old, exe)
        raise


def install(port, say):
    here, folder = Path(__file__).resolve().parent, port / BACKUP
    exe, again = port / 'Bloodborne.exe', (folder / 'installed.json').is_file()
    parts = [p.relative_to(here / FOLDER) for p in sorted((here / FOLDER).rglob('*')) if p.is_file()]
    if not {'ReShade64.dll', 'parry_trainer.addon64'} <= {p.name for p in parts}:
        raise Stop('files are missing from this download (an antivirus?). Unpack the zip again.')
    texts = {name: read_text(port / name) for name in LISTED}
    new_texts = {name: with_block(name, text) for name, (text, _crlf) in texts.items()}
    program = exe.read_bytes()
    new_program = patched_exe(program)
    renamed = any(c[0] == KEY for c in cheats(launcher_code(program)))      # our line is there, under the old name
    for name in SCRIPTS:                       # another mod may have brought a file of the same name
        there = port / 'scripts' / name
        if there.is_file() and there.read_bytes() != (here / 'scripts' / name).read_bytes() and not again:
            raise Stop(f'scripts\\{name} is already there and is not this mod\'s.')
    if (port / FOLDER).exists() and not again and not (port / FOLDER / 'parry_trainer.addon64').is_file():
        raise Stop(f'the folder {FOLDER} is already there and is not this mod\'s.')
    folder.mkdir(exist_ok=True)
    if new_program is not None:
        if not renamed:                        # else the original is already kept, and this one is not it
            (folder / 'Bloodborne.original.exe').write_bytes(program)
        test = port / 'Bloodborne.parry-trainer-test.exe'
        test.write_bytes(new_program)
        try:
            if not starts(test, folder, say):
                raise Stop('The edited launcher did not start in the test (an antivirus?). Nothing was changed.')
        except BaseException:
            test.unlink(missing_ok=True)
            raise
    for name in SCRIPTS:
        shutil.copyfile(here / 'scripts' / name, port / 'scripts' / name)
    for part in parts:
        there = port / FOLDER / part
        there.parent.mkdir(parents=True, exist_ok=True)
        if part.suffix == '.ini' and there.is_file():
            continue                           # the player's own gem size and height
        if not (there.is_file() and there.read_bytes() == (here / FOLDER / part).read_bytes()):
            shutil.copyfile(here / FOLDER / part, there)
    for name, (text, crlf) in texts.items():
        path, old = port / name, (port / name).read_bytes()
        if BEGIN not in text:
            (folder / (path.stem + '.original.py')).write_bytes(old)
        plain = strip_block(text)
        write_text(path, new_texts[name], crlf)
        for before in (old, (plain.replace('\n', '\r\n') if crlf else plain).encode('utf-8')):
            relist(port, name, sha(before), sha(path.read_bytes()))
    note = folder / 'installed.json'
    info = json.loads(note.read_text()) if note.is_file() else {}
    if new_program is not None:
        swap(test, exe, folder)
        if not renamed:
            info.update(original=sha(program), patched=sha(new_program))
        elif info.get('patched') == sha(program):  # only our edit in it: Uninstall may still put the original back
            info['patched'] = sha(new_program)
    note.write_text(json.dumps(info))
    say(f'INSTALLED into {port}')
    say('')
    say('1. Open Bloodborne.exe (close it first if it is open now).')
    say('2. Switch on "Expert view" at the bottom of the side bar and open "Cheats".')
    say(f'3. Tick "{LABEL[0]}", then press PLAY.')
    say('Lock on to an enemy: the gem over it is orange-red, and turns blue-green while a shot would parry.')


def uninstall(port, say):
    folder, exe = port / BACKUP, port / 'Bloodborne.exe'
    note = folder / 'installed.json'
    if not note.is_file():
        raise Stop('This mod is not installed here.')
    info = json.loads(note.read_text())
    for name in LISTED:
        path = port / name
        text, crlf = read_text(path)
        if strip_block(text) != text:
            changed = sha(path.read_bytes())
            write_text(path, strip_block(text), crlf)
            relist(port, name, changed, sha(path.read_bytes()))
    original, new = folder / 'Bloodborne.original.exe', port / 'Bloodborne.restore.exe'
    program = exe.read_bytes()
    if sha(program) == info.get('patched') and original.is_file() and sha(original.read_bytes()) == info.get('original'):
        shutil.copyfile(original, new)
        swap(new, exe, folder)
        say('The original launcher is back.')
    else:                                      # another mod edited it too, or bbport was updated: only our line goes
        try:
            without = patched_exe(program, add=False)
        except Stop:
            without = None
        if without is not None:
            new.write_bytes(without)
            if starts(new, folder, say):
                swap(new, exe, folder)
                say("This mod's line is gone from the Cheats page; other mods' lines stay.")
            else:
                new.unlink(missing_ok=True)
                say('The launcher is left as it is: its Cheats line does nothing any more.')
        else:
            say('The launcher was updated since: it is left as it is.')
    for name in SCRIPTS:
        (port / 'scripts' / name).unlink(missing_ok=True)
    shutil.rmtree(port / FOLDER, ignore_errors=True)
    ini = port / 'bbport.ini'
    if ini.is_file():
        raw = ini.read_bytes()
        kept = b''.join(l for l in raw.splitlines(True) if not l.startswith(KEY.encode() + b'='))
        if kept != raw:
            ini.write_bytes(kept)
    note.unlink()
    if (port / FOLDER).exists():
        say(f'The folder {FOLDER} is still in use: close the game, then delete it.')
    say(f'UNINSTALLED. The folder {BACKUP} can be deleted.')


def main():
    action, port, log = sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3])
    lines = []
    try:
        for need in ('Bloodborne.exe', *LISTED):
            if not (port / need).is_file():
                raise Stop(f'{port} is not a bbport folder ({need} is missing).')
        {'install': install, 'uninstall': uninstall}[action](port, lines.append)
        code = 0
    except Stop as why:
        lines += [f'NOT DONE: {why}', 'Nothing in bbport was changed.' if action == 'install' else '']
        code = 1
    except PermissionError as why:
        lines += ['NOT DONE: Windows does not let this program change files here:', f'  {why.filename or port}', '',
                  'Close the game and bbport and try again. If bbport is in a protected folder (Program Files), right-click',
                  f'{action.capitalize()}.cmd and choose "Run as administrator", or move bbport to another folder.']
        code = 1
    except Exception:
        lines += ['SOMETHING WENT WRONG. Please post this text on the mod page:', traceback.format_exc()]
        code = 2
    log.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    sys.exit(code)


if __name__ == '__main__':
    main()
