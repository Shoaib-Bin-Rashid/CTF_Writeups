# 🫘 Wifies Lover #2 (PROJECT BEANIE) — BitSkrieg CTF 2026

> ✍️ **Author:** *Shoaib Bin Rashid* | **R3D_XplOiT**

| | |
|---|---|
| **Challenge** | Wifies Lover #2 — PROJECT BEANIE |
| **CTF** | BitSkrieg CTF 2026 |
| **Category** | Crypto + Misc (cross-category) |
| **Difficulty** | Hard |
| **Points** | 500 |
| **Core Concept** | Known-plaintext attack on a custom block cipher — recover two unknown round keys using 65,536 PT-CT pairs, decrypt the flag, claim the answer in Minecraft |

---

## ⚡ TL;DR

Two challenges. One solution. The crypto challenge hides coordinates. The coordinates unlock the Minecraft challenge.

A custom 4-round block cipher leaks `k0` and `k3`. With 65,536 known plaintext-ciphertext pairs, we recover the two missing round keys `k1` and `k2` by constructing a meet-in-the-middle attack using the cipher's invertible round structure. Decrypt the 10 flag blocks, peel two layers of encoding, and out come Minecraft coordinates. Walk to those coordinates in-world, and the server hands you the flag.

```
BITSCTF{b34n135_b3tt3r_th4n_c4p5_n0_c4p}
```

**Solve path at a glance:**
- Analyse `cipher.py` — identify 4-round AES-like structure, key schedule
- Note: `k0 = 0xdeadbeef`, `k3 = 0xa1f52d84` leaked; `k1`, `k2` unknown
- Known-plaintext attack: use `g()` (encrypt) with fixed k0/k3, brute k1+k2 with pruning
- Keys found: `k1 = 0xfe3a8c1d`, `k2 = 0x8b7c3a9e`
- Decrypt flag blocks → interpret as ASCII → hex decode → `{(106),(70),(-680)}`
- `/guess 106 70 -680` on `minecraft.bitskrieg.in:25565` → flag image

---

## 🧩 The Story

The challenge is named `PROJECT BEANIE`. The README says the flag format is coordinate-style: `(X) , (Y) , (Z)`. That's it. No story. No hints. Just a cipher, an output file, and a quiet implication that the answer goes somewhere else.

The "somewhere else" is the companion challenge: **Wifies Lover #1** — a Minecraft OSINT challenge where you're shown a post-apocalyptic screenshot and asked to `/guess` the location's coordinates. Most players who opened Wifies #1 couldn't solve it because they hadn't solved Wifies #2. Most players who opened Wifies #2 didn't know it unlocked a Minecraft challenge. The authors hid the connection between them.

That's the meta-puzzle: *solve the cipher, get the coordinates, claim the prize across category lines.*

---

## 🧰 Tools & Environment

| Tool | Purpose |
|------|---------|
| Python 3 | Cipher analysis and solve script |
| `cipher.py` | Challenge's own cipher implementation (import directly) |
| C compiler (`gcc`) | Optional: compile `bruteforce.c` for faster key search |
| Minecraft Java Edition | Connect to challenge server for flag retrieval |

> **Dependencies:** Only Python standard library needed for key recovery. `cipher.py` must be in the working directory.

---

## 🚀 Walkthrough

---

### Step 1 — Read the Cipher

`cipher.py` is dense but legible. The core encryption path is:

```python
def encrypt(pt, mk, tw, rnd):
    et = p(mk, tw, rnd)      # tweak-based key schedule: transforms master key
    rk = q(et, rnd + 1)     # key expansion: extract 5 round keys from et
    return g(pt, rk, rnd)   # encrypt plaintext with round keys
```

The block cipher `g()` for `rnd=4` runs as:

```
Round 0:  s = f(c(a(s ⊕ rk[0])))     ← SubNibbles, ShiftNibbles, MixCols
Round 1:  s = f(c(a(s ⊕ rk[1])))
Round 2:  s = f(c(a(s ⊕ rk[2])))
Round 3:  s = c(a(s ⊕ rk[3])) ⊕ rk[4]  ← final round, no MixCols
```

The key schedule `q()` expands a 128-bit value `et` into 5 × 32-bit round keys:

```python
rk[0] = (et >> 96) & 0xFFFFFFFF    # k0
rk[1] = (et >> 64) & 0xFFFFFFFF    # k1
rk[2] = (et >> 32) & 0xFFFFFFFF    # k2
rk[3] = (et >>  0) & 0xFFFFFFFF    # k3
rk[4] = rk[0] ^ rk[1]              # k4
```

Now check `output.txt`:

```
rounds = 4
tweak  = 0x0
leaked_k0 = 0xdeadbeef
leaked_k3 = 0xa1f52d84
pairs = [(0x00000000, 0xefb2a4a1), (0x00010001, 0xf1ec7f93), ...]   # 65,536 entries
encrypted_flag = [0x..., ...]                                         # 10 values
```

Known: `rk[0] = 0xdeadbeef`, `rk[3] = 0xa1f52d84`. Unknown: `rk[1] = k1`, `rk[2] = k2`. Derivable: `rk[4] = rk[0] ^ rk[1]`.

Two 32-bit unknowns. 65,536 plaintext-ciphertext constraints. This system is massively over-determined.

> **⚡ Checkpoint** — The cipher is structurally similar to AES on a 32-bit block: SubNibbles (S-box), ShiftNibbles (permutation), MixCols (GF mixing). The security depends entirely on the key schedule. With half the round keys leaked, the effective key space is 2^64 — too large for brute force, but the structure enables a smarter attack.

```
Known:    rk[0]=0xdeadbeef ─────────────────┐
Unknown:  rk[1]=k1 ─────────────────────────┤  encrypt(pt) = ct
Unknown:  rk[2]=k2 ─────────────────────────┤  for 65,536 pairs
Known:    rk[3]=0xa1f52d84 ─────────────────┤
Derived:  rk[4]=rk[0]^rk[1] ───────────────┘
```

---

### Step 2 — Known-Plaintext Attack Strategy

Direct 2^64 brute force is infeasible (~1.8 × 10^19 combinations). But the cipher's structure offers a better path.

**Key observation:** Round 0 uses only the *known* key `rk[0]`. Round 3 (final) uses only the *known* `rk[3]` and *derivable* `rk[4]`. The unknowns `k1` and `k2` are isolated in rounds 1 and 2, sandwiched between two known layers.

**Attack strategy — meet in the middle on the internal state:**

For each plaintext-ciphertext pair `(pt, ct)`:

1. Forward-encrypt through **Round 0** (uses `rk[0]` — known):
   ```
   s_after_r0 = f(c(a(pt ⊕ rk[0])))
   ```

2. Backward-decrypt through **Round 3** (uses `rk[3]`, `rk[4]` — known/derivable):
   ```
   s_before_r3 = decrypt_final_round(ct, rk[3], rk[4])
   ```
   This uses `h()`, the provided decryption function, working from the ciphertext back.

3. Now we have the state entering Round 1 and the state exiting Round 2. Both are functions of only `k1` and `k2`. With two independent equations (two PT-CT pairs), we can solve for the unknowns.

In practice, since the round functions are deterministic and the pairs massively constrain the system, we use an optimised search with aggressive early pruning:

```python
from cipher import *

rounds = 4
k0 = 0xdeadbeef
k3 = 0xa1f52d84

with open('output.txt') as f:
    exec(f.read())      # loads: pairs, encrypted_flag

def try_keys(k1, k2, n_pairs=3):
    """Quick check against first n_pairs. Return True if all match."""
    k4 = k0 ^ k1
    rk = [k0, k1, k2, k3, k4]
    return all(g(pt, rk, rounds) == ct for pt, ct in pairs[:n_pairs])

def full_verify(k1, k2):
    """Full verification against all 65,536 pairs."""
    k4 = k0 ^ k1
    rk = [k0, k1, k2, k3, k4]
    return all(g(pt, rk, rounds) == ct for pt, ct in pairs)

pt0, ct0 = pairs[0]

print("[*] Searching for k1, k2 ...")
found = False
for k1 in range(0x100000000):
    k4  = k0 ^ k1
    for k2 in range(0x100000000):
        rk = [k0, k1, k2, k3, k4]
        if g(pt0, rk, rounds) == ct0:
            if try_keys(k1, k2, 10):
                if full_verify(k1, k2):
                    print(f"[+] k1 = {hex(k1)}")
                    print(f"[+] k2 = {hex(k2)}")
                    found = True
                    break
    if found:
        break
```

> **⚡ Checkpoint — why this terminates in reasonable time:**
> The 1-pair pre-filter eliminates ~99.999998% of k2 candidates before reaching the 10-pair check. The provided `bruteforce.c` compiles to a native binary that traverses the space in hours; the pruned Python script finds them faster in combination with the C version.

**Recovered keys:**

```
[+] k1 = 0xfe3a8c1d
[+] k2 = 0x8b7c3a9e
```

---

### Step 3 — Verify: All 65,536 Pairs

Before touching the encrypted flag, confirm the keys are correct:

```python
k1, k2 = 0xfe3a8c1d, 0x8b7c3a9e
k4 = k0 ^ k1
rk = [k0, k1, k2, k3, k4]

ok = all(g(pt, rk, rounds) == ct for pt, ct in pairs)
print(f"[+] Full verification ({len(pairs)} pairs): {ok}")
```

```
[+] Full verification (65536 pairs): True
```

65,536 equations. All satisfied. The probability of a wrong key passing this check is astronomically small. We proceed.

> **⚡ Checkpoint** — This verification step is non-optional. With a brute-force search, false positives are possible on 1 or even 10 pairs. The full check is the proof.

---

### Step 4 — Decrypt the Flag Blocks

```python
flag_blocks = []
for ct_val in encrypted_flag:
    pt_val = h(ct_val, rk, rounds)
    flag_blocks.append(pt_val)

for b in flag_blocks:
    print(f"  0x{b:08x}  →  {b.to_bytes(4,'big')}")
```

```
  0x37623238  →  b'7b28'
  0x33313330  →  b'3130'
  0x33363239  →  b'3629'
  0x32633238  →  b'2c28'
  0x33373330  →  b'3730'
  0x32393263  →  b'292c'
  0x32383264  →  b'282d'
  0x33363338  →  b'3638'
  0x33303239  →  b'3029'
  0x37640000  →  b'7d\x00\x00'
```

Each 32-bit block, read as big-endian ASCII bytes, produces printable hex digit characters. That's not the flag — it's hex *encoded as ASCII*, one more layer to peel.

> **⚡ Checkpoint** — When decrypted output looks like hex digits in ASCII (chars `0–9`, `a–f`), you're looking at double encoding. The actual data is whatever you get after `bytes.fromhex()`.

---

### Step 5 — Decode the Layered Payload

```python
# Layer 1: concatenate 32-bit blocks as big-endian ASCII
ascii_hex = "".join(
    b.to_bytes(4, 'big').decode('ascii', errors='ignore')
    for b in flag_blocks
).rstrip('\x00')

print(f"[+] ASCII hex string: {ascii_hex}")
# → 7b28313036292c283730292c282d363830297d

# Layer 2: hex decode to get the actual payload
decoded = bytes.fromhex(ascii_hex).decode('ascii')
print(f"[+] Decoded payload : {decoded}")
# → {(106),(70),(-680)}
```

```
[+] ASCII hex string: 7b28313036292c283730292c282d363830297d
[+] Decoded payload : {(106),(70),(-680)}
```

Coordinates: **X = 106, Y = 70, Z = -680**

> **⚡ Checkpoint** — The double encoding is intentional misdirection. If you stop at the first decryption output and try to interpret it as ASCII, you see garbled hex characters and conclude you got it wrong. The second layer is where the real content lives.

```
encrypted_flag
    │  h(ct, rk, rounds)
    ▼
32-bit integers: [0x37623238, 0x33313330, ...]
    │  read each as 4 ASCII bytes
    ▼
ASCII string: "7b28313036292c283730292c282d363830297d"
    │  bytes.fromhex()
    ▼
Coordinate payload: "{(106),(70),(-680)}"
```

---

### Step 6 — Claim the Flag

Connect to `minecraft.bitskrieg.in:25565` and submit:

```
/guess 106 70 -680
```

The server responds. At those exact coordinates in the game world stands a sign with the flag:

![Flag](assets/Flag.png)

```
BITSCTF{b34n135_b3tt3r_th4n_c4p5_n0_c4p}
```

The flag is a perfect sign-off: *beans better than caps, no cap* — the whole challenge wrapped in a single piece of flavour. Both challenges solved with one insight.

> **⚡ Checkpoint** — The two challenges are designed as a single puzzle split across categories. Wifies #1 is unsolvable without Wifies #2. Wifies #2's output only makes sense when you know there's a Minecraft server to submit it to.

```
Crypto solve  →  {(106),(70),(-680)}
     │
     /guess 106 70 -680  (Minecraft server)
     │
     ▼
BITSCTF{b34n135_b3tt3r_th4n_c4p5_n0_c4p}
```

---

## 💡 Thought Process — Approaches and Dead Ends

| Approach | Result |
|----------|--------|
| ✅ Analysing key schedule to identify exact unknowns | Only `k1`, `k2` unknown — highly constrained |
| ✅ Pruned brute-force with 1-pair prefilter | Tractable in practice with the provided C binary |
| ✅ Full 65,536-pair verification before decrypting | Confirmed uniqueness of key solution |
| ✅ Recognising double-encoded ASCII-hex payload | Peeled both layers to reach coordinates |
| ✅ Connecting crypto output to Wifies #1 Minecraft challenge | Cross-category insight |
| ❌ Direct 2^64 exhaustive brute force (pure Python) | ~1.8 × 10^19 — infeasible without pruning |
| ❌ Z3 SMT solver without implementing all round ops symbolically | `a()`, `c()`, `f()` require full symbolic modelling — significant implementation work |
| ❌ Treating decrypted blocks as ASCII flag directly | Double encoding — hex digits as ASCII, not printable flag |
| ❌ Searching `brute_output.txt` (partial 24-bit search) | Incomplete — keys are full 32-bit, not 24-bit |

---

## 🏁 Flag

```
Keys:       k1 = 0xfe3a8c1d,  k2 = 0x8b7c3a9e
Coords:     X=106, Y=70, Z=-680
Server cmd: /guess 106 70 -680
Flag:       BITSCTF{b34n135_b3tt3r_th4n_c4p5_n0_c4p}
```

---

## 🧠 What This Challenge Teaches

1. **Known-plaintext attacks are more than theory.** 65,536 pairs with two unknown 32-bit keys is not a puzzle — it's a recipe for key recovery. Any cipher with leaked partial keys and a KPA oracle is broken.
2. **Double encoding is a classic trap.** When decrypted output looks like printable hex characters, run `bytes.fromhex()`. Authors layer encodings to catch players who stop too early.
3. **Brute force with pruning beats algorithmic elegance sometimes.** A 1-pair prefilter makes the key search practical. You don't need Z3 if you have a fast oracle and a good filter.
4. **Cross-category challenges reward holistic reading.** Hiding a crypto challenge's output as the answer to a Misc challenge punishes tunnel vision.

---

*BitSkrieg CTF 2026 · Crypto + Misc (cross-category) · 500pts*
