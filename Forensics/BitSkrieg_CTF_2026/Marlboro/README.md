# 🚬 Marlboro — BitSkrieg CTF 2026

> ✍️ **Author:** *Shoaib Bin Rashid* | **R3D_XplOiT**

> 🔁 **Reworked in December 2026 with AI help (Claude).** The first version showed output that did not match the challenge file. The values below come from the original file, and [`assets/solve.py`](./assets/solve.py) reproduces them.

| | |
|---|---|
| **Challenge** | Marlboro |
| **Category** | Forensics |
| **Points** | 500 |
| **File** | `SaveMeFromThisHell.zip` → `Marlboro.jpg` (4,738,054 bytes) |
| **SHA-256 of zip** | `634c1a5c7c092abe9c422597561cd38b9354686ea66b6e8a8cc671171c3bb456` |
| **Core idea** | JPEG with a ZIP behind it → XOR key in PNG least significant bits → Malbolge program |

## ⚡ TL;DR

```
SaveMeFromThisHell.zip
└── Marlboro.jpg
    └── ZIP appended at offset 3754399
        ├── smoke.png       LSB of R,G,B holds a 32-byte XOR key
        └── encrypted.bin   XOR with that key → Malbolge source → flag
```

```
BITSCTF{d4mn_y0ur_r34lly_w3n7_7h47_d33p}
```

## 🧩 The hints

The description says that where there is smoke there is fire, and that the sender loved a "programming language from hell". Smoke points to `smoke.png`. The language is **Malbolge**, named after the eighth circle of hell in Dante's *Inferno*.

## 📦 Step 1: Split the JPEG

```bash
unzip SaveMeFromThisHell.zip
unzip Marlboro.jpg        # unzip skips the extra bytes in front
```

A ZIP is read from its end and a JPEG from its start, so one file can be both. This gives `smoke.png` (800×600 RGB) and `encrypted.bin` (422 bytes).

## 🖼️ Step 2: Get the key from smoke.png

The metadata has a hint:

```bash
exiftool -Author smoke.png
# aHR0cHM6Ly96YjMubWUvbWFsYm9sZ2UtdG9vbHMv
echo aHR0cHM6Ly96YjMubWUvbWFsYm9sZ2UtdG9vbHMv | base64 -d
# https://zb3.me/malbolge-tools/
```

That confirms Malbolge. The key is in the pixels. Take the lowest bit of R, G and B for each pixel, row by row, and pack them into bytes with the first bit highest. After a 4-byte length you can read:

```
# Marlboro Decryption Key
# Format: 32-byte XOR key in hexadecimal
KEY=c7027f5fdeb20dc7308ad4a6999a8a3e069cb5c8111d56904641cd344593b657
```

## 🔓 Step 3: Decrypt

XOR `encrypted.bin` with the 32 key bytes, repeating:

```
Content-Type: text/x-malbolge
Interpreter: https://zb3.me/malbolge-tools/#interpreter
Language: Malbolge

D'`$##\!<5|jWVT/eRcONp_oJJHHF!3gfBc!?a_{)(xwYon4rq...
```

## 🔥 Step 4: Run the Malbolge program

Everything after the blank line is the program. `solve.py` has a small Malbolge interpreter, so it does every step offline:

```bash
pip install pillow
python3 assets/solve.py Marlboro.jpg
```

```
files in JPEG: ['smoke.png', 'encrypted.bin']
LSB key      : c7027f5fdeb20dc7308ad4a6999a8a3e069cb5c8111d56904641cd344593b657
Content-Type: text/x-malbolge
Interpreter: https://zb3.me/malbolge-tools/#interpreter
Language: Malbolge
flag         : BITSCTF{d4mn_y0ur_r34lly_w3n7_7h47_d33p}
```

## 🧠 Takeaways

1. **Check for data after the end of an image.** `unzip -l` on the JPEG is enough here.
2. **Look at metadata and LSBs on every PNG.** Here one named the language and the other held the key.
3. **Known plaintext can confirm a key.** XORing the ciphertext with `Content-Type: ` gives the first bytes of the same key.

---

*BitSkrieg CTF 2026 · Forensics · 500pts*
