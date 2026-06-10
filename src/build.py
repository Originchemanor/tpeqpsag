#!/usr/bin/env python3
"""Сборка компактной шпаргалки для печати из src/source.txt в index.html.

Источник состоит из двух частей:
  1) словарь терминов («Термин — определение»), идущий до темы «10. …»;
  2) пронумерованные экзаменационные темы 10–50.

Скрипт переформатирует «рваный» текст (часть тем выгружена из iCloud с
жёсткими переносами строк и маркерами «•») в плотную многоколоночную вёрстку,
оптимизированную под печать на A4 мелким шрифтом.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "source.txt"
OUT = ROOT / "index.html"

TOPIC_RE = re.compile(r"^\s*(\d{1,2})\.\s*([^\d].*)$")


def load_lines() -> list[str]:
    return SRC.read_text(encoding="utf-8").splitlines()


def split_sections(lines: list[str]) -> tuple[list[str], list[tuple[int, list[str]]]]:
    """Разделяем на словарь терминов и список тем [(номер, строки)]."""
    first_topic = None
    for i, line in enumerate(lines):
        m = TOPIC_RE.match(line)
        if m and 10 <= int(m.group(1)) <= 50:
            first_topic = i
            break
    glossary = lines[:first_topic]
    rest = lines[first_topic:]

    topics: list[tuple[int, list[str]]] = []
    cur_num: int | None = None
    cur: list[str] = []
    for line in rest:
        m = TOPIC_RE.match(line)
        if m and 10 <= int(m.group(1)) <= 50:
            if cur_num is not None:
                topics.append((cur_num, cur))
            cur_num = int(m.group(1))
            cur = [line]
        else:
            cur.append(line)
    if cur_num is not None:
        topics.append((cur_num, cur))
    return glossary, topics


# --------------------------- словарь терминов ---------------------------

TERM_RE = re.compile(r"([A-ZА-ЯЁ][\w «»()\-–/]*?)\s—\s")


def render_glossary(lines: list[str]) -> str:
    items = []
    for raw in lines:
        t = raw.strip()
        if not t:
            continue
        esc = html.escape(t)
        esc = TERM_RE.sub(lambda m: f"<b>{m.group(1)}</b> — ", esc)
        items.append(f'<div class="g">{esc}</div>')
    return "\n".join(items)


# ------------------------------- темы -----------------------------------

def reflow_format_a(num: int, lines: list[str]) -> list[str]:
    """Темы с жёсткими переносами и маркерами «•» (10, 11, 12)."""
    # Заголовок: до строки, заканчивающейся точкой, или до первого «•».
    title_parts: list[str] = []
    body_start = len(lines)
    for i, line in enumerate(lines):
        s = line.strip()
        if is_bullet(s):
            body_start = i
            break
        title_parts.append(s)
        if s.endswith("."):
            body_start = i + 1
            break
    else:
        body_start = len(lines)
    title = " ".join(p for p in title_parts if p)

    segments: list[str] = []
    cur: list[str] = []

    def flush():
        if cur:
            segments.append(" ".join(x for x in cur if x).strip())
            cur.clear()

    for line in lines[body_start:]:
        s = line.strip()
        if not s:
            flush()
            continue
        if is_bullet(s):
            flush()
            cur.append(s.lstrip("•-").strip())
        else:
            cur.append(s)
    flush()

    out = [f'<h3>{html.escape(title)}</h3>']
    for seg in segments:
        if not seg:
            continue
        out.append(render_body_line(seg, bullet=True))
    return out


SUBHEAD_MAX = 55
LABEL_RE = re.compile(r"^([A-ZА-ЯЁ][^:.]{0,40}):\s+(.+)$")
HEADER_START_RE = re.compile(r"^[A-ZА-ЯЁ«]")


def is_bullet(s: str) -> bool:
    return s.startswith("•") or s.startswith("-")


def looks_like_header(t: str) -> bool:
    """Короткая самостоятельная строка-заголовок без завершающей пунктуации."""
    if len(t) > 46:
        return False
    if t[-1] in ".:;,!?":
        return False
    return bool(HEADER_START_RE.match(t))


def render_body_line(t: str, bullet: bool = False) -> str:
    t = t.strip()
    if not t:
        return ""
    if t.endswith(":") and len(t) <= SUBHEAD_MAX:
        return f'<div class="sh">{html.escape(t)}</div>'
    if not bullet and looks_like_header(t):
        return f'<div class="sh">{html.escape(t)}</div>'
    m = LABEL_RE.match(t)
    if m:
        cls = "li" if bullet else "p"
        return (
            f'<div class="{cls}"><b>{html.escape(m.group(1))}:</b> '
            f"{html.escape(m.group(2))}</div>"
        )
    cls = "li" if bullet else "p"
    return f'<div class="{cls}">{html.escape(t)}</div>'


def render_format_b(num: int, lines: list[str]) -> list[str]:
    title = lines[0].strip()
    out = [f'<h3>{html.escape(title)}</h3>']
    for line in lines[1:]:
        s = line.strip()
        if not s:
            continue
        out.append(render_body_line(s))
    return out


def render_topic(num: int, lines: list[str]) -> str:
    is_a = any(l.strip().startswith("•") for l in lines)
    parts = reflow_format_a(num, lines) if is_a else render_format_b(num, lines)
    return f'<section class="topic">{"".join(parts)}</section>'


# ------------------------------- HTML -----------------------------------

CSS = """
:root { --fs: 6.5pt; --lh: 1.14; --cols-g: 4; --cols-t: 3; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body {
  font-family: Arial, "Helvetica Neue", Helvetica, sans-serif;
  font-size: var(--fs);
  line-height: var(--lh);
  color: #000;
  background: #f3f3f3;
  hyphens: auto;
  -webkit-hyphens: auto;
}
.page { background: #fff; padding: 8px 10px; max-width: 1100px; margin: 0 auto; }
h1 { font-size: 11pt; margin: 0 0 2px; }
h2 {
  font-size: 9pt; margin: 8px 0 3px; padding: 1px 4px;
  background: #000; color: #fff; border-radius: 2px;
}
.sub { font-size: 6pt; color: #444; margin: 0 0 6px; }
.cols-g { column-count: var(--cols-g); column-gap: 8px; }
.cols-t { column-count: var(--cols-t); column-gap: 9px; }
.g { margin: 0 0 1.5px; text-align: justify; break-inside: avoid; }
.g b { white-space: nowrap; }
.topic { break-inside: avoid-column; margin: 0 0 4px; padding: 0; }
h3 {
  font-size: 7pt; font-weight: 700; margin: 0 0 1px;
  border-top: 0.6pt solid #000; padding-top: 1px; break-after: avoid;
}
.p, .li, .sh { margin: 0; text-align: justify; }
.li { padding-left: 5px; text-indent: -4px; }
.li::before { content: "‣ "; }
.sh { font-weight: 700; margin-top: 1px; }

.toolbar {
  position: sticky; top: 0; z-index: 10; background: #222; color: #fff;
  padding: 6px 10px; font-family: Arial, sans-serif; font-size: 12px;
  display: flex; gap: 8px; align-items: center; flex-wrap: wrap;
}
.toolbar button {
  font-size: 12px; padding: 3px 8px; cursor: pointer;
  border: 1px solid #888; background: #fff; border-radius: 4px;
}
.toolbar .label { opacity: .8; margin-left: 6px; }

@media print {
  @page { size: A4; margin: 7mm; }
  body { background: #fff; }
  .toolbar { display: none; }
  .page { max-width: none; padding: 0; margin: 0; }
  h2 { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
}
"""

JS = """
function setVar(name, val){ document.documentElement.style.setProperty(name, val); }
function bump(name, delta, unit){
  const cs = getComputedStyle(document.documentElement).getPropertyValue(name);
  const cur = parseFloat(cs);
  setVar(name, (cur + delta).toFixed(2) + unit);
}
document.addEventListener('DOMContentLoaded', function(){
  document.getElementById('fs-').onclick = () => bump('--fs', -0.3, 'pt');
  document.getElementById('fs+').onclick = () => bump('--fs', 0.3, 'pt');
  document.getElementById('tc-').onclick = () => bump('--cols-t', -1, '');
  document.getElementById('tc+').onclick = () => bump('--cols-t', 1, '');
  document.getElementById('gc-').onclick = () => bump('--cols-g', -1, '');
  document.getElementById('gc+').onclick = () => bump('--cols-g', 1, '');
  document.getElementById('print').onclick = () => window.print();
});
"""


def build() -> None:
    lines = load_lines()
    glossary, topics = split_sections(lines)
    topics.sort(key=lambda x: x[0])

    g_html = render_glossary(glossary)
    t_html = "\n".join(render_topic(num, body) for num, body in topics)

    page = f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Шпаргалки по истории</title>
<style>{CSS}</style>
</head>
<body>
<div class="toolbar no-print">
  <button id="print">🖨 Печать / PDF</button>
  <span class="label">Шрифт</span>
  <button id="fs-">A−</button><button id="fs+">A+</button>
  <span class="label">Колонок (темы)</span>
  <button id="tc-">−</button><button id="tc+">+</button>
  <span class="label">Колонок (термины)</span>
  <button id="gc-">−</button><button id="gc+">+</button>
</div>
<div class="page">
  <h1>Шпаргалки по истории</h1>
  <div class="sub">Термины + темы 10–50. Мелкий шрифт для печати. Кнопки сверху — подгонка плотности; «Печать / PDF» — печать или сохранение в PDF (поля 7&nbsp;мм, A4).</div>

  <h2>Термины</h2>
  <div class="cols-g">
{g_html}
  </div>

  <h2>Темы</h2>
  <div class="cols-t">
{t_html}
  </div>
</div>
<script>{JS}</script>
</body>
</html>
"""
    OUT.write_text(page, encoding="utf-8")
    print(f"Готово: {OUT} ({len(topics)} тем, {g_html.count('class=\"g\"')} терминов-строк)")


if __name__ == "__main__":
    build()
