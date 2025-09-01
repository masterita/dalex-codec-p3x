#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys, re
from pathlib import Path
import dalex_codec as codec

# mappa per estensioni “pack”
PACK_EXTS = {".p3x": "p3x", ".p2": "p2", ".p2x": "p2x", ".pack": "pack"}

def detect_pack(s: str) -> str | None:
    s = s.strip()
    if re.match(r"<<P3X\|S=.*>>\Z", s, re.DOTALL):  return "p3x"
    if re.match(r"<<P2X\|S=.*>>\Z", s, re.DOTALL):  return "p2x"
    if re.match(r"<<P2\|D=.*\|S=.*>>\Z", s, re.DOTALL):  return "p2"
    if s.startswith("<<PACK ") and "|D=" in s and "|S=" in s and s.endswith(">>"): return "pack"
    return None

def ensure_unique(p: Path) -> Path:
    if not p.exists(): return p
    i = 1
    while True:
        cand = p.with_name(f"{p.stem}({i}){p.suffix}")
        if not cand.exists(): return cand
        i += 1

def compress_text_to_file(text: str, base: Path, fmt: str = "p3x") -> Path:
    if fmt == "p3x": s = codec.pack_v3x(text)
    elif fmt == "p2": s = codec.pack_v2(text, include_patch=True)
    elif fmt == "p2x": s = codec.pack_v2(text, include_patch=False)
    elif fmt == "pack": s = codec.pack_v1(text)
    else: raise SystemExit(f"Formato sconosciuto: {fmt}")
    out = ensure_unique(base.with_suffix(f".{fmt}"))
    out.write_text(s, encoding="utf-8")
    print(f"[OK] Compresso → {out}")
    return out

def decompress_pack_to_file(packed: str, base: Path) -> Path:
    kind = detect_pack(packed)
    if kind == "p3x": text = codec.unpack_v3x(packed)
    elif kind == "p2x": text = codec.unpack_v2x(packed)
    elif kind == "p2":  text = codec.unpack_v2(packed)
    elif kind == "pack": text = codec.unpack_v1(packed)
    else:
        raise SystemExit("Errore: contenuto non riconosciuto come pack valido.")
    out = ensure_unique(base.with_suffix(".txt"))
    out.write_text(text, encoding="utf-8")
    print(f"[OK] Decompresso ({kind.upper()}) → {out}")
    return out

def auto_mode(path: Path, default_fmt: str = "p3x"):
    data = path.read_text(encoding="utf-8", errors="ignore")
    ext = path.suffix.lower()

    # Caso 1: estensione .txt ⇒ COMPRIMI
    if ext == ".txt":
        # Se per errore il .txt contiene un pack, avvisa e decompatta
        detected = detect_pack(data)
        if detected:
            print(f"[AVVISO] Il file .txt contiene un pack {detected.upper()}: lo decompatto.")
            return decompress_pack_to_file(data, path)
        return compress_text_to_file(data, path, default_fmt)

    # Caso 2: estensione “pack” ⇒ DECOMPRIMI
    if ext in PACK_EXTS:
        detected = detect_pack(data)
        if not detected:
            raise SystemExit(f"Errore: {path.name} ha estensione {ext} ma il contenuto non è un pack valido.")
        return decompress_pack_to_file(data, path)

    # Caso 3: altre estensioni ⇒ best effort
    detected = detect_pack(data)
    if detected:
        return decompress_pack_to_file(data, path)
    else:
        return compress_text_to_file(data, path, default_fmt)

def main():
    args = sys.argv[1:]
    if not args:
        print("Uso:")
        print("  p3x <file>                 (AUTO: .txt→compress, .p3x/.p2/.p2x/.pack→decompress)")
        print("  p3x compress <file.txt> [--fmt p3x|p2|p2x|pack]")
        print("  p3x decompress <file.pack|.p2|.p2x|.p3x>")
        return

    # Modalità: un solo argomento = AUTO (drag & drop)
    if len(args) == 1 and not args[0].startswith("-"):
        f = Path(args[0])
        if not f.exists(): raise SystemExit(f"File non trovato: {f}")
        auto_mode(f); return

    cmd = args[0].lower()
    if cmd == "compress":
        if len(args) < 2: raise SystemExit("Manca il file .txt")
        f = Path(args[1]); 
        if not f.exists(): raise SystemExit(f"File non trovato: {f}")
        fmt = "p3x"
        if "--fmt" in args:
            i = args.index("--fmt")
            if i + 1 < len(args): fmt = args[i+1].lower()
        text = f.read_text(encoding="utf-8", errors="ignore")
        compress_text_to_file(text, f, fmt)

    elif cmd == "decompress":
        if len(args) < 2: raise SystemExit("Manca il file pack")
        f = Path(args[1]); 
        if not f.exists(): raise SystemExit(f"File non trovato: {f}")
        packed = f.read_text(encoding="utf-8", errors="ignore")
        decompress_pack_to_file(packed, f)

    else:
        raise SystemExit(f"Comando sconosciuto: {cmd}")

if __name__ == "__main__":
    main()
