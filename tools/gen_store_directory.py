#!/usr/bin/env python3
"""Generate 8-language store directory hub pages /store/<lang> listing all
67 stores, link them from landing pages + homepage guides, update sitemap.
Purpose: internal-link hub so crawlers discover the 536 store pages.
Rerunnable: python3 tools/gen_store_directory.py
"""
import html, json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from gen_store_pages import (LANGS, HREFLANG, T, STYLE, CHECKED, kkday_esim,
                             KKDAY_AIRPORT, KLOOK, load_data, fee_text,
                             store_name, PUB, ROOT)

DIR_T = {
 "en": dict(title="Japan tax refund fees by store 2026 — all 67 stores",
   desc="Tax refund handling fees for 67 Japanese stores under the 2026 refund system, from Don Quijote 0% to Takashimaya 23% of the tax. Checked {checked}.",
   h1="Japan tax refund fees by store (2026 new system)",
   intro="Every store takes a different cut of your refund. Pick a store to see its fee and worked examples, or calculate your exact refund first.",
   all="All 67 stores", guide5="All 67 stores' tax refund fees compared"),
 "zh-tw": dict(title="日本退稅手續費總覽 2026 — 67 間店一次看",
   desc="2026 退稅新制下 67 間日本店家的退稅手續費，從唐吉訶德 0% 到高島屋占退稅額 23%。{checked} 查核。",
   h1="日本退稅手續費總覽（2026 新制）",
   intro="每間店抽的手續費都不一樣。點店名看費率與試算，或先用計算機算你的實退。",
   all="全部 67 間店", guide5="67 間店退稅手續費總覽"),
 "zh-cn": dict(title="日本退税手续费总览 2026 — 67 家店一次看",
   desc="2026 退税新制下 67 家日本店家的退税手续费，从唐吉诃德 0% 到高岛屋占退税额 23%。{checked} 核查。",
   h1="日本退税手续费总览（2026 新制）",
   intro="每家店抽的手续费都不一样。点店名看费率与试算，或先用计算器算你的实退。",
   all="全部 67 家店", guide5="67 家店退税手续费总览"),
 "ko": dict(title="일본 세금 환급 수수료 총정리 2026 — 67개 상점",
   desc="2026 환급 제도에서 일본 67개 상점의 수수료. 돈키호테 0%부터 다카시마야 환급액의 23%까지. {checked} 확인.",
   h1="일본 세금 환급 수수료 총정리 (2026 새 제도)",
   intro="상점마다 수수료가 다릅니다. 상점을 눌러 요율과 예시를 보거나, 먼저 계산기로 실제 환급액을 계산하세요.",
   all="전체 67개 상점", guide5="67개 상점 환급 수수료 총정리"),
 "ja": dict(title="日本の消費税還付手数料まとめ 2026 — 全67店舗",
   desc="2026年還付制度における日本の67店舗の手数料。ドン・キホーテ0%から高島屋の還付額23%まで。{checked}確認。",
   h1="日本の消費税還付手数料まとめ（2026年新制度）",
   intro="店舗ごとに手数料が違います。店舗名を押すと料率と試算が見られます。まず計算機で実受取額を出すのもおすすめです。",
   all="全67店舗", guide5="全67店舗の還付手数料まとめ"),
 "th": dict(title="ค่าธรรมเนียมคืนภาษีญี่ปุ่นตามร้าน 2026 — ครบ 67 ร้าน",
   desc="ค่าธรรมเนียมคืนภาษีของร้านญี่ปุ่น 67 ร้านภายใต้ระบบใหม่ 2026 ตั้งแต่ดองกิ 0% ถึงทาคาชิมายะ 23% ของภาษี ตรวจสอบ {checked}",
   h1="ค่าธรรมเนียมคืนภาษีญี่ปุ่นตามร้าน (ระบบใหม่ 2026)",
   intro="แต่ละร้านหักค่าธรรมเนียมไม่เท่ากัน กดชื่อร้านเพื่อดูอัตราและตัวอย่าง หรือคำนวณเงินคืนจริงก่อน",
   all="ครบ 67 ร้าน", guide5="รวมค่าธรรมเนียมคืนภาษีครบ 67 ร้าน"),
 "vi": dict(title="Phí hoàn thuế Nhật Bản theo cửa hàng 2026 — đủ 67 cửa hàng",
   desc="Phí hoàn thuế của 67 cửa hàng Nhật theo hệ thống mới 2026, từ Don Quijote 0% đến Takashimaya 23% tiền thuế. Kiểm tra {checked}.",
   h1="Phí hoàn thuế Nhật Bản theo cửa hàng (hệ thống mới 2026)",
   intro="Mỗi cửa hàng trừ phí khác nhau. Nhấn tên cửa hàng để xem mức phí và ví dụ, hoặc tính tiền thực nhận trước.",
   all="Đủ 67 cửa hàng", guide5="Tổng hợp phí hoàn thuế đủ 67 cửa hàng"),
 "id": dict(title="Biaya pengembalian pajak Jepang per toko 2026 — 67 toko",
   desc="Biaya pengembalian pajak 67 toko Jepang dalam sistem baru 2026, dari Don Quijote 0% hingga Takashimaya 23% dari pajak. Dicek {checked}.",
   h1="Biaya pengembalian pajak Jepang per toko (sistem baru 2026)",
   intro="Setiap toko memotong biaya yang berbeda. Ketuk nama toko untuk melihat tarif dan contoh, atau hitung refund sebenarnya dulu.",
   all="Semua 67 toko", guide5="Ringkasan biaya pengembalian pajak 67 toko"),
}
LANG_LABEL = {"en": "English", "zh-tw": "繁體中文", "zh-cn": "简体中文", "ko": "한국어",
              "ja": "日本語", "th": "ไทย", "vi": "Tiếng Việt", "id": "Bahasa Indonesia"}
GUIDES_KEY = {"en": "en", "zh-tw": "zh", "zh-cn": "cn", "ko": "ko", "ja": "ja",
              "th": "th", "vi": "vi", "id": "id"}

def render_dir(lang, stores, l10n):
    t, d = T[lang], DIR_T[lang]
    url = f"https://japantaxrefund.app/store/{lang}"
    desc = d["desc"].format(checked=CHECKED)
    hreflangs = "\n".join(
        f'<link rel="alternate" hreflang="{HREFLANG[l]}" href="https://japantaxrefund.app/store/{l}">'
        for l in LANGS)
    lang_nav = " · ".join(f'<a href="/store/{l}">{LANG_LABEL[l]}</a>' for l in LANGS)
    rows = "".join(
        f'<tr><td><a href="/store/{lang}/{st["id"]}">{html.escape(store_name(st, lang, l10n))}</a></td>'
        f'<td>{html.escape(fee_text(st, t))}</td></tr>'
        for st in stores)
    items = [{"@type": "ListItem", "position": i + 1,
              "name": store_name(st, lang, l10n),
              "url": f"https://japantaxrefund.app/store/{lang}/{st['id']}"}
             for i, st in enumerate(stores)]
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "ItemList",
                         "name": d["title"], "description": desc,
                         "inLanguage": HREFLANG[lang], "url": url,
                         "numberOfItems": len(stores), "itemListElement": items},
                        ensure_ascii=False)
    return f"""<!doctype html>
<html lang="{HREFLANG[lang]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(d['title'])}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
{hreflangs}
<link rel="alternate" hreflang="x-default" href="https://japantaxrefund.app/store/en">
<meta property="og:type" content="website">
<meta property="og:title" content="{html.escape(d['title'])}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<style>{STYLE}</style>
<script type="application/ld+json">{jsonld}</script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-XNFHC15F23"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-XNFHC15F23');</script>
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
</head>
<body><div class="wrap">
<p><a href="/">← Japan Tax Refund Calculator</a> · <a href="/{lang}">{t['landing']}</a><br>{lang_nav}</p>
<h1>{html.escape(d['h1'])}</h1>
<p class="meta">{t['meta'].format(checked=CHECKED)}</p>
<p>{html.escape(d['intro'])}</p>
<div class="cta"><strong>{t['cta_text']}</strong><br><a href="/?lang={lang}">{t['cta']}</a></div>
<h2>{html.escape(d['all'])}</h2>
<table><tr><th>{html.escape(d['all'])}</th><th>{t['fee_h']}</th></tr>{rows}</table>
<p class="meta">{t['table_note']}</p>
<div class="slot"><strong>{t['trip']}</strong><br>
<a href="{kkday_esim(lang)}" target="_blank" rel="noopener sponsored">{t['esim']}</a><br>
<a href="{KKDAY_AIRPORT}" target="_blank" rel="noopener sponsored">{t['airport']}</a><br>
<a href="{KLOOK}" target="_blank" rel="noopener sponsored">{t['klook']}</a></div>
<footer>{t['footer']}</footer>
</div></body></html>
"""

def main():
    data = load_data()
    stores, l10n = data["stores"], data["l10n"]
    assert len(stores) == 67, len(stores)
    for lang in LANGS:
        (PUB / "store" / f"{lang}.html").write_text(render_dir(lang, stores, l10n))

    # sitemap: add 8 directory urls if missing
    sm = PUB / "sitemap.xml"
    s = sm.read_text()
    added = 0
    for lang in LANGS:
        loc = f"https://japantaxrefund.app/store/{lang}"
        if f"<loc>{loc}</loc>" not in s:
            entry = (f"  <url>\n    <loc>{loc}</loc>\n"
                     "    <changefreq>monthly</changefreq>\n"
                     "    <priority>0.7</priority>\n  </url>\n")
            s = s.replace("</urlset>", entry + "</urlset>")
            added += 1
    sm.write_text(s)

    # landing pages: append directory link to store-links block
    for lang in LANGS:
        p = PUB / f"{lang}.html"
        s = p.read_text()
        if f'href="/store/{lang}"' not in s:
            link = f' · <a href="/store/{lang}"><strong>{html.escape(DIR_T[lang]["all"])} →</strong></a>'
            s = re.sub(r'(<p id="store-links">.*?)(</p>)',
                       lambda m: m.group(1) + link + m.group(2), s, count=1, flags=re.S)
            p.write_text(s)

    # homepage guides: guide5 item + GUIDES_UI strings + lang-aware href
    for p in [PUB / "index.html", ROOT / "index.html"]:
        s = p.read_text()
        if 'id="guideStoreDir"' not in s:
            li = ('      <li><a id="guideStoreDir" href="/store/en">'
                  '<span data-ui="guide5">All 67 stores\' tax refund fees compared</span> →</a></li>\n')
            s = s.replace('    </ul>\n  </section>\n\n  <footer>',
                          li + '    </ul>\n  </section>\n\n  <footer>', 1)
        for lang in LANGS:
            key = GUIDES_KEY[lang]
            if f'guide5:' not in s.split(f'{key}:{{guidesTitle')[1].split('},')[0]:
                s = re.sub(r'(\b' + key + r':\{guidesTitle:.*?\n)',
                           lambda m: m.group(1), s, count=1, flags=re.S)
                # insert after guide4 line of this lang block
                pat = re.compile(r'(\b' + key + r':\{guidesTitle:.*?guide4:"[^"]*",\n)', re.S)
                s = pat.sub(lambda m: m.group(1) +
                            f'      guide5:{json.dumps(DIR_T[lang]["guide5"], ensure_ascii=False)},\n',
                            s, count=1)
        if "guideStoreDir" in s and "STORE_DIR_LANG" not in s:
            hook = ('    var STORE_DIR_LANG = {en:"en",zh:"zh-tw",cn:"zh-cn",ko:"ko",ja:"ja",th:"th",vi:"vi",id:"id"};\n'
                    '    var dirLink = document.getElementById("guideStoreDir");\n'
                    '    if(dirLink) dirLink.setAttribute("href", "/store/" + (STORE_DIR_LANG[lang] || "en"));\n')
            s = s.replace('    var th = THEME_UI[lang] || THEME_UI.en;\n',
                          hook + '    var th = THEME_UI[lang] || THEME_UI.en;\n', 1)
        p.write_text(s)
    total = len(re.findall(r"<url>", sm.read_text()))
    print(f"directory pages: 8, sitemap added: {added}, sitemap urls: {total}")

if __name__ == "__main__":
    main()
