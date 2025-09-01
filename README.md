# Dalex Codec (P3X)

**Author:** Daniele Di Mario  
**Date:** September 2025  
**License:** MIT License  

---

## 📌 Overview
Dalex Codec (P3X) is a custom lightweight **text compression and representation format** designed for human-readable, dictionary-based encoding of messages.  
Unlike traditional compressors (ZIP, gzip), P3X keeps the output compact but still **searchable and semi-legible**.

---

## 🚀 Features
- Dictionary-based word → ID mapping (up to 6000 unique words).
- Reserved pool (IDs 1–500) for common/short words.  
- Randomized allocation for other words (IDs 501–6000).  
- Special markers:
  - `~word~` → Proper names (vowels stripped).  
  - `<,>` → Comma placeholder.  
  - `+/-` → Base62 deltas for compact sequences.  
- Multiple encoding modes:
  - **P1 (PACK v1)** → Simple integer mapping.  
  - **P2 (PACK v2)** → Base62 + delta encoding.  
  - **P2X (PACK v2X)** → Compact “bare” codes only.  
  - **P3X (PACK v3X)** → Extended, optimized format (`=`, `!` markers for repetition).  

---

## 🛠️ Installation
Requirements:
- Python 3.8+  
- No external dependencies (pure Python).  

Clone the repository:
$ git clone https://github.com/yourusername/dalex-codec-p3x.git  
$ cd dalex-codec-p3x  

---

## 📖 Usage

Reset Dictionary  
$ python alex_codec.py reset_dict  

Show Dictionary Stats  
$ python alex_codec.py stats  

Pack (v1)  
$ python alex_codec.py pack --text "your text here"  

Unpack (v1)  
$ python alex_codec.py unpack --pack "<<PACK v1|...>>"  

Pack (v2)  
$ python alex_codec.py pack2 --text "your text here"  

Unpack (v2)  
$ python alex_codec.py unpack2 --pack "<<P2|...>>"  

Pack (v2X — bare mode)  
$ python alex_codec.py pack2x --text "your text here"  

Unpack (v2X — bare mode)  
$ python alex_codec.py unpack2x --pack "<<P2X|...>>"  

Pack (v3X — optimized mode)  
$ python alex_codec.py pack3x --text "your text here"  

Unpack (v3X — optimized mode)  
$ python alex_codec.py unpack3x --pack "<<P3X|...>>"  

---

## 📂 License
This project is licensed under the Apache License 2.0.  
© 2025 Daniele Di Mario  

⚠️ **Attribution required**: This project includes a `NOTICE` file.  
Any distribution or derivative must retain this NOTICE and credit **Daniele Di Mario** as the creator of *P3X (Dalex Codec)*.

