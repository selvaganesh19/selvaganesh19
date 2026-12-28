"""Draw the link buttons and project cards into assets/. Edit BUTTONS or CARDS, then run.

Setup:  pip install fonttools
Usage:  python scripts/art/cards.py
"""
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / 'assets'
F = {k: TTFont(HERE / f'fonts/{k}.ttf') for k in ('semi', 'med')}
G = {k: (f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm) for k, f in F.items()}

def width(font, s, size):
    gs, cm, u = G[font]; return sum(gs[cm[ord(c)]].width for c in s) * size / u
def text(s, x, y, size, font, fill, anchor='start', fit=None):
    if fit: size = size * fit / width(font, s, size)
    if anchor == 'middle': x -= width(font, s, size) / 2
    gs, cm, u = G[font]; k = size / u
    pen = SVGPathPen(gs, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.'))
    for c in s:
        g = gs[cm[ord(c)]]; g.draw(TransformPen(pen, (k, 0, 0, -k, x, y))); x += g.width * k
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'

THEME = dict(ink='#ffffff', muted='#b9cdf2', copper='#ff9d5c', ok='#5fe0ac', panel='#0a2a66', line='#2f66c4')
BUTTONS = ('Portfolio', 'LinkedIn', 'Hugging Face', 'Email')

def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">{body}</svg>\n'

def wire(d, c):
    return f'<path d="{d}" stroke="{c}" stroke-width="2"/>'

def head(x, y, way, c):
    d = {'r': 'l-8 -4.5v9z', 'l': 'l8 -4.5v9z', 'd': 'l-4.5 -8h9z', 'u': 'l-4.5 8h9z'}[way]
    return f'<path fill="{c}" d="M{x} {y}{d}"/>'

def button(label, t):
    return svg(150, 38, f'<path d="M0 19H10M140 19H150" stroke="{t["copper"]}" stroke-width="2"/>'
        f'<rect x="10" y="1" width="130" height="36" rx="4" fill="{t["panel"]}" stroke="{t["ink"]}" stroke-width="1.6"/>'
        + text(label, 75, 24.5, 17, 'semi', t['ink'], 'middle'))

def dot(x, y, c): return f'<circle cx="{x}" cy="{y}" r="4.5" fill="{c}"/>'
def m_loop(t):   # issue in, retry loop, PR out
    c = t['copper']
    return wire('M0 20H70', c) + wire('M50 20V8Q50 2 44 2H28Q22 2 22 8V20', c) + head(22, 20, 'd', c) + dot(0, 20, t['ink']) + head(76, 20, 'r', t['ok'])
def m_merge(t):  # two searches fused into one ranking
    c = t['copper']
    return wire('M0 4H22Q32 4 32 14Q32 20 40 20H70', c) + wire('M0 36H22Q32 36 32 26Q32 20 40 20', c) + dot(0, 4, t['ink']) + dot(0, 36, t['ink']) + head(76, 20, 'r', c)
def m_rows(t):   # many pages into one index
    c = t['copper']
    return ''.join(wire(f'M0 {y}H40', c) + dot(0, y, t['ink']) for y in (2, 14, 26, 38)) + f'<rect x="40" y="-4" width="32" height="48" rx="3" fill="{t["ink"]}"/>'
def m_trace(t):  # spans of a trace
    return ''.join(f'<rect x="{x}" y="{y}" width="{w}" height="7" rx="1.5" fill="{c}"/>' for x, y, w, c in
        ((0, 0, 76, t['ink']), (0, 12, 22, t['copper']), (22, 24, 16, t['copper']), (38, 36, 38, t['copper'])))

CARDS = {
 'issue2pr': ('Issue2PR', ('Agent that turns a GitHub issue into a', 'tested pull request, and retries on failure'), 'Python · Groq · FastAPI · GitHub Actions', m_loop),
 'document-qa': ('Local LLM Document Q&A', ('Hybrid search and reranking, with every', 'answer cited back to its source passage'), 'FastAPI · ChromaDB · BM25 · vLLM', m_merge),
 'knowledge-hub': ('Knowledge Base Hub', ('Harvests web pages from a CSV of URLs,', 'then searches them in plain language'), 'FastAPI · FAISS · SQLite · Docker', m_rows),
 'pdf-rag': ('PDF RAG with tracing', ('PDF chatbot that records latency, tokens', 'and retrieval results for every question'), 'Gradio · FAISS · RAGObserve · OpenRouter', m_trace)}
def card(k, t):
    title, desc, stack, motif = CARDS[k]
    for d in desc: assert width('med', d, 17.5) < 356, d
    assert width('semi', title, 27) < 262, title
    return svg(400, 172, f'<rect x="1" y="1" width="398" height="170" rx="6" fill="{t["panel"]}" stroke="{t["line"]}" stroke-width="1.6"/>'
        + text(title, 22, 48, 27, 'semi', t['ink']) + f'<g transform="translate(300 22)">{motif(t)}</g>'
        + text(desc[0], 22, 86, 17.5, 'med', t['muted']) + text(desc[1], 22, 109, 17.5, 'med', t['muted'])
        + text(stack, 22, 147, 16, 'med', t['copper']))

if __name__ == '__main__':
    for b in BUTTONS:
        (OUT / f'button-{b.lower().replace(" ", "")}.svg').write_text(button(b, THEME), encoding='utf-8', newline='\n')
    for k in CARDS:
        (OUT / f'project-{k}.svg').write_text(card(k, THEME), encoding='utf-8', newline='\n')
