#!/usr/bin/env python3
"""Render the dystopia news/research archive as a static GitHub Pages site.

Input:  data/items.json
Output: index.html

Only the Python standard library is used. The output is deterministic for a
given input file: it contains no build timestamp and no external assets.
"""

from __future__ import annotations

import html
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "items.json"
OUTPUT_PATH = ROOT / "index.html"

CATEGORIES = ["監視", "AI統治", "スコアリング", "デジタルID・通貨", "脳・身体", "軍事"]

CATEGORY_STYLE = {
    "監視": ("#67e8f9", "#164e63", "カメラと視線"),
    "AI統治": ("#c4b5fd", "#4c1d95", "回路と統治"),
    "スコアリング": ("#fbbf24", "#78350f", "評価と数値"),
    "デジタルID・通貨": ("#6ee7b7", "#064e3b", "身分証と通貨"),
    "脳・身体": ("#f9a8d4", "#831843", "脳と身体"),
    "軍事": ("#fca5a5", "#7f1d1d", "自律兵器"),
}

MOOD_LABEL = {
    "smirk": "にやり",
    "wry": "苦笑い",
    "worried": "心配",
    "impressed": "感心",
    "surprised": "驚き",
    "sleepy": "眠そう",
}


def esc(value: object) -> str:
    """Escape text and attribute values."""
    return html.escape("" if value is None else str(value), quote=True)


def split_sentences(text: str) -> list[str]:
    """Split Japanese prose at sentence-ending punctuation.

    Closing brackets/quotes immediately after the punctuation stay with the
    sentence they close. Decimal points are not treated as sentence ends.
    """
    sentences: list[str] = []
    start = 0
    closers = "」』）】〕〉》”’"
    for index, char in enumerate(text):
        if char not in "。！？":
            continue
        end = index + 1
        while end < len(text) and text[end] in closers:
            end += 1
        sentence = text[start:end].strip()
        if sentence:
            sentences.append(sentence)
        start = end
    tail = text[start:].strip()
    if tail:
        sentences.append(tail)
    return sentences


def split_summary(summary: str) -> tuple[str, str]:
    """Return (two-sentence lead, detailed explanation)."""
    text = summary.strip()
    if "\n" in text:
        lead, explanation = text.split("\n", 1)
        return lead.strip(), explanation.strip()

    sentences = split_sentences(text)
    if len(sentences) >= 2 and sentences[0].startswith("要約："):
        return "".join(sentences[:2]), "".join(sentences[2:])
    return text, ""


def format_date(value: str) -> str:
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError):
        return value
    return f"{parsed.year}年{parsed.month}月{parsed.day}日"


def category_visual(category: str, item_id: object) -> str:
    """Create a local, category-based symbolic SVG illustration."""
    accent, deep, motif = CATEGORY_STYLE.get(category, ("#93c5fd", "#1e3a8a", "記録"))
    seed = sum(ord(char) for char in f"{category}-{item_id}")
    circles = []
    for i in range(7):
        cx = 45 + ((seed * (i + 3)) % 510)
        cy = 35 + ((seed * (i + 5)) % 190)
        r = 3 + ((seed + i * 7) % 13)
        opacity = 0.16 + (i % 4) * 0.08
        circles.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{accent}" opacity="{opacity:.2f}"/>'
        )

    if category == "監視":
        motif_svg = """
          <circle cx="300" cy="128" r="72" fill="none" stroke="{accent}" stroke-width="5"/>
          <circle cx="300" cy="128" r="34" fill="{accent}" opacity=".9"/>
          <circle cx="300" cy="128" r="13" fill="#07111f"/>
          <path d="M92 128 Q300 8 508 128 Q300 248 92 128Z" fill="none" stroke="#e0f2fe" stroke-width="3" opacity=".72"/>
          <path d="M300 56v-28M300 228v-28M228 128h-28M400 128h-28" stroke="{accent}" stroke-width="5" stroke-linecap="round"/>
        """
    elif category == "AI統治":
        motif_svg = """
          <rect x="238" y="62" width="124" height="124" rx="18" fill="none" stroke="{accent}" stroke-width="5"/>
          <circle cx="300" cy="124" r="25" fill="{accent}"/>
          <path d="M238 92H150v48H82M362 92h88v48h68M238 158h-62v42H96M362 158h62v42h80M300 62V28M300 220v-34" fill="none" stroke="#ede9fe" stroke-width="4" stroke-linecap="round"/>
          <circle cx="82" cy="140" r="9" fill="{accent}"/><circle cx="518" cy="140" r="9" fill="{accent}"/>
          <circle cx="96" cy="200" r="9" fill="{accent}"/><circle cx="504" cy="200" r="9" fill="{accent}"/>
        """
    elif category == "スコアリング":
        motif_svg = """
          <path d="M118 210V92M218 210V62M318 210V126M418 210V44" stroke="{accent}" stroke-width="34" stroke-linecap="round"/>
          <path d="M76 210h448" stroke="#fef3c7" stroke-width="5" stroke-linecap="round"/>
          <path d="M118 92l100-30 100 64 100-82" fill="none" stroke="#fff7ed" stroke-width="5" stroke-linejoin="round"/>
          <circle cx="418" cy="44" r="12" fill="#fff7ed"/>
        """
    elif category == "デジタルID・通貨":
        motif_svg = """
          <rect x="142" y="58" width="316" height="142" rx="22" fill="none" stroke="{accent}" stroke-width="5"/>
          <circle cx="226" cy="116" r="34" fill="none" stroke="#ecfdf5" stroke-width="5"/>
          <path d="M192 176c10-25 58-25 68 0M292 98h104M292 132h76M292 166h92" stroke="#ecfdf5" stroke-width="6" stroke-linecap="round"/>
          <circle cx="468" cy="196" r="38" fill="{accent}"/>
          <text x="468" y="210" text-anchor="middle" font-size="42" font-weight="700" fill="#052e22">¥</text>
        """
    elif category == "脳・身体":
        motif_svg = """
          <path d="M300 48c-24-24-78-18-94 14-34 4-52 42-34 68-18 30 2 68 34 74 14 30 66 38 94 12 28 26 80 18 94-12 32-6 52-44 34-74 18-26 0-64-34-68-16-32-70-38-94-14Z" fill="none" stroke="{accent}" stroke-width="5"/>
          <path d="M300 54v154M244 92c28 18 18 42-8 56M356 92c-28 18-18 42 8 56M248 174c24-14 42-8 52 12M352 174c-24-14-42-8-52 12" fill="none" stroke="#fdf2f8" stroke-width="4" stroke-linecap="round"/>
          <circle cx="300" cy="132" r="13" fill="{accent}"/>
        """
    else:  # 軍事
        motif_svg = """
          <circle cx="300" cy="128" r="76" fill="none" stroke="{accent}" stroke-width="5"/>
          <circle cx="300" cy="128" r="42" fill="none" stroke="#fee2e2" stroke-width="4"/>
          <path d="M300 28v58M300 170v58M200 128h58M342 128h58" stroke="{accent}" stroke-width="6" stroke-linecap="round"/>
          <path d="M300 128l74-62M374 66l-8 34M374 66l-34 8" fill="none" stroke="#fee2e2" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="300" cy="128" r="11" fill="{accent}"/>
        """

    return f"""
      <figure class="visual" aria-label="{esc(category)}を象徴する{esc(motif)}のイラスト">
        <svg viewBox="0 0 600 256" role="img" aria-hidden="true" focusable="false">
          <defs>
            <linearGradient id="bg-{esc(item_id)}" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stop-color="{deep}"/>
              <stop offset="1" stop-color="#07111f"/>
            </linearGradient>
          </defs>
          <rect width="600" height="256" fill="url(#bg-{esc(item_id)})"/>
          {''.join(circles)}
          {motif_svg.format(accent=accent)}
        </svg>
        <figcaption>イメージ画像（イラスト）— 実際の報道写真ではありません</figcaption>
      </figure>
    """


def face_visual(mood: str) -> str:
    """Create a small local SVG face; the viewer's right side is mechanical."""
    label = MOOD_LABEL.get(mood, "感想")
    brows = {
        "smirk": ("M28 42l17 4", "M76 40l-16 7"),
        "wry": ("M28 40l17 6", "M76 46l-16-5"),
        "worried": ("M28 47l17-7", "M76 40l-16 7"),
        "impressed": ("M28 39q9-6 18 0", "M58 39q9-6 18 0"),
        "surprised": ("M28 37q9-7 18 0", "M58 37q9-7 18 0"),
        "sleepy": ("M28 45q9 5 18 0", "M58 45q9 5 18 0"),
    }.get(mood, ("M28 42q9-5 18 0", "M58 42q9-5 18 0"))
    mouths = {
        "smirk": "M38 78q17 10 31-4",
        "wry": "M39 80q13-7 27 1",
        "worried": "M39 83q13-9 27 0",
        "impressed": "M39 76q13 12 27 0",
        "surprised": "M46 76h13v13h-13z",
        "sleepy": "M42 80q10 5 21 0",
    }
    mouth = mouths.get(mood, "M39 78q13 8 27 0")
    left_eye = (
        '<path d="M29 58q8 6 16 0" fill="none" stroke="#172033" stroke-width="4" stroke-linecap="round"/>'
        if mood == "sleepy"
        else '<circle cx="37" cy="57" r="4.5" fill="#172033"/>'
    )
    mouth_svg = (
        f'<rect x="46" y="75" width="13" height="14" rx="6" fill="#7c2d12"/>'
        if mood == "surprised"
        else f'<path d="{mouth}" fill="none" stroke="#7c2d12" stroke-width="4" stroke-linecap="round"/>'
    )
    return f"""
      <span class="face" role="img" aria-label="倉田くんの{esc(label)}顔">
        <svg viewBox="0 0 104 104" aria-hidden="true" focusable="false">
          <circle cx="52" cy="52" r="47" fill="#f4c7a1"/>
          <path d="M8 48c2-31 22-45 45-45 25 0 42 15 43 42-13-18-25-25-43-25-18 0-32 8-45 28Z" fill="#26324a"/>
          <path d="M73 18h23v50H84c-8-14-12-31-11-50Z" fill="#64748b" opacity=".9"/>
          <path d="{brows[0]}M{brows[1][1:]}" fill="none" stroke="#26324a" stroke-width="4" stroke-linecap="round"/>
          {left_eye}
          <circle cx="68" cy="57" r="12" fill="#0f172a" stroke="#94a3b8" stroke-width="3"/>
          <circle cx="68" cy="57" r="6" fill="#22ff88"/>
          <circle cx="68" cy="57" r="2.4" fill="#ecfdf5"/>
          <path d="M80 57h13M68 45V31M68 82V69" stroke="#94a3b8" stroke-width="3" stroke-linecap="round"/>
          {mouth_svg}
          <path d="M18 72h12M74 88h14" stroke="#94a3b8" stroke-width="3" stroke-linecap="round"/>
        </svg>
      </span>
    """


def article_html(item: dict) -> str:
    item_id = item.get("id", "")
    category = str(item.get("category", ""))
    headline = str(item.get("headline", ""))
    source = str(item.get("sourceName", ""))
    published = str(item.get("publishedDate", ""))
    date_note = item.get("dateNote")
    url = str(item.get("url", ""))
    comment = str(item.get("comment", ""))
    mood = str(item.get("mood", "smirk"))
    lead, explanation = split_summary(str(item.get("summary", "")))
    sentences = split_sentences(explanation)

    if len(sentences) >= 5:
        visible = "".join(sentences[:3])
        hidden = "".join(sentences[3:])
        body = f"""
          <p class="body-text"><strong>{esc(lead)}</strong><br>{esc(visible)}<span class="more-text" id="more-{esc(item_id)}" hidden>{esc(hidden)}</span></p>
          <button class="read-more" type="button" aria-expanded="false" aria-controls="more-{esc(item_id)}">続きを読む</button>
        """
    else:
        body = f'<p class="body-text"><strong>{esc(lead)}</strong><br>{esc(explanation)}</p>'

    note = f'<span class="date-note">（{esc(date_note)}）</span>' if date_note else ""
    return f"""
      <article class="article" data-category="{esc(category)}" data-id="{esc(item_id)}">
        {category_visual(category, item_id)}
        <div class="article-main">
          <div class="meta">
            <span class="category">{esc(category)}</span>
            <time datetime="{esc(published)}">{esc(format_date(published))}</time>{note}
            <span class="source">{esc(source)}</span>
          </div>
          <h2>{esc(headline)}</h2>
          {body}
          <p class="original"><a href="{esc(url)}" target="_blank" rel="noopener noreferrer">元記事を読む</a></p>
          <aside class="kurata" aria-label="倉田くんのひと言">
            {face_visual(mood)}
            <div>
              <p class="kurata-label">倉田くんのひと言</p>
              <p>{esc(comment)}</p>
            </div>
          </aside>
        </div>
      </article>
    """


def load_items() -> list[dict]:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    items = data["items"] if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise ValueError("data/items.json must contain an items array")
    return items


def render() -> str:
    items = load_items()
    counts = Counter(str(item.get("category", "")) for item in items)
    latest = max((str(item.get("publishedDate", "")) for item in items), default="")
    filter_buttons = [
        f'<button type="button" class="filter is-active" data-filter="すべて" aria-pressed="true">すべて <span>{len(items)}</span></button>'
    ]
    for category in CATEGORIES:
        filter_buttons.append(
            f'<button type="button" class="filter" data-filter="{esc(category)}" aria-pressed="false">'
            f'{esc(category)} <span>{counts.get(category, 0)}</span></button>'
        )

    articles = "\n".join(article_html(item) for item in items)
    return f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="監視、AI統治、スコアリング、デジタルID・通貨、脳・身体、軍事に関する信頼できる情報元のニュースと研究をまとめた資料庫です。">
  <title>ディストピアニュース・研究まとめ</title>
  <style>
    :root {{ color-scheme: dark; --bg:#07111f; --panel:#0d1b2e; --panel2:#10243d; --text:#edf4ff; --muted:#a9bdd6; --line:#24415f; --accent:#22ff88; --link:#7dd3fc; }}
    * {{ box-sizing:border-box; }}
    html {{ scroll-behavior:smooth; }}
    body {{ margin:0; background:radial-gradient(circle at 15% -10%, #17365d 0, transparent 34rem), var(--bg); color:var(--text); font-family:system-ui,-apple-system,BlinkMacSystemFont,"Hiragino Sans","Yu Gothic UI","Noto Sans JP",sans-serif; line-height:1.75; }}
    a {{ color:var(--link); }}
    a:focus-visible, button:focus-visible {{ outline:3px solid var(--accent); outline-offset:3px; }}
    .skip {{ position:absolute; left:1rem; top:-5rem; z-index:10; background:#fff; color:#07111f; padding:.5rem 1rem; border-radius:.5rem; }}
    .skip:focus {{ top:1rem; }}
    header {{ max-width:1120px; margin:0 auto; padding:3.5rem 1.25rem 1.5rem; }}
    .eyebrow {{ color:var(--accent); font-weight:700; letter-spacing:.14em; font-size:.82rem; }}
    h1 {{ margin:.25rem 0 .75rem; font-size:clamp(2rem,6vw,4rem); line-height:1.18; letter-spacing:.02em; }}
    .lead {{ max-width:52rem; color:var(--muted); font-size:1.05rem; }}
    .stats {{ display:flex; flex-wrap:wrap; gap:.65rem; margin-top:1.25rem; color:var(--muted); }}
    .stats span {{ border:1px solid var(--line); background:rgba(16,36,61,.72); border-radius:999px; padding:.25rem .8rem; }}
    .toolbar {{ position:sticky; top:0; z-index:5; backdrop-filter:blur(14px); background:rgba(7,17,31,.88); border-block:1px solid var(--line); }}
    .toolbar-inner {{ max-width:1120px; margin:0 auto; padding:.85rem 1.25rem; display:flex; flex-wrap:wrap; gap:.55rem; align-items:center; }}
    .filter {{ appearance:none; border:1px solid var(--line); background:var(--panel); color:var(--text); border-radius:999px; padding:.48rem .9rem; font:inherit; cursor:pointer; }}
    .filter span {{ color:var(--muted); font-size:.88em; margin-left:.25rem; }}
    .filter:hover {{ border-color:#3b638c; }}
    .filter.is-active {{ background:#dcfce7; color:#052e16; border-color:#dcfce7; font-weight:700; }}
    .filter.is-active span {{ color:#166534; }}
    #result-status {{ margin-left:auto; color:var(--muted); font-size:.92rem; }}
    main {{ max-width:1120px; margin:0 auto; padding:1.5rem 1.25rem 3rem; }}
    .article {{ display:grid; grid-template-columns:minmax(240px,360px) 1fr; gap:1.5rem; background:linear-gradient(145deg,rgba(16,36,61,.96),rgba(10,24,42,.96)); border:1px solid var(--line); border-radius:1.25rem; padding:1.25rem; margin:0 0 1.25rem; box-shadow:0 18px 50px rgba(0,0,0,.22); }}
    .article[hidden] {{ display:none; }}
    .visual {{ margin:0; align-self:start; }}
    .visual svg {{ display:block; width:100%; height:auto; border-radius:.9rem; border:1px solid rgba(255,255,255,.12); }}
    figcaption {{ color:var(--muted); font-size:.78rem; margin-top:.45rem; }}
    .meta {{ display:flex; flex-wrap:wrap; gap:.45rem .8rem; align-items:center; color:var(--muted); font-size:.9rem; }}
    .category {{ color:#052e16; background:var(--accent); border-radius:999px; padding:.08rem .65rem; font-weight:800; }}
    h2 {{ margin:.65rem 0 .8rem; font-size:clamp(1.35rem,2.6vw,1.85rem); line-height:1.45; }}
    .body-text {{ margin:0; color:#dce9f8; overflow-wrap:anywhere; }}
    .body-text strong {{ color:#fff; }}
    .read-more {{ margin-top:.8rem; appearance:none; border:1px solid #3b638c; background:#132c49; color:#e0f2fe; border-radius:999px; padding:.45rem 1rem; font:inherit; font-weight:700; cursor:pointer; }}
    .read-more:hover {{ background:#1a3a5f; }}
    .original {{ margin:.9rem 0 0; font-weight:700; }}
    .kurata {{ display:flex; gap:1rem; align-items:flex-start; margin-top:1.15rem; padding:1rem; border:1px solid rgba(34,255,136,.28); border-radius:1rem; background:rgba(5,46,22,.28); }}
    .kurata p {{ margin:0; }}
    .kurata-label {{ color:var(--accent); font-weight:800; font-size:.88rem; letter-spacing:.06em; }}
    .face {{ flex:0 0 64px; width:64px; height:64px; }}
    .face svg {{ display:block; width:100%; height:100%; filter:drop-shadow(0 0 10px rgba(34,255,136,.18)); }}
    .policy {{ margin-top:2rem; border:1px solid var(--line); border-radius:1.25rem; padding:1.25rem; background:rgba(13,27,46,.9); }}
    .policy h2 {{ margin-top:0; font-size:1.35rem; }}
    .policy p {{ color:var(--muted); margin:.5rem 0; }}
    footer {{ max-width:1120px; margin:0 auto; padding:0 1.25rem 3rem; color:var(--muted); font-size:.9rem; }}
    @media (max-width:760px) {{
      header {{ padding-top:2.25rem; }}
      .article {{ grid-template-columns:1fr; padding:1rem; }}
      #result-status {{ width:100%; margin-left:0; }}
      .kurata {{ padding:.85rem; }}
      .face {{ flex-basis:54px; width:54px; height:54px; }}
    }}
    @media (prefers-reduced-motion:reduce) {{ html {{ scroll-behavior:auto; }} }}
  </style>
</head>
<body>
  <a class="skip" href="#articles">記事一覧へ移動</a>
  <header>
    <p class="eyebrow">DYSTOPIA NEWS &amp; RESEARCH ARCHIVE</p>
    <h1>ディストピアニュース・研究まとめ</h1>
    <p class="lead">監視、AIによる統治、スコアリング、デジタルID・通貨、脳・身体、軍事。管理社会につながりうるニュースと研究を、信頼できる情報元から集めて平易にまとめています。</p>
    <div class="stats" aria-label="収録状況">
      <span>収録 {len(items)}件</span>
      <span>最新記事 {esc(format_date(latest))}</span>
      <span>信頼できる情報元のみ</span>
    </div>
  </header>

  <nav class="toolbar" aria-label="カテゴリで絞り込む">
    <div class="toolbar-inner">
      {''.join(filter_buttons)}
      <span id="result-status" role="status" aria-live="polite">{len(items)}件を表示中</span>
    </div>
  </nav>

  <main>
    <section id="articles" aria-label="記事一覧">
      {articles}
    </section>

    <section class="policy" aria-labelledby="policy-title">
      <h2 id="policy-title">情報元の基準</h2>
      <p>主要メディア、査読誌、大学・公的研究機関、政府・議会などの公式発表など、信頼できる情報元で実在と内容を確認できた記事だけを収録します。</p>
      <p>SNS投稿、個人ブログ、まとめサイト、出典を確認できない情報は使いません。各記事の画像はテーマを象徴するイラストであり、実際の報道写真ではありません。</p>
    </section>
  </main>

  <footer>
    <p>各記事の詳細は、元記事リンク先でご確認ください。</p>
  </footer>

  <script>
    (() => {{
      const filters = [...document.querySelectorAll('.filter')];
      const articles = [...document.querySelectorAll('.article')];
      const status = document.getElementById('result-status');

      filters.forEach((button) => {{
        button.addEventListener('click', () => {{
          const selected = button.dataset.filter;
          let visible = 0;
          filters.forEach((item) => {{
            const active = item === button;
            item.classList.toggle('is-active', active);
            item.setAttribute('aria-pressed', String(active));
          }});
          articles.forEach((article) => {{
            const show = selected === 'すべて' || article.dataset.category === selected;
            article.hidden = !show;
            if (show) visible += 1;
          }});
          status.textContent = visible + '件を表示中';
        }});
      }});

      document.querySelectorAll('.read-more').forEach((button) => {{
        button.addEventListener('click', () => {{
          const target = document.getElementById(button.getAttribute('aria-controls'));
          if (!target) return;
          const expanded = button.getAttribute('aria-expanded') === 'true';
          target.hidden = expanded;
          button.setAttribute('aria-expanded', String(!expanded));
          button.textContent = expanded ? '続きを読む' : '閉じる';
        }});
      }});
    }})();
  </script>
</body>
</html>
"""


def main() -> None:
    OUTPUT_PATH.write_text(render(), encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
