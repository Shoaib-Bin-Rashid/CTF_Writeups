# 👻 gcc (Ghost C Compiler) — BitSkrieg CTF 2026

> ✍️ **Author:** *Shoaib Bin Rashid* | **R3D_XplOiT**

> 🔁 **Reworked in December 2026 with AI help (Claude).** The first version showed output that did not match the challenge file. The values below come from the original file, and [`assets/solve.py`](./assets/solve.py) reproduces them.

| | |
|---|---|
| **Challenge** | gcc (Ghost C Compiler) |
| **Category** | Reverse Engineering |
| **Points** | 500 |
| **File** | `chall.zip` → `ghost_compiler` (14,552 bytes, stripped x86-64 PIE) |
| **SHA-256 of zip** | `1485aeb789e81b364dd3ceac2959afd422075d2f2e77877841a885f837445482` |
| **Core idea** | The flag is encrypted with a hash of the binary's other bytes, and the binary wipes it on the first run |

## ⚡ TL;DR

1. Find the 8-byte magic `9a a5 22 e8 1e fa 91 90` at file offset `0x3020`.
2. Hash the whole file with 64-bit FNV-1a, skipping the 64 bytes that start there.
3. XOR the hash with `0xcafebabe00000000` to get the key.
4. Decrypt those 64 bytes with `byte ^ (key & 0xff)`, rotating the key right by one bit each time.

```
BITSCTF{n4n0m1t3s_4nd_s3lf_d3struct_0ur0b0r0s}
```

## 🧭 What the binary does

`ghost_compiler` really does compile: it builds the string `gcc <your arguments>` and passes it to `system()`. The interesting part happens before that. From `main` at `0x165f`:

| Address | Step |
|---|---|
| `0x1697` → `0x1349` | Open its own file (`argv[0]`) and search for the magic bytes stored in `.data` |
| `0x16ce` → `0x14b5` | Hash its own file, skipping `[offset, offset + 0x3f]` |
| `0x183a` → `0x1583` | Decrypt 8 bytes and check that they are `BITSCTF{` |
| `0x187a` | `memset` the 64-byte blob to zero in its in-memory copy |
| `0x188c`–`0x1946` | `unlink` itself, write the wiped copy in its place, `chmod 755` |
| `0x1a74` | `system("gcc ...")` |

So the flag is never printed, and **one run destroys it**. If you have already run the binary, extract a fresh copy from the zip. This is the "self destruct" in the flag.

## 🔍 Step 1: Find the blob

```bash
unzip chall.zip && objdump -s -j .data ghost_compiler
```

The magic is at virtual address `0x4020`, which is file offset `0x3020`. It is also the first 8 bytes of the ciphertext, not a marker in front of it.

That gives a quick check on the cipher. XOR the magic with `BITSCTF{` and you get the first 8 keystream bytes, `d8 ec 76 bb 5d ae d7 eb`. Each one is the previous one shifted right by a bit, with a new top bit. That is what a one-bit right rotation looks like.

## 🔑 Step 2: Derive the key

The hash function at `0x14b5` loads two constants:

- `0xcbf29ce484222325`, the 64-bit FNV offset basis
- `0x100000001b3`, the 64-bit FNV prime

It XORs each byte before multiplying, so it is FNV-1a. When the position is inside the blob, the byte is skipped. At the end (`0x1573`) the hash is XORed with `0xcafebabe00000000`.

Skipping the blob is necessary. Otherwise the ciphertext would depend on a key that depends on the ciphertext.

## 🔓 Step 3: Decrypt

The loop at `0x15bb` XORs each byte with the low byte of the key, then runs `ror key, 1`. The binary only decrypts 8 bytes to check itself. We continue for all 64.

```bash
python3 assets/solve.py ghost_compiler
```

```
blob offset : 0x3020
FNV-1a hash : 0x9bbb6737c16375d8
key         : 0x5145dd89c16375d8
flag        : BITSCTF{n4n0m1t3s_4nd_s3lf_d3struct_0ur0b0r0s}
```

## 🧠 Takeaways

1. **Read before you run.** A binary that opens `argv[0]` and calls `unlink` may change itself. Work on a copy.
2. **Constants identify algorithms.** The FNV basis and prime name the hash at once.
3. **A known prefix tests a theory cheaply.** `BITSCTF{` confirmed the rotation before the key was known.
4. **Patching breaks self-keyed data.** Changing any byte outside the blob changes the key.

---

*BitSkrieg CTF 2026 · Reverse Engineering · 500pts*
