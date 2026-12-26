#!/usr/bin/env python3
"""El Diablo: recover the flag and license from the VM bytecode, without running the binary.

Usage: upx -d challenge -o unpacked && python3 solve.py unpacked
Needs: pip install cryptography
"""
import string
import struct
import sys

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

PROGRAM_OFFSET, PROGRAM_LEN = 0xAB00, 0x3A0  # VA 0xbb00, length set at 0x3275
FIRST_CHAR = 0x82                            # bytecode offset of the first flag character

# Each anti-debug check that passes ORs one part into the key (0x2e82).
KEY = struct.pack("<Q", 0xA623000000000000 | 0x73A700000000 | 0x70290000 | 0x31C7) * 2

data = open(sys.argv[1], "rb").read()
cipher = data[PROGRAM_OFFSET:PROGRAM_OFFSET + PROGRAM_LEN]
code = Cipher(algorithms.AES(KEY), modes.CBC(bytes(16))).decryptor().update(cipher)

# One 17-byte group per character:
#   01 00 lo hi   r0 = constant
#   01 03 ii 00   r3 = license index
#   82 01 03      r1 = license[r3]
#   20 00 00 01   r0 = r0 ^ r1
#   84 00         print r0 (only with PRINT_FLAG_CHAR set)
consts, pc = [], FIRST_CHAR
while code[pc] == 0x01:
    i = len(consts)
    expected = bytes([1, 3, i % 10, 0, 0x82, 1, 3, 0x20, 0, 0, 1, 0x84, 0])
    assert code[pc + 4:pc + 17] == expected, f"unexpected bytecode at {pc:#x}"
    consts.append(struct.unpack_from("<H", code, pc + 2)[0])
    pc += 17
print(f"{len(consts)} characters, 10-byte repeating key")


def decode(key):
    return "".join("?" if key[i % 10] is None else chr(c ^ key[i % 10]) for i, c in enumerate(consts))


# The known prefix gives 8 of the 10 key bytes.
key = [c ^ p for c, p in zip(consts, b"BITSCTF{")] + [None, None]
print("known prefix :", decode(key))

# Bytes 8 and 9: list every value that gives only flag-like characters.
allowed = set(string.ascii_letters + string.digits + "_")
for lane in (8, 9):
    for value in range(256):
        chars = [chr(c ^ value) for c in consts[lane::10]]
        if set(chars) <= allowed:
            print(f"  byte {lane} = {value:#04x} -> {' '.join(chars)}")

# l4y3r / unr4v3l / 53cr375 are the only readable words: 0xf6 and 0x3c.
key[8:] = [0xF6, 0x3C]
print("license      :", "LICENSE-" + bytes(key).hex())
print("flag         :", decode(key))
