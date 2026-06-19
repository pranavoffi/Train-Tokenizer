#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
═══════════════════════════════════════════════════════════════════
  TAMIL BPE TOKENIZER
  Byte Pair Encoding trained from scratch on Tamil text

  Usage:
      python3 bpe_tokenizer.py thirukural.txt
      python3 bpe_tokenizer.py thirukural.txt --merges 200

  Input : plain-text Tamil file (one kural / sentence per line)
  Output: merge log, vocabulary table, per-line tokenization,
          and summary statistics

  Optional flags:
      --merges N    number of BPE merge operations (default: 100)
      --top    N    top-N tokens shown in vocab table  (default: 40)
      --show   N    number of lines shown in detail    (default: 10)
═══════════════════════════════════════════════════════════════════
"""

import sys
import os
import argparse
from collections import defaultdict, Counter

# ──────────────────────────────────────────────────────────────────
# SECTION 1 ── Tamil Unicode Helpers
# ──────────────────────────────────────────────────────────────────

PULLI       = '\u0BCD'       # ் virama / pulli
NEDIL_SIGNS = set('\u0BBE\u0BC0\u0BC2\u0BC7\u0BC8\u0BCB\u0BCC')
#                  ா       ீ       ூ       ே       ை       ோ       ௌ

def _is_cons(c):  return 0x0B95 <= ord(c) <= 0x0BB9
def _is_vowel(c): return 0x0B85 <= ord(c) <= 0x0B94
def _is_vsign(c): return 0x0BBE <= ord(c) <= 0x0BCC


def word_to_chars(word: str):
    """
    Split a Tamil word into its smallest grapheme clusters.
    Each cluster is one of:
      • independent vowel           e.g. அ ஆ இ
      • consonant + vowel sign      e.g. க கா கி
      • consonant + pulli           e.g. க்  ல்  ர்
      • bare consonant              e.g. க  (inherent-a)

    These are the starting 'characters' that BPE will merge.
    """
    chars, i = [], 0
    cl = list(word)
    while i < len(cl):
        c = cl[i]
        if _is_cons(c) and i + 1 < len(cl):
            n = cl[i + 1]
            if n == PULLI or _is_vsign(n):
                chars.append(c + n)
                i += 2
                continue
        if _is_vowel(c) or _is_cons(c):
            chars.append(c)
        i += 1
    return chars


# ──────────────────────────────────────────────────────────────────
# SECTION 2 ── BPE Core
# ──────────────────────────────────────────────────────────────────

def build_word_freq(lines):
    """
    Build a frequency dictionary of words represented as
    tuples of grapheme-cluster 'characters'.

    Example:  "அகர" appears 3 times
              → { ('அ', 'க', 'ர'): 3 }
    """
    wf = defaultdict(int)
    for line in lines:
        for word in line.split():
            ch = word_to_chars(word)
            if ch:
                wf[tuple(ch)] += 1
    return wf


def get_pair_frequencies(wf):
    """Count every adjacent (A, B) bigram across all words."""
    pairs = defaultdict(int)
    for word, freq in wf.items():
        for i in range(len(word) - 1):
            pairs[(word[i], word[i + 1])] += freq
    return pairs


def merge_pair(pair, wf):
    """
    Replace every occurrence of (A, B) with the merged token AB
    in the word-frequency dictionary.
    """
    new_wf = {}
    for word, freq in wf.items():
        new_word, i = [], 0
        while i < len(word):
            if (i < len(word) - 1
                    and word[i] == pair[0]
                    and word[i + 1] == pair[1]):
                new_word.append(word[i] + word[i + 1])
                i += 2
            else:
                new_word.append(word[i])
                i += 1
        new_wf[tuple(new_word)] = freq
    return new_wf


def train_bpe(lines, num_merges=100):
    """
    Run BPE training.

    Algorithm:
      1. Start with character-level representation of every word.
      2. Find the most frequent adjacent pair in the corpus.
      3. Merge that pair into a single token everywhere.
      4. Repeat for `num_merges` rounds.

    Returns (merge_log, final_word_freq)
      merge_log: list of ((A, B), frequency_at_time_of_merge)
    """
    wf = build_word_freq(lines)
    merge_log = []

    print(f'\n  Starting vocabulary (unique chars): '
          f'{len({c for word in wf for c in word})}')
    print(f'  Running {num_merges} merge operations …\n')

    for step in range(1, num_merges + 1):
        pairs = get_pair_frequencies(wf)
        if not pairs:
            print(f'  No more pairs to merge. Stopped at step {step - 1}.')
            break

        best_pair = max(pairs, key=pairs.get)
        best_freq = pairs[best_pair]

        wf = merge_pair(best_pair, wf)
        merge_log.append((best_pair, best_freq))

        # progress every 10 steps
        if step % 10 == 0 or step <= 5:
            merged = ''.join(best_pair)
            a_tok, b_tok = best_pair
            print(f'  Step {step:>4}: merged  "{a_tok}" + "{b_tok}"'
                  f'  →  "{merged}"   (freq {best_freq})')

    return merge_log, wf


def build_vocab(lines, merge_log):
    """
    Apply all learned merges to every line and count token frequencies.
    Returns (vocab dict with token→ID, frequency Counter).
    Token IDs are assigned by descending frequency.
    """
    freq = Counter()
    for line in lines:
        freq.update(tokenize(line, merge_log))
    vocab = {tok: idx for idx, (tok, _) in enumerate(freq.most_common())}
    return vocab, freq


# ──────────────────────────────────────────────────────────────────
# SECTION 3 ── Tokenizer API
# ──────────────────────────────────────────────────────────────────

def tokenize_word(word: str, merge_log):
    """Apply learned BPE merges to a single word."""
    syms = word_to_chars(word)
    if not syms:
        return []
    for (a, b), _ in merge_log:
        i, new = 0, []
        while i < len(syms):
            if i < len(syms) - 1 and syms[i] == a and syms[i + 1] == b:
                new.append(a + b)
                i += 2
            else:
                new.append(syms[i])
                i += 1
        syms = new
    return syms


def tokenize(text: str, merge_log):
    """Tokenize a full sentence using learned BPE merges."""
    toks = []
    for word in text.split():
        toks.extend(tokenize_word(word, merge_log))
    return toks


def encode(text: str, vocab: dict, merge_log):
    """Convert a sentence to a list of integer token IDs. -1 = unknown."""
    return [vocab.get(tok, -1) for tok in tokenize(text, merge_log)]


# ──────────────────────────────────────────────────────────────────
# SECTION 4 ── Pretty Printers
# ──────────────────────────────────────────────────────────────────

SEP  = '─' * 76
WIDE = '═' * 76


def print_merge_log(merge_log, top_n=30):
    print(f'\n  TOP {top_n} MERGE OPERATIONS  (most impactful first by frequency)')
    print(f'  {SEP}')
    print(f'  {"Step":>6}  {"Left token":<20}  {"Right token":<20}  '
          f'{"Merged":<22}  {"Freq":>6}')
    print(f'  {SEP}')
    # sort by frequency descending for display
    sorted_log = sorted(enumerate(merge_log, 1), key=lambda x: -x[1][1])
    for step, ((a, b), freq) in sorted_log[:top_n]:
        merged = a + b
        print(f'  {step:>6}  {a:<20}  {b:<20}  {merged:<22}  {freq:>6}')
    print(f'  {SEP}')


def print_vocab_table(vocab, freq, top_n=40):
    print(f'\n  LEARNED VOCABULARY  (top {top_n} tokens by frequency)')
    print(f'  {SEP}')
    print(f'  {"Token":<26}  {"ID":>5}  {"Freq":>7}  {"Chars":>6}')
    print(f'  {SEP}')
    for tok, idx in list(vocab.items())[:top_n]:
        print(f'  {tok:<26}  {idx:>5}  {freq[tok]:>7}  {len(tok):>6}')
    print(f'  {SEP}')


def print_tokenization(lines, vocab, merge_log, show_n=10):
    print(f'\n  TOKENIZATION  (first {show_n} lines)')
    print(f'  {SEP}')
    for i, line in enumerate(lines[:show_n]):
        toks = tokenize(line, merge_log)
        ids  = encode(line, vocab, merge_log)
        print(f'\n  Line {i + 1:>4}: {line}')
        print(f'  Tokens   : {" | ".join(toks)}')
        print(f'  Token IDs: {ids}')
        print(f'  Count    : {len(toks)} tokens')


def print_char_vs_bpe(lines, merge_log, show_n=5):
    """Show how BPE reduces token count vs raw character level."""
    print(f'\n  CHARACTER-LEVEL vs BPE  (first {show_n} lines)')
    print(f'  {SEP}')
    print(f'  {"Line":>5}  {"Char tokens":>12}  {"BPE tokens":>12}  '
          f'{"Reduction":>12}')
    print(f'  {SEP}')
    for i, line in enumerate(lines[:show_n]):
        char_toks = []
        for w in line.split():
            char_toks.extend(word_to_chars(w))
        bpe_toks = tokenize(line, merge_log)
        reduction = (1 - len(bpe_toks) / len(char_toks)) * 100 if char_toks else 0
        print(f'  {i + 1:>5}  {len(char_toks):>12}  {len(bpe_toks):>12}  '
              f'{reduction:>11.1f}%')
    print(f'  {SEP}')


def print_stats(lines, vocab, freq, merge_log):
    token_counts = [len(tokenize(l, merge_log)) for l in lines]
    char_counts  = [sum(len(word_to_chars(w)) for w in l.split()) for l in lines]
    total_tokens = sum(token_counts)
    total_chars  = sum(char_counts)
    total_raw_ch = sum(len(l.replace(' ', '')) for l in lines)

    # token length distribution
    len_dist = Counter(len(tok) for tok in vocab)

    print(f'\n  CORPUS STATISTICS')
    print(f'  {SEP}')
    print(f'  {"Metric":<40}  {"Value":>12}')
    print(f'  {SEP}')
    print(f'  {"Total lines (kurals)":<40}  {len(lines):>12}')
    print(f'  {"Vocabulary size (unique BPE tokens)":<40}  {len(vocab):>12}')
    print(f'  {"Total tokens (after merges)":<40}  {total_tokens:>12}')
    print(f'  {"Total character-level tokens (before)":<40}  {total_chars:>12}')
    print(f'  {"Total raw Tamil characters":<40}  {total_raw_ch:>12}')
    print(f'  {"Avg tokens per line":<40}  {total_tokens / len(lines):>12.2f}')
    print(f'  {"Avg chars per BPE token":<40}  {total_raw_ch / total_tokens:>12.3f}')
    print(f'  {"BPE compression vs char-level":<40}  '
          f'{(1 - total_tokens / total_chars) * 100:>11.1f}%')
    print(f'  {"Max tokens in a line":<40}  {max(token_counts):>12}')
    print(f'  {"Min tokens in a line":<40}  {min(token_counts):>12}')
    print(f'  {SEP}')

    print(f'\n  TOKEN LENGTH DISTRIBUTION  (num Tamil grapheme-clusters per token)')
    print(f'  {SEP}')
    print(f'  {"Length":>8}  {"Unique tokens":>14}  {"Pct of vocab":>14}')
    print(f'  {SEP}')
    for length in sorted(len_dist):
        pct = len_dist[length] / len(vocab) * 100
        bar = '█' * int(pct / 2)
        print(f'  {length:>8}  {len_dist[length]:>14}  {pct:>13.1f}%  {bar}')
    print(f'  {SEP}')


# ──────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description='Tamil BPE Tokenizer — train from scratch on a Tamil text file.')
    parser.add_argument('input_file',
                        help='Tamil text file (one sentence per line)')
    parser.add_argument('--merges', type=int, default=100,
                        help='Number of BPE merge operations (default: 100)')
    parser.add_argument('--top',   type=int, default=40,
                        help='Top-N tokens to show in vocab table (default: 40)')
    parser.add_argument('--show',  type=int, default=10,
                        help='Number of lines to show in detail (default: 10)')
    args = parser.parse_args()

    # ── load data ─────────────────────────────────────────────
    if not os.path.exists(args.input_file):
        print(f'\nError: File not found → {args.input_file}\n')
        sys.exit(1)

    with open(args.input_file, encoding='utf-8') as f:
        lines = [l.strip() for l in f if l.strip()]

    print(f'\n{WIDE}')
    print('  TAMIL BPE TOKENIZER  (Byte Pair Encoding)')
    print(f'  Input file   : {args.input_file}')
    print(f'  Lines loaded : {len(lines)}')
    print(f'  Merge ops    : {args.merges}')
    print(WIDE)

    # ── train ─────────────────────────────────────────────────
    merge_log, _ = train_bpe(lines, num_merges=args.merges)
    print(f'\n  Training complete. {len(merge_log)} merges learned.')

    # ── build vocab ───────────────────────────────────────────
    vocab, freq = build_vocab(lines, merge_log)
    print(f'  Final vocabulary size = {len(vocab)} tokens.')

    # ── print results ─────────────────────────────────────────
    print_merge_log(merge_log, top_n=30)
    print_vocab_table(vocab, freq, top_n=args.top)
    print_char_vs_bpe(lines, merge_log, show_n=args.show)
    print_tokenization(lines, vocab, merge_log, show_n=args.show)
    print_stats(lines, vocab, freq, merge_log)

    print(f'\n{WIDE}')
    print('  HOW BPE WORKS')
    print(f'  {SEP}')
    print("""
  Step 1 — Character Split
    Every Tamil word is split into its base grapheme clusters:
      • bare consonant   க     (inherent-a sound)
      • consonant+sign   கா கி கீ கு கூ கெ கே கை கொ கோ கௌ
      • consonant+pulli  க்  ல்  ர்   (the ஒற்று / pure consonants)
      • standalone vowel அ ஆ இ ஈ உ ஊ எ ஏ ஐ ஒ ஓ ஔ

  Step 2 — Count Pairs
    Every adjacent pair (A, B) is counted across the whole corpus.

  Step 3 — Merge the Best Pair
    The most frequent pair is merged into a single new token AB.
    This merge is applied everywhere in the corpus.

  Step 4 — Repeat
    Steps 2-3 repeat for the chosen number of merge operations.
    With more data and more merges, common Tamil morphemes
    (suffixes, roots) gradually emerge as single tokens.

  Step 5 — Assign Token IDs
    Every unique token in the final corpus is ranked by frequency.
    Most common token → ID 0.  Rarest → highest ID.

  Key insight: BPE discovers patterns statistically.
  With a large corpus (all 1330 kurals or modern Tamil text),
  tokens naturally align with common Tamil morphemes and roots.
""")
    print(WIDE)


if __name__ == '__main__':
    main()
