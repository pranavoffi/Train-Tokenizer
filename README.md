# தமிழ் Tokenizer Showdown: Rule-Based Grammar vs. BPE from Scratch

Two Tamil tokenizers, built entirely from scratch with no external NLP libraries, trained and benchmarked head-to-head on all 1,330 couplets of the **Thirukkural** (திருக்குறள்) — the classical Tamil text on ethics and virtue attributed to Tiruvalluvar.

![Tamil Tokenizer Comparison Dashboard](tokenizer_comparison.png)

## 🧠 What's Here

Most tokenizer comparisons just diff byte-pair-encoding settings. This project goes one step further: it pits a **linguistically-informed tokenizer**, built on classical Tamil prosody (யாப்பிலக்கணம்) grammar rules, against a **statistically-learned BPE tokenizer** trained from raw Tamil text — both implemented from first principles using only Tamil Unicode codepoint ranges, with no `sentencepiece`, `tokenizers`, or other external tokenizer library involved.

1. **`rule_based_tokenizer.py`** — Tokenizes Tamil using the traditional நேர்/நிரை (Nēr/Nirai) **அசை (asai)** classification system from Tamil grammar, which groups letters into prosodic units the way classical Tamil poetry scans them.
2. **`bpe_tokenizer.py`** — A from-scratch Byte Pair Encoding implementation that operates on Tamil *grapheme clusters* (not raw bytes or Unicode codepoints) and learns merges purely from corpus statistics.
3. **`compare.py`** — Trains both tokenizers (BPE at multiple merge counts) on the full corpus and renders an 6-panel comparison dashboard plus a console metrics summary.

---

## 🔤 1. Rule-Based Tokenizer (`rule_based_tokenizer.py`)

Implements the classical **அசை (asai)** segmentation used in Tamil prosody:

- **Step 1 — Syllabify:** every word is broken into grapheme clusters classified as `kuril` (short vowel/short-vowel-sign syllable), `nedil` (long vowel/long-vowel-sign syllable), or `ottru` (pure consonant + pulli ்).
- **Step 2 — Apply the 8 asai rules** in a greedy left-to-right scan, covering both நேர் (single prosodic unit: lone kuril, lone nedil, kuril+ottru, nedil+ottru) and நிரை (double prosodic unit: kuril+kuril, kuril+nedil, and their ottru-extended forms).
- **Step 3 — Vocabulary:** every unique asai token is assigned an ID by descending frequency.

Run it directly:
```bash
python3 rule_based_tokenizer.py thirukural.txt
```
This prints the vocabulary table, a detailed asai breakdown for the first few lines, tokenization of the first 10 lines (tokens + token IDs), and full corpus statistics including the asai type distribution.

## ✂️ 2. BPE Tokenizer (`bpe_tokenizer.py`)

A textbook Byte Pair Encoding algorithm, implemented from scratch and trained on this corpus:

- **Step 1 — Grapheme split:** words are split into their smallest meaningful units — independent vowels, consonant+vowel-sign combinations, and consonant+pulli (ஒற்று) — rather than raw Unicode codepoints, so merges operate on linguistically valid building blocks.
- **Step 2 — Count pairs:** every adjacent pair of symbols is counted across the whole corpus.
- **Step 3 — Merge:** the most frequent pair is merged into a new token, everywhere.
- **Step 4 — Repeat** for a configurable number of merge operations.
- **Step 5 — Vocabulary:** final tokens are ranked and ID'd by frequency.

Run it directly:
```bash
python3 bpe_tokenizer.py thirukural.txt --merges 200
```

| Flag | Default | Description |
|---|---|---|
| `--merges` | 100 | Number of BPE merge operations to learn |
| `--top` | 40 | Top-N tokens shown in the vocabulary table |
| `--show` | 10 | Number of lines shown in tokenization detail |

Output includes the merge log, the learned vocabulary, a character-level-vs-BPE token reduction comparison, per-line tokenization, and corpus statistics including a token-length histogram.

## 📊 3. Head-to-Head Comparison (`compare.py`)

Trains BPE at three merge depths (300 / 1000 / 2000 merges) alongside the rule-based tokenizer, computes per-kural and corpus-wide metrics for all of them, and renders a dark-themed, six-panel dashboard (`tokenizer_comparison.png`, 1200×1500px) plus a full metrics summary printed to the console.

Run it:
```bash
python3 compare.py thirukural.txt
```
> Training BPE at multiple merge depths over the full corpus takes roughly 2 minutes on a typical laptop CPU — there's no GPU dependency here.

### Dashboard panels
| Panel | What it shows |
|---|---|
| ① Core Metrics Comparison | Vocabulary size, avg. tokens/kural, and total tokens for Rule-Based vs. BPE-300 vs. BPE-2000 |
| ② BPE Compression Curve | How BPE's compression vs. character-level tokenization improves with more merge operations, with the crossover point against the rule-based baseline marked |
| ④ Tokens per Kural — Distribution | Box plots of token counts per kural for each tokenizer |
| ⑤ Token Length Distribution | Histogram of characters-per-token for Rule-Based vs. BPE-2000 |
| ⑦ Normalised Performance Matrix | A heatmap scoring each tokenizer on vocab compactness, average tokens, compression, and chars/token |
| ⑨ Characters vs. Tokens per Kural | Scatter + trend lines showing how output token count scales with raw character-level token count |

---

## 📈 Results (full 1,330-kural corpus)

| Metric | Rule-Based | BPE-300 | BPE-2000 |
|---|---|---|---|
| Vocabulary size | 3,176 | 500 | 2,162 |
| Avg. tokens / kural | 16 | 21 | 14 |
| Total tokens (÷100) | 211 | 277 | 184 |
| Compression vs. char-level | 48.4% | — | 55% |

**BPE-2000 wins overall** — about 2.0 fewer tokens per kural than the rule-based tokenizer, at 55% compression versus the rule-based tokenizer's 48.4%. The BPE compression curve crosses the rule-based baseline at roughly 1,000 merge operations, meaning BPE only pulls ahead once it has seen enough merges to start capturing common Tamil suffixes and morphemes (e.g. க்கு, த்து, ன்று) as single tokens — at low merge counts (like BPE-300) it actually produces *more* tokens per kural than the grammar-based approach.

---

## 📁 Project Structure

```
Train-Tokenizer/
├── rule_based_tokenizer.py   # Tamil prosody (யாப்பு) grammar-based tokenizer + CLI
├── bpe_tokenizer.py          # From-scratch BPE tokenizer + CLI
├── compare.py                # Trains both, generates the comparison dashboard
├── thirukural.txt            # Corpus: all 1,330 Thirukkural couplets (one per line)
└── tokenizer_comparison.png  # Generated dashboard (output of compare.py)
```

## 📚 About the Corpus

The [Thirukkural](https://en.wikipedia.org/wiki/Tirukku%E1%B9%9Ba%E1%B7%AD) is a classic collection of 1,330 couplets on ethics, governance, and love, traditionally attributed to the Tamil poet-philosopher Tiruvalluvar. As an ancient public-domain text, it's an ideal corpus for tokenizer experiments: dense, morphologically rich classical Tamil with no copyright restrictions.

## 🧰 Requirements

- Python 3.8+
- `numpy`
- `matplotlib`
- `seaborn`

(`rule_based_tokenizer.py` and `bpe_tokenizer.py` use only the Python standard library; `numpy`, `matplotlib`, and `seaborn` are only needed for `compare.py`'s dashboard generation.)

```bash
pip install numpy matplotlib seaborn
```

## 🤝 Contributing

Ideas for extending this — subword evaluation on downstream tasks, additional tokenization strategies (e.g. morphological segmentation), or testing on a larger modern Tamil corpus — are welcome. Feel free to open an issue or PR.

## 👤 Author

**Pranav** — [@pranavoffi](https://github.com/pranavoffi)

## 📄 License

The code in this repository is provided as-is; add a `LICENSE` file (e.g. MIT) if you'd like to specify usage terms. The Thirukkural text itself is a public-domain classical work with no copyright restrictions.
