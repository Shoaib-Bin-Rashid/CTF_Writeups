#!/usr/bin/env python3
"""gcc (Ghost C Compiler): decrypt the flag without running the binary.

Usage: python3 solve.py ghost_compiler
"""
import sys

MASK = (1 << 64) - 1
BLOB_LEN = 0x40
MAGIC = bytes.fromhex("9aa522e81efa9190")  # .data, compared at 0x13a6-0x1415


def fnv1a_64(data, skip_start, skip_end):
    h = 0xCBF29CE484222325
    for i, b in enumerate(data):
        if not skip_start <= i < skip_end:
            h = ((h ^ b) * 0x100000001B3) & MASK
    return h


def decrypt(blob, key):
    out = bytearray()
    for b in blob:
        out.append(b ^ (key & 0xFF))
        key = (key >> 1) | ((key & 1) << 63)  # ror key, 1
    return bytes(out)


data = open(sys.argv[1], "rb").read()
n = data.find(MAGIC)
if n == -1:
    sys.exit("magic not found: the binary has already been run and wiped itself, extract it again")

h = fnv1a_64(data, n, n + BLOB_LEN)
key = h ^ 0xCAFEBABE00000000
print(f"blob offset : {n:#x}")
print(f"FNV-1a hash : {h:#018x}")
print(f"key         : {key:#018x}")
print(f"flag        : {decrypt(data[n:n + BLOB_LEN], key).rstrip(bytes(1)).decode()}")
