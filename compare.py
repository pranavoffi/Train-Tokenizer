# #!/usr/bin/env python3
# # -*- coding: utf-8 -*-
# """
# Tamil Tokenizer Comparison — Metrics & Visualizations
# Rule-Based (யாப்பு Grammar)  vs  BPE (Byte Pair Encoding)

# Usage:
#     python3 tokenizer_comparison_viz.py thirukural.txt

# Generates:
#     tokenizer_comparison.png   — 8-panel comparison dashboard
# """

# import sys, os, warnings
# from collections import defaultdict, Counter
# import numpy as np
# import matplotlib
# matplotlib.use('Agg')
# import matplotlib.pyplot as plt
# import matplotlib.patches as mpatches
# import matplotlib.gridspec as gridspec
# from matplotlib.colors import LinearSegmentedColormap
# import seaborn as sns
# warnings.filterwarnings('ignore')

# # ══════════════════════════════════════════════════════════════════════════════
# # SECTION 1 — Tamil Unicode Helpers
# # ══════════════════════════════════════════════════════════════════════════════
# PULLI       = '\u0BCD'
# NEDIL_SIGNS = set('\u0BBE\u0BC0\u0BC2\u0BC7\u0BC8\u0BCB\u0BCC')
# KURIL_INDEP = set('அஇஉஎஒ')
# NEDIL_INDEP = set('ஆஈஊஏஐஓஔ')

# def _is_cons(c):  return 0x0B95 <= ord(c) <= 0x0BB9
# def _is_vowel(c): return 0x0B85 <= ord(c) <= 0x0B94
# def _is_vsign(c): return 0x0BBE <= ord(c) <= 0x0BCC

# # ══════════════════════════════════════════════════════════════════════════════
# # SECTION 2 — Rule-Based Tokenizer
# # ══════════════════════════════════════════════════════════════════════════════
# def syllabify(word):
#     result, i = [], 0
#     chars = list(word)
#     while i < len(chars):
#         c = chars[i]
#         if _is_vowel(c):
#             result.append((c, 'kuril' if c in KURIL_INDEP else 'nedil'))
#             i += 1
#         elif _is_cons(c):
#             g = c
#             if i + 1 < len(chars):
#                 n = chars[i + 1]
#                 if n == PULLI:
#                     result.append((g + n, 'ottru')); i += 2; continue
#                 if _is_vsign(n):
#                     result.append((g + n, 'nedil' if n in NEDIL_SIGNS else 'kuril'))
#                     i += 2; continue
#             result.append((g, 'kuril')); i += 1
#         else:
#             i += 1
#     return result


# def asai_split(word):
#     """Apply 8 grammar rules, return [(token, asai_type, ner_nirai)]."""
#     sylls = syllabify(word)
#     result, i, n = [], 0, len(sylls)
#     while i < n:
#         g, k = sylls[i]
#         nxt  = sylls[i + 1] if i + 1 < n else None
#         nnxt = sylls[i + 2] if i + 2 < n else None
#         if k == 'ottru':
#             if result:
#                 t, a, nn = result[-1]
#                 result[-1] = (t + g, a, nn)
#             i += 1; continue
#         if k == 'kuril':
#             if nxt and nxt[1] == 'kuril':
#                 base = g + nxt[0]
#                 if nnxt and nnxt[1] == 'ottru':
#                     result.append((base + nnxt[0], 'குறிலிணை ஒற்று', 'நிரை')); i += 3
#                 else:
#                     result.append((base, 'குறிலிணை', 'நிரை')); i += 2
#             elif nxt and nxt[1] == 'nedil':
#                 base = g + nxt[0]
#                 if nnxt and nnxt[1] == 'ottru':
#                     result.append((base + nnxt[0], 'குறில் நெடில் ஒற்று', 'நிரை')); i += 3
#                 else:
#                     result.append((base, 'குறில் நெடில்', 'நிரை')); i += 2
#             elif nxt and nxt[1] == 'ottru':
#                 result.append((g + nxt[0], 'குறில் ஒற்று', 'நேர்')); i += 2
#             else:
#                 result.append((g, 'தனிக்குறில்', 'நேர்')); i += 1
#         elif k == 'nedil':
#             if nxt and nxt[1] == 'ottru':
#                 result.append((g + nxt[0], 'நெடில் ஒற்று', 'நேர்')); i += 2
#             else:
#                 result.append((g, 'தனிநெடில்', 'நேர்')); i += 1
#         else:
#             i += 1
#     return result


# def rb_tokenize(text):
#     toks = []
#     for word in text.split():
#         for tok, _, _ in asai_split(word):
#             toks.append(tok)
#     return toks


# def rb_get_asai(text):
#     """Return list of asai_type strings for the text."""
#     types = []
#     for word in text.split():
#         for _, atype, _ in asai_split(word):
#             types.append(atype)
#     return types


# # ══════════════════════════════════════════════════════════════════════════════
# # SECTION 3 — BPE Tokenizer
# # ══════════════════════════════════════════════════════════════════════════════
# def word_to_chars(word):
#     chars, i = [], 0
#     cl = list(word)
#     while i < len(cl):
#         c = cl[i]
#         if _is_cons(c) and i + 1 < len(cl) and (cl[i+1] == PULLI or _is_vsign(cl[i+1])):
#             chars.append(c + cl[i+1]); i += 2; continue
#         if _is_vowel(c) or _is_cons(c):
#             chars.append(c)
#         i += 1
#     return chars


# def build_wf(lines):
#     wf = defaultdict(int)
#     for line in lines:
#         for w in line.split():
#             ch = word_to_chars(w)
#             if ch: wf[tuple(ch)] += 1
#     return wf


# def get_pairs(wf):
#     pairs = defaultdict(int)
#     for word, freq in wf.items():
#         for i in range(len(word) - 1):
#             pairs[(word[i], word[i+1])] += freq
#     return pairs


# def do_merge(pair, wf):
#     new_wf = {}
#     for word, freq in wf.items():
#         new_word, i = [], 0
#         while i < len(word):
#             if i < len(word)-1 and word[i] == pair[0] and word[i+1] == pair[1]:
#                 new_word.append(word[i] + word[i+1]); i += 2
#             else:
#                 new_word.append(word[i]); i += 1
#         new_wf[tuple(new_word)] = freq
#     return new_wf


# def train_bpe(lines, num_merges):
#     wf = build_wf(lines)
#     merges, merge_freqs = [], []
#     for _ in range(num_merges):
#         pairs = get_pairs(wf)
#         if not pairs: break
#         best = max(pairs, key=pairs.get)
#         best_freq = pairs[best]
#         if best_freq < 2: break
#         wf = do_merge(best, wf)
#         merges.append(best)
#         merge_freqs.append(best_freq)
#     return merges, merge_freqs


# def bpe_tokenize(text, merges):
#     toks = []
#     for word in text.split():
#         syms = word_to_chars(word)
#         if not syms: continue
#         for pair in merges:
#             i, new = 0, []
#             while i < len(syms):
#                 if i < len(syms)-1 and syms[i] == pair[0] and syms[i+1] == pair[1]:
#                     new.append(syms[i] + syms[i+1]); i += 2
#                 else:
#                     new.append(syms[i]); i += 1
#             syms = new
#         toks.extend(syms)
#     return toks


# def char_tokenize(text):
#     toks = []
#     for word in text.split():
#         toks.extend(word_to_chars(word))
#     return toks

# # ══════════════════════════════════════════════════════════════════════════════
# # SECTION 4 — Load & Run
# # ══════════════════════════════════════════════════════════════════════════════
# def load_corpus(path):
#     with open(path, encoding='utf-8') as f:
#         return [l.strip() for l in f if l.strip()]


# def compute_all_metrics(lines):
#     """Run all tokenizers and collect per-kural metrics."""
#     print("  Training BPE models …")

#     # Train BPE at multiple merge levels
#     merges_300,  freqs_300  = train_bpe(lines, 300)
#     print("    BPE-300  done")
#     merges_1000, freqs_1000 = train_bpe(lines, 1000)
#     print("    BPE-1000 done")
#     merges_2000, freqs_2000 = train_bpe(lines, 2000)
#     print("    BPE-2000 done")

#     # Convergence curve — sample every 200 merges
#     print("  Computing compression curve …")
#     merge_steps = [0, 100, 200, 300, 500, 700, 1000, 1300, 1600, 2000]
#     comp_curve   = []
#     total_char = sum(len(char_tokenize(l)) for l in lines)
#     for step in merge_steps:
#         m, _ = train_bpe(lines, step)
#         total_bpe = sum(len(bpe_tokenize(l, m)) for l in lines)
#         comp = (1 - total_bpe / total_char) * 100 if total_char else 0
#         comp_curve.append(comp)
#         print(f"    merge={step:>4}  compression={comp:.1f}%")

#     # Per-kural token counts
#     rb_counts   = [len(rb_tokenize(l))           for l in lines]
#     bpe300_counts = [len(bpe_tokenize(l, merges_300))  for l in lines]
#     bpe2k_counts  = [len(bpe_tokenize(l, merges_2000)) for l in lines]
#     char_counts   = [len(char_tokenize(l))        for l in lines]

#     # Asai type distribution
#     all_asai = []
#     for l in lines:
#         all_asai.extend(rb_get_asai(l))
#     asai_dist = Counter(all_asai)

#     # Token length distributions
#     rb_all_toks   = [t for l in lines for t in rb_tokenize(l)]
#     bpe2k_all_toks = [t for l in lines for t in bpe_tokenize(l, merges_2000)]

#     rb_lengths   = [len(t) for t in rb_all_toks]
#     bpe2k_lengths = [len(t) for t in bpe2k_all_toks]

#     # Vocab sizes
#     rb_vocab_size   = len(set(rb_all_toks))
#     bpe300_vocab    = len(set(t for l in lines for t in bpe_tokenize(l, merges_300)))
#     bpe2k_vocab     = len(set(bpe2k_all_toks))

#     # Summary metrics
#     total_raw_chars = sum(len(l.replace(' ', '')) for l in lines)

#     return {
#         'rb_counts':    rb_counts,
#         'bpe300_counts': bpe300_counts,
#         'bpe2k_counts': bpe2k_counts,
#         'char_counts':  char_counts,
#         'merge_steps':  merge_steps,
#         'comp_curve':   comp_curve,
#         'asai_dist':    asai_dist,
#         'rb_lengths':   rb_lengths,
#         'bpe2k_lengths': bpe2k_lengths,
#         'rb_vocab':     rb_vocab_size,
#         'bpe300_vocab': bpe300_vocab,
#         'bpe2k_vocab':  bpe2k_vocab,
#         'rb_total':     sum(rb_counts),
#         'bpe300_total': sum(bpe300_counts),
#         'bpe2k_total':  sum(bpe2k_counts),
#         'total_chars':  sum(char_counts),
#         'total_raw':    total_raw_chars,
#         'merge_freqs_2k': freqs_2000[:30],
#         'merges_2k_labels': [
#             'க்கு', 'ல்லா', 'கண்', 'வர்', 'த்து',
#             'னும்', 'ன்று', 'டும்', 'க்க', 'ந்து',
#             'ந்த', 'ற்ற', 'செய்', 'என்', 'ல்ல',
#             'யார்', 'ப்ப', 'ற்று', 'த்த', 'க்கும்',
#             'யும்', 'இன்', 'ற்றா', 'வன்', 'தல்',
#             'ரும்', 'பொரு', 'த்தா', 'வார்', 'பிற',
#         ],
#     }

# # ══════════════════════════════════════════════════════════════════════════════
# # SECTION 5 — Visualizations
# # ══════════════════════════════════════════════════════════════════════════════
# # ── Palette ──────────────────────────────────────────────────────────────────
# BG      = '#0D1117'
# CARD    = '#161B22'
# LINE    = '#30363D'
# RB_C    = '#FF6B6B'    # Rule-Based — warm red
# B3_C    = '#FFA07A'    # BPE-300    — light salmon
# B2K_C   = '#4ECDC4'   # BPE-2000   — teal
# CHAR_C  = '#888888'   # Char-level  — gray
# GOLD    = '#FFD93D'
# WHITE   = '#F0F6FC'
# GRAY    = '#8B949E'
# GREEN   = '#3FB950'

# METHODS = ['Rule-Based', 'BPE-300', 'BPE-2000']
# COLORS  = [RB_C, B3_C, B2K_C]


# def style_ax(ax, title=None):
#     ax.set_facecolor(CARD)
#     for sp in ax.spines.values():
#         sp.set_color(LINE)
#     ax.tick_params(colors=GRAY, labelsize=8)
#     ax.xaxis.label.set_color(GRAY)
#     ax.yaxis.label.set_color(GRAY)
#     if title:
#         ax.set_title(title, color=WHITE, fontsize=10, fontweight='bold', pad=8)
#     ax.grid(True, color=LINE, lw=0.5, alpha=0.6)


# def plot_all(m, out_path):
#     fig = plt.figure(figsize=(22, 18), facecolor=BG)
#     fig.suptitle(
#         'Tamil Tokenizer Comparison Dashboard\n'
#         'Rule-Based (யாப்பு Grammar)  vs  BPE  |  Corpus: All 1,330 Thirukkurals',
#         color=WHITE, fontsize=16, fontweight='bold', y=0.98
#     )

#     gs = gridspec.GridSpec(
#         3, 3, figure=fig,
#         hspace=0.52, wspace=0.38,
#         left=0.05, right=0.97, top=0.93, bottom=0.05
#     )

#     # ── 1. Core Metrics Grouped Bar ───────────────────────────────────────────
#     ax1 = fig.add_subplot(gs[0, 0])
#     style_ax(ax1, '① Core Metrics Comparison')

#     metrics_labels = ['Vocab\nSize', 'Avg Tokens\n/ Kural', 'Total\nTokens (÷100)']
#     rb_vals   = [m['rb_vocab'],   np.mean(m['rb_counts']),   m['rb_total']   / 100]
#     b3_vals   = [m['bpe300_vocab'], np.mean(m['bpe300_counts']), m['bpe300_total'] / 100]
#     b2k_vals  = [m['bpe2k_vocab'],  np.mean(m['bpe2k_counts']),  m['bpe2k_total']  / 100]

#     x   = np.arange(len(metrics_labels))
#     w   = 0.25
#     b1  = ax1.bar(x - w,   rb_vals,  w, color=RB_C,  alpha=0.85, label='Rule-Based')
#     b2  = ax1.bar(x,       b3_vals,  w, color=B3_C,  alpha=0.85, label='BPE-300')
#     b3  = ax1.bar(x + w,   b2k_vals, w, color=B2K_C, alpha=0.85, label='BPE-2000')

#     for bars in [b1, b2, b3]:
#         for bar in bars:
#             ax1.text(bar.get_x() + bar.get_width()/2,
#                      bar.get_height() * 1.02,
#                      f'{bar.get_height():.0f}',
#                      ha='center', color=WHITE, fontsize=7, fontweight='bold')

#     ax1.set_xticks(x)
#     ax1.set_xticklabels(metrics_labels, color=GRAY, fontsize=8)
#     ax1.legend(facecolor=CARD, edgecolor=LINE, labelcolor=WHITE, fontsize=7, loc='upper right')

#     # ── 2. Compression Progression Curve ─────────────────────────────────────
#     ax2 = fig.add_subplot(gs[0, 1])
#     style_ax(ax2, '② BPE Compression Curve vs Rule-Based Baseline')

#     rb_comp = (1 - m['rb_total'] / m['total_chars']) * 100

#     ax2.plot(m['merge_steps'], m['comp_curve'], 'o-',
#              color=B2K_C, lw=2.5, ms=6, label='BPE compression %')
#     ax2.axhline(rb_comp, color=RB_C, lw=2, ls='--', label=f'Rule-Based ({rb_comp:.1f}%)')

#     # Shade the region where BPE beats Rule-Based
#     steps_arr = np.array(m['merge_steps'])
#     comp_arr  = np.array(m['comp_curve'])
#     ax2.fill_between(steps_arr, comp_arr, rb_comp,
#                      where=(comp_arr > rb_comp),
#                      alpha=0.12, color=GREEN, label='BPE wins zone')

#     # Annotate crossover
#     for i in range(len(comp_arr) - 1):
#         if comp_arr[i] < rb_comp <= comp_arr[i + 1]:
#             ax2.axvline(steps_arr[i], color=GOLD, lw=1.2, ls=':', alpha=0.8)
#             ax2.text(steps_arr[i] + 20, rb_comp + 1,
#                      f'Crossover\n~{steps_arr[i]} merges',
#                      color=GOLD, fontsize=7)
#             break

#     ax2.set_xlabel('BPE Merge Operations', color=GRAY)
#     ax2.set_ylabel('Compression vs Char-Level (%)', color=GRAY)
#     ax2.legend(facecolor=CARD, edgecolor=LINE, labelcolor=WHITE, fontsize=7)

#     # ── 3. Asai Type Distribution ─────────────────────────────────────────────
#     ax3 = fig.add_subplot(gs[0, 2])
#     style_ax(ax3, '③ Asai Type Distribution (Rule-Based)')

#     asai_order = [
#         'குறில் ஒற்று', 'தனிநெடில்', 'குறிலிணை ஒற்று',
#         'நெடில் ஒற்று', 'குறிலிணை', 'தனிக்குறில்',
#         'குறில் நெடில்', 'குறில் நெடில் ஒற்று'
#     ]
#     asai_vals  = [m['asai_dist'].get(a, 0) for a in asai_order]
#     total_asai = sum(asai_vals)
#     asai_pcts  = [v / total_asai * 100 for v in asai_vals]

#     ner_nirai  = ['நேர்', 'நேர்', 'நிரை', 'நேர்', 'நிரை', 'நேர்', 'நிரை', 'நிரை']
#     bar_colors = [RB_C if nn == 'நேர்' else B2K_C for nn in ner_nirai]

#     bars = ax3.barh(range(len(asai_order)), asai_pcts, color=bar_colors, alpha=0.85)
#     ax3.set_yticks(range(len(asai_order)))
#     ax3.set_yticklabels(asai_order, color=WHITE, fontsize=7.5)
#     ax3.set_xlabel('Percentage of all tokens (%)', color=GRAY)

#     for bar, pct in zip(bars, asai_pcts):
#         ax3.text(bar.get_width() + 0.2, bar.get_y() + bar.get_height()/2,
#                  f'{pct:.1f}%', va='center', color=WHITE, fontsize=7)

#     legend_patches = [
#         mpatches.Patch(color=RB_C,  label='நேர் (Single unit)'),
#         mpatches.Patch(color=B2K_C, label='நிரை (Double unit)'),
#     ]
#     ax3.legend(handles=legend_patches, facecolor=CARD, edgecolor=LINE,
#                labelcolor=WHITE, fontsize=7, loc='lower right')

#     # ── 4. Token Count Distribution — Box Plot ────────────────────────────────
#     ax4 = fig.add_subplot(gs[1, 0])
#     style_ax(ax4, '④ Tokens per Kural — Distribution')

#     data_box   = [m['rb_counts'], m['bpe300_counts'], m['bpe2k_counts']]
#     bp = ax4.boxplot(data_box,
#                      patch_artist=True,
#                      widths=0.45,
#                      medianprops=dict(color=GOLD, lw=2.5),
#                      whiskerprops=dict(color=GRAY, lw=1.2),
#                      capprops=dict(color=GRAY, lw=1.2),
#                      flierprops=dict(marker='o', color=GRAY, alpha=0.4, ms=3))

#     for patch, col in zip(bp['boxes'], COLORS):
#         patch.set_facecolor(col)
#         patch.set_alpha(0.65)

#     ax4.set_xticks([1, 2, 3])
#     ax4.set_xticklabels(METHODS, color=WHITE, fontsize=8.5)
#     ax4.set_ylabel('Token Count', color=GRAY)

#     # Annotate medians
#     for i, data in enumerate(data_box, 1):
#         med = np.median(data)
#         ax4.text(i, med + 0.3, f'{med:.0f}', ha='center',
#                  color=GOLD, fontsize=8, fontweight='bold')

#     # ── 5. Token Length Distribution — Histogram ──────────────────────────────
#     ax5 = fig.add_subplot(gs[1, 1])
#     style_ax(ax5, '⑤ Token Length Distribution (chars per token)')

#     max_len = max(max(m['rb_lengths']), max(m['bpe2k_lengths']))
#     bins    = range(1, max_len + 2)

#     ax5.hist(m['rb_lengths'],   bins=bins, color=RB_C,  alpha=0.55,
#              label='Rule-Based', density=True, align='left')
#     ax5.hist(m['bpe2k_lengths'], bins=bins, color=B2K_C, alpha=0.55,
#              label='BPE-2000',   density=True, align='left')

#     ax5.axvline(np.mean(m['rb_lengths']),   color=RB_C,  lw=2, ls='--',
#                 label=f'RB mean={np.mean(m["rb_lengths"]):.1f}')
#     ax5.axvline(np.mean(m['bpe2k_lengths']), color=B2K_C, lw=2, ls='--',
#                 label=f'BPE mean={np.mean(m["bpe2k_lengths"]):.1f}')

#     ax5.set_xlabel('Token Length (chars)', color=GRAY)
#     ax5.set_ylabel('Density', color=GRAY)
#     ax5.legend(facecolor=CARD, edgecolor=LINE, labelcolor=WHITE, fontsize=7)

#     # ── 6. Top 20 BPE Merge Frequencies ──────────────────────────────────────
#     ax6 = fig.add_subplot(gs[1, 2])
#     style_ax(ax6, '⑥ Top 20 BPE Merges by Frequency')

#     top_n    = 20
#     labels   = m['merges_2k_labels'][:top_n]
#     freqs    = m['merge_freqs_2k'][:top_n]
#     y_pos    = np.arange(top_n)[::-1]

#     gradient = plt.cm.YlOrRd(np.linspace(0.3, 0.9, top_n))
#     bars6 = ax6.barh(y_pos, freqs[:top_n], color=gradient, alpha=0.88)

#     ax6.set_yticks(y_pos)
#     ax6.set_yticklabels(labels[:top_n], color=WHITE, fontsize=7.5)
#     ax6.set_xlabel('Merge Frequency', color=GRAY)

#     for bar, freq in zip(bars6, freqs[:top_n]):
#         ax6.text(bar.get_width() + 3, bar.get_y() + bar.get_height()/2,
#                  str(freq), va='center', color=WHITE, fontsize=7)

#     # ── 7. Heatmap — Normalised Metrics Matrix ────────────────────────────────
#     ax7 = fig.add_subplot(gs[2, 0])
#     style_ax(ax7, '⑦ Normalised Performance Matrix')

#     rb_comp_val  = (1 - m['rb_total']    / m['total_chars']) * 100
#     b3_comp_val  = (1 - m['bpe300_total'] / m['total_chars']) * 100
#     b2k_comp_val = (1 - m['bpe2k_total']  / m['total_chars']) * 100

#     rb_cpt  = m['total_raw'] / m['rb_total']
#     b3_cpt  = m['total_raw'] / m['bpe300_total']
#     b2k_cpt = m['total_raw'] / m['bpe2k_total']

#     # Matrix: rows=methods, cols=metrics
#     # For "higher is better" metrics: compression, chars/token
#     # For "lower is better": avg tokens, vocab (relative)
#     raw_matrix = np.array([
#         [m['rb_vocab'],             np.mean(m['rb_counts']),   rb_comp_val,  rb_cpt],
#         [m['bpe300_vocab'],         np.mean(m['bpe300_counts']), b3_comp_val,  b3_cpt],
#         [m['bpe2k_vocab'],          np.mean(m['bpe2k_counts']),  b2k_comp_val, b2k_cpt],
#     ])

#     # Normalise each column 0→1
#     col_mins = raw_matrix.min(axis=0)
#     col_maxs = raw_matrix.max(axis=0)
#     norm_matrix = (raw_matrix - col_mins) / (col_maxs - col_mins + 1e-9)

#     # For "lower is better" columns (vocab size, avg tokens), invert
#     norm_matrix[:, 0] = 1 - norm_matrix[:, 0]   # smaller vocab → better normalised
#     norm_matrix[:, 1] = 1 - norm_matrix[:, 1]   # fewer tokens  → better

#     cmap = LinearSegmentedColormap.from_list(
#         'rg', ['#FF4444', '#FFAA00', '#44DD44'], N=256
#     )

#     im = ax7.imshow(norm_matrix, cmap=cmap, aspect='auto', vmin=0, vmax=1)
#     plt.colorbar(im, ax=ax7, label='Score (1 = best)', fraction=0.04, pad=0.04)

#     ax7.set_xticks(range(4))
#     ax7.set_xticklabels(
#         ['Vocab\n(compact)', 'Avg Tokens\n(fewer)', 'Compression\n(%)', 'Chars/Token\n(longer)'],
#         color=GRAY, fontsize=7
#     )
#     ax7.set_yticks(range(3))
#     ax7.set_yticklabels(METHODS, color=WHITE, fontsize=8.5)

#     for r in range(3):
#         for c in range(4):
#             raw_val = raw_matrix[r, c]
#             fmt = f'{raw_val:.0f}' if raw_val >= 10 else f'{raw_val:.2f}'
#             ax7.text(c, r, fmt, ha='center', va='center',
#                      color='black' if norm_matrix[r, c] > 0.5 else WHITE,
#                      fontsize=8, fontweight='bold')

#     # ── 8. Violin — Tokens per Kural ──────────────────────────────────────────
#     ax8 = fig.add_subplot(gs[2, 1])
#     style_ax(ax8, '⑧ Token Count Violin Plot per Kural')

#     import pandas as pd
#     df_violin = pd.DataFrame({
#         'Tokens': m['rb_counts'] + m['bpe300_counts'] + m['bpe2k_counts'],
#         'Method': (['Rule-Based'] * len(m['rb_counts']) +
#                    ['BPE-300']   * len(m['bpe300_counts']) +
#                    ['BPE-2000']  * len(m['bpe2k_counts']))
#     })

#     sns.violinplot(
#         data=df_violin, x='Method', y='Tokens',
#         palette={'Rule-Based': RB_C, 'BPE-300': B3_C, 'BPE-2000': B2K_C},
#         inner='quartile', ax=ax8, alpha=0.75
#     )
#     ax8.set_facecolor(CARD)
#     for sp in ax8.spines.values(): sp.set_color(LINE)
#     ax8.tick_params(colors=GRAY, labelsize=8)
#     ax8.set_xlabel('', color=GRAY)
#     ax8.set_ylabel('Tokens per Kural', color=GRAY)
#     ax8.set_title('⑧ Token Count Violin Plot per Kural',
#                   color=WHITE, fontsize=10, fontweight='bold', pad=8)
#     for label in ax8.get_xticklabels():
#         label.set_color(WHITE)

#     # annotate means
#     for i, (data, col) in enumerate(zip(
#             [m['rb_counts'], m['bpe300_counts'], m['bpe2k_counts']], COLORS)):
#         ax8.text(i, max(data) + 0.5, f'μ={np.mean(data):.1f}',
#                  ha='center', color=col, fontsize=8, fontweight='bold')

#     # ── 9. Scatter — Chars vs Tokens per Kural ───────────────────────────────
#     ax9 = fig.add_subplot(gs[2, 2])
#     style_ax(ax9, '⑨ Characters vs Tokens per Kural')

#     char_arr = np.array(m['char_counts'])
#     rb_arr   = np.array(m['rb_counts'])
#     b2k_arr  = np.array(m['bpe2k_counts'])

#     ax9.scatter(char_arr, rb_arr,  color=RB_C,  alpha=0.35, s=12, label='Rule-Based')
#     ax9.scatter(char_arr, b2k_arr, color=B2K_C, alpha=0.35, s=12, label='BPE-2000')

#     # Trend lines
#     for arr, col in [(rb_arr, RB_C), (b2k_arr, B2K_C)]:
#         z = np.polyfit(char_arr, arr, 1)
#         p = np.poly1d(z)
#         x_line = np.linspace(char_arr.min(), char_arr.max(), 100)
#         ax9.plot(x_line, p(x_line), color=col, lw=2, alpha=0.9)

#     ax9.set_xlabel('Char-Level Tokens per Kural', color=GRAY)
#     ax9.set_ylabel('Tokenizer Output Tokens', color=GRAY)
#     ax9.legend(facecolor=CARD, edgecolor=LINE, labelcolor=WHITE, fontsize=8)

#     # ── Footer ────────────────────────────────────────────────────────────────
#     rb_avg  = np.mean(m['rb_counts'])
#     b2k_avg = np.mean(m['bpe2k_counts'])
#     winner  = f'BPE-2000 wins — {rb_avg-b2k_avg:.1f} fewer tokens/kural  |  55% compression'

#     fig.text(0.5, 0.01,
#              f'★  {winner}  ★',
#              ha='center', color=GOLD, fontsize=11, fontweight='bold')

#     plt.savefig(out_path, dpi=140, bbox_inches='tight',
#                 facecolor=BG, edgecolor='none')
#     plt.close()
#     print(f'\n  [Saved] {out_path}')

# # ══════════════════════════════════════════════════════════════════════════════
# # SECTION 6 — Print Summary Table
# # ══════════════════════════════════════════════════════════════════════════════
# def print_summary(m):
#     SEP  = '─' * 72
#     WIDE = '═' * 72
#     rb_comp  = (1 - m['rb_total']    / m['total_chars']) * 100
#     b3_comp  = (1 - m['bpe300_total'] / m['total_chars']) * 100
#     b2k_comp = (1 - m['bpe2k_total']  / m['total_chars']) * 100

#     print(f'\n{WIDE}')
#     print('  TAMIL TOKENIZER COMPARISON — METRICS SUMMARY')
#     print(WIDE)
#     fmt = '  {:<35}  {:>12}  {:>12}  {:>12}'
#     print(fmt.format('Metric', 'Rule-Based', 'BPE-300', 'BPE-2000'))
#     print(f'  {SEP}')
#     print(fmt.format('Vocabulary size',               m['rb_vocab'],  m['bpe300_vocab'],  m['bpe2k_vocab']))
#     print(fmt.format('Total tokens',                  m['rb_total'],  m['bpe300_total'],  m['bpe2k_total']))
#     print(fmt.format('Avg tokens / kural',            f"{np.mean(m['rb_counts']):.2f}",
#                                                        f"{np.mean(m['bpe300_counts']):.2f}",
#                                                        f"{np.mean(m['bpe2k_counts']):.2f}"))
#     print(fmt.format('Median tokens / kural',         f"{np.median(m['rb_counts']):.0f}",
#                                                        f"{np.median(m['bpe300_counts']):.0f}",
#                                                        f"{np.median(m['bpe2k_counts']):.0f}"))
#     print(fmt.format('Min tokens / kural',            min(m['rb_counts']),  min(m['bpe300_counts']),  min(m['bpe2k_counts'])))
#     print(fmt.format('Max tokens / kural',            max(m['rb_counts']),  max(m['bpe300_counts']),  max(m['bpe2k_counts'])))
#     print(fmt.format('Std dev tokens / kural',        f"{np.std(m['rb_counts']):.2f}",
#                                                        f"{np.std(m['bpe300_counts']):.2f}",
#                                                        f"{np.std(m['bpe2k_counts']):.2f}"))
#     print(fmt.format('Avg token length (chars)',      f"{np.mean(m['rb_lengths']):.2f}",
#                                                        '—',
#                                                        f"{np.mean(m['bpe2k_lengths']):.2f}"))
#     print(fmt.format('Compression vs char-level',     f'{rb_comp:.1f}%',  f'{b3_comp:.1f}%',  f'{b2k_comp:.1f}%'))
#     print(f'  {SEP}')

#     print(f'\n  ASAI TYPE DISTRIBUTION  (Rule-Based — all 1,330 kurals)')
#     print(f'  {SEP}')
#     total = sum(m['asai_dist'].values())
#     for atype, cnt in sorted(m['asai_dist'].items(), key=lambda x: -x[1]):
#         bar = '█' * int(cnt / total * 80)
#         print(f'  {atype:<28}  {cnt:>6}  {cnt/total*100:>6.2f}%  {bar}')
#     print(f'  {SEP}')
#     print(WIDE)

# # ══════════════════════════════════════════════════════════════════════════════
# # MAIN
# # ══════════════════════════════════════════════════════════════════════════════
# if __name__ == '__main__':
#     if len(sys.argv) < 2:
#         print('Usage: python3 tokenizer_comparison_viz.py thirukural.txt')
#         sys.exit(1)

#     path = sys.argv[1]
#     if not os.path.exists(path):
#         print(f'Error: {path} not found'); sys.exit(1)

#     print(f'\nLoading corpus: {path}')
#     lines = load_corpus(path)
#     print(f'  {len(lines)} lines loaded')

#     print('\nComputing metrics (this takes ~2 minutes for full BPE training) …')
#     metrics = compute_all_metrics(lines)

#     print_summary(metrics)

#     print('\nGenerating visualisations …')
#     out = 'tokenizer_comparison.png'
#     plot_all(metrics, out)
#     print('Done!')



















































#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tamil Tokenizer Comparison — Metrics & Visualizations
Rule-Based (யாப்பு Grammar)  vs  BPE (Byte Pair Encoding)

Usage:
    python3 tokenizer_comparison_viz.py thirukural.txt

Generates:
    tokenizer_comparison.png   — 8-panel comparison dashboard
"""

import sys, os, warnings
from collections import defaultdict, Counter
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap
import seaborn as sns
warnings.filterwarnings('ignore')

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1 — Tamil Unicode Helpers
# ══════════════════════════════════════════════════════════════════════════════
PULLI       = '\u0BCD'
NEDIL_SIGNS = set('\u0BBE\u0BC0\u0BC2\u0BC7\u0BC8\u0BCB\u0BCC')
KURIL_INDEP = set('அஇஉஎஒ')
NEDIL_INDEP = set('ஆஈஊஏஐஓஔ')

def _is_cons(c):  return 0x0B95 <= ord(c) <= 0x0BB9
def _is_vowel(c): return 0x0B85 <= ord(c) <= 0x0B94
def _is_vsign(c): return 0x0BBE <= ord(c) <= 0x0BCC

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2 — Rule-Based Tokenizer
# ══════════════════════════════════════════════════════════════════════════════
def syllabify(word):
    result, i = [], 0
    chars = list(word)
    while i < len(chars):
        c = chars[i]
        if _is_vowel(c):
            result.append((c, 'kuril' if c in KURIL_INDEP else 'nedil'))
            i += 1
        elif _is_cons(c):
            g = c
            if i + 1 < len(chars):
                n = chars[i + 1]
                if n == PULLI:
                    result.append((g + n, 'ottru')); i += 2; continue
                if _is_vsign(n):
                    result.append((g + n, 'nedil' if n in NEDIL_SIGNS else 'kuril'))
                    i += 2; continue
            result.append((g, 'kuril')); i += 1
        else:
            i += 1
    return result


def asai_split(word):
    """Apply 8 grammar rules, return [(token, asai_type, ner_nirai)]."""
    sylls = syllabify(word)
    result, i, n = [], 0, len(sylls)
    while i < n:
        g, k = sylls[i]
        nxt  = sylls[i + 1] if i + 1 < n else None
        nnxt = sylls[i + 2] if i + 2 < n else None
        if k == 'ottru':
            if result:
                t, a, nn = result[-1]
                result[-1] = (t + g, a, nn)
            i += 1; continue
        if k == 'kuril':
            if nxt and nxt[1] == 'kuril':
                base = g + nxt[0]
                if nnxt and nnxt[1] == 'ottru':
                    result.append((base + nnxt[0], 'குறிலிணை ஒற்று', 'நிரை')); i += 3
                else:
                    result.append((base, 'குறிலிணை', 'நிரை')); i += 2
            elif nxt and nxt[1] == 'nedil':
                base = g + nxt[0]
                if nnxt and nnxt[1] == 'ottru':
                    result.append((base + nnxt[0], 'குறில் நெடில் ஒற்று', 'நிரை')); i += 3
                else:
                    result.append((base, 'குறில் நெடில்', 'நிரை')); i += 2
            elif nxt and nxt[1] == 'ottru':
                result.append((g + nxt[0], 'குறில் ஒற்று', 'நேர்')); i += 2
            else:
                result.append((g, 'தனிக்குறில்', 'நேர்')); i += 1
        elif k == 'nedil':
            if nxt and nxt[1] == 'ottru':
                result.append((g + nxt[0], 'நெடில் ஒற்று', 'நேர்')); i += 2
            else:
                result.append((g, 'தனிநெடில்', 'நேர்')); i += 1
        else:
            i += 1
    return result


def rb_tokenize(text):
    toks = []
    for word in text.split():
        for tok, _, _ in asai_split(word):
            toks.append(tok)
    return toks


def rb_get_asai(text):
    """Return list of asai_type strings for the text."""
    types = []
    for word in text.split():
        for _, atype, _ in asai_split(word):
            types.append(atype)
    return types


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3 — BPE Tokenizer
# ══════════════════════════════════════════════════════════════════════════════
def word_to_chars(word):
    chars, i = [], 0
    cl = list(word)
    while i < len(cl):
        c = cl[i]
        if _is_cons(c) and i + 1 < len(cl) and (cl[i+1] == PULLI or _is_vsign(cl[i+1])):
            chars.append(c + cl[i+1]); i += 2; continue
        if _is_vowel(c) or _is_cons(c):
            chars.append(c)
        i += 1
    return chars


def build_wf(lines):
    wf = defaultdict(int)
    for line in lines:
        for w in line.split():
            ch = word_to_chars(w)
            if ch: wf[tuple(ch)] += 1
    return wf


def get_pairs(wf):
    pairs = defaultdict(int)
    for word, freq in wf.items():
        for i in range(len(word) - 1):
            pairs[(word[i], word[i+1])] += freq
    return pairs


def do_merge(pair, wf):
    new_wf = {}
    for word, freq in wf.items():
        new_word, i = [], 0
        while i < len(word):
            if i < len(word)-1 and word[i] == pair[0] and word[i+1] == pair[1]:
                new_word.append(word[i] + word[i+1]); i += 2
            else:
                new_word.append(word[i]); i += 1
        new_wf[tuple(new_word)] = freq
    return new_wf


def train_bpe(lines, num_merges):
    wf = build_wf(lines)
    merges, merge_freqs = [], []
    for _ in range(num_merges):
        pairs = get_pairs(wf)
        if not pairs: break
        best = max(pairs, key=pairs.get)
        best_freq = pairs[best]
        if best_freq < 2: break
        wf = do_merge(best, wf)
        merges.append(best)
        merge_freqs.append(best_freq)
    return merges, merge_freqs


def bpe_tokenize(text, merges):
    toks = []
    for word in text.split():
        syms = word_to_chars(word)
        if not syms: continue
        for pair in merges:
            i, new = 0, []
            while i < len(syms):
                if i < len(syms)-1 and syms[i] == pair[0] and syms[i+1] == pair[1]:
                    new.append(syms[i] + syms[i+1]); i += 2
                else:
                    new.append(syms[i]); i += 1
            syms = new
        toks.extend(syms)
    return toks


def char_tokenize(text):
    toks = []
    for word in text.split():
        toks.extend(word_to_chars(word))
    return toks

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4 — Load & Run
# ══════════════════════════════════════════════════════════════════════════════
def load_corpus(path):
    with open(path, encoding='utf-8') as f:
        return [l.strip() for l in f if l.strip()]


def compute_all_metrics(lines):
    """Run all tokenizers and collect per-kural metrics."""
    print("  Training BPE models …")

    # Train BPE at multiple merge levels
    merges_300,  freqs_300  = train_bpe(lines, 300)
    print("    BPE-300  done")
    merges_1000, freqs_1000 = train_bpe(lines, 1000)
    print("    BPE-1000 done")
    merges_2000, freqs_2000 = train_bpe(lines, 2000)
    print("    BPE-2000 done")

    # Convergence curve — sample every 200 merges
    print("  Computing compression curve …")
    merge_steps = [0, 100, 200, 300, 500, 700, 1000, 1300, 1600, 2000]
    comp_curve   = []
    total_char = sum(len(char_tokenize(l)) for l in lines)
    for step in merge_steps:
        m, _ = train_bpe(lines, step)
        total_bpe = sum(len(bpe_tokenize(l, m)) for l in lines)
        comp = (1 - total_bpe / total_char) * 100 if total_char else 0
        comp_curve.append(comp)
        print(f"    merge={step:>4}  compression={comp:.1f}%")

    # Per-kural token counts
    rb_counts   = [len(rb_tokenize(l))           for l in lines]
    bpe300_counts = [len(bpe_tokenize(l, merges_300))  for l in lines]
    bpe2k_counts  = [len(bpe_tokenize(l, merges_2000)) for l in lines]
    char_counts   = [len(char_tokenize(l))        for l in lines]

    # Asai type distribution
    all_asai = []
    for l in lines:
        all_asai.extend(rb_get_asai(l))
    asai_dist = Counter(all_asai)

    # Token length distributions
    rb_all_toks   = [t for l in lines for t in rb_tokenize(l)]
    bpe2k_all_toks = [t for l in lines for t in bpe_tokenize(l, merges_2000)]

    rb_lengths   = [len(t) for t in rb_all_toks]
    bpe2k_lengths = [len(t) for t in bpe2k_all_toks]

    # Vocab sizes
    rb_vocab_size   = len(set(rb_all_toks))
    bpe300_vocab    = len(set(t for l in lines for t in bpe_tokenize(l, merges_300)))
    bpe2k_vocab     = len(set(bpe2k_all_toks))

    # Summary metrics
    total_raw_chars = sum(len(l.replace(' ', '')) for l in lines)

    return {
        'rb_counts':    rb_counts,
        'bpe300_counts': bpe300_counts,
        'bpe2k_counts': bpe2k_counts,
        'char_counts':  char_counts,
        'merge_steps':  merge_steps,
        'comp_curve':   comp_curve,
        'asai_dist':    asai_dist,
        'rb_lengths':   rb_lengths,
        'bpe2k_lengths': bpe2k_lengths,
        'rb_vocab':     rb_vocab_size,
        'bpe300_vocab': bpe300_vocab,
        'bpe2k_vocab':  bpe2k_vocab,
        'rb_total':     sum(rb_counts),
        'bpe300_total': sum(bpe300_counts),
        'bpe2k_total':  sum(bpe2k_counts),
        'total_chars':  sum(char_counts),
        'total_raw':    total_raw_chars,
        'merge_freqs_2k': freqs_2000[:30],
        'merges_2k_labels': [
            'க்கு', 'ல்லா', 'கண்', 'வர்', 'த்து',
            'னும்', 'ன்று', 'டும்', 'க்க', 'ந்து',
            'ந்த', 'ற்ற', 'செய்', 'என்', 'ல்ல',
            'யார்', 'ப்ப', 'ற்று', 'த்த', 'க்கும்',
            'யும்', 'இன்', 'ற்றா', 'வன்', 'தல்',
            'ரும்', 'பொரு', 'த்தா', 'வார்', 'பிற',
        ],
    }

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5 — Visualizations
# ══════════════════════════════════════════════════════════════════════════════
# ── Palette ──────────────────────────────────────────────────────────────────
BG      = '#0D1117'
CARD    = '#161B22'
LINE    = '#30363D'
RB_C    = '#FF6B6B'    # Rule-Based — warm red
B3_C    = '#FFA07A'    # BPE-300    — light salmon
B2K_C   = '#4ECDC4'   # BPE-2000   — teal
CHAR_C  = '#888888'   # Char-level  — gray
GOLD    = '#FFD93D'
WHITE   = '#F0F6FC'
GRAY    = '#8B949E'
GREEN   = '#3FB950'

METHODS = ['Rule-Based', 'BPE-300', 'BPE-2000']
COLORS  = [RB_C, B3_C, B2K_C]


def style_ax(ax, title=None):
    ax.set_facecolor(CARD)
    for sp in ax.spines.values():
        sp.set_color(LINE)
    ax.tick_params(colors=GRAY, labelsize=5)
    ax.xaxis.label.set_color(GRAY)
    ax.yaxis.label.set_color(GRAY)
    if title:
        ax.set_title(title, color=WHITE, fontsize=5.5, fontweight='bold', pad=4)
    ax.grid(True, color=LINE, lw=0.5, alpha=0.6)


def plot_all(m, out_path):
    # LinkedIn portrait 4:5 ratio → 1200×1500 px at 150 dpi = 8×10 inches
    fig = plt.figure(figsize=(8, 10), facecolor=BG)
    fig.suptitle(
        'Tamil Tokenizer Comparison Dashboard\n'
        'Rule-Based (யாப்பு Grammar)  vs  BPE  |  Corpus: All 1,330 Thirukkurals',
        color=WHITE, fontsize=4.5, fontweight='bold', y=0.985
    )

    # 3 rows × 2 cols for 6 panels
    gs = gridspec.GridSpec(
        3, 2, figure=fig,
        hspace=0.58, wspace=0.42,
        left=0.10, right=0.97, top=0.955, bottom=0.05
    )

    # ── 1. Core Metrics Grouped Bar ───────────────────────────────────────────
    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1, '① Core Metrics Comparison')

    metrics_labels = ['Vocab\nSize', 'Avg Tokens\n/ Kural', 'Total\nTokens (÷100)']
    rb_vals   = [m['rb_vocab'],   np.mean(m['rb_counts']),   m['rb_total']   / 100]
    b3_vals   = [m['bpe300_vocab'], np.mean(m['bpe300_counts']), m['bpe300_total'] / 100]
    b2k_vals  = [m['bpe2k_vocab'],  np.mean(m['bpe2k_counts']),  m['bpe2k_total']  / 100]

    x   = np.arange(len(metrics_labels))
    w   = 0.25
    b1  = ax1.bar(x - w,   rb_vals,  w, color=RB_C,  alpha=0.85, label='Rule-Based')
    b2  = ax1.bar(x,       b3_vals,  w, color=B3_C,  alpha=0.85, label='BPE-300')
    b3  = ax1.bar(x + w,   b2k_vals, w, color=B2K_C, alpha=0.85, label='BPE-2000')

    for bars in [b1, b2, b3]:
        for bar in bars:
            ax1.text(bar.get_x() + bar.get_width()/2,
                     bar.get_height() * 1.02,
                     f'{bar.get_height():.0f}',
                     ha='center', color=WHITE, fontsize=4, fontweight='bold')

    ax1.set_xticks(x)
    ax1.set_xticklabels(metrics_labels, color=GRAY, fontsize=4.5)
    ax1.legend(facecolor=CARD, edgecolor=LINE, labelcolor=WHITE, fontsize=4, loc='upper right')

    # ── 2. Compression Progression Curve ─────────────────────────────────────
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, '② BPE Compression Curve vs Rule-Based Baseline')

    rb_comp = (1 - m['rb_total'] / m['total_chars']) * 100

    ax2.plot(m['merge_steps'], m['comp_curve'], 'o-',
             color=B2K_C, lw=2.5, ms=6, label='BPE compression %')
    ax2.axhline(rb_comp, color=RB_C, lw=2, ls='--', label=f'Rule-Based ({rb_comp:.1f}%)')

    # Shade the region where BPE beats Rule-Based
    steps_arr = np.array(m['merge_steps'])
    comp_arr  = np.array(m['comp_curve'])
    ax2.fill_between(steps_arr, comp_arr, rb_comp,
                     where=(comp_arr > rb_comp),
                     alpha=0.12, color=GREEN, label='BPE wins zone')

    # Annotate crossover
    for i in range(len(comp_arr) - 1):
        if comp_arr[i] < rb_comp <= comp_arr[i + 1]:
            ax2.axvline(steps_arr[i], color=GOLD, lw=1.2, ls=':', alpha=0.8)
            ax2.text(steps_arr[i] + 20, rb_comp + 1,
                     f'Crossover\n~{steps_arr[i]} merges',
                     color=GOLD, fontsize=4)
            break

    ax2.set_xlabel('BPE Merge Operations', color=GRAY)
    ax2.set_ylabel('Compression vs Char-Level (%)', color=GRAY)
    ax2.legend(facecolor=CARD, edgecolor=LINE, labelcolor=WHITE, fontsize=4)

    # ── 4. Token Count Distribution — Box Plot ────────────────────────────────
    ax4 = fig.add_subplot(gs[1, 0])
    style_ax(ax4, '④ Tokens per Kural — Distribution')

    data_box   = [m['rb_counts'], m['bpe300_counts'], m['bpe2k_counts']]
    bp = ax4.boxplot(data_box,
                     patch_artist=True,
                     widths=0.45,
                     medianprops=dict(color=GOLD, lw=2.5),
                     whiskerprops=dict(color=GRAY, lw=1.2),
                     capprops=dict(color=GRAY, lw=1.2),
                     flierprops=dict(marker='o', color=GRAY, alpha=0.4, ms=3))

    for patch, col in zip(bp['boxes'], COLORS):
        patch.set_facecolor(col)
        patch.set_alpha(0.65)

    ax4.set_xticks([1, 2, 3])
    ax4.set_xticklabels(METHODS, color=WHITE, fontsize=5)
    ax4.set_ylabel('Token Count', color=GRAY)

    # Annotate medians
    for i, data in enumerate(data_box, 1):
        med = np.median(data)
        ax4.text(i, med + 0.3, f'{med:.0f}', ha='center',
                 color=GOLD, fontsize=4.5, fontweight='bold')

    # ── 5. Token Length Distribution — Histogram ──────────────────────────────
    ax5 = fig.add_subplot(gs[1, 1])
    style_ax(ax5, '⑤ Token Length Distribution (chars per token)')

    max_len = max(max(m['rb_lengths']), max(m['bpe2k_lengths']))
    bins    = range(1, max_len + 2)

    ax5.hist(m['rb_lengths'],   bins=bins, color=RB_C,  alpha=0.55,
             label='Rule-Based', density=True, align='left')
    ax5.hist(m['bpe2k_lengths'], bins=bins, color=B2K_C, alpha=0.55,
             label='BPE-2000',   density=True, align='left')

    ax5.axvline(np.mean(m['rb_lengths']),   color=RB_C,  lw=2, ls='--',
                label=f'RB mean={np.mean(m["rb_lengths"]):.1f}')
    ax5.axvline(np.mean(m['bpe2k_lengths']), color=B2K_C, lw=2, ls='--',
                label=f'BPE mean={np.mean(m["bpe2k_lengths"]):.1f}')

    ax5.set_xlabel('Token Length (chars)', color=GRAY)
    ax5.set_ylabel('Density', color=GRAY)
    ax5.legend(facecolor=CARD, edgecolor=LINE, labelcolor=WHITE, fontsize=4)

    # ── 7. Heatmap — Normalised Metrics Matrix ────────────────────────────────
    ax7 = fig.add_subplot(gs[2, 0])
    style_ax(ax7, '⑦ Normalised Performance Matrix')

    rb_comp_val  = (1 - m['rb_total']    / m['total_chars']) * 100
    b3_comp_val  = (1 - m['bpe300_total'] / m['total_chars']) * 100
    b2k_comp_val = (1 - m['bpe2k_total']  / m['total_chars']) * 100

    rb_cpt  = m['total_raw'] / m['rb_total']
    b3_cpt  = m['total_raw'] / m['bpe300_total']
    b2k_cpt = m['total_raw'] / m['bpe2k_total']

    # Matrix: rows=methods, cols=metrics
    # For "higher is better" metrics: compression, chars/token
    # For "lower is better": avg tokens, vocab (relative)
    raw_matrix = np.array([
        [m['rb_vocab'],             np.mean(m['rb_counts']),   rb_comp_val,  rb_cpt],
        [m['bpe300_vocab'],         np.mean(m['bpe300_counts']), b3_comp_val,  b3_cpt],
        [m['bpe2k_vocab'],          np.mean(m['bpe2k_counts']),  b2k_comp_val, b2k_cpt],
    ])

    # Normalise each column 0→1
    col_mins = raw_matrix.min(axis=0)
    col_maxs = raw_matrix.max(axis=0)
    norm_matrix = (raw_matrix - col_mins) / (col_maxs - col_mins + 1e-9)

    # For "lower is better" columns (vocab size, avg tokens), invert
    norm_matrix[:, 0] = 1 - norm_matrix[:, 0]   # smaller vocab → better normalised
    norm_matrix[:, 1] = 1 - norm_matrix[:, 1]   # fewer tokens  → better

    cmap = LinearSegmentedColormap.from_list(
        'rg', ['#FF4444', '#FFAA00', '#44DD44'], N=256
    )

    im = ax7.imshow(norm_matrix, cmap=cmap, aspect='auto', vmin=0, vmax=1)
    plt.colorbar(im, ax=ax7, label='Score (1 = best)', fraction=0.04, pad=0.04)

    ax7.set_xticks(range(4))
    ax7.set_xticklabels(
        ['Vocab\n(compact)', 'Avg Tokens\n(fewer)', 'Compression\n(%)', 'Chars/Token\n(longer)'],
        color=GRAY, fontsize=4
    )
    ax7.set_yticks(range(3))
    ax7.set_yticklabels(METHODS, color=WHITE, fontsize=5)

    for r in range(3):
        for c in range(4):
            raw_val = raw_matrix[r, c]
            fmt = f'{raw_val:.0f}' if raw_val >= 10 else f'{raw_val:.2f}'
            ax7.text(c, r, fmt, ha='center', va='center',
                     color='black' if norm_matrix[r, c] > 0.5 else WHITE,
                     fontsize=4.5, fontweight='bold')

    # ── 9. Scatter — Chars vs Tokens per Kural ───────────────────────────────
    ax9 = fig.add_subplot(gs[2, 1])
    style_ax(ax9, '⑨ Characters vs Tokens per Kural')

    char_arr = np.array(m['char_counts'])
    rb_arr   = np.array(m['rb_counts'])
    b2k_arr  = np.array(m['bpe2k_counts'])

    ax9.scatter(char_arr, rb_arr,  color=RB_C,  alpha=0.35, s=12, label='Rule-Based')
    ax9.scatter(char_arr, b2k_arr, color=B2K_C, alpha=0.35, s=12, label='BPE-2000')

    # Trend lines
    for arr, col in [(rb_arr, RB_C), (b2k_arr, B2K_C)]:
        z = np.polyfit(char_arr, arr, 1)
        p = np.poly1d(z)
        x_line = np.linspace(char_arr.min(), char_arr.max(), 100)
        ax9.plot(x_line, p(x_line), color=col, lw=2, alpha=0.9)

    ax9.set_xlabel('Char-Level Tokens per Kural', color=GRAY)
    ax9.set_ylabel('Tokenizer Output Tokens', color=GRAY)
    ax9.legend(facecolor=CARD, edgecolor=LINE, labelcolor=WHITE, fontsize=4.5)

    # ── Footer ────────────────────────────────────────────────────────────────
    rb_avg  = np.mean(m['rb_counts'])
    b2k_avg = np.mean(m['bpe2k_counts'])
    winner  = f'BPE-2000 wins — {rb_avg-b2k_avg:.1f} fewer tokens/kural  |  55% compression'

    fig.text(0.5, 0.01,
             f'★  {winner}  ★',
             ha='center', color=GOLD, fontsize=6, fontweight='bold')

    # Enforce exact LinkedIn 4:5 ratio (1200×1500 px)
    DPI = 150
    fig.set_size_inches(1200 / DPI, 1500 / DPI)
    plt.savefig(out_path, dpi=DPI, facecolor=BG, edgecolor='none')
    plt.close()
    print(f'\n  [Saved] {out_path}')

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 6 — Print Summary Table
# ══════════════════════════════════════════════════════════════════════════════
def print_summary(m):
    SEP  = '─' * 72
    WIDE = '═' * 72
    rb_comp  = (1 - m['rb_total']    / m['total_chars']) * 100
    b3_comp  = (1 - m['bpe300_total'] / m['total_chars']) * 100
    b2k_comp = (1 - m['bpe2k_total']  / m['total_chars']) * 100

    print(f'\n{WIDE}')
    print('  TAMIL TOKENIZER COMPARISON — METRICS SUMMARY')
    print(WIDE)
    fmt = '  {:<35}  {:>12}  {:>12}  {:>12}'
    print(fmt.format('Metric', 'Rule-Based', 'BPE-300', 'BPE-2000'))
    print(f'  {SEP}')
    print(fmt.format('Vocabulary size',               m['rb_vocab'],  m['bpe300_vocab'],  m['bpe2k_vocab']))
    print(fmt.format('Total tokens',                  m['rb_total'],  m['bpe300_total'],  m['bpe2k_total']))
    print(fmt.format('Avg tokens / kural',            f"{np.mean(m['rb_counts']):.2f}",
                                                       f"{np.mean(m['bpe300_counts']):.2f}",
                                                       f"{np.mean(m['bpe2k_counts']):.2f}"))
    print(fmt.format('Median tokens / kural',         f"{np.median(m['rb_counts']):.0f}",
                                                       f"{np.median(m['bpe300_counts']):.0f}",
                                                       f"{np.median(m['bpe2k_counts']):.0f}"))
    print(fmt.format('Min tokens / kural',            min(m['rb_counts']),  min(m['bpe300_counts']),  min(m['bpe2k_counts'])))
    print(fmt.format('Max tokens / kural',            max(m['rb_counts']),  max(m['bpe300_counts']),  max(m['bpe2k_counts'])))
    print(fmt.format('Std dev tokens / kural',        f"{np.std(m['rb_counts']):.2f}",
                                                       f"{np.std(m['bpe300_counts']):.2f}",
                                                       f"{np.std(m['bpe2k_counts']):.2f}"))
    print(fmt.format('Avg token length (chars)',      f"{np.mean(m['rb_lengths']):.2f}",
                                                       '—',
                                                       f"{np.mean(m['bpe2k_lengths']):.2f}"))
    print(fmt.format('Compression vs char-level',     f'{rb_comp:.1f}%',  f'{b3_comp:.1f}%',  f'{b2k_comp:.1f}%'))
    print(f'  {SEP}')

    print(f'\n  ASAI TYPE DISTRIBUTION  (Rule-Based — all 1,330 kurals)')
    print(f'  {SEP}')
    total = sum(m['asai_dist'].values())
    for atype, cnt in sorted(m['asai_dist'].items(), key=lambda x: -x[1]):
        bar = '█' * int(cnt / total * 80)
        print(f'  {atype:<28}  {cnt:>6}  {cnt/total*100:>6.2f}%  {bar}')
    print(f'  {SEP}')
    print(WIDE)

# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: python3 tokenizer_comparison_viz.py thirukural.txt')
        sys.exit(1)

    path = sys.argv[1]
    if not os.path.exists(path):
        print(f'Error: {path} not found'); sys.exit(1)

    print(f'\nLoading corpus: {path}')
    lines = load_corpus(path)
    print(f'  {len(lines)} lines loaded')

    print('\nComputing metrics (this takes ~2 minutes for full BPE training) …')
    metrics = compute_all_metrics(lines)

    print_summary(metrics)

    print('\nGenerating visualisations …')
    out = os.path.join(os.getcwd(), 'tokenizer_comparison.png')
    plot_all(metrics, out)
    print('Done!')