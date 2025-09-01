#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
alex_codec.py — “paglia pressata” per le nostre chat.

Formati:
- PACK v1  : <<PACK v1|D=...|S=...>>  (autosufficiente)
- PACK v2  : <<P2|D=...|S=...>>       (autosufficiente, base62 + delta)
- PACK v2X : <<P2X|S=...>>            (bare, solo codici)
- PACK v3X : <<P3X|S=...>>            (bare, solo codici)  [nuovo]
           Ottimizzazioni:
             • '=' + base62(count)  -> ripeti l’ultimo ID count volte (count >= 1)
             • '!'                  -> ripeti l’ultimo token non numerico

CLI:
  python alex_codec.py reset_dict
  python alex_codec.py stats
  python alex_codec.py pack     --text "..."
  python alex_codec.py unpack   --pack "<<PACK ...>>"
  python alex_codec.py pack2    --text "..."
  python alex_codec.py unpack2  --pack "<<P2|...>>"  | --pack-file path
  python alex_codec.py pack2x   --text "..."
  python alex_codec.py unpack2x --pack "<<P2X|...>>" | --pack-file path
  python alex_codec.py pack3x   --text "..."         [NUOVO]
  python alex_codec.py unpack3x --pack "<<P3X|...>>" | --pack-file path  [NUOVO]
"""

import argparse, json, random, re, os, sys
from pathlib import Path

# -------------------- Config --------------------
def _user_data_dir() -> Path:
    # Windows: %APPDATA%\P3X, altri OS: ~/.p3x
    if os.name == "nt":
        base = os.getenv("APPDATA")
        if not base:
            base = str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "P3X"
    else:
        return Path.home() / ".p3x"

if getattr(sys, "frozen", False):
    # EXE PyInstaller: persistenza del dizionario in una cartella stabile
    _data = _user_data_dir()
    _data.mkdir(parents=True, exist_ok=True)
    DICT_PATH = _data / "codec_dictionary.json"
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent
    DICT_PATH = BASE_DIR / "codec_dictionary.json"

MAX_VOCAB = 100000
SMALL_POOL_MAX = 5000
COMMA_TOKEN = "\x1F"       # segnaposto per la virgola (1 byte non stampabile)

COMMON_WORDS = set("""
e di a da in su con per tra fra che non più anche qui lì ora poi però quindi perché
il lo la i gli le un uno una al allo alla ai agli alle nel nello nella nei negli nelle
mi ti si ci vi ne me te se noi voi lui lei loro tuo tua tuoi tue suo sua suoi sue nostro nostra nostri nostre
questo questa questi queste quello quella quelli quelle come dove quando quanto quale quali chi cui
ok va sto sta sono sei sia era ero eri fui

and the to of for on at with from in out up as is are was were be been being not no yes or but if then so
this that these those here there who whom whose which what where when why how
i you he she it we they me him her us them my your his her its our their mine yours ours theirs

de la el los las un una unos unas y o pero porque como donde cuando cuanto cual cuales quien quienes
este esta estos estas ese esa esos esas aqui alli ahora tambien mas menos muy ya
mi tu su sus nuestro nuestra nuestros nuestras

le la les un une des du au aux et ou mais parce que comme où quand combien quel quels quelle quelles qui
ce cette ces ici là aussi plus moins très déjà
mon ton son ses notre nos votre vos leur leurs

der die das den dem des ein eine einem einen eines und oder aber weil wie wo wann warum welcher welche welches
dies dieser diese dieses hier dort auch mehr weniger sehr schon
mein dein sein ihr unser eure ihre

de do da em no na nos nas um uma uns umas e ou mas porque como onde quando quanto qual quais quem
este esta estes estas esse essa esses essas aqui ali também mais menos muito já
meu minha meus minhas teu tua teus tuas seu sua seus suas nosso nossa nossos nossas

de la lui o a în pe prin pentru fără cu dar sau că care cine ce când unde cât cum
acesta aceasta acești acestea acela aceea acei acelea aici acolo deja foarte mai puțin mult

""".split())

# Token: lettere latine estese + cifre + apostrofi dritti e tipografici; punteggiatura comune + virgolette tipografiche + trattino
TOKEN_RE = re.compile(
    r"[A-Za-zÀ-ÖØ-öø-ÿ0-9’']+|[.,!?;:()\[\]{}«»\"“”‘’…-]",
    re.UNICODE
)

VOWELS = set(list("aeiouAEIOUàèéìíîòóùúÀÈÉÌÍÎÒÓÙÚ"))

# Piccole/parole-funzione multilingua per escludere falsi positivi nei Nomi Propri
SMALL_START_WORDS = set("""
il lo la i gli le un uno una di a da in su con per tra fra e o ma se
the a an of to in on at by for and or but if as
el la los las un una de a en con por para y o pero si
le la les un une des du au aux et ou mais si
der die das ein eine und oder aber wenn von zu im am
o a os as de do da em para por e ou mas se
de a la în pe prin pentru fără cu și sau dacă ca
""".split())

# Interruttore per mascheramento dei "nomi"
MASK_NAMES = False  # True = offusca (~...~) ⇒ non round-trip; False = round-trip fedele

_rng = random.SystemRandom()

# -------------------- Base62 --------------------
B62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
def to_b62(n:int)->str:
    if n == 0: return "0"
    s = ""
    while n > 0:
        n, r = divmod(n, 62)
        s = B62[r] + s
    return s
def from_b62(s:str)->int:
    x = 0
    for ch in s:
        x = x*62 + B62.index(ch)
    return x

# -------------------- Dizionario --------------------
def load_dict():
    if DICT_PATH.exists():
        d = json.loads(DICT_PATH.read_text(encoding="utf-8"))
        return {str(k): int(v) for k, v in d.items()}
    return {}
def save_dict(d):
    DICT_PATH.write_text(json.dumps(d, ensure_ascii=False, separators=(",",":")), encoding="utf-8")

def next_small_id(d):
    used = set(d.values())
    for i in range(1, SMALL_POOL_MAX + 1):
        if i not in used:
            return i
    return None
def next_random_long_id(d):
    used = set(d.values())
    pool = [i for i in range(SMALL_POOL_MAX + 1, MAX_VOCAB + 1) if i not in used]
    if not pool: return None
    return _rng.choice(pool)

# -------------------- Token rules --------------------
def tokenize(text:str):
    return TOKEN_RE.findall(text)

def is_word(tok:str)->bool:
    # include anche l’apostrofo tipografico ’
    return re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9’']+", tok) is not None

def looks_like_name(tok:str)->bool:
    if tok.startswith("@"): return True
    if not tok.isalpha():   return False
    if tok.isupper():       return False
    if tok.istitle() and len(tok) >= 3 and tok.casefold() not in SMALL_START_WORDS:
        return True
    return False

def strip_vowels_name(tok:str)->str:
    return "".join(ch for ch in tok if ch not in VOWELS)

def normalize_word(tok: str) -> str:
    # normalizza apostrofi tipografici in semplice apostrofo e rimuove apostrofi di bordo
    t = tok.replace("’", "'").strip("'")
    # casefold per lingue latine (più robusto di lower)
    t = t.casefold()
    return t

# -------------------- Encode/Decode --------------------
def encode_tokens(tokens, d, allow_new=True):
    patch = {}
    seq = []
    for tok in tokens:
        if not is_word(tok):
            seq.append(COMMA_TOKEN if tok == "," else tok)
            continue

        # Mascheramento nomi solo se esplicitamente attivato
        if MASK_NAMES and looks_like_name(tok):
            seq.append(f"~{strip_vowels_name(tok)}~")
            continue

        word = normalize_word(tok)
        if not word:
            continue

        if word in d:
            seq.append(d[word])
            continue

        if allow_new:
            if len(word) <= 2 or word in COMMON_WORDS:
                nid = next_small_id(d)
            else:
                nid = next_random_long_id(d)
            if nid is None:
                seq.append("`" + word + "`")
            else:
                d[word] = nid
                patch[word] = nid
                seq.append(nid)
        else:
            seq.append("`" + word + "`")
    return seq, patch

def detokenize(items):
    text = " ".join(COMMA_TOKEN if str(t)=="," else str(t) for t in items)
    text = text.replace(COMMA_TOKEN, ",")
    text = re.sub(r"\s+([.,!?;:)\]\}»\"…])", r"\1", text)
    text = re.sub(r"([(\[\{«\"…])\s+", r"\1", text)
    return re.sub(r"\s{2,}", " ", text).strip()

def decode_seq(seq, d, dict_patch=None):
    inv = {v:k for k, v in d.items()}
    if dict_patch:
        inv.update({int(v): k for k, v in dict_patch.items()})
    out = []
    for s in seq:
        if isinstance(s, int):
            out.append(inv.get(s, f"`UNK{s}`"))
        elif isinstance(s, str):
            if s == COMMA_TOKEN: out.append(",")
            elif s.startswith("~") and s.endswith("~"): out.append("N:" + s[1:-1])
            elif s.startswith("`") and s.endswith("`"): out.append(s[1:-1])
            else: out.append(s)
        else:
            out.append(str(s))
    return detokenize(out)

# -------------------- PACK v1 --------------------
def pack_v1(text):
    d = load_dict()
    seq, patch = encode_tokens(tokenize(text), d, allow_new=True)
    save_dict(d)
    d_items = ",".join(f"{w}:{i}" for w, i in patch.items())
    s_items = ",".join(str(t) if isinstance(t,int) else t for t in seq)
    return f"<<PACK v1|D={d_items}|S={s_items}>>"

def unpack_v1(packed):
    packed = packed.strip()
    if not (packed.startswith("<<PACK ") and packed.endswith(">>")):
        raise AssertionError("Formato PACK non valido")
    inner = packed[7:-2]
    if "|D=" not in inner or "|S=" not in inner:
        raise AssertionError("PACK mancante D/S")
    _, rest = inner.split("|D=", 1)
    d_part, s_part = rest.split("|S=", 1)

    dict_patch = {}
    d_part = d_part.strip()
    if d_part:
        for pair in d_part.split(","):
            if not pair: continue
            w, sid = pair.rsplit(":", 1)
            dict_patch[w] = int(sid)

    # split grezzo + fix legacy "<,>" e "<COMMA>"
    _raw = s_part.split(",")
    parts = []
    i = 0
    while i < len(_raw):
        t = _raw[i]
        if t == "<" and i + 1 < len(_raw) and _raw[i+1] == ">":
            parts.append(COMMA_TOKEN); i += 2; continue
        if t == "<COMMA>":
            parts.append(COMMA_TOKEN); i += 1; continue
        parts.append(t); i += 1

    seq = []
    for tok in parts:
        if tok == "": continue
        if tok == COMMA_TOKEN: seq.append(COMMA_TOKEN)
        elif tok.startswith("~") and tok.endswith("~"): seq.append(tok)
        elif tok.startswith("`") and tok.endswith("`"): seq.append(tok)
        else:
            try: seq.append(int(tok))
            except: seq.append(tok)

    d = load_dict()
    return decode_seq(seq, d, dict_patch)

# -------------------- PACK v2 (base62 + delta) --------------------
def pack_v2(text, include_patch=True):
    d = load_dict()
    seq, patch = encode_tokens(tokenize(text), d, allow_new=True)
    save_dict(d)

    d_items = ",".join(f"{w}:{to_b62(i)}" for w, i in patch.items()) if include_patch else ""

    s_parts = []
    last_num = None
    for t in seq:
        if isinstance(t, int):
            if last_num is None:
                s_parts.append(to_b62(t))
            else:
                delta = t - last_num
                s_parts.append(("+" if delta >= 0 else "-") + to_b62(abs(delta)))
            last_num = t
        else:
            s_parts.append(t)
            last_num = None

    if include_patch:
        return f"<<P2|D={d_items}|S={','.join(s_parts)}>>"
    else:
        return f"<<P2X|S={','.join(s_parts)}>>"

def unpack_v2(packed):
    packed = packed.strip()
    m = re.match(r"<<P2\|D=(.*)\|S=(.*)>>\Z", packed, re.DOTALL)
    if not m:
        raise AssertionError("Formato P2 non valido")
    d_part, s_part = m.group(1), m.group(2)

    dict_patch = {}
    d_part = d_part.strip()
    if d_part:
        for pair in d_part.split(","):
            if not pair: continue
            w, sid = pair.rsplit(":", 1)
            dict_patch[w] = from_b62(sid)

    # split grezzo + fix legacy "<,>" e "<COMMA>"
    _raw = s_part.split(",")
    parts = []
    i = 0
    while i < len(_raw):
        t = _raw[i]
        if t == "<" and i + 1 < len(_raw) and _raw[i+1] == ">":
            parts.append(COMMA_TOKEN); i += 2; continue
        if t == "<COMMA>":
            parts.append(COMMA_TOKEN); i += 1; continue
        parts.append(t); i += 1

    seq = []
    last_num = None
    for tok in parts:
        if tok == "": continue
        if tok == COMMA_TOKEN:
            seq.append(COMMA_TOKEN); last_num = None; continue
        if tok.startswith("~") and tok.endswith("~"):
            seq.append(tok); last_num = None; continue
        if tok.startswith("`") and tok.endswith("`"):
            seq.append(tok); last_num = None; continue

        if tok[0] in "+-":
            if last_num is None:
                seq.append(tok); last_num = None; continue
            val = from_b62(tok[1:])
            if tok[0] == "-": val = -val
            num = last_num + val
            seq.append(num); last_num = num; continue

        if re.fullmatch(r"[0-9A-Za-z]+", tok):
            num = from_b62(tok); seq.append(num); last_num = num; continue

        seq.append(tok); last_num = None

    d = load_dict()
    return decode_seq(seq, d, dict_patch)

# -------------------- PACK v2X (bare: solo codici) ----------------------
def unpack_v2x(packed):
    packed = packed.strip()
    m = re.match(r"<<P2X\|S=(.*)>>\Z", packed, re.DOTALL)
    if not m:
        raise AssertionError("Formato P2X non valido")
    s_part = m.group(1)

    # split grezzo + fix legacy "<,>" e "<COMMA>"
    _raw = s_part.split(",")
    parts = []
    i = 0
    while i < len(_raw):
        t = _raw[i]
        if t == "<" and i + 1 < len(_raw) and _raw[i+1] == ">":
            parts.append(COMMA_TOKEN); i += 2; continue
        if t == "<COMMA>":
            parts.append(COMMA_TOKEN); i += 1; continue
        parts.append(t); i += 1

    seq = []
    last_num = None
    for tok in parts:
        if tok == "": continue
        if tok == COMMA_TOKEN:
            seq.append(COMMA_TOKEN); last_num = None; continue
        if tok.startswith("~") and tok.endswith("~"):
            seq.append(tok); last_num = None; continue
        if tok.startswith("`") and tok.endswith("`"):
            seq.append(tok); last_num = None; continue

        if tok[0] in "+-":
            if last_num is None:
                seq.append(tok); last_num = None; continue
            val = from_b62(tok[1:])
            if tok[0] == "-": val = -val
            num = last_num + val
            seq.append(num); last_num = num; continue

        if re.fullmatch(r"[0-9A-Za-z]+", tok):
            num = from_b62(tok); seq.append(num); last_num = num; continue

        seq.append(tok); last_num = None

    d = load_dict()
    return decode_seq(seq, d, dict_patch=None)

# -------------------- PACK v3X (bare: '=' ripetizioni, '!' ripeti string) -
def pack_v3x(text):
    d = load_dict()
    seq, _ = encode_tokens(tokenize(text), d, allow_new=True)
    save_dict(d)

    s_parts = []
    last_num = None
    last_str = None
    repeat_count = 0  # per ID uguali consecutivi

    def flush_repeats():
        nonlocal repeat_count
        if repeat_count > 0:
            s_parts.append("=" + to_b62(repeat_count))
            repeat_count = 0

    for t in seq:
        if isinstance(t, int):
            # quando arriva un int, eventuali ripetizioni di string vanno chiuse
            if last_str is not None:
                last_str = None
            if last_num is None:
                flush_repeats()
                s_parts.append(to_b62(t))
                last_num = t
            else:
                if t == last_num:
                    repeat_count += 1  # contiamo ripetizioni
                else:
                    flush_repeats()
                    delta = t - last_num
                    s_parts.append(("+" if delta >= 0 else "-") + to_b62(abs(delta)))
                    last_num = t
        else:
            # t è una stringa/simbolo
            flush_repeats()
            if last_str is not None and t == last_str:
                s_parts.append("!")
            else:
                s_parts.append(t)
            last_num = None
            last_str = t

    # flush finale
    flush_repeats()
    return f"<<P3X|S={','.join(s_parts)}>>"

def unpack_v3x(packed):
    packed = packed.strip()
    m = re.match(r"<<P3X\|S=(.*)>>\Z", packed, re.DOTALL)
    if not m:
        raise AssertionError("Formato P3X non valido")
    s_part = m.group(1)

    # split grezzo + fix legacy "<,>" e "<COMMA>"
    _raw = s_part.split(",")
    parts = []
    i = 0
    while i < len(_raw):
        t = _raw[i]
        if t == "<" and i + 1 < len(_raw) and _raw[i+1] == ">":
            parts.append(COMMA_TOKEN); i += 2; continue
        if t == "<COMMA>":
            parts.append(COMMA_TOKEN); i += 1; continue
        parts.append(t); i += 1

    seq = []
    last_num = None
    last_str = None

    for tok in parts:
        if tok == "":
            continue
        if tok == COMMA_TOKEN:
            seq.append(COMMA_TOKEN); last_num = None; last_str = COMMA_TOKEN; continue
        if tok == "!":
            if last_str is None:
                seq.append("!"); last_num = None; last_str = "!"
            else:
                seq.append(last_str); last_num = None
            continue
        if tok.startswith("="):
            # '=' + base62(count) -> ripeti l’ultimo ID count volte
            if last_num is None:
                # se non c'è ultimo numero, trattiamo come simbolo grezzo
                seq.append(tok); last_str = tok; continue
            cnt = from_b62(tok[1:]) if len(tok) > 1 else 1
            for _ in range(cnt):
                seq.append(last_num)
            continue
        if tok.startswith("~") and tok.endswith("~"):
            seq.append(tok); last_num = None; last_str = tok; continue
        if tok.startswith("`") and tok.endswith("`"):
            seq.append(tok); last_num = None; last_str = tok; continue

        # delta numerico o assoluto
        if tok[0] in "+-":
            if last_num is None:
                seq.append(tok); last_str = tok; continue
            val = from_b62(tok[1:])
            if tok[0] == "-": val = -val
            num = last_num + val
            seq.append(num); last_num = num; last_str = None; continue

        if re.fullmatch(r"[0-9A-Za-z]+", tok):
            num = from_b62(tok)
            seq.append(num); last_num = num; last_str = None; continue

        # altro simbolo
        seq.append(tok); last_num = None; last_str = tok

    d = load_dict()
    return decode_seq(seq, d, dict_patch=None)

# -------------------- Info / manutenzione --------------------
def stats():
    d = load_dict()
    used = len(d)
    free = MAX_VOCAB - used
    return used, free
def reset_dict():
    if DICT_PATH.exists(): DICT_PATH.unlink()

# -------------------- CLI --------------------
def main():
    ap = argparse.ArgumentParser(description="Dalex Codec — dizionario random + pack")
    sp = ap.add_subparsers(dest="cmd", required=True)

    sp.add_parser("stats")
    sp.add_parser("reset_dict")

    p1 = sp.add_parser("pack");      p1.add_argument("--text", required=True)
    u1 = sp.add_parser("unpack");    u1.add_argument("--pack", required=True)

    p2 = sp.add_parser("pack2");     p2.add_argument("--text", required=True)
    u2 = sp.add_parser("unpack2")
    u2.add_argument("--pack", required=False)
    u2.add_argument("--pack-file", required=False)

    p2x = sp.add_parser("pack2x");   p2x.add_argument("--text", required=True)
    u2x = sp.add_parser("unpack2x")
    u2x.add_argument("--pack", required=False)
    u2x.add_argument("--pack-file", required=False)

    p3x = sp.add_parser("pack3x");   p3x.add_argument("--text", required=True)   # NUOVO
    u3x = sp.add_parser("unpack3x")                                                # NUOVO
    u3x.add_argument("--pack", required=False)
    u3x.add_argument("--pack-file", required=False)

    args = ap.parse_args()

    if args.cmd == "stats":
        u, f = stats()
        print(f"VOCAB usati={u} liberi={f} (max={MAX_VOCAB})")
        print(f"Dizionario: {DICT_PATH}")

    elif args.cmd == "reset_dict":
        reset_dict(); print("Dizionario azzerato.")

    elif args.cmd == "pack":
        print(pack_v1(args.text))

    elif args.cmd == "unpack":
        print(unpack_v1(args.pack))

    elif args.cmd == "pack2":
        print(pack_v2(args.text, include_patch=True))

    elif args.cmd == "unpack2":
        def read_any_text(path):
            data = Path(path).read_bytes()
            if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
                return data.decode("utf-16").strip()
            if data.startswith(b"\xef\xbb\xbf"):
                return data.decode("utf-8-sig").strip()
            try:
                return data.decode("utf-8").strip()
            except UnicodeDecodeError:
                return data.decode("latin-1").strip()
        if args.pack_file:
            packed = read_any_text(args.pack_file)
            print(unpack_v2(packed))
        elif args.pack:
            print(unpack_v2(args.pack.strip()))
        else:
            raise SystemExit("Errore: usa --pack o --pack-file")

    elif args.cmd == "pack2x":
        print(pack_v2(args.text, include_patch=False))

    elif args.cmd == "unpack2x":
        def read_any_text(path):
            data = Path(path).read_bytes()
            if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
                return data.decode("utf-16").strip()
            if data.startswith(b"\xef\xbb\xbf"):
                return data.decode("utf-8-sig").strip()
            try:
                return data.decode("utf-8").strip()
            except UnicodeDecodeError:
                return data.decode("latin-1").strip()
        if args.pack_file:
            packed = read_any_text(args.pack_file)
            print(unpack_v2x(packed))
        elif args.pack:
            print(unpack_v2x(args.pack.strip()))
        else:
            raise SystemExit("Errore: usa --pack o --pack-file")

    elif args.cmd == "pack3x":
        print(pack_v3x(args.text))

    elif args.cmd == "unpack3x":
        def read_any_text(path):
            data = Path(path).read_bytes()
            if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
                return data.decode("utf-16").strip()
            if data.startswith(b"\xef\xbb\xbf"):
                return data.decode("utf-8-sig").strip()
            try:
                return data.decode("utf-8").strip()
            except UnicodeDecodeError:
                return data.decode("latin-1").strip()
        if args.pack_file:
            packed = read_any_text(args.pack_file)
            print(unpack_v3x(packed))
        elif args.pack:
            print(unpack_v3x(args.pack.strip()))
        else:
            raise SystemExit("Errore: usa --pack o --pack-file")

if __name__ == "__main__":
    main()
