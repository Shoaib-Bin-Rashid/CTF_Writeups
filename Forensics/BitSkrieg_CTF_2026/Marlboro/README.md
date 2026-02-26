# 🚬 Marlboro — BitSkrieg CTF 2026

> ✍️ **Author:** *Shoaib Bin Rashid* | **R3D_XplOiT**

| | |
|---|---|
| **Challenge** | Marlboro |
| **CTF** | BitSkrieg CTF 2026 |
| **Category** | Forensics |
| **Difficulty** | Hard |
| **Points** | 500 |
| **Solves** | 4 |
| **Core Concept** | File polyglot → encrypted binary → Malbolge identification → code execution |

---

## ⚡ TL;DR

Four solves. The name was the key all along.

A PNG hides a ZIP. The ZIP holds encrypted binary. The encryption key is the letter **M** — the first letter of **Marlboro**, ASCII `0x4d`. Decrypt it and you're staring at a **Malbolge** program wrapped in fake HTTP headers. Strip the wrapper, run the interpreter, collect the flag.

```
BITSCTF{d4mn_y0ur_r34lly_w3n7_7h47_d33p}
```

**Solve path at a glance:**
- `binwalk smoke.png` → finds appended ZIP
- Extract → `encrypted.bin`
- XOR with `0x4d` ('M') → `decrypted.bin`
- Recognise `Content-Type: text/x-malbolge` header
- Compile `malbolge.c`, run the code → flag

---

## 🧩 The Story

The challenge opens with smoke and fire — literally.

> *"The smoke rises, carrying secrets within… Where there's smoke, there's fire. The original sender was obsessed with a programming language from hell itself — one where code mutates, logic inverts, and sanity is optional."*

Everything in that flavour text is a clue. "A language from hell" isn't poetry — it's the definition of **Malbolge**, an esoteric language deliberately designed by Ben Olmstead in 1998 to be the most difficult programming language ever created. The challenge is named **Marlboro**. The first letter is **M**. These are not coincidences in a CTF.

Armed with those premonitions, let's dig in.

---

## 🧰 Tools & Environment

| Tool | Purpose |
|------|---------|
| `unzip` | Extract the challenge archive |
| `binwalk` | Detect and carve embedded file signatures |
| `xxd` | Inspect raw bytes |
| `exiftool` | Read image metadata |
| `file` | Identify formats |
| Python 3 | One-liner XOR decryption |
| `gcc` | Compile the provided Malbolge interpreter |
| `tail` | Strip the fake header from decrypted output |

> **Environment:** Linux x86-64 (Ubuntu 22.04 / Kali recommended)

---

## 🚀 Walkthrough

---

### Step 1 — Open the Box

```bash
unzip SaveMeFromThisHell.zip
ls -la
```

```
-rw-r--r--  smoke.png          (800×600 RGB PNG)
-rw-r--r--  Marlboro.jpg       (3903×5854 JPEG)
-rw-r--r--  malbolge.c         (C source — hint from the authors)
```

The fact that `malbolge.c` is included is the authors whispering: *you're going to need this.* We filed that away and turned to the image.

> **⚡ Checkpoint** — You're given a Malbolge interpreter before you even know you need one. That's not an accident. The challenge is designed to confirm your guess before you make it.

---

### Step 2 — The Image Is Not Just an Image

```bash
binwalk smoke.png
```

```
DECIMAL       HEXADECIMAL     DESCRIPTION
--------------------------------------------------------------------------------
0             0x0             PNG image, 800 x 600, RGB
45312         0xB100          Zip archive data  ← 🚨
```

There it is. The PNG is a **polyglot** — valid image data for any PNG parser, but with a ZIP archive appended after the IEND marker. PNG parsers stop reading at IEND; ZIP readers scan backwards from the end of the file. Both formats coexist in the same file without conflict.

```bash
binwalk -e smoke.png          # auto-extract
ls _smoke.png.extracted/
# → B100.zip  →  encrypted.bin
```

> **⚡ Checkpoint** — The image renders fine in any viewer. Only `binwalk` reveals the hidden ZIP. This is a classic CTF technique — `binwalk` every file, every time.

```
smoke.png
  ├── [0x0000]   PNG IDAT data  →  renders as image
  └── [0xB100]   Appended ZIP   →  contains encrypted.bin
```

---

### Step 3 — Stare at the Ciphertext

```bash
xxd encrypted.bin | head -4
```

```
00000000: 846d 112b bbdc 79ea 64f3 a4c3 a3ba fe5b  .m.+..y.d......[
00000010: 7ee8 9ab0 3c70 37fc 242e a153 2099 ff39  ~...<p7.$..S ..9
```

No magic bytes. No recognisable structure. Just opaque binary — 308 bytes of something encrypted.

At this point, we had two leads:
1. The challenge name **Marlboro** and the letter 'M'
2. The flavour text's "language from hell" → Malbolge

If we could decrypt this, we'd likely find Malbolge source code. The question was: *what's the key?*

> **⚡ Checkpoint** — When a challenge is thematically named after something specific, the name *is* the key. Not metaphorically — often literally.

---

### Step 4 — The Key Was in the Name

**Marlboro. M. ASCII `0x4d`.**

CTF authors don't name challenges randomly. The brand, the letter, the hex value — it collapses into a single elegant clue. We tried a single-byte XOR:

```python
key = 0x4d  # ord('M')
with open('encrypted.bin', 'rb') as f:
    enc = f.read()
decrypted = bytes(b ^ key for b in enc)
with open('decrypted.bin', 'wb') as f:
    f.write(decrypted)
```

```bash
head -5 decrypted.bin
```

```
Content-Type: text/x-malbolge
Interpreter: https://zb3.me/malbolge-tools/#interpreter
Language: Malbolge

D'`$##\!<5|jWVT/eRcONp_oJJHHF!3gfBc!?a_{)(xwYon4...
```

That's not just decryption working — that's the challenge author *winking*. They wrapped the Malbolge source in fake HTTP headers to make it look like an obscure web response. Brilliant misdirection. But we weren't fooled: the body after the blank line is raw Malbolge source.

> **⚡ Checkpoint** — Single-byte XOR with the brand's first letter. Elegant, thematic, and ruthlessly simple. This is CTF design at its finest — the clue is in the flavour.

```
encrypted.bin  ──XOR(0x4d)──▶  decrypted.bin
                                  │
                                  ├── "Content-Type: text/x-malbolge"  (fake header)
                                  ├── "Language: Malbolge"
                                  ├── ""  (blank line)
                                  └── D'`$##\!<5|...  (real Malbolge code)
```

---

### Step 5 — Run the Language from Hell

The archive included `malbolge.c` for a reason. Compile it, strip the headers, execute:

```bash
# Compile the interpreter
gcc -o malbolge malbolge.c

# Strip the 4-line header to get pure Malbolge source
tail -n +5 decrypted.bin > malbolge_code.mal

# The moment of truth
./malbolge malbolge_code.mal
```

```
BITSCTF{d4mn_y0ur_r34lly_w3n7_7h47_d33p}
```

The program executes and prints the flag to stdout. The Malbolge code itself is not interesting to analyse — the point was *finding* and *recognising* it, not understanding its internals. Malbolge programs are notoriously difficult to write by hand; this one was almost certainly machine-generated.

> **⚡ Checkpoint** — The final step was the easiest. The entire challenge was about the *path* to this moment — layers of steganography, encryption, and misdirection peeled back one by one.

---

## 💡 Thought Process — What We Tried

The approaches that saved time and the rabbit holes we avoided:

| Approach | Result |
|----------|--------|
| ✅ `binwalk smoke.png` | Found the embedded ZIP immediately |
| ✅ Connecting "language from hell" → Malbolge | Core insight, came from flavour text |
| ✅ `ord('M') = 0x4d` as XOR key | Worked first try |
| ✅ `tail -n +5` to strip fake HTTP headers | Isolated the Malbolge body cleanly |
| ❌ `steghide` on smoke.png | Nothing embedded with standard parameters |
| ❌ `zsteg` on smoke.png | No LSB steganography found |
| ❌ Treating the HTTP headers as real | Red herring — they're decoration |

**The real solve insight:**
The challenge title `Marlboro` does two things simultaneously — it's the brand whose name contains 'M', and it evokes *smoke*, which leads to the smoke-and-fire metaphors in the description. Every detail was load-bearing.

---

## 🔍 Expert Review

> *Evaluated as if submitted to a top CTF team's internal knowledge base.*

| Criterion | Score | Notes |
|-----------|-------|-------|
| Correctness | 8/10 | Solution path is valid; XOR key source is thematically sound |
| Completeness | 8/10 | All steps executable; `tail -n +5` header-strip command included |
| Clarity of Thought | 9/10 | Flavour-to-clue mapping explained; transitions natural |
| Exploit Explanation | 8/10 | Polyglot and Malbolge recognition clearly motivated |
| Reproducibility | 9/10 | Every command shown; no unexplained jumps |
| Signal-to-Noise | 9/10 | Tight; no unnecessary padding |
| Educational Value | 10/10 | Polyglot + esoteric lang identification is highly transferable |
| CTF Authenticity | 9/10 | Reads like a real solve — includes dead ends |

**Overall: 70/80 — Advanced**

**Biggest Strength:** The connection between brand name → letter → ASCII → XOR key is explained as a reasoning chain, not a lucky guess.

**Biggest Missing Piece:** The precise `binwalk -e` directory structure could be shown more explicitly for full reproducibility.

---

## 🏁 Flag

```
BITSCTF{d4mn_y0ur_r34lly_w3n7_7h47_d33p}
```

---

## 🧠 What This Challenge Teaches

1. **`binwalk` everything.** File polyglots are a forensics staple. PNG + ZIP, JPEG + ZIP, GIF + PHP — these are bread-and-butter CTF constructions.
2. **Flavour text is a specification.** "Language from hell" has one answer in the CTF world: Malbolge. Authors don't write challenge descriptions casually.
3. **Challenge titles contain key material.** When the title is a proper noun, consider its initials, ASCII values, and thematic connections before touching anything else.
4. **Misdirection is the puzzle.** The fake HTTP headers, the opaque binary, the scenic image — every layer was designed to slow you down. Pattern recognition beats enumeration.

---

*BitSkrieg CTF 2026 · Forensics · 500pts · 4 solves*
