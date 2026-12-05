# ディストピアニュース・研究まとめ（GitHub Pages版）

信頼できる情報元から集めた、監視・AI統治・スコアリング・デジタルID・通貨・脳・身体・軍事に関するニュースと研究の静的アーカイブです。

## 構成

- `data/items.json` — 記事データ
- `scripts/render.py` — Python標準ライブラリだけで `index.html` を生成するレンダラー
- `index.html` — 生成済みの静的ページ（CSS・JavaScript・SVGイラストを内包し、外部アセットに依存しません）
- `.github/workflows/pages.yml` — `main` ブランチへのpushでGitHub Pagesへデプロイするワークフロー

## ローカルで再生成する

```bash
python3 scripts/render.py
```

生成後は `index.html` をブラウザで開いて確認できます。

## 毎日の更新フロー

1. 元のフルスタック版アーカイブを更新し、新しい記事が信頼できる情報元で確認済みであることを確かめます。
2. フルスタック版の `listitems` アクションで現在の記事一覧を取得します。
3. 取得結果をもとに `data/items.json` を置き換えます。元記事URLは変更せず、そのまま保持します。
4. `python3 scripts/render.py` を実行して `index.html` を再生成します。
5. 生成結果を確認し、変更をコミットして `main` ブランチへpushします。
6. GitHub ActionsがPages用アーティファクトを作成し、同じ公開URLへ自動デプロイします。

## 記事データの形式

`data/items.json` は `items` 配列を持ち、各記事に次の項目を含めます。

- `id`
- `category`（`監視`、`AI統治`、`スコアリング`、`デジタルID・通貨`、`脳・身体`、`軍事` のいずれか）
- `headline`
- `sourceName`
- `publishedDate`（`YYYY-MM-DD`）
- `dateNote`（任意。なければ `null`）
- `url`（元記事URL）
- `summary`（太字表示される2文の「要約：」で始まる要約、改行、詳細説明）
- `comment`（倉田くんのひと言）
- `mood`（`smirk`、`wry`、`worried`、`impressed`、`surprised`、`sleepy` のいずれか）

本文説明が5文以上の記事では、最初の3文だけを表示し、残りを「続きを読む」ボタンで展開します。

## 情報元の基準

主要メディア、査読誌、大学・公的研究機関、政府・議会などの公式発表など、信頼できる情報元で実在と内容を確認できた記事だけを収録します。SNS投稿、個人ブログ、まとめサイト、出典を確認できない情報は使いません。

記事ごとの画像は、カテゴリを象徴するローカル生成SVGイラストです。実際の報道写真ではありません。
