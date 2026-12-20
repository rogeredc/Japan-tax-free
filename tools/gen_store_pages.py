#!/usr/bin/env python3
"""Generate long-tail store fee pages: 67 stores x 8 languages.
Data source: public/index.html var STORES + STORE_L10N (parsed via node).
Fee math replicates storeFeeAmt() in index.html exactly.
Rerunnable: python3 tools/gen_store_pages.py
"""
import html, json, pathlib, re, subprocess, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
LANGS = ["en", "zh-tw", "zh-cn", "ko", "ja", "th", "vi", "id"]
HREFLANG = {"en": "en", "zh-tw": "zh-Hant", "zh-cn": "zh-Hans", "ko": "ko",
            "ja": "ja", "th": "th", "vi": "vi", "id": "id"}
L10N_KEY = {"zh-cn": "cn", "ko": "ko", "ja": "ja", "th": "th", "vi": "vi", "id": "id"}
CHECKED = "2026-12-13"
AMOUNTS = [11000, 33000, 55000, 110000]

# Real product pages (verified 2026-12-20); old category list landed on
# empty search and airport list returned 404.
KKDAY_ESIM_ZH = "https://www.kkday.com/zh-tw/product/263150?cid=28766"
KKDAY_ESIM_EN = "https://www.kkday.com/en/product/137689?cid=28766"
KKDAY_AIRPORT = "https://www.kkday.com/en/product/147371?cid=28766"

def kkday_esim(lang):
    return KKDAY_ESIM_ZH if lang in ("zh-tw", "zh-cn") else KKDAY_ESIM_EN
KLOOK = "https://affiliate.klook.com/redirect?aid=147794&aff_adid=1641958&k_site=https%3A%2F%2Fwww.klook.com%2F"

# Template strings per language. {name} {fee} placeholders.
T = {
"en": dict(
  title="{name} Japan tax refund fee 2026 — how much do you get back?",
  desc="{name} tax refund handling fee under Japan's 2026 refund system: {fee}. Worked examples for ¥11,000–¥110,000 purchases, checked {checked}.",
  h1="{name}: tax refund fee in Japan (2026 new system)",
  meta="Updated December 2026 · For purchases from 1 November 2026 · Fee checked {checked}",
  fee_h="Handling fee", src_official="Official published rate", src_reported="Publicly reported rate (not officially published)",
  src_unknown="Rate not published", checked="checked {checked}",
  of_tax="of the tax refund", of_pre="of the pre-tax price", of_incl="of the tax-inclusive price",
  per_receipt=" per receipt", zero="No store handling fee (0%)", unknown="Fee charged but rate unpublished — confirm at the till before paying",
  no_taxfree="This store does not offer tax-free shopping, so there is no refund to calculate.",
  range_note="range, estimate uses the midpoint", extra="plus payout fee {x}% of pre-tax (included in estimate)",
  gf="1.5% of pre-tax + tax on the fee + remittance 5% of refund (+tax)",
  table_h="How much you actually get back", col_amt="Purchase (tax incl., 10% goods)", col_tax="Tax inside",
  col_fee="Handling fee", col_back="You get back", unknown_cell="unknown — confirm in store",
  table_note="General goods at 10% consumption tax. Minimum ¥5,000 pre-tax, same store, same day. Refund arrives after customs confirmation at departure, minus the fee above.",
  coupon_h="Coupons & visitor discounts", note_h="Notes", none="—",
  steps_h="2026 refund system in 4 steps",
  steps=["<strong>Pay the full price in store.</strong> Say you want tax-free shopping before paying, show your passport, register how the refund is paid.",
         "<strong>Keep goods and receipts together.</strong> No sealed bags, but anything used in Japan earns no refund.",
         "<strong>Customs check before check-in.</strong> Scan your passport at the airport customs kiosk before checking bags, within 90 days of purchase.",
         "<strong>Refund arrives afterwards.</strong> The shop or its operator sends the tax back minus its fee, typically weeks later."],
  cta="Calculate your exact refund →", cta_text="Free calculator with fees for 67 stores, in your language.",
  landing="Japan tax refund guide", popular="Popular store fees",
  trip="Planning your trip?", esim="Japan eSIM on KKday →", airport="Airport transfers on KKday →", klook="Japan eSIM & tours on Klook →",
  footer="Rules checked December 2026. Store fees can change; what the store tells you on the day decides. General information, not tax advice.",
  equiv="≈ {x}% of the tax"),
"zh-tw": dict(
  title="{name} 日本退稅手續費 2026 — 實退多少？",
  desc="{name} 在日本 2026 退稅新制的手續費：{fee}。含 ¥11,000–¥110,000 試算，{checked} 查核。",
  h1="{name}：日本退稅手續費（2026 新制）",
  meta="2026 年 12 月更新 · 適用 2026 年 11 月 1 日起購物 · 費率 {checked} 查核",
  fee_h="退稅手續費", src_official="官方公布費率", src_reported="公開資料費率（官方未公布）",
  src_unknown="費率未公布", checked="{checked} 查核",
  of_tax="（占退稅額）", of_pre="（占未稅價）", of_incl="（占含稅價）",
  per_receipt="／每筆收據", zero="店家不收手續費（0%）", unknown="會收手續費但未公布費率，結帳前先確認",
  no_taxfree="這間店不提供退稅，沒有可計算的退款。",
  range_note="區間費率，試算以中間值計", extra="另加提領費未稅價 {x}%（試算已含）",
  gf="未稅價 1.5%＋手續費的消費稅＋匯款費退稅額 5%（＋稅）",
  table_h="實際能退多少", col_amt="購物金額（含稅，一般品 10%）", col_tax="內含消費稅",
  col_fee="手續費", col_back="實退金額", unknown_cell="未知，結帳前確認",
  table_note="一般品消費稅 10%。門檻：同店同日未稅 ¥5,000。退款在出境海關確認後匯回，並扣除上表手續費。",
  coupon_h="優惠券與訪日客折扣", note_h="備註", none="—",
  steps_h="2026 退稅新制四步驟",
  steps=["<strong>店內付含稅全額。</strong>結帳前告知要退稅、出示護照、登記退款方式。",
         "<strong>商品與收據一起保留。</strong>不再用密封袋，但在日本用掉的商品不能退。",
         "<strong>託運前先過海關。</strong>在機場海關機台掃護照，須在購買後 90 天內、託運行李之前。",
         "<strong>退款之後才到。</strong>店家或退稅業者扣除手續費後匯回，通常要數週。"],
  cta="用計算機算你的實退 →", cta_text="免費計算機，內含 67 間店手續費，支援你的語言。",
  landing="日本退稅指南", popular="熱門店家手續費",
  trip="在規劃行程嗎？", esim="KKday 日本 eSIM →", airport="KKday 機場接送 →", klook="Klook 日本 eSIM 與行程 →",
  footer="規則於 2026 年 12 月查核。手續費可能變動，以購物當天店家說明為準。一般資訊，非稅務建議。",
  equiv="≈ 退稅額 {x}%"),
"zh-cn": dict(
  title="{name} 日本退税手续费 2026 — 实退多少？",
  desc="{name} 在日本 2026 退税新制的手续费：{fee}。含 ¥11,000–¥110,000 试算，{checked} 核查。",
  h1="{name}：日本退税手续费（2026 新制）",
  meta="2026 年 12 月更新 · 适用 2026 年 11 月 1 日起购物 · 费率 {checked} 核查",
  fee_h="退税手续费", src_official="官方公布费率", src_reported="公开资料费率（官方未公布）",
  src_unknown="费率未公布", checked="{checked} 核查",
  of_tax="（占退税额）", of_pre="（占未税价）", of_incl="（占含税价）",
  per_receipt="／每笔收据", zero="商家不收手续费（0%）", unknown="会收手续费但未公布费率，结账前先确认",
  no_taxfree="这家店不提供退税，没有可计算的退款。",
  range_note="区间费率，试算以中间值计", extra="另加提领费未税价 {x}%（试算已含）",
  gf="未税价 1.5%＋手续费的消费税＋汇款费退税额 5%（＋税）",
  table_h="实际能退多少", col_amt="购物金额（含税，一般品 10%）", col_tax="内含消费税",
  col_fee="手续费", col_back="实退金额", unknown_cell="未知，结账前确认",
  table_note="一般品消费税 10%。门槛：同店同日未税 ¥5,000。退款在出境海关确认后汇回，并扣除上表手续费。",
  coupon_h="优惠券与访日客折扣", note_h="备注", none="—",
  steps_h="2026 退税新制四步骤",
  steps=["<strong>店内付含税全额。</strong>结账前告知要退税、出示护照、登记退款方式。",
         "<strong>商品与收据一起保留。</strong>不再用密封袋，但在日本用掉的商品不能退。",
         "<strong>托运前先过海关。</strong>在机场海关机台扫护照，须在购买后 90 天内、托运行李之前。",
         "<strong>退款之后才到。</strong>商家或退税机构扣除手续费后汇回，通常要数周。"],
  cta="用计算器算你的实退 →", cta_text="免费计算器，内含 67 家店手续费，支持你的语言。",
  landing="日本退税指南", popular="热门店家手续费",
  trip="在规划行程吗？", esim="KKday 日本 eSIM →", airport="KKday 机场接送 →", klook="Klook 日本 eSIM 与行程 →",
  footer="规则于 2026 年 12 月核查。手续费可能变动，以购物当天商家说明为准。一般信息，非税务建议。",
  equiv="≈ 退税额 {x}%"),
"ko": dict(
  title="{name} 일본 세금 환급 수수료 2026 — 실제로 얼마 받나?",
  desc="일본 2026 환급 제도에서 {name}의 수수료: {fee}. ¥11,000–¥110,000 예시 포함, {checked} 확인.",
  h1="{name}: 일본 세금 환급 수수료 (2026 새 제도)",
  meta="2026년 12월 업데이트 · 2026년 11월 1일 이후 구매 적용 · 수수료 {checked} 확인",
  fee_h="환급 수수료", src_official="공식 발표 요율", src_reported="공개 자료 요율 (공식 미발표)",
  src_unknown="요율 미발표", checked="{checked} 확인",
  of_tax="(환급액 기준)", of_pre="(세전 가격 기준)", of_incl="(세금 포함 가격 기준)",
  per_receipt=" / 영수증당", zero="상점 수수료 없음 (0%)", unknown="수수료는 있으나 요율 미발표 — 결제 전 확인하세요",
  no_taxfree="이 상점은 면세 쇼핑을 제공하지 않아 환급이 없습니다.",
  range_note="구간 요율, 중간값으로 계산", extra="인출 수수료 세전 {x}% 추가 (계산 포함)",
  gf="세전 1.5% + 수수료에 대한 세금 + 송금 수수료 환급액 5% (+세금)",
  table_h="실제로 받는 금액", col_amt="구매액 (세금 포함, 일반 상품 10%)", col_tax="포함된 세금",
  col_fee="수수료", col_back="실제 환급액", unknown_cell="미상 — 매장에서 확인",
  table_note="일반 상품 소비세 10%. 최소 세전 ¥5,000, 같은 상점·같은 날. 환급은 출국 세관 확인 후 수수료를 빼고 입금됩니다.",
  coupon_h="쿠폰 및 방일객 할인", note_h="비고", none="—",
  steps_h="2026 환급 제도 4단계",
  steps=["<strong>상점에서 전액 결제.</strong> 결제 전 면세 쇼핑을 알리고 여권을 보여주고 환급 방법을 등록하세요.",
         "<strong>상품과 영수증을 함께 보관.</strong> 밀봉 봉투는 없지만 일본에서 사용한 상품은 환급되지 않습니다.",
         "<strong>수하물 위탁 전 세관 확인.</strong> 공항 세관 키오스크에서 여권을 스캔하세요. 구매 후 90일 이내, 위탁 전이어야 합니다.",
         "<strong>환급은 나중에.</strong> 상점이나 환급 사업자가 수수료를 빼고 보내며 보통 몇 주 걸립니다."],
  cta="정확한 환급액 계산하기 →", cta_text="67개 상점 수수료가 들어간 무료 계산기, 한국어 지원.",
  landing="일본 세금 환급 가이드", popular="인기 상점 수수료",
  trip="여행 계획 중인가요?", esim="KKday 일본 eSIM →", airport="KKday 공항 이동 →", klook="Klook 일본 eSIM·투어 →",
  footer="규정은 2026년 12월 확인. 수수료는 바뀔 수 있으며 구매 당일 상점 안내가 기준입니다. 일반 정보이며 세무 조언이 아닙니다.",
  equiv="≈ 환급액의 {x}%"),
"ja": dict(
  title="{name} 免税還付手数料 2026 — 実際にいくら戻る？",
  desc="2026年リファンド方式における{name}の手数料：{fee}。¥11,000〜¥110,000の試算付き、{checked}確認。",
  h1="{name}：免税還付手数料（2026年新制度）",
  meta="2026年12月更新 · 2026年11月1日以降の購入が対象 · 手数料{checked}確認",
  fee_h="還付手数料", src_official="公式発表の料率", src_reported="公開資料の料率（公式未発表）",
  src_unknown="料率未発表", checked="{checked}確認",
  of_tax="（還付額に対して）", of_pre="（税抜価格に対して）", of_incl="（税込価格に対して）",
  per_receipt="／レシート1件あたり", zero="店舗手数料なし（0%）", unknown="手数料はかかりますが料率未発表 — 会計前にご確認ください",
  no_taxfree="この店舗は免税販売を行っていないため、還付はありません。",
  range_note="幅のある料率、試算は中間値", extra="出金手数料 税抜{x}%を追加（試算に含む）",
  gf="税抜1.5%＋手数料への消費税＋送金手数料 還付額5%（＋税）",
  table_h="実際に戻る金額", col_amt="購入金額（税込・一般物品10%）", col_tax="含まれる消費税",
  col_fee="手数料", col_back="実際の還付額", unknown_cell="不明 — 店頭で確認",
  table_note="一般物品の消費税は10%。条件は同一店舗・同日で税抜¥5,000以上。還付は出国時の税関確認後、手数料を差し引いて支払われます。",
  coupon_h="クーポン・訪日客向け特典", note_h="備考", none="—",
  steps_h="2026年リファンド方式の4ステップ",
  steps=["<strong>店舗で税込全額を支払う。</strong>会計前に免税購入を伝え、パスポートを提示し、還付方法を登録します。",
         "<strong>商品とレシートを一緒に保管。</strong>密封袋は廃止されましたが、日本国内で使用した商品は還付対象外です。",
         "<strong>預け入れ前に税関確認。</strong>空港の税関端末でパスポートをスキャン。購入から90日以内、荷物を預ける前に行います。",
         "<strong>還付は後日。</strong>店舗または還付事業者が手数料を差し引いて送金します。通常数週間かかります。"],
  cta="正確な還付額を計算する →", cta_text="67店舗の手数料データ入り無料計算機。日本語対応。",
  landing="日本免税還付ガイド", popular="人気店舗の手数料",
  trip="旅行の計画中ですか？", esim="KKday 日本eSIM →", airport="KKday 空港送迎 →", klook="Klook 日本eSIM・ツアー →",
  footer="制度は2026年12月に確認。手数料は変更される場合があり、購入当日の店舗案内が優先します。一般情報であり税務助言ではありません。",
  equiv="≈ 還付額の{x}%"),
"th": dict(
  title="ค่าธรรมเนียมคืนภาษี {name} ญี่ปุ่น 2026 — ได้คืนจริงเท่าไหร่?",
  desc="ค่าธรรมเนียมคืนภาษีของ {name} ภายใต้ระบบใหม่ปี 2026: {fee} พร้อมตัวอย่าง ¥11,000–¥110,000 ตรวจเมื่อ {checked}",
  h1="{name}: ค่าธรรมเนียมคืนภาษีญี่ปุ่น (ระบบใหม่ 2026)",
  meta="อัปเดต ธันวาคม 2026 · สำหรับการซื้อตั้งแต่ 1 พฤศจิกายน 2026 · ตรวจค่าธรรมเนียม {checked}",
  fee_h="ค่าธรรมเนียม", src_official="อัตราที่ประกาศอย่างเป็นทางการ", src_reported="อัตราจากข้อมูลสาธารณะ (ไม่ได้ประกาศทางการ)",
  src_unknown="ไม่ได้ประกาศอัตรา", checked="ตรวจเมื่อ {checked}",
  of_tax="ของเงินคืนภาษี", of_pre="ของราคาก่อนภาษี", of_incl="ของราคารวมภาษี",
  per_receipt=" ต่อใบเสร็จ", zero="ไม่มีค่าธรรมเนียมร้าน (0%)", unknown="มีค่าธรรมเนียมแต่ไม่ได้ประกาศอัตรา — ถามก่อนจ่ายเงิน",
  no_taxfree="ร้านนี้ไม่ให้บริการช้อปปลอดภาษี จึงไม่มีเงินคืน",
  range_note="อัตราเป็นช่วง คำนวณด้วยค่ากลาง", extra="บวกค่าธรรมเนียมถอน {x}% ของราคาก่อนภาษี (รวมในตัวอย่างแล้ว)",
  gf="1.5% ของราคาก่อนภาษี + ภาษีของค่าธรรมเนียม + ค่าโอน 5% ของเงินคืน (+ภาษี)",
  table_h="ได้คืนจริงเท่าไหร่", col_amt="ยอดซื้อ (รวมภาษี สินค้าทั่วไป 10%)", col_tax="ภาษีที่รวมอยู่",
  col_fee="ค่าธรรมเนียม", col_back="ได้คืนจริง", unknown_cell="ไม่ทราบ — ถามที่ร้าน",
  table_note="สินค้าทั่วไปภาษี 10% ขั้นต่ำ ¥5,000 ก่อนภาษี ร้านเดียวกัน วันเดียวกัน เงินคืนโอนหลังศุลกากรยืนยันตอนออกประเทศ หักค่าธรรมเนียมข้างต้น",
  coupon_h="คูปองและส่วนลดนักท่องเที่ยว", note_h="หมายเหตุ", none="—",
  steps_h="ระบบคืนภาษี 2026 ใน 4 ขั้นตอน",
  steps=["<strong>จ่ายราคาเต็มที่ร้าน</strong> แจ้งว่าต้องการช้อปปลอดภาษีก่อนจ่าย แสดงพาสปอร์ต ลงทะเบียนวิธีรับเงินคืน",
         "<strong>เก็บสินค้าและใบเสร็จไว้ด้วยกัน</strong> ไม่มีถุงปิดผนึกแล้ว แต่สินค้าที่ใช้ในญี่ปุ่นจะไม่ได้รับคืน",
         "<strong>ตรวจศุลกากรก่อนเช็กอิน</strong> สแกนพาสปอร์ตที่ตู้ศุลกากรในสนามบินก่อนโหลดกระเป๋า ภายใน 90 วันหลังซื้อ",
         "<strong>เงินคืนมาทีหลัง</strong> ร้านหรือบริษัทคืนภาษีโอนคืนหักค่าธรรมเนียม โดยทั่วไปหลายสัปดาห์"],
  cta="คำนวณเงินคืนของคุณ →", cta_text="เครื่องคำนวณฟรี มีข้อมูลค่าธรรมเนียม 67 ร้าน รองรับภาษาไทย",
  landing="คู่มือคืนภาษีญี่ปุ่น", popular="ค่าธรรมเนียมร้านยอดนิยม",
  trip="กำลังวางแผนทริป?", esim="eSIM ญี่ปุ่นบน KKday →", airport="รถรับส่งสนามบินบน KKday →", klook="eSIM และทัวร์ญี่ปุ่นบน Klook →",
  footer="ตรวจกฎเมื่อธันวาคม 2026 ค่าธรรมเนียมอาจเปลี่ยน เงื่อนไขที่ร้านแจ้งวันซื้อคือคำตัดสิน ข้อมูลทั่วไป ไม่ใช่คำแนะนำภาษี",
  equiv="≈ {x}% ของเงินคืน"),
"vi": dict(
  title="Phí hoàn thuế {name} Nhật Bản 2026 — thực nhận bao nhiêu?",
  desc="Phí hoàn thuế của {name} theo hệ thống mới 2026: {fee}. Ví dụ ¥11.000–¥110.000, kiểm tra {checked}.",
  h1="{name}: phí hoàn thuế Nhật Bản (hệ thống mới 2026)",
  meta="Cập nhật tháng 12/2026 · Áp dụng cho mua sắm từ 1/11/2026 · Phí kiểm tra {checked}",
  fee_h="Phí xử lý", src_official="Mức phí công bố chính thức", src_reported="Mức phí từ thông tin công khai (chưa công bố chính thức)",
  src_unknown="Chưa công bố mức phí", checked="kiểm tra {checked}",
  of_tax="tiền thuế được hoàn", of_pre="giá trước thuế", of_incl="giá đã gồm thuế",
  per_receipt=" mỗi hóa đơn", zero="Không phí cửa hàng (0%)", unknown="Có thu phí nhưng chưa công bố mức — hỏi trước khi trả tiền",
  no_taxfree="Cửa hàng này không bán miễn thuế nên không có tiền hoàn.",
  range_note="mức phí theo khoảng, tính theo giá trị giữa", extra="cộng phí rút tiền {x}% giá trước thuế (đã gồm trong ví dụ)",
  gf="1,5% giá trước thuế + thuế trên phí + phí chuyển tiền 5% tiền hoàn (+thuế)",
  table_h="Bạn thực nhận bao nhiêu", col_amt="Số tiền mua (đã gồm thuế, hàng thường 10%)", col_tax="Thuế bên trong",
  col_fee="Phí xử lý", col_back="Thực nhận", unknown_cell="chưa rõ — hỏi tại cửa hàng",
  table_note="Hàng thường thuế 10%. Tối thiểu ¥5.000 trước thuế, cùng cửa hàng, cùng ngày. Tiền hoàn chuyển sau khi hải quan xác nhận lúc xuất cảnh, trừ phí ở trên.",
  coupon_h="Phiếu giảm giá cho khách du lịch", note_h="Ghi chú", none="—",
  steps_h="Hệ thống hoàn thuế 2026 trong 4 bước",
  steps=["<strong>Trả đủ giá tại cửa hàng.</strong> Báo muốn mua miễn thuế trước khi trả, xuất trình hộ chiếu, đăng ký cách nhận hoàn.",
         "<strong>Giữ hàng và hóa đơn cùng nhau.</strong> Không còn túi niêm phong, nhưng hàng dùng tại Nhật không được hoàn.",
         "<strong>Kiểm tra hải quan trước khi ký gửi.</strong> Quét hộ chiếu tại ki-ốt hải quan ở sân bay trước khi gửi hành lý, trong 90 ngày kể từ ngày mua.",
         "<strong>Tiền hoàn đến sau.</strong> Cửa hàng hoặc công ty hoàn thuế chuyển lại sau khi trừ phí, thường vài tuần."],
  cta="Tính tiền hoàn của bạn →", cta_text="Máy tính miễn phí, dữ liệu phí 67 cửa hàng, hỗ trợ tiếng Việt.",
  landing="Hướng dẫn hoàn thuế Nhật Bản", popular="Phí cửa hàng phổ biến",
  trip="Đang lên kế hoạch chuyến đi?", esim="eSIM Nhật Bản trên KKday →", airport="Đưa đón sân bay trên KKday →", klook="eSIM & tour Nhật Bản trên Klook →",
  footer="Quy định kiểm tra tháng 12/2026. Phí có thể thay đổi; điều kiện cửa hàng thông báo ngày mua là quyết định. Thông tin chung, không phải tư vấn thuế.",
  equiv="≈ {x}% tiền thuế hoàn"),
"id": dict(
  title="Biaya pengembalian pajak {name} Jepang 2026 — berapa yang kembali?",
  desc="Biaya pengembalian pajak {name} dalam sistem baru 2026: {fee}. Contoh ¥11.000–¥110.000, diperiksa {checked}.",
  h1="{name}: biaya pengembalian pajak Jepang (sistem baru 2026)",
  meta="Diperbarui Desember 2026 · Untuk pembelian sejak 1 November 2026 · Biaya diperiksa {checked}",
  fee_h="Biaya penanganan", src_official="Tarif resmi yang diterbitkan", src_reported="Tarif dari informasi publik (belum diterbitkan resmi)",
  src_unknown="Tarif belum diterbitkan", checked="diperiksa {checked}",
  of_tax="dari pajak yang dikembalikan", of_pre="dari harga sebelum pajak", of_incl="dari harga termasuk pajak",
  per_receipt=" per struk", zero="Tanpa biaya toko (0%)", unknown="Ada biaya tetapi tarif belum diterbitkan — tanyakan sebelum membayar",
  no_taxfree="Toko ini tidak melayani belanja bebas pajak, jadi tidak ada pengembalian.",
  range_note="tarif berupa rentang, contoh memakai nilai tengah", extra="ditambah biaya penarikan {x}% harga sebelum pajak (sudah termasuk contoh)",
  gf="1,5% harga sebelum pajak + pajak atas biaya + biaya transfer 5% pengembalian (+pajak)",
  table_h="Berapa yang benar-benar kembali", col_amt="Belanja (termasuk pajak, barang umum 10%)", col_tax="Pajak di dalamnya",
  col_fee="Biaya", col_back="Yang kembali", unknown_cell="belum diketahui — tanyakan di toko",
  table_note="Barang umum pajak 10%. Minimum ¥5.000 sebelum pajak, toko yang sama, hari yang sama. Pengembalian ditransfer setelah konfirmasi bea cukai saat keberangkatan, dikurangi biaya di atas.",
  coupon_h="Kupon & diskon wisatawan", note_h="Catatan", none="—",
  steps_h="Sistem pengembalian 2026 dalam 4 langkah",
  steps=["<strong>Bayar harga penuh di toko.</strong> Sampaikan ingin belanja bebas pajak sebelum membayar, tunjukkan paspor, daftarkan cara pengembalian.",
         "<strong>Simpan barang dan struk bersama.</strong> Tidak ada lagi kantong tersegel, tetapi barang yang dipakai di Jepang tidak dikembalikan pajaknya.",
         "<strong>Pemeriksaan bea cukai sebelum check-in.</strong> Pindai paspor di kios bea cukai bandara sebelum menitipkan bagasi, dalam 90 hari setelah pembelian.",
         "<strong>Pengembalian datang kemudian.</strong> Toko atau operator mengirim pajak kembali dikurangi biaya, biasanya beberapa minggu."],
  cta="Hitung pengembalian Anda →", cta_text="Kalkulator gratis dengan data biaya 67 toko, mendukung Bahasa Indonesia.",
  landing="Panduan pengembalian pajak Jepang", popular="Biaya toko populer",
  trip="Merencanakan perjalanan?", esim="eSIM Jepang di KKday →", airport="Antar-jemput bandara di KKday →", klook="eSIM & tur Jepang di Klook →",
  footer="Aturan diperiksa Desember 2026. Biaya dapat berubah; ketentuan toko pada hari pembelian yang berlaku. Informasi umum, bukan nasihat pajak.",
  equiv="≈ {x}% dari pajak yang kembali"),
}


ADDR_T = {
"en": dict(addr_h="Representative store", addr_note="Representative location only. Other branches may apply the same fee; the in-store notice on the day decides.", maps="Open in Google Maps →", official="Official website →", taxfree="Official tax-free guide →"),
"zh-tw": dict(addr_h="代表店舗", addr_note="僅列代表店舗。其他分店費率可能相同，以店內公告為準。", maps="在 Google Maps 開啟 →", official="官方網站 →", taxfree="官方退稅說明 →"),
"zh-cn": dict(addr_h="代表店铺", addr_note="仅列代表店铺。其他分店费率可能相同，以店内公告为准。", maps="在 Google Maps 打开 →", official="官方网站 →", taxfree="官方退税说明 →"),
"ko": dict(addr_h="대표 점포", addr_note="대표 점포만 표시합니다. 다른 지점도 같은 요율일 수 있으며, 매장 안내가 기준입니다.", maps="Google 지도에서 열기 →", official="공식 웹사이트 →", taxfree="공식 면세 안내 →"),
"ja": dict(addr_h="代表店舗", addr_note="代表店舗のみ掲載。他店舗も同料率の場合がありますが、店内掲示が優先します。", maps="Google マップで開く →", official="公式サイト →", taxfree="公式免税案内 →"),
"th": dict(addr_h="ร้านตัวแทน", addr_note="แสดงเฉพาะร้านตัวแทน สาขาอื่นอาจใช้อัตราเดียวกัน ให้ยึดประกาศในร้านเป็นหลัก", maps="เปิดใน Google Maps →", official="เว็บไซต์ทางการ →", taxfree="คู่มือปลอดภาษีทางการ →"),
"vi": dict(addr_h="Cửa hàng đại diện", addr_note="Chỉ liệt kê cửa hàng đại diện. Chi nhánh khác có thể cùng mức phí; thông báo tại cửa hàng là quyết định.", maps="Mở trong Google Maps →", official="Trang web chính thức →", taxfree="Hướng dẫn miễn thuế chính thức →"),
"id": dict(addr_h="Toko perwakilan", addr_note="Hanya toko perwakilan. Cabang lain mungkin memakai tarif sama; pemberitahuan di toko yang berlaku.", maps="Buka di Google Maps →", official="Situs resmi →", taxfree="Panduan bebas pajak resmi →"),
}

# Refund operator / app info for hot stores (query demand 2026-12-18).
# Sources: store-fee-research-2026-12-13.md; Don Quijote=J-TaxRefund and
# Takashimaya=Global Blue (reported, official page does not name operator)
# verified via public guides 2026-12-18.
OPERATORS = {
  "workman": ("JPrefund (Smart Detax)", "jprefund"),
  "aeon": ("Planet (Global Tax Free) / JPrefund", "varies"),
  "donki": ("J-TaxRefund (J&J Tax Free)", "jtax"),
  "takashimaya": ("Global Blue", "globalblue"),
  "uniqlo": ("J-TaxRefund (J&J Tax Free)", "jtax"),
  "shimamura": ("JPrefund (Smart Detax)", "jprefund"),
  "daikoku": ("J-TaxRefund (J&J Tax Free)", "jtax"),
}
OP_T = {
"en": dict(h="Refund company / app", jtax="Refunds are handled by <strong>{op}</strong>. There is no app to install: scan the QR code on your receipt, register your passport and refund method on the operator website within 180 days of purchase. Registering on another company's site will not work. Payout to card or mobile payment; airport cash carries an extra operator fee.",
 jprefund="Refunds are handled by <strong>{op}</strong> (publicly reported). Scan the QR code on your receipt and register on the operator website within 200 days of purchase; no separate store app is needed. Remittance to cards/apps may carry an extra fee on top of the store fee above.",
 globalblue="Refunds are handled by <strong>{op}</strong> (publicly reported; the store's official page does not name the operator). Register at the tax-free counter on the day of purchase, with a card in the same name as your passport, and follow the QR/email instructions on your refund document. The fee deducted is printed on that document.",
 varies="The refund operator <strong>varies by store and tenant</strong> — publicly reported as Planet (Global Tax Free) in some regions (e.g. Okinawa), with some tenants on JPrefund. There is no single AEON tax refund app: scan the QR code on your receipt and register with the operator named there. The reported 1.5% of pre-tax fee is not mall-wide."),
"zh-tw": dict(h="退稅公司／App", jtax="退稅由 <strong>{op}</strong> 處理。沒有 App 要裝：掃收據上的 QR code，在業者網站登記護照與退款方式，須在購買後 180 天內完成。在別家退稅公司網站登記會無法處理。退款可入卡或行動支付；機場領現金另收業者費用。",
 jprefund="退稅由 <strong>{op}</strong> 處理（公開資料）。掃收據 QR code，在業者網站登記，須在購買後 200 天內完成，不需另裝店家 App。匯到卡片／App 可能另收匯款費，疊加在上表手續費之上。",
 globalblue="退稅由 <strong>{op}</strong> 處理（公開資料；店家官方頁未寫業者名稱）。購物當天先到免稅櫃台登記，卡片姓名須與護照相同，再依退款文件上的 QR／Email 指示操作，扣除金額會印在文件上。",
 varies="退稅業者<strong>依分店與專櫃而異</strong>：公開資料顯示部分地區（如沖繩）為 Planet (Global Tax Free)，部分專櫃為 JPrefund。沒有統一的 AEON 退稅 App：掃收據 QR code，向收據上寫明的業者登記即可。公開資料的未稅價 1.5% 非全館統一。"),
"zh-cn": dict(h="退税公司／App", jtax="退税由 <strong>{op}</strong> 处理。没有 App 要装：扫描收据上的 QR code，在机构网站登记护照与退款方式，须在购买后 180 天内完成。在别家退税公司网站登记将无法处理。退款可入卡或移动支付；机场领现金另收机构费用。",
 jprefund="退税由 <strong>{op}</strong> 处理（公开资料）。扫描收据 QR code，在机构网站登记，须在购买后 200 天内完成，无需另装商家 App。汇到卡片／App 可能另收汇款费，叠加在上表手续费之上。",
 globalblue="退税由 <strong>{op}</strong> 处理（公开资料；商家官方页未写机构名称）。购物当天先到免税柜台登记，卡片姓名须与护照相同，再按退款文件上的 QR／Email 指示操作，扣除金额会印在文件上。",
 varies="退税机构<strong>依分店与专柜而异</strong>：公开资料显示部分地区（如冲绳）为 Planet (Global Tax Free)，部分专柜为 JPrefund。没有统一的 AEON 退税 App：扫描收据 QR code，向收据上写明的机构登记即可。公开资料的未税价 1.5% 非全馆统一。"),
"ko": dict(h="환급 회사 / 앱", jtax="환급은 <strong>{op}</strong>가 처리합니다. 설치할 앱은 없습니다. 영수증 QR 코드를 스캔해 사업자 웹사이트에서 여권과 환급 방법을 구매 후 180일 이내에 등록하세요. 다른 회사 사이트에 등록하면 처리되지 않습니다. 카드·모바일 결제로 지급되며 공항 현금 수령은 별도 수수료가 있습니다.",
 jprefund="환급은 <strong>{op}</strong>가 처리합니다(공개 자료). 영수증 QR 코드를 스캔해 사업자 웹사이트에서 구매 후 200일 이내에 등록하세요. 별도 상점 앱은 필요 없습니다. 카드/앱 송금 시 위 수수료에 송금 수수료가 추가될 수 있습니다.",
 globalblue="환급은 <strong>{op}</strong>가 처리합니다(공개 자료, 공식 페이지에는 사업자명 미표기). 구매 당일 면세 카운터에서 여권과 같은 이름의 카드로 등록하고 환급 문서의 QR/이메일 안내를 따르세요. 공제 금액은 문서에 인쇄됩니다.",
 varies="환급 사업자는 <strong>점포와 입점 매장마다 다릅니다</strong>. 공개 자료로는 일부 지역(오키나와 등)이 Planet (Global Tax Free), 일부 매장은 JPrefund입니다. 통일된 AEON 환급 앱은 없습니다. 영수증 QR 코드를 스캔해 영수증에 적힌 사업자에 등록하세요. 세전 1.5%는 전관 통일이 아닙니다."),
"ja": dict(h="還付事業者／アプリ", jtax="還付は <strong>{op}</strong> が行います。アプリのインストールは不要です。レシートのQRコードを読み取り、事業者サイトでパスポートと還付方法を購入後180日以内に登録してください。他社サイトでの登録では処理できません。カード・モバイル決済への支払いが可能で、空港での現金受取には別途手数料がかかります。",
 jprefund="還付は <strong>{op}</strong> が行います（公開資料）。レシートのQRコードを読み取り、事業者サイトで購入後200日以内に登録してください。店舗アプリは不要です。カード／アプリへの送金には上記手数料に加え送金手数料がかかる場合があります。",
 globalblue="還付は <strong>{op}</strong> が行います（公開資料。公式ページに事業者名の記載はありません）。購入当日に免税カウンターで、パスポートと同名義のカードで登録し、還付書類のQR／メール案内に従ってください。控除額は書類に印字されます。",
 varies="還付事業者は<strong>店舗・テナントにより異なります</strong>。公開資料では一部地域（沖縄など）は Planet (Global Tax Free)、一部テナントは JPrefund です。統一のAEON還付アプリはありません。レシートのQRコードを読み取り、レシート記載の事業者に登録してください。税抜1.5%は全館統一ではありません。"),
"th": dict(h="บริษัทคืนภาษี / แอป", jtax="การคืนภาษีดำเนินการโดย <strong>{op}</strong> ไม่มีแอปให้ติดตั้ง สแกน QR บนใบเสร็จ ลงทะเบียนหนังสือเดินทางและวิธีรับเงินบนเว็บไซต์ของผู้ให้บริการภายใน 180 วันหลังซื้อ ลงทะเบียนกับบริษัทอื่นจะใช้ไม่ได้ จ่ายเข้าบัตรหรือมือถือ รับเงินสดที่สนามบินมีค่าธรรมเนียมเพิ่ม",
 jprefund="การคืนภาษีดำเนินการโดย <strong>{op}</strong> (ข้อมูลสาธารณะ) สแกน QR บนใบเสร็จและลงทะเบียนบนเว็บไซต์ของผู้ให้บริการภายใน 200 วันหลังซื้อ ไม่ต้องใช้แอปร้านแยก การโอนเข้าบัตร/แอปอาจมีค่าธรรมเนียมเพิ่มจากค่าธรรมเนียมข้างต้น",
 globalblue="การคืนภาษีดำเนินการโดย <strong>{op}</strong> (ข้อมูลสาธารณะ หน้าเว็บทางการของร้านไม่ได้ระบุชื่อผู้ให้บริการ) ลงทะเบียนที่เคาน์เตอร์ปลอดภาษีในวันซื้อ ด้วยบัตรชื่อเดียวกับหนังสือเดินทาง และทำตาม QR/อีเมลในเอกสารคืนภาษี จำนวนที่หักจะพิมพ์ในเอกสาร",
 varies="ผู้ให้บริการคืนภาษี<strong>แตกต่างกันตามสาขาและร้านค้า</strong> ข้อมูลสาธารณะระบุบางพื้นที่ (เช่น โอกินาวา) เป็น Planet (Global Tax Free) และบางร้านเป็น JPrefund ไม่มีแอปคืนภาษี AEON เดียว สแกน QR บนใบเสร็จและลงทะเบียนกับผู้ให้บริการที่ระบุในใบเสร็จ ค่าธรรมเนียม 1.5% ของราคาก่อนภาษีไม่ใช่ทั้งห้าง"),
"vi": dict(h="Công ty hoàn thuế / ứng dụng", jtax="Việc hoàn thuế do <strong>{op}</strong> xử lý. Không cần cài ứng dụng: quét mã QR trên hóa đơn, đăng ký hộ chiếu và cách nhận tiền trên trang web của công ty trong vòng 180 ngày sau khi mua. Đăng ký ở trang của công ty khác sẽ không được xử lý. Hoàn qua thẻ hoặc ví điện tử; nhận tiền mặt tại sân bay mất thêm phí.",
 jprefund="Việc hoàn thuế do <strong>{op}</strong> xử lý (thông tin công khai). Quét mã QR trên hóa đơn và đăng ký trên trang web của công ty trong vòng 200 ngày sau khi mua; không cần ứng dụng riêng của cửa hàng. Chuyển vào thẻ/ứng dụng có thể mất thêm phí chuyển tiền ngoài phí ở bảng trên.",
 globalblue="Việc hoàn thuế do <strong>{op}</strong> xử lý (thông tin công khai; trang chính thức của cửa hàng không nêu tên công ty). Đăng ký tại quầy miễn thuế ngay ngày mua, thẻ phải cùng tên với hộ chiếu, và làm theo hướng dẫn QR/email trên chứng từ hoàn thuế. Số tiền bị trừ được in trên chứng từ.",
 varies="Công ty hoàn thuế <strong>khác nhau theo chi nhánh và gian hàng</strong>: thông tin công khai cho thấy một số khu vực (như Okinawa) dùng Planet (Global Tax Free), một số gian hàng dùng JPrefund. Không có một ứng dụng hoàn thuế AEON thống nhất: quét mã QR trên hóa đơn và đăng ký với công ty ghi trên hóa đơn. Mức 1,5% giá trước thuế không áp dụng cho toàn bộ trung tâm."),
"id": dict(h="Perusahaan pengembalian / aplikasi", jtax="Pengembalian ditangani oleh <strong>{op}</strong>. Tidak ada aplikasi yang perlu dipasang: pindai QR pada struk, daftarkan paspor dan cara pengembalian di situs operator dalam 180 hari setelah pembelian. Mendaftar di situs perusahaan lain tidak akan diproses. Dibayar ke kartu atau pembayaran seluler; tunai di bandara dikenai biaya tambahan.",
 jprefund="Pengembalian ditangani oleh <strong>{op}</strong> (informasi publik). Pindai QR pada struk dan daftar di situs operator dalam 200 hari setelah pembelian; tidak perlu aplikasi toko terpisah. Transfer ke kartu/aplikasi mungkin dikenai biaya transfer di atas biaya pada tabel.",
 globalblue="Pengembalian ditangani oleh <strong>{op}</strong> (informasi publik; halaman resmi toko tidak menyebut nama operator). Daftar di konter bebas pajak pada hari pembelian dengan kartu atas nama yang sama dengan paspor, lalu ikuti petunjuk QR/email pada dokumen pengembalian. Jumlah potongan tercetak pada dokumen.",
 varies="Operator pengembalian <strong>berbeda menurut cabang dan tenant</strong>: informasi publik menyebut Planet (Global Tax Free) di beberapa wilayah (mis. Okinawa), sebagian tenant memakai JPrefund. Tidak ada satu aplikasi pengembalian AEON: pindai QR pada struk dan daftar ke operator yang tertulis di struk. Tarif 1,5% harga sebelum pajak bukan untuk seluruh mal."),
}

STYLE = """:root{--bg:#f6f0e2;--surface:#fffdf6;--ink:#28201a;--muted:#6e6050;--line:#ddd0b8;--accent:#b93a2b;--navy:#26436b}
@media(prefers-color-scheme:dark){:root{--bg:#171310;--surface:#221c16;--ink:#f3ead8;--muted:#bfae94;--line:#4a3b29;--accent:#e0684f;--navy:#9db8d9}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI","Noto Sans Thai","Noto Sans",sans-serif;line-height:1.7}
.wrap{max-width:760px;margin:0 auto;padding:28px 18px 64px}
a{color:var(--accent)}h1{font-size:1.9rem;line-height:1.3;margin:.4em 0}h2{margin-top:1.6em;line-height:1.35}
.meta{color:var(--muted);font-size:.9rem}.cta{background:var(--surface);border:1px solid var(--line);border-left:5px solid var(--accent);border-radius:12px;padding:18px 20px;margin:28px 0}
.cta a{font-weight:700}.slot{background:var(--surface);border:1px dashed var(--line);border-radius:12px;padding:16px 20px;margin:28px 0}
table{width:100%;border-collapse:collapse;background:var(--surface)}th,td{border:1px solid var(--line);padding:10px;text-align:left;vertical-align:top}
.fee{font-size:1.25rem;font-weight:800}
footer{color:var(--muted);font-size:.88rem;margin-top:48px;border-top:1px solid var(--line);padding-top:16px}"""

def load_data():
    src = (PUB / "index.html").read_text()
    chunk = src[src.index("var STORES"):src.index("function feeLabel")]
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
        f.write(chunk + "\nconsole.log(JSON.stringify({stores:STORES,l10n:STORE_L10N}))")
        path = f.name
    out = subprocess.check_output(["node", path], text=True)
    return json.loads(out)

def fee_amt(st, incl):
    """Replicates storeFeeAmt(st, incl, pre, tax) for 10% goods."""
    if st["feeType"] in ("unknown", "none"):
        return None
    pre, tax = incl / 1.1, incl - incl / 1.1
    if st["id"] == "grandfront":
        return min(pre * 0.0165 + tax * 0.055, tax)
    if st["id"] == "hankyu":
        hr = 1.6 if pre > 10000000 else 1.8 if pre >= 3000000 else 2.1 if pre >= 1000000 else 2.3
        return min(pre * hr / 100, tax)
    if st["feeType"] == "tax":
        rate = 21 if st["id"] == "takashimaya" and pre >= 1000000 else st["fee"]
        amt = tax * rate / 100
    elif st["feeType"] == "pre":
        amt = pre * st["fee"] / 100
    elif st["feeType"] == "incl":
        amt = incl * st["fee"] / 100
    else:
        amt = st["fee"]
    if st.get("extraPre"):
        amt += pre * st["extraPre"] / 100
    return min(amt, tax)

def fmt(n):
    return "¥" + f"{round(n):,}"

def num(x):
    return ("%g" % x)

def fee_text(st, t):
    if st["feeType"] == "none":
        return t["no_taxfree"]
    if st["id"] == "grandfront":
        return t["gf"]
    if st["feeType"] == "unknown":
        return t["unknown"]
    if st["fee"] == 0:
        return t["zero"]
    if "feeMin" in st:
        s = f"{num(st['feeMin'])}–{num(st['feeMax'])}% {t['of_pre']} ({t['range_note']})"
    elif st["feeType"] == "fixed":
        s = f"¥{num(st['fee'])}{t['per_receipt']}"
    elif st["feeType"] == "tax":
        s = f"{num(st['fee'])}% {t['of_tax']}"
    elif st["feeType"] == "pre":
        s = f"{num(st['fee'])}% {t['of_pre']} ({t['equiv'].format(x=num(round(st['fee']*100)/10))})"
    else:
        s = f"{num(st['fee'])}% {t['of_incl']} ({t['equiv'].format(x=num(round(st['fee']*110)/10))})"
    if st.get("extraPre"):
        s += "; " + t["extra"].format(x=num(st["extraPre"]))
    return s

def store_name(st, lang, l10n):
    if lang == "en":
        return st["en"]
    if lang == "zh-tw":
        return st["zh"]
    if lang == "ja":
        return st["jp"]
    entry = l10n.get(L10N_KEY[lang], {}).get(st["id"], {})
    return entry.get("n", st["en"])

def disc_note(st, lang, l10n):
    if lang == "zh-tw":
        return st.get("discZh", "—"), st.get("noteZh")
    entry = l10n.get(L10N_KEY.get(lang, ""), {}).get(st["id"], {}) if lang != "en" else {}
    disc = entry.get("d", st.get("discEn", "—"))
    note = entry.get("t", st.get("noteEn"))
    return disc, note

def render(st, lang, l10n, all_stores, addresses=None):
    t = T[lang]
    name = store_name(st, lang, l10n)
    fee = fee_text(st, t)
    title = t["title"].format(name=name)
    desc = t["desc"].format(name=name, fee=fee, checked=CHECKED)
    url = f"https://japantaxrefund.app/store/{lang}/{st['id']}"
    hreflangs = "\n".join(
        f'<link rel="alternate" hreflang="{HREFLANG[l]}" href="https://japantaxrefund.app/store/{l}/{st["id"]}">'
        for l in LANGS)
    src_label = t["src_official"] if st["src"] == "official" else t["src_reported"]
    if st["feeType"] == "unknown":
        src_label = t["src_unknown"] + " · " + src_label
    disc, note = disc_note(st, lang, l10n)
    rows = ""
    for amt in AMOUNTS:
        tax = amt - amt / 1.1
        f = fee_amt(st, amt)
        if st["feeType"] == "none":
            fee_cell, back_cell = "—", "—"
        elif f is None:
            fee_cell, back_cell = html.escape(t["unknown_cell"]), "—"
        else:
            fee_cell, back_cell = fmt(f), fmt(tax - f)
        rows += f"<tr><td>{fmt(amt)}</td><td>{fmt(tax)}</td><td>{fee_cell}</td><td><strong>{back_cell}</strong></td></tr>"
    steps = "".join(f"<li>{s}</li>" for s in t["steps"])
    popular_ids = ["donki", "uniqlo", "takashimaya", "matsukiyo", "bic"]
    by_id = {s["id"]: s for s in all_stores}
    popular = " · ".join(
        f'<a href="/store/{lang}/{pid}">{html.escape(store_name(by_id[pid], lang, l10n))}</a>'
        for pid in popular_ids if pid != st["id"])
    lang_nav = " · ".join(
        f'<a href="/store/{l}/{st["id"]}">{ {"en":"English","zh-tw":"繁體中文","zh-cn":"简体中文","ko":"한국어","ja":"日本語","th":"ไทย","vi":"Tiếng Việt","id":"Bahasa Indonesia"}[l] }</a>'
        for l in LANGS)
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "WebPage",
                         "name": title, "description": desc, "inLanguage": HREFLANG[lang],
                         "url": url, "datePublished": CHECKED}, ensure_ascii=False)
    at = ADDR_T[lang]
    addr = (addresses or {}).get(st["id"], {})
    addr_html = ""
    if addr.get("address_jp") or addr.get("official_url") or addr.get("taxfree_url"):
        import urllib.parse
        parts = [f"<h2>{at['addr_h']}</h2>"]
        if addr.get("store_jp_name"):
            parts.append(f"<p><strong>{html.escape(addr['store_jp_name'])}</strong></p>")
        if addr.get("address_jp"):
            q = urllib.parse.quote((addr.get("store_jp_name") or "") + " " + addr["address_jp"])
            parts.append(f"<p>{html.escape(addr['address_jp'])}<br><a href=\"https://www.google.com/maps/search/?api=1&query={q}\" target=\"_blank\" rel=\"noopener\">{at['maps']}</a></p>")
        if addr.get("taxfree_url"):
            parts.append(f'<p><a href="{html.escape(addr["taxfree_url"])}" target="_blank" rel="noopener">{at["taxfree"]}</a></p>')
        if addr.get("official_url"):
            parts.append(f'<p><a href="{html.escape(addr["official_url"])}" target="_blank" rel="noopener">{at["official"]}</a></p>')
        parts.append(f"<p class=\"meta\">{at['addr_note']}</p>")
        addr_html = "".join(parts)
    note_html = f"<h2>{t['note_h']}</h2><p>{html.escape(note)}</p>" if note else ""
    op_html = ""
    if st["id"] in OPERATORS:
        op_name, op_kind = OPERATORS[st["id"]]
        ot = OP_T[lang]
        op_html = f"<h2>{ot['h']}</h2><p>{ot[op_kind].format(op=op_name)}</p>"
    disc_html = f"<h2>{t['coupon_h']}</h2><p>{html.escape(disc)}</p>" if disc and disc != "—" else ""
    return f"""<!doctype html>
<html lang="{HREFLANG[lang]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
{hreflangs}
<link rel="alternate" hreflang="x-default" href="https://japantaxrefund.app/store/en/{st['id']}">
<meta property="og:type" content="website">
<meta property="og:title" content="{html.escape(title)}">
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
<h1>{html.escape(t['h1'].format(name=name))}</h1>
<p class="meta">{t['meta'].format(checked=CHECKED)}</p>
<h2>{t['fee_h']}</h2>
<p class="fee">{html.escape(fee)}</p>
<p class="meta">{src_label} · {t['checked'].format(checked=CHECKED)}</p>
<h2>{t['table_h']}</h2>
<table><tr><th>{t['col_amt']}</th><th>{t['col_tax']}</th><th>{t['col_fee']}</th><th>{t['col_back']}</th></tr>{rows}</table>
<p class="meta">{t['table_note']}</p>
{disc_html}{note_html}{op_html}{addr_html}
<div class="cta"><strong>{t['cta_text']}</strong><br><a href="/?lang={lang}">{t['cta']}</a></div>
<h2>{t['steps_h']}</h2>
<ol>{steps}</ol>
<p><strong>{t['popular']}:</strong> {popular}</p>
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
    addr_path = ROOT / "tools" / "store_addresses.json"
    addresses = json.loads(addr_path.read_text()) if addr_path.exists() else {}
    urls = []
    for lang in LANGS:
        d = PUB / "store" / lang
        d.mkdir(parents=True, exist_ok=True)
        for st in stores:
            (d / f"{st['id']}.html").write_text(render(st, lang, l10n, stores, addresses))
            urls.append(f"https://japantaxrefund.app/store/{lang}/{st['id']}")
    # sitemap: keep non-store urls, replace store urls
    sm = PUB / "sitemap.xml"
    existing = re.findall(r"<url>.*?</url>", sm.read_text(), re.S)
    keep = [u for u in existing if "/store/" not in u]
    store_entries = [f"  <url>\n    <loc>{u}</loc>\n    <changefreq>monthly</changefreq>\n    <priority>0.6</priority>\n  </url>" for u in urls]
    sm.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                  + "\n".join(keep + store_entries) + "\n</urlset>\n")
    # landing pages: popular store links
    popular_ids = ["donki", "uniqlo", "takashimaya", "matsukiyo", "bic"]
    by_id = {s["id"]: s for s in stores}
    for lang in LANGS:
        p = PUB / f"{lang}.html"
        s = p.read_text()
        if 'id="store-links"' in s:
            s = re.sub(r'<p id="store-links">.*?</p>\n?', "", s, flags=re.S)
        links = " · ".join(
            f'<a href="/store/{lang}/{pid}">{html.escape(store_name(by_id[pid], lang, l10n))}</a>'
            for pid in popular_ids)
        block = f'<p id="store-links"><strong>{T[lang]["popular"]}:</strong> {links}</p>\n'
        if '<div class="slot">' in s:
            s = s.replace('<div class="slot">', block + '<div class="slot">', 1)
        else:
            s = s.replace("</div></body>", block + "</div></body>", 1)
        p.write_text(s)
    print(f"generated {len(urls)} store pages, sitemap urls: {len(keep)+len(urls)}")

if __name__ == "__main__":
    main()
