#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════
  TAMIL RULE-BASED TOKENIZER
  Based on யாப்பிலக்கணம் நேர் / நிரை Grammar Rules

  Usage:
      python3 rule_based_tokenizer.py thirukural.txt

  Input : plain-text Tamil file (one kural / sentence per line)
  Output: vocabulary table, token IDs, per-line tokenization,
          and summary statistics
═══════════════════════════════════════════════════════════════════
"""

import sys
import os
from collections import Counter

# ──────────────────────────────────────────────────────────────────
# SECTION 1 ── Tamil Unicode Constants
# ──────────────────────────────────────────────────────────────────

PULLI = '\u0BCD'          # ் virama / புள்ளி  → marks a pure consonant (ஒற்று)

# Vowel signs that make a syllable LONG (நெடில்)
NEDIL_SIGNS = set('\u0BBE'   # ா  aa
                  '\u0BC0'   # ீ  ii
                  '\u0BC2'   # ூ  uu
                  '\u0BC7'   # ே  ee
                  '\u0BC8'   # ை  ai
                  '\u0BCB'   # ோ  oo
                  '\u0BCC')  # ௌ  au

# Independent SHORT vowels (குறில்)
KURIL_INDEP = set('அஇஉஎஒ')
# Independent LONG  vowels (நெடில்)
NEDIL_INDEP = set('ஆஈஊஏஐஓஔ')

def _is_cons(c):  return 0x0B95 <= ord(c) <= 0x0BB9   # க … ன
def _is_vowel(c): return 0x0B85 <= ord(c) <= 0x0B94   # அ … ஔ
def _is_vsign(c): return 0x0BBE <= ord(c) <= 0x0BCC   # vowel sign


# ──────────────────────────────────────────────────────────────────
# SECTION 2 ── Syllable Parser
# ──────────────────────────────────────────────────────────────────

def syllabify(word: str):
    """
    Break a Tamil word into (glyph, kind) pairs.

    kind values
    ───────────
    'kuril'  – short-vowel syllable  (அ இ உ எ ஒ and their consonant forms)
    'nedil'  – long-vowel  syllable  (ஆ ஈ ஊ ஏ ஐ ஓ ஔ and their forms)
    'ottru'  – pure consonant        (consonant + pulli  e.g. ல் ர் ன்)

    Example:  "அகர"  →  [('அ','kuril'), ('க','kuril'), ('ர','kuril')]
              "தால்" →  [('தா','nedil'), ('ல்','ottru')]
    """
    result, i = [], 0
    chars = list(word)

    while i < len(chars):
        c = chars[i]

        if _is_vowel(c):
            kind = 'kuril' if c in KURIL_INDEP else 'nedil'
            result.append((c, kind))
            i += 1

        elif _is_cons(c):
            glyph = c
            if i + 1 < len(chars):
                n = chars[i + 1]
                if n == PULLI:                          # consonant + pulli = ஒற்று
                    result.append((glyph + n, 'ottru'))
                    i += 2
                    continue
                if _is_vsign(n):                        # consonant + vowel sign
                    kind = 'nedil' if n in NEDIL_SIGNS else 'kuril'
                    result.append((glyph + n, kind))
                    i += 2
                    continue
            # no following sign → inherent 'a' → kuril
            result.append((glyph, 'kuril'))
            i += 1

        else:
            i += 1   # skip spaces / punctuation / non-Tamil chars

    return result


# ──────────────────────────────────────────────────────────────────
# SECTION 3 ── Asai (அசை) Grouper — the 8 Grammar Rules
# ──────────────────────────────────────────────────────────────────
"""
The நேர்நிரை grammar sheet defines 8 asai types:

  நேர் (single unit):
    1. தனிக்குறில்          →  lone kuril               count = 1
    2. தனிநெடில்            →  lone nedil               count = 1
    3. குறில் ஒற்று         →  kuril + ottru            count = 2
    4. நெடில் ஒற்று         →  nedil + ottru            count = 2

  நிரை (double unit):
    5. குறிலிணை             →  kuril + kuril            count = 2
    6. குறில் நெடில்        →  kuril + nedil            count = 2
    7. குறிலிணை ஒற்று      →  kuril + kuril + ottru    count = 3
    8. குறில் நெடில் ஒற்று  →  kuril + nedil + ottru   count = 3

Algorithm: greedy left-to-right scan.
A stray ottru is always absorbed into the previous token.
"""

def asai_split(word: str):
    """
    Apply the 8 நேர்/நிரை rules to split a word into asai tokens.

    Returns list of (token_text, asai_type, ner_nirai, letter_count)
    """
    sylls = syllabify(word)
    tokens = []
    i, n = 0, len(sylls)

    while i < n:
        g, k = sylls[i]
        nxt  = sylls[i + 1] if i + 1 < n else None
        nnxt = sylls[i + 2] if i + 2 < n else None

        # ── stray ottru: absorb into previous token ──────────
        if k == 'ottru':
            if tokens:
                t, atype, nn, cnt = tokens[-1]
                tokens[-1] = (t + g, atype, nn, cnt + 1)
            i += 1
            continue

        # ── kuril rules ───────────────────────────────────────
        if k == 'kuril':

            if nxt and nxt[1] == 'kuril':
                base = g + nxt[0]
                if nnxt and nnxt[1] == 'ottru':                  # rule 7
                    tokens.append((base + nnxt[0],
                                   'குறிலிணை ஒற்று', 'நிரை', 3))
                    i += 3
                else:                                             # rule 5
                    tokens.append((base, 'குறிலிணை', 'நிரை', 2))
                    i += 2

            elif nxt and nxt[1] == 'nedil':
                base = g + nxt[0]
                if nnxt and nnxt[1] == 'ottru':                  # rule 8
                    tokens.append((base + nnxt[0],
                                   'குறில் நெடில் ஒற்று', 'நிரை', 3))
                    i += 3
                else:                                             # rule 6
                    tokens.append((base, 'குறில் நெடில்', 'நிரை', 2))
                    i += 2

            elif nxt and nxt[1] == 'ottru':                      # rule 3
                tokens.append((g + nxt[0], 'குறில் ஒற்று', 'நேர்', 2))
                i += 2

            else:                                                 # rule 1
                tokens.append((g, 'தனிக்குறில்', 'நேர்', 1))
                i += 1

        # ── nedil rules ───────────────────────────────────────
        elif k == 'nedil':

            if nxt and nxt[1] == 'ottru':                        # rule 4
                tokens.append((g + nxt[0], 'நெடில் ஒற்று', 'நேர்', 2))
                i += 2
            else:                                                 # rule 2
                tokens.append((g, 'தனிநெடில்', 'நேர்', 1))
                i += 1

        else:
            i += 1

    return tokens   # [(text, asai_type, ner_nirai, count), ...]


# ──────────────────────────────────────────────────────────────────
# SECTION 4 ── Tokenizer API
# ──────────────────────────────────────────────────────────────────

def tokenize(text: str):
    """Tokenize a sentence; return list of token strings."""
    tokens = []
    for word in text.split():
        for tok, _, _, _ in asai_split(word):
            tokens.append(tok)
    return tokens


def tokenize_with_info(text: str):
    """Tokenize and return full asai metadata for each token."""
    result = []
    for word in text.split():
        for tok, atype, nn, cnt in asai_split(word):
            result.append({
                'token': tok,
                'asai_type': atype,
                'ner_nirai': nn,
                'letter_count': cnt
            })
    return result


def build_vocab(lines):
    """
    Build vocabulary from a list of sentences.
    Token IDs assigned by descending frequency (most common = 0).
    Returns (vocab dict, frequency Counter).
    """
    freq = Counter()
    for line in lines:
        freq.update(tokenize(line))
    vocab = {tok: idx for idx, (tok, _) in enumerate(freq.most_common())}
    return vocab, freq


def encode(text: str, vocab: dict):
    """Convert text to a list of integer token IDs."""
    return [vocab.get(tok, -1) for tok in tokenize(text)]


# ──────────────────────────────────────────────────────────────────
# SECTION 5 ── Pretty Printers
# ──────────────────────────────────────────────────────────────────

SEP  = '─' * 76
WIDE = '═' * 76

def print_vocab_table(vocab, freq, top_n=40):
    print(f'\n  VOCABULARY  (top {top_n} tokens, sorted by frequency)')
    print(f'  {SEP}')
    print(f'  {"Token":<22}  {"ID":>5}  {"Freq":>6}  {"Asai Type":<24}  {"நேர்/நிரை"}')
    print(f'  {SEP}')
    for tok, idx in list(vocab.items())[:top_n]:
        # get asai info for display (single-word tokens only)
        parts = asai_split(tok)
        if parts:
            _, atype, nn, _ = parts[0]
        else:
            atype, nn = '—', '—'
        print(f'  {tok:<22}  {idx:>5}  {freq[tok]:>6}  {atype:<24}  {nn}')
    print(f'  {SEP}')


def print_tokenization(lines, vocab, show_n=10):
    print(f'\n  TOKENIZATION  (first {show_n} lines)')
    print(f'  {SEP}')
    for i, line in enumerate(lines[:show_n]):
        toks = tokenize(line)
        ids  = encode(line, vocab)
        print(f'\n  Line {i+1:>4}: {line}')
        print(f'  Tokens  : {" | ".join(toks)}')
        print(f'  Token IDs: {ids}')
        print(f'  Count    : {len(toks)} tokens')


def print_asai_detail(lines, show_n=3):
    print(f'\n  DETAILED ASAI BREAKDOWN  (first {show_n} lines)')
    print(f'  {SEP}')
    for i, line in enumerate(lines[:show_n]):
        print(f'\n  Line {i+1}: {line}')
        print(f'  {"Token":<18}  {"Asai Type":<26}  {"நேர்/நிரை":<10}  {"Count"}')
        print(f'  {"─"*66}')
        for entry in tokenize_with_info(line):
            print(f'  {entry["token"]:<18}  {entry["asai_type"]:<26}'
                  f'  {entry["ner_nirai"]:<10}  {entry["letter_count"]}')


def print_stats(lines, vocab, freq):
    token_counts = [len(tokenize(l)) for l in lines]
    total_tokens = sum(token_counts)
    total_chars  = sum(len(l.replace(' ', '')) for l in lines)

    # asai type distribution
    type_dist = Counter()
    for line in lines:
        for entry in tokenize_with_info(line):
            type_dist[entry['asai_type']] += 1

    print(f'\n  CORPUS STATISTICS')
    print(f'  {SEP}')
    print(f'  {"Metric":<40}  {"Value":>10}')
    print(f'  {SEP}')
    print(f'  {"Total lines (kurals)":<40}  {len(lines):>10}')
    print(f'  {"Vocabulary size":<40}  {len(vocab):>10}')
    print(f'  {"Total tokens":<40}  {total_tokens:>10}')
    print(f'  {"Total characters":<40}  {total_chars:>10}')
    print(f'  {"Avg tokens per line":<40}  {total_tokens/len(lines):>10.2f}')
    print(f'  {"Avg chars per token (compression)":<40}  {total_chars/total_tokens:>10.3f}')
    print(f'  {"Max tokens in a line":<40}  {max(token_counts):>10}')
    print(f'  {"Min tokens in a line":<40}  {min(token_counts):>10}')
    print(f'  {SEP}')

    print(f'\n  ASAI TYPE DISTRIBUTION')
    print(f'  {SEP}')
    print(f'  {"Asai Type":<28}  {"நேர்/நிரை":<12}  {"Count":>8}  {"Percent":>8}')
    print(f'  {SEP}')
    for atype, cnt in type_dist.most_common():
        # determine ner/nirai
        nn = 'நேர்' if atype in ('தனிக்குறில்', 'தனிநெடில்',
                                   'குறில் ஒற்று', 'நெடில் ஒற்று') else 'நிரை'
        pct = cnt / total_tokens * 100
        print(f'  {atype:<28}  {nn:<12}  {cnt:>8}  {pct:>7.2f}%')
    print(f'  {SEP}')


# ──────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────

def main():
    # ── argument check ────────────────────────────────────────
    if len(sys.argv) < 2:
        print('\nUsage: python3 rule_based_tokenizer.py <input_file.txt>')
        print('  The text file should have one Tamil sentence/kural per line.\n')
        sys.exit(1)

    input_file = sys.argv[1]
    if not os.path.exists(input_file):
        print(f'\nError: File not found → {input_file}\n')
        sys.exit(1)

    # ── load data ─────────────────────────────────────────────
    with open(input_file, encoding='utf-8') as f:
        lines = [l.strip() for l in f if l.strip()]

    print(f'\n{WIDE}')
    print('  TAMIL RULE-BASED TOKENIZER  (யாப்பு Grammar)')
    print(f'  Input file : {input_file}')
    print(f'  Lines loaded: {len(lines)}')
    print(WIDE)

    # ── train (build vocab) ───────────────────────────────────
    print('\n  Building vocabulary …')
    vocab, freq = build_vocab(lines)
    print(f'  Done. Vocabulary size = {len(vocab)} unique tokens.')

    # ── print results ─────────────────────────────────────────
    print_vocab_table(vocab, freq, top_n=40)
    print_asai_detail(lines, show_n=3)
    print_tokenization(lines, vocab, show_n=10)
    print_stats(lines, vocab, freq)

    print(f'\n{WIDE}')
    print('  HOW IT WORKS')
    print(f'  {SEP}')
    print("""
  Step 1 — Syllabify
    Each Tamil word is broken into grapheme clusters:
      • Independent vowel            → kuril or nedil
      • Consonant + vowel sign       → kuril (short signs) or nedil (long signs)
      • Consonant + pulli (்)        → ottru (pure consonant)
      • Consonant alone              → kuril (inherent 'a' sound)

  Step 2 — Apply the 8 Asai Rules (greedy, left-to-right)
    நேர் tokens (single prosodic unit):
      kuril alone              → தனிக்குறில்          (1 letter)
      nedil alone              → தனிநெடில்            (1 letter)
      kuril + ottru            → குறில் ஒற்று         (2 letters)
      nedil + ottru            → நெடில் ஒற்று         (2 letters)

    நிரை tokens (double prosodic unit):
      kuril + kuril            → குறிலிணை             (2 letters)
      kuril + nedil            → குறில் நெடில்        (2 letters)
      kuril + kuril + ottru    → குறிலிணை ஒற்று      (3 letters)
      kuril + nedil + ottru    → குறில் நெடில் ஒற்று  (3 letters)

  Step 3 — Assign Token IDs
    Every unique asai string is assigned an integer ID
    sorted by descending frequency (most common token = ID 0).
""")
    print(WIDE)


if __name__ == '__main__':
    main()
