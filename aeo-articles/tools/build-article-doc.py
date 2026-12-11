#!/usr/bin/env python3
# お役立ち記事：原稿チェック＋Google ドキュメント用 HTML の生成（1ファイルで完結。外部ライブラリ不要）
# 使い方:
#   python3 build-article-doc.py 原稿.html --check                      … チェックだけ
#   python3 build-article-doc.py 原稿.html --series 村上作 --out doc.html  … チェックに合格したら HTML を書き出す
#   オプション: --target 3300（想定文字数）／--charts-base <図の PNG を置いた公開 URL の末尾スラッシュまで>
# 原稿の形:
#   先頭に <!-- タイトル行 + 「項目：値」の行（メタ情報）--> 、その後に本文（<h2> <h3> <p> <ul><li> <table>）。
#   メタ情報の「画像プロンプト1：」〜「画像プロンプト3：」が、本文の【画像：…】の位置にプロンプトとして入る。
#   本文の <p>【図：ファイル名.png】図N 説明</p> は、--charts-base の URL の画像になる。
import re, sys, argparse, html as H

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('--series', default=''); ap.add_argument('--out')
ap.add_argument('--target', type=int, default=3300); ap.add_argument('--check', action='store_true')
ap.add_argument('--charts-base', default='')
a = ap.parse_args()

COMMON = ('写真のようにリアルな、報道写真風の画像。日本の採用コンサル会社のブログ記事に載せます。自然な窓の光、20〜50代のリアルな日本人、'
          '仕事中の自然な一瞬、背景は少しぼかす、横長16:9。文字・数字・ロゴ・看板・透かしは一切入れない（紙は白紙か簡単なグラフと線だけ、'
          'パソコンやスマートフォンの画面は抽象的な図形だけ、ホワイトボードやカレンダーには何も書かない）。実在の人物や有名人は描かない。'
          '落ち着いた色味の、すっきりした現代的な雰囲気。オレンジ色の小物をひとつだけ控えめに入れる（ファイル、ネックストラップ、椅子など）。')

src = open(a.src, encoding='utf-8').read()
m = re.match(r'\s*<!--([\s\S]*?)-->\s*([\s\S]*)$', src)
if not m: sys.exit('先頭のメタ情報コメント <!-- --> がありません')
meta = [l.strip() for l in m.group(1).strip().split('\n') if l.strip()]
title = next((l.split('：', 1)[1] for l in meta if l.startswith('タイトル') and '：' in l), meta[0])
body = re.sub(r'<!--[\s\S]*?-->\s*', '', m.group(2))
prompts = {int(x.group(1)): x.group(2).rstrip('。') + '。' for l in meta for x in [re.match(r'画像プロンプト(\d)：(.*)', l)] if x}

# ---------- チェック ----------
txt = lambda s: H.unescape(re.sub(r'<[^>]+>', '', s)).strip()
blocks = [(t, txt(c)) for t, c in re.findall(r'<(h1|h2|h3|p|li)[^>]*>([\s\S]*?)</\1>', body)]
allbody = ''.join(c for t, c in blocks if t != 'h1')
chars = len(re.sub(r'\s', '', allbody))
ng, warn = [], []
lo, hi = round(a.target * 0.9), round(a.target * 1.1)
if not lo <= chars <= hi: ng.append(f'文字数 {chars} 字が想定 {a.target}±10%（{lo}〜{hi}）の範囲外')
if any(t == 'h1' for t, _ in blocks): ng.append('本文に <h1> がある（タイトルは本文に入れない）')
h2 = [c for t, c in blocks if t == 'h2']
if not 3 <= len(h2) <= 7: ng.append(f'H2 が {len(h2)} 本（3〜7 本にする。まとめ・よくある質問を含む）')
plen = [len(re.sub(r'\s', '', c)) for t, c in blocks if t == 'p']
for t, c in blocks:
    if t != 'p': continue
    n = len(re.sub(r'\s', '', c))
    if n > 150: ng.append(f'段落が {n} 字（150字以内に分ける）:「{c[:30]}…」')
    elif n > 140: warn.append(f'段落が {n} 字（できれば140字以内）:「{c[:30]}…」')
for w in ['今年', '来年', '昨年', '去年', '今の時期', '最近', '現在', '今後', '今シーズン', '直近', '先月', '来月', '今月', '足元']:
    if w in allbody: ng.append(f'相対時制の語「{w}」がある（卒業年次から数える書き方にする）')
x = re.search(r'.{0,8}採[らりるれろっ].{0,4}', allbody)
if x: ng.append(f'「採る／採れる」系の表現がある（「採用する／採用できる」にする）:「{x.group(0)}」')
if re.search(r'20\d\d年', allbody): warn.append('西暦年が本文にある（数年残る記事なので、なくて済むか確認）')
for w in ['ほぼ例外なく', '必ず成功', '絶対に', '100%', '誰でも', '間違いなく', '劇的に', '圧倒的']:
    if w in allbody: ng.append(f'強すぎる断定「{w}」がある')
for w in ['材料', '視座']:
    if w in allbody: warn.append(f'「{w}」は避けたい言い方（村上さんの指示。言い換えを検討）')
if re.search(r'[［］]', allbody): ng.append('擬似ボタン「［ ］」がある（CTA はボタンで置くので本文に入れない）')
if '　' in allbody: ng.append('全角スペースがある')
if '**' in allbody or re.search(r'^#+\s', txt(body), re.M): ng.append('Markdown 記法（# や **）がある')
if re.search(r'から(、)?(こうした|よく)?相談を受け', allbody): ng.append('導入の「〜から相談を受けます」の型は使わない')
si = next((i for i, c in enumerate(h2) if 'まとめ' in c), -1)
if si < 0: ng.append('「まとめ」の H2 がない')
else:
    after = re.split(r'<h2[^>]*>[^<]*まとめ[^<]*</h2>', body)[1].split('<h2')[0]
    items = len(re.findall(r'<li', after))
    if items < 3: ng.append('まとめが箇条書き（<ul><li>）になっていない、または3項目未満')
if 'よくある質問' not in h2: warn.append('「よくある質問」の H2 がない')
imgs = len(re.findall(r'【画像[:：]', body))
if imgs != 3: warn.append(f'画像の指定が {imgs} 枚（3枚にする）')
if imgs and len(prompts) < imgs: ng.append(f'メタ情報の「画像プロンプトN：」が {len(prompts)} 個しかない（画像 {imgs} 枚分いる）')
print(f'文字数: {chars} 字（想定 {a.target}）／H2: {len(h2)} 本／段落最長: {max(plen) if plen else 0} 字／画像: {imgs} 枚')
for w in warn: print('注意:', w)
for n in ng: print('NG:', n)
print(f'結果: NG {len(ng)} 件' if ng else '結果: 合格')
if a.check or ng: sys.exit(1 if ng else 0)

# ---------- ドキュメント用 HTML ----------
BAND, MARK, HEAD, SUB = '#FFF4E8', '#FFD9A8', '#222222', '#6B6B6B'
def first_end(t):
    d = 0
    for i, c in enumerate(t):
        if c in '「（『': d += 1
        elif c in '」）』': d = max(0, d - 1)
        elif d == 0 and c in '。！？': return i + 1
    return -1
lines = body.split('\n'); start, auto = 0, True; secs = []
for i, l in enumerate(lines):
    if l.startswith('<h2>'):
        secs.append((start, i, auto)); start = i + 1
        auto = not re.match(r'<h2>(まとめ|よくある質問)</h2>', l)
secs.append((start, len(lines), auto))
for s, e, au in secs:
    if not au or any('<strong>' in l for l in lines[s:e]): continue
    for i in range(s, e):
        l = lines[i]
        if re.match(r'<(h3|ul|ol|table)', l): break
        if l.startswith('<p>') and not re.match(r'<p>【(画像|図)', l):
            mm = re.match(r'<p>([^<]*)', l); k = first_end(mm.group(1)) if mm else -1
            if k > 0: lines[i] = f'<p><strong>{mm.group(1)[:k]}</strong>{l[3 + k:]}'
            break
b = '\n'.join(lines)
cnt = [0]
def img(mm):
    cnt[0] += 1; n = cnt[0]
    return (f'<p style="text-align:center;color:{SUB}">画像{n}</p>\n'
            f'<p style="color:{SUB};font-size:10pt">画像{n}のプロンプト（Gemini に貼る。Studio に貼るときはこの段落を消す）：{prompts.get(n, "")}{COMMON}</p>')
b = re.sub(r'<p>【画像[:：][^<]*</p>', img, b)
def fig(mm):
    if not a.charts_base:
        return f'<p style="text-align:center;color:#C00000">【図：{mm.group(1)}】{mm.group(2)}（図の画像は未作成）</p>'
    return (f'<p style="text-align:center"><img src="{a.charts_base}{mm.group(1)}" width="612"></p>\n'
            f'<p style="text-align:center;color:{SUB};font-size:10pt">{mm.group(2)}</p>')
b = re.sub(r'<p>【図：([^】]+)】([^<]*)</p>', fig, b)
def faq(mm):
    q = re.sub(r'<[^>]+>', '', mm.group(1)); ans = mm.group(2)
    return ('<table style="width:100%;border-collapse:collapse;border:1px solid #E5E5E5"><col width="48"><col>'
            f'<tr><td style="background-color:#EEEEEE;color:#F15A24;font-weight:bold;padding:10px">Q.</td><td style="background-color:#EEEEEE;font-weight:bold;padding:10px">{q}</td></tr>'
            f'<tr><td style="background-color:#FFFFFF;font-weight:bold;padding:10px">A.</td><td style="background-color:#FFFFFF;padding:10px">{ans}</td></tr></table>\n<p></p>')
qi = b.find('<h2>よくある質問</h2>')
if qi >= 0:
    b = b[:qi] + re.sub(r'<h3[^>]*>(.*?)</h3>\s*<p>(.*?)</p>', faq, b[qi:])
b = re.sub(r'<strong>([\s\S]*?)</strong>', rf'<strong><span style="background-color:{MARK}">\1</span></strong>', b)
b = re.sub(r'<h2>([\s\S]*?)</h2>', rf'<h2 style="color:{HEAD};font-weight:normal"><span style="font-weight:normal;background-color:{BAND}">　\1　</span></h2>', b)
b = re.sub(r'<h3>([\s\S]*?)</h3>', rf'<h3 style="color:{HEAD};font-weight:normal"><span style="font-weight:normal">\1</span></h3>', b)
b = re.sub(r'<th>([\s\S]*?)</th>', rf'<th style="background-color:{BAND};text-align:left">\1</th>', b)
b = re.sub(r'<p>【要確認', '<p style="color:#C00000;background-color:#FFF0F0">【要確認', b)
doc_title = f'{a.series}　{title}' if a.series else title
out = [f'<html><head><meta charset="utf-8"><title>{H.escape(doc_title)}</title></head><body>', b.strip(), '<hr>',
       '<h2 style="font-weight:normal"><span style="font-weight:normal">-----掲載用メタ情報（この区切り線より下は本文に貼らない）</span></h2>',
       '<p>記事番号：未定（公開時に番号とスラッグを振る）</p>',
       '<p>画像：本文中の「画像1」〜「画像3」の位置に、すぐ下のプロンプトで Gemini に作らせた画像を貼る。Studio に貼るときはプロンプトの段落を消す</p>',
       '<p>太字：本文中の太字は Studio でマーカー付きの強調になる箇所。貼り付け後に太字が残っているか確認する</p>',
       '<p>よくある質問：Q.（質問）と A.（回答）の形。Studio のよくある質問（開閉式）に、表の右側の文だけを貼る</p>']
out += [f'<p>{H.escape(l)}</p>' for l in meta[1:] if not l.startswith('画像プロンプト')]
out.append('</body></html>')
open(a.out or '/dev/stdout', 'w', encoding='utf-8').write('\n'.join(out))
print(f'書き出し: {a.out}（画像 {cnt[0]} 枚、太字 {b.count("<strong>")} 箇所）', file=sys.stderr)
