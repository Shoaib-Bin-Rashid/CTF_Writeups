#!/usr/bin/env python3
"""Marlboro: JPEG -> appended ZIP -> LSB key -> XOR -> Malbolge.

Usage: python3 solve.py Marlboro.jpg      (needs: pip install pillow)
"""
import io
import re
import sys
import zipfile

from PIL import Image

XLAT1 = r'''+b(29e*j1VMEKLyC})8&m#~W>qxdRp0wkrUo[D7,XTcA"lI.v%{gJh4G\-=O@5`_3i<?Z';FNQuY]szf$!BS/|t:Pn6^Ha'''
XLAT2 = r'''5z]&gqtyfr$(we4{WP)H-Zn,[%\3dL+Q;>U!pJS72FhOA1CB6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G"i@'''


def crazy(a, d):
    table = ((1, 0, 0), (1, 0, 2), (2, 2, 1))
    result, power = 0, 1
    for _ in range(10):
        result += table[d % 3][a % 3] * power
        a, d, power = a // 3, d // 3, power * 3
    return result


def malbolge(source):
    mem = [ord(ch) for ch in source if not ch.isspace()]
    while len(mem) < 59049:
        mem.append(crazy(mem[-1], mem[-2]))
    a = c = d = 0
    out = []
    while 33 <= mem[c] <= 126:
        op = XLAT1[(mem[c] - 33 + c) % 94]
        if op == "j":
            d = mem[d]
        elif op == "i":
            c = mem[d]
        elif op == "*":
            a = mem[d] = mem[d] // 3 + mem[d] % 3 * 19683
        elif op == "p":
            a = mem[d] = crazy(a, mem[d])
        elif op == "<":
            out.append(chr(a % 256))
        elif op == "v":
            break
        if 33 <= mem[c] <= 126:
            mem[c] = ord(XLAT2[mem[c] - 33])
        c, d = (c + 1) % 59049, (d + 1) % 59049
    return "".join(out)


def lsb_bytes(image):
    bits = [value & 1 for pixel in image.convert("RGB").getdata() for value in pixel]
    return bytes(int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, 4096, 8))


archive = zipfile.ZipFile(sys.argv[1])  # zipfile skips the JPEG in front of the archive
print("files in JPEG:", archive.namelist())

hidden = lsb_bytes(Image.open(io.BytesIO(archive.read("smoke.png"))))
key = bytes.fromhex(re.search(rb"KEY=([0-9a-f]{64})", hidden).group(1).decode())
print("LSB key      :", key.hex())

encrypted = archive.read("encrypted.bin")
plain = bytes(b ^ key[i % len(key)] for i, b in enumerate(encrypted)).decode()
header, program = plain.split("\n\n", 1)
print(header)
print("flag         :", malbolge(program))
