# SPDX-License-Identifier: GPL-2.0-or-later
"""Parry Visualizer for bbport: the game side. Called by patches.py when the Cheats toggle is on (offline, game 01.09).

The game puts SpEffect 50 ("can be broken by a gunshot") on an enemy while its attack can be parried by a shot. The
function that adds effects to a character, 0x17E28D0 (esi = the effect, rdx = the character), gets a small hook: for
effect 50 it counts up and notes the character in a ring of four. Nothing else in the game is changed. The add-on
(parry_trainer/parry_trainer.addon64) finds MARKER, reads the ring and draws the gem.
The code sits in unused zero bytes at the end of the code segment, the counter and ring in the data segment's unused tail."""
import struct

ADD_EFFECT, ADD_EFFECT_BACK = 0x17E28D0, 0x17E28D6
ADD_EFFECT_BYTES = bytes.fromhex('554889e54157')          # push rbp; mov rbp, rsp; push r15
PARRY_WINDOW_EFFECT = 50
SEQ, RING = 0x56D3FD4, 0x56D3FD8                          # u32 count; 4 x u64 characters, at count & 3
MARKER, CODE, END = 0x50D80D0, 0x50D80E0, 0x50D8120
MARKER_BYTES = b'BBPORT-PARRY-01\0'


def code_writes():
    data = bytearray()

    def rip(opcode, target):                              # an instruction ending in a rip-relative disp32
        raw = bytes.fromhex(opcode)
        data.extend(raw + struct.pack('<i', target - (CODE + len(data) + len(raw) + 4)))

    data += bytes.fromhex('83fe') + bytes([PARRY_WINDOW_EFFECT])   # cmp esi, 50
    data += bytes.fromhex('7500')                                  # jne original
    jump = len(data)
    data += bytes.fromhex('5051')                                  # push rax; push rcx
    rip('8b05', SEQ)                                               # mov eax, [seq]
    data += bytes.fromhex('ffc0')                                  # inc eax
    rip('8905', SEQ)                                               # mov [seq], eax
    data += bytes.fromhex('83e003')                                # and eax, 3
    rip('488d0d', RING)                                            # lea rcx, [ring]
    data += bytes.fromhex('488914c1')                              # mov [rcx+rax*8], rdx
    data += bytes.fromhex('5958')                                  # pop rcx; pop rax
    data[jump - 1] = len(data) - jump
    data += ADD_EFFECT_BYTES                                       # original: what the hook replaced
    rip('e9', ADD_EFFECT_BACK)
    if CODE + len(data) > END:
        raise ValueError('Parry Visualizer: the code does not fit')
    hook = b'\xe9' + struct.pack('<i', CODE - (ADD_EFFECT + 5)) + b'\x90'
    return [(MARKER, MARKER_BYTES), (CODE, bytes(data)), (ADD_EFFECT, hook)]


def check_original(image_bytes, writes=()):
    """image_bytes(start, end): the clean program's bytes; writes: the patches already chosen (none may touch ours)."""
    if image_bytes(ADD_EFFECT, ADD_EFFECT_BACK) != ADD_EFFECT_BYTES:
        raise ValueError('Parry Visualizer: this game version is not the one it was made for')
    if any(image_bytes(MARKER, END)):
        raise ValueError('Parry Visualizer: its space in the program is not free')
    for start, end in ((ADD_EFFECT, ADD_EFFECT_BACK), (MARKER, END), (SEQ, RING + 32)):
        if any(offset < end and start < offset + len(data) for offset, data in writes):
            raise ValueError('Parry Visualizer: another patch uses the same place')
