"""Book-wide check: is each abbreviation's first PROSE use (in reading order) spelled out?

Prose excludes headings, captions, tables, figures (TikZ), math, verbatim, index/label/ref/cite
arguments and comments, following the author's rule that those never count as first use.
A first prose use counts as spelled out when it sits inside parentheses right after its
expansion, i.e. the token is immediately preceded by "(" (optionally after a space).
"""
import re, os, sys

# Usage: python -I -X utf8 tools/check_abbreviations.py [repo root]  (default: this script's parent folder)
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER = [f'chapter{i}' for i in range(1, 22)] + ['appendix_datasets', 'appendix_glossary', 'appendix_careers']

ENVS_DROP = ['tikzpicture', 'tabular', 'verbatim', 'equation', 'equation*', 'align', 'align*',
             'lstlisting', 'displaymath', 'gather', 'gather*', 'multline', 'multline*']


def strip(t):
    t = re.sub(r'(?<!\\)%.*', '', t)
    for env in ENVS_DROP:
        e = re.escape(env)
        t = re.sub(r'\\begin\{' + e + r'\}.*?\\end\{' + e + r'\}', ' ', t, flags=re.S)
    t = re.sub(r'\\begin\{(bookfigure|booktable)\}(\[[^\]]*\])*', r'\\begin{\1}', t)
    # drop the caption and label arguments of bookfigure / booktable
    out, i = [], 0
    for m in re.finditer(r'\\begin\{(bookfigure|booktable)\}', t):
        out.append(t[i:m.end()])
        j = m.end()
        for _ in range(2):
            while j < len(t) and t[j] in ' \n':
                j += 1
            if j < len(t) and t[j] == '{':
                d = 0
                while j < len(t):
                    if t[j] == '\\':
                        j += 2; continue
                    if t[j] == '{': d += 1
                    elif t[j] == '}':
                        d -= 1
                        if d == 0:
                            j += 1; break
                    j += 1
        i = j
    out.append(t[i:])
    t = ''.join(out)
    t = t.replace('\\$', ' DOLLAR ')
    t = re.sub(r'\$\$.*?\$\$', ' ', t, flags=re.S)
    t = re.sub(r'\$[^$]*\$', ' MATH ', t)
    t = re.sub(r'\\\[.*?\\\]', ' ', t, flags=re.S)
    t = re.sub(r'\\(index|label|ref|eqref|pageref|chnum|apnum|chapterkey|appendixkey|cite|parencite|textcite|frcite|weheading|url|href|includegraphics|caption|subfile|input|texttt)\*?(\[[^\]]*\])?\{[^{}]*\}', ' ', t)
    t = re.sub(r'\\(chapter|section|subsection|subsubsection|paragraph|notocsection|vignetteheading)\*?\{[^{}]*(\{[^{}]*\}[^{}]*)*\}', ' HEADING ', t)
    t = re.sub(r'\\weheading\{[^{}]*\}\{[^{}]*\}\{[^{}]*\}', ' HEADING ', t)
    return t


TOKEN = re.compile(r'(?<![A-Za-z\\])([A-Z][A-Za-z0-9&\-]*[A-Z][A-Za-z0-9&]*)(?:s|\'s)?(?![A-Za-z])')
SKIP = {'MATH', 'DOLLAR', 'HEADING', 'AAA', 'AA', 'BBB', 'BB', 'CCC', 'CC', 'II', 'III', 'IV', 'VI', 'VII',
        'VIII', 'IX', 'XI', 'XII', 'OK'}

def defined_here(s, start, end, tok):
    """Expansion-first '(ABC', or a defining pattern right at the first use."""
    before = s[max(0, start - 3):start].strip()
    after = s[end:end + 60]
    pre = s[max(0, start - 60):start]
    if before.endswith('('):
        return True
    if re.match(r'\s*\(', after):                      # ABC (expansion)
        return True
    if re.match(r'\s*(is|are|stands for|denotes)\b', after) and re.search(r'\bwhere\s*$', pre):
        return True                                    # where ABC is ...
    if re.match(r',\s*(the|a|an)\s+[A-Za-z]', after):  # ABC, the Current Expected Credit Loss ...
        return True
    if re.search(r',\s*or\s*$', pre):                  # International Financial Reporting Standards, or IFRS
        return True
    return False


first = {}
for name in ORDER:
    p = os.path.join(ROOT, 'chapters', name + '.tex')
    raw = open(p, encoding='utf-8').read()
    body = raw[raw.find('\\begin{document}'):]
    s = strip(body)
    for m in TOKEN.finditer(s):
        tok = m.group(1)
        if len(tok) > 3 and tok.endswith('s') and tok[-2].isupper():
            tok = tok[:-1]                             # plural of an abbreviation
        if tok in SKIP or len(tok) > 10 or sum(c.isupper() for c in tok) < 2:
            continue
        if not re.fullmatch(r'[A-Z0-9&\-/]+', tok):
            continue                                   # CamelCase names: NumPy, BlackRock, AlexNet
        if tok not in first:
            ctx = re.sub(r'\s+', ' ', s[max(0, m.start() - 90):m.end() + 40])
            first[tok] = (name, defined_here(s, m.start(), m.end(), tok), ctx)

bad = [(n, t, c) for t, (n, ok, c) in first.items() if not ok]
order = {n: i for i, n in enumerate(ORDER)}
bad.sort(key=lambda x: (order[x[0]], x[1]))
print(f'{len(first)} distinct abbreviations; {len(bad)} first used without a parenthesized expansion:')
for n, t, c in bad:
    print(f'{n:18s} {t:10s} ... {c}')
