# 😈 El Diablo — BitSkrieg CTF 2026

> ✍️ **Author:** *Shoaib Bin Rashid* | **R3D_XplOiT**

> 🔁 **Reworked in December 2026 with AI help (Claude).** The first version showed output that did not match the challenge file. The values below come from the original file, and [`assets/solve.py`](./assets/solve.py) reproduces them.

| | |
|---|---|
| **Challenge** | El Diablo |
| **Category** | Reverse Engineering |
| **Points** | 500 |
| **File** | `challenge` (15,364 bytes, UPX-packed x86-64 ELF) |
| **SHA-256** | `185aa2673ad451de2999fb60b04deaa52d529f402a6e16be36d7a340af854e51` |
| **Core idea** | UPX → anti-debug checks that build an AES key → encrypted VM bytecode → 10-byte repeating XOR |

## ⚡ TL;DR

The program runs a small virtual machine. Its bytecode is AES-128-CBC encrypted, and the key is built from constants in the anti-debug code. The decrypted bytecode prints 46 characters, each one a constant XORed with `license[i % 10]`. The flag format gives 8 of the 10 license bytes, and the last two are found by reading the text.

```
License : LICENSE-99f5671124d520d5f63c
Flag    : BITSCTF{l4y3r_by_l4y3r_y0u_unr4v3l_my_53cr375}
```

The solve is fully static: the binary was not run.

## 📦 Layer 1: UPX

```bash
upx -d challenge -o unpacked
strings unpacked
```

Useful strings: `LICENSE-`, `PRINT_FLAG_CHAR`, `DEBUGGER DETECTED!` and names such as `strace`, `ltrace` and `radare2`.

The program takes a file that contains `LICENSE-` and hex digits, and turns the hex into bytes (`0x3126`).

## 🪤 Layer 2: The anti-debug checks are the key

`0x2e82` runs four checks. Each check that passes ORs a constant into a 64-bit value:

| Check | How it detects a debugger | Constant |
|---|---|---|
| `0x2894` | `ptrace(PTRACE_TRACEME)` fails | `0xa623000000000000` |
| `0x2901` | `TracerPid` in `/proc/self/status` is not 0 | `0x000073a700000000` |
| `0x2a63` | A counting loop takes over 100 ms | `0x0000000070290000` |
| `0x2b3c` | The parent process is a known debugger | `0x00000000000031c7` |

With all four passed, the value is `0xa62373a7702931c7`. Patching a check out without setting its constant gives a wrong key, so a careless patch leads to garbage bytecode.

## 🔐 Layer 3: AES

After the checks, `main` executes `ud2`. That raises `SIGILL`, and the signal handler (`0x3379`) starts the decryption, which hides the call from the normal control flow. It decrypts `0x3a0` bytes from `0xbb00` (file offset `0xab00`):

- AES-CBC with an all-zero IV
- Key: the 64-bit value in little-endian order, repeated. The code fills 32 bytes, but only the first 16 give a correct decryption, so this is AES-128.

The correct result is easy to recognise: it contains `Hello! Congrats on making it this far :)`.

## 🤖 Layer 4: The VM

After three strings, the bytecode repeats one 17-byte group 46 times, once per character:

```
01 00 lo hi     r0 = constant
01 03 ii 00     r3 = i % 10
82 01 03        r1 = license[r3]
20 00 00 01     r0 = r0 ^ r1
84 00           print r0, only if PRINT_FLAG_CHAR is set
```

The bytecode never checks the license. It just prints `constant[i] ^ license[i % 10]`, so a wrong license prints a wrong flag.

## 🔓 Layer 5: Repeating XOR

The flag starts with `BITSCTF{`, which gives license bytes 0 to 7:

```
99 f5 67 11 24 d5 20 d5 ?? ??
BITSCTF{??y3r_by_l??3r_y0u_u??4v3l_my_??cr375}
```

Each missing byte controls several positions at once. Keeping only values that give letters, digits or `_` leaves 17 options for byte 8 and 5 for byte 9. The pair that makes words is `f6` (`l 4 n 5`) and `3c` (`4 y r 3`), which reads **l4y3r**, **l4y3r**, **unr4v3l**, **53cr375**.

```bash
pip install cryptography
python3 assets/solve.py unpacked
```

```
46 characters, 10-byte repeating key
known prefix : BITSCTF{??y3r_by_l??3r_y0u_u??4v3l_my_??cr375}
  ...
license      : LICENSE-99f5671124d520d5f63c
flag         : BITSCTF{l4y3r_by_l4y3r_y0u_unr4v3l_my_53cr375}
```

## 🧠 Takeaways

1. **Read anti-debug code before removing it.** Here it also built the decryption key.
2. **`ud2` can be control flow.** If a program installs a `SIGILL` handler, the handler is part of the logic.
3. **For a custom VM, find the repeating pattern first.** Four opcodes were enough here.
4. **A repeating XOR key falls to a known prefix.** Each guessed byte can be checked at several positions.

---

*BitSkrieg CTF 2026 · Reverse Engineering · 500pts*
