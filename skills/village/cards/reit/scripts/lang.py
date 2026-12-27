"""카드 글을 영어로 바꾼다. 카드를 한국어로 다 만든 뒤, 글 조각마다 표에서 찾아 바꾼다.
- data/en.json: 글 조각 → 영어. 숫자 자리는 한국어 쪽에 #, 영어 쪽에 {0} {1} … (달 이름은 {1:mon}).
- 아래 RULES: 이름이 끼어 있는 문장(정규식).
- 표에 없는 조각은 한국어 그대로 둔다(회사·ETF 이름 등). python3 lang.py card.html 로 안 바뀐 조각을 볼 수 있다."""
import re, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
NUM = r'[−\-+]?\d[\d,]*\.?\d*'
MON = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
HAN = re.compile(r'[가-힣]')
_T = None
NAME = {}   # 한국어 회사 이름 → 티커. etf.py가 채운다
RESOLVE = None   # 한국 ETF·한국 회사 이름 → 영어 이름을 찾아 주는 함수. etf.py가 넣는다
def nm(x):
    x = x.strip()
    if x in NAME: return NAME[x]
    e = RESOLVE(x) if RESOLVE and HAN.search(x) and len(x) <= 40 else None
    if e: NAME[x] = e
    return e or x

IDX = {'항셍테크': 'Hang Seng TECH', '항셍중국기업(H주)': 'Hang Seng China Enterprises', '중국 CSI300': 'CSI 300', '중국 CSI500': 'CSI 500',
       '중국 STAR50': 'STAR 50', '중국 과창판50': 'STAR 50', '중국 차이넥스트': 'ChiNext', '중국 창업판': 'ChiNext', 'MSCI 인도': 'MSCI India',
       'MSCI 중국': 'MSCI China', '중국 인터넷': 'CSI China Internet', '독일 DAX': 'DAX', '일본': 'Japan', '코스피200': 'KOSPI 200'}
SECT = {'정보기술': 'Technology', '경기소비재': 'Consumer discretionary', '산업재': 'Industrials', '통신서비스': 'Communication', '금융': 'Financials',
        '헬스케어': 'Health care', '소재': 'Materials', '필수소비재': 'Consumer staples', '에너지': 'Energy', '유틸리티': 'Utilities', '부동산': 'Real estate', '기타': 'Other'}
VERD = {'싼 편': 'on the cheap side', '비싼 편': 'on the expensive side', '중간': 'middle', '바닥 근처': 'near the low'}
RATE = {'국고채': 'Korea Treasury', '미국 국채': 'US Treasury', '회사채(AA-)': 'Korea corporate (AA-)', 'CD': 'CD'}
idx = lambda k: IDX.get(k, k)


# ── 지주사 카드 ──
def won(s):
    def f(m):
        v=float(m[2].replace(',','')); sg='-' if m[1] else ''
        if m[3]=='조': return f'{sg}₩{v:g}tn'
        return f'{sg}₩{v/10:,.1f}bn' if v>=10 else f'{sg}₩{v*100:,.0f}m'
    return re.sub(r'([−\-])?([\d,]+\.?\d*)(조|억) 원',f,s)
MW=r'[−\-]?[\d,]+\.?\d*(?:조|억) 원'
HOLD=[
    (r'^('+MW+r')$', lambda m: won(m[1])),
    (r'^지분 (\d+)% · (장부 값 )?('+MW+r')$', lambda m: f'Stake {m[1]}% · {"book value " if m[2] else ""}{won(m[3])}'),
    (r'^(?:총자산 ('+MW+r'))?(?: · )?(?:(한 해 순이익|순손실) ('+MW+r'))?$', lambda m: ' · '.join(([f'Total assets {won(m[1])}'] if m[1] else [])+([('Net profit for the year ' if m[2]=='한 해 순이익' else 'Net loss ')+won(m[3])] if m[2] else []))),
    (r'^시가총액 ('+MW+r') · 가진 것 ('+MW+r')$', lambda m: f'Market value {won(m[1])} · What it owns {won(m[2])}'),
    (r'^상장 자회사 지분을 오늘 주가로 친 값입니다\. 이 회사의 시가총액은 ('+MW+r')입니다\.(?: 지주사 혼자 진 빚은 ('+MW+r')입니다\.)?$', lambda m: f"Listed subsidiary stakes at today's prices. The company's market value is {won(m[1])}."+(f" The holding company's own debt is {won(m[2])}." if m[2] else '')),
    (r'^그 밖 (\d+)곳$', lambda m: f'{m[1]} others'), (r'^(\d+)곳$', lambda m: f'{m[1]} companies'),
    (r'^배당 ([\d.]+)%$', lambda m: f'Dividend {m[1]}%'),
    (r'^([\d,]+)원 \((\d+)년\)$', lambda m: f'{m[1]} won ({m[2]})'),
    (r'^(\d+)년 말보다 주식 수$', lambda m: f'Share count vs end of {m[1]}'),
    (r'^⚠ 가진 지분의 (\d+)%가 비상장이거나 주가를 못 넣은 회사입니다\. 장부에 적힌 값이라 실제 값과 다를 수 있습니다\.$', lambda m: f'⚠ {m[1]}% of its holdings are unlisted or could not be priced. They are at book value, which can differ from real value.'),
    (r'^⚠ (.+) 한 곳이 가진 지분의 (\d+)%입니다\. 사실상 이 회사를 싸게 사는 셈입니다\.$', lambda m: f'⚠ {m[1]} alone is {m[2]}% of its holdings. In effect this is a cheaper way to own that company.'),
    (r'^가진 지분의 (\d+)%가 비상장 회사입니다\. 비상장 회사는 장부에 적힌 값밖에 알 수 없어, 가진 것의 값을 믿을 만하게 낼 수 없습니다\.$', lambda m: f'{m[1]}% of its holdings are unlisted companies. Only their book value is known, so the value of what it owns cannot be stated reliably.'),
    (r'^기록이 (\d+)달뿐이라 지금 할인율이 넓은 편인지 견줄 과거가 없습니다\.$', lambda m: f'Only {m[1]} months of record, so there is no past to compare the current discount with.'),
    (r'^지난 10년 가운데 (\d+)달은 시가총액이 계산한 가진 것보다 컸습니다\. 비상장 자회사나 지주사가 직접 하는 사업이 장부 값으로만 들어가 가진 것이 작게 나오는 회사라, 이 자로는 잴 수 없습니다\.$', lambda m: f'In {m[1]} months of the past 10 years, market value was above the calculated value of what it owns. Unlisted subsidiaries or its own businesses enter only at book value and make what it owns look small, so this ruler does not work here.'),
    (r'^다른 회사 지분이 가진 것의 (\d+)%뿐입니다\. 지주사라기보다 직접 사업을 하는 회사라, 이 자로는 잴 수 없습니다\. 매수매도분석으로 보세요\.$', lambda m: f'Stakes in other companies are only {m[1]}% of what it owns. It runs its own business rather than holding others, so this ruler does not work. Use the buy-sell skill.'),
    (r'^상장 자회사 중 주가를 맞춰 넣지 못한 곳이 장부 값으로 (\d+)%입니다\. 틀린 숫자를 내는 대신 비워 둡니다\.$', lambda m: f'Listed subsidiaries that could not be priced make up {m[1]}% of book value. Left blank rather than showing a wrong number.'),
    (r'^사업보고서 \((\d+)\.12\)에 회사가 적은 숫자 그대로입니다\. 총자산과.*$', lambda m: f"Figures as the company wrote them in its {m[1]} annual report. Total assets and net profit are for the whole company; the holding company's share is its stake. Net profit is one year's figure and may include one-off gains or losses. No value was estimated from these figures."),
    (r'^사업보고서 \((\d+)\.12\)의 지분에 오늘 주가를 곱했습니다\..*$', lambda m: f"Holdings from the {m[1]} annual report times today's prices. Stakes bought or sold since are not included. Unlisted companies stay at book value and are not estimated. The holding company's own businesses and brand royalties are also only at book value, so a company with large ones looks smaller than it is. Bottom row = the holding company's own equity − book value of its stakes."),
    (r'^출처: 지분', lambda m: 'Sources: holdings, book values, share counts and dividends from annual reports on DART; prices from Yahoo; subsidiary market values from Naver.'),
]

REIT=[
    (r'^펀드 지분 ('+MW+r')\(가진 것의 (\d+)%\)$', lambda m: f'Fund stakes {won(m[1])} ({m[2]}% of what it owns)'),
    (r'^(오르막|정상 근처|내리막|골짜기 근처|Upslope|Near the top|Downslope|Near the valley) · (채권으로 돈 빌리기가 쉬워지는 중|쉬워지던 것이 멈추는 중|채권으로 돈 빌리기가 어려워지는 중|어려워지던 것이 멈추는 중) · 회사채와 국고채 차이 ([\d.]+)%p\. .*$', lambda m: {'오르막':'Upslope','정상 근처':'Near the top','내리막':'Downslope','골짜기 근처':'Near the valley'}.get(m[1],m[1])+' · '+{'채권으로 돈 빌리기가 쉬워지는 중':'borrowing with bonds is getting easier','쉬워지던 것이 멈추는 중':'the easing is stalling','채권으로 돈 빌리기가 어려워지는 중':'borrowing with bonds is getting harder','어려워지던 것이 멈추는 중':'the tightening is stalling'}[m[2]]+f' · corporate minus Treasury yield {m[3]}%p. It tracks high-grade bonds, so it moves later and less than what REITs face'),
    (r'^🏦 리츠 금리 (?:사이클|cycle) · (\d{4}-\d{2})$', lambda m: f'🏦 REIT rate cycle · {m[1]}'),
    (r'^한 주의 순자산 ([\d,]+)원 · 주가 ([\d,]+)원 · 시가총액 ('+MW+r')$', lambda m: f'Net assets per share ₩{m[1]} · price ₩{m[2]} · market value {won(m[3])}'),
    (r'^건물 값 ('+MW+r')\(감정평가\. 장부에는 산 값 ('+MW+r')\) · (.+)$', lambda m: f'Building value {won(m[1])} (appraised; booked at cost {won(m[2])}) · {_fd(m[3])}'),
    (r'^건물 값 ('+MW+r')\(회사가 감정가와 장부 값이 거의 같다고 적음\) · (.+)$', lambda m: f'Building value {won(m[1])} (the company states appraised value is close to book) · {_fd(m[2])}'),
    (r'^건물 값 ('+MW+r')\(장부에 시세로 적음\) · (.+)$', lambda m: f'Building value {won(m[1])} (booked at market value) · {_fd(m[2])}'),
    (r'^(이자와 보증금 포함\. )?(?:그중 담보 없이 빌린 시장 빚 ('+MW+r')\. ?)?(?:환헤지로 내줄 돈 ('+MW+r')\. ?)?가진 현금 ('+MW+r')\.(?: 대출과 채권을 한 줄로 적어 나눌 수 없음\.)?$', lambda m: ('Includes interest and deposits. ' if m[1] else '')+(f'Unsecured market debt {won(m[2])}. ' if m[2] else '')+(f'Owed on currency hedges {won(m[3])}. ' if m[3] else '')+f'Cash on hand {won(m[4])}.'+(' Loans and bonds are reported on one line and cannot be split.' if '나눌 수 없음' in m[0] else '')),
    (r'^지난 12달 배당 ([\d,]+)원 ÷ 주가\. 건물을 판 돈으로 준 배당이 섞였을 수 있음$', lambda m: f'Dividends of ₩{m[1]} over the past 12 months ÷ price. Some may have come from selling a building'),
    (r'^보고서를 낸 뒤 주식 수가 바뀌었습니다\(보고서 ([\d,]+)만 주, 지금 시가총액으로는 ([\d,]+)만 주쯤\)\. .*$', lambda m: f'The share count changed after the report ({m[1]}0 thousand in the report, about {m[2]}0 thousand by today\'s market value). Net assets per share cannot be recomputed, so it is left blank.'),
    (r'^주요 세입자: (.+)$', lambda m: 'Main tenants: '+m[1]),
    (r'^자료를 받지 못했습니다: (.+)$', lambda m: 'Could not fetch the data: '+m[1]),
]
def _fd(x):
    m=re.match(r'감정평가일 (\d{4}-\d{2})(?: ~ (\d{4}-\d{2}))?$',x)
    return (f'appraised {m[1]}'+(f' to {m[2]}' if m[2] else '')) if m else 'appraisal date not read'
USD=r'[\d,]+\.?\d*(?:조|억|만) 달러'
def usd(x):
    m=re.match(r'([\d,]+\.?\d*)(조|억|만) 달러',x); v=float(m[1].replace(',',''))*{'조':1e12,'억':1e8,'만':1e4}[m[2]]
    return f'${v/1e12:,.2f}tn' if v>=1e12 else f'${v/1e9:,.1f}bn' if v>=1e9 else f'${v/1e6:,.0f}m'
USREIT=[
    (r'^⚠ 마지막 사업보고서 뒤 큰 인수·합병을 마쳤다고 공시했습니다\((\d{4}-\d\d-\d\d)\)\. 시가총액·빚·임대료 칸은 그 전 숫자입니다$', lambda m: f'⚠ It reported completing a large acquisition or merger after its last annual report ({m[1]}). The market cap, debt and rent figures are from before that'),
    (r'^⚠ 마지막 사업보고서 뒤 주식 수가 (\d+)% 바뀌었습니다\(합병이나 증자\)\. 빚·임대료 칸은 그 전 숫자입니다$', lambda m: f'⚠ The share count has changed {m[1]}% since the last annual report (a merger or a share issue). The debt and rent boxes show the earlier figures'),
    (r'^('+USD+r')$', lambda m: usd(m[1])),
    (r'^주가 ([\d,.]+)달러(?: · 시가총액 ('+USD+r'))?$', lambda m: f'Price ${m[1]}'+(f' · market value {usd(m[2])}' if m[2] else '')),
    (r'^지난 12달 배당 ([\d.]+)달러 ÷ 주가\. 한 번짜리 특별배당은 뺐습니다$', lambda m: f'Dividends of ${m[1]} over the past 12 months ÷ price. One-off special dividends are left out'),
    (r'^⚠ 최근 2년 안에 배당을 줄였습니다 \(([\d.]+)달러 → ([\d.]+)달러\)$', lambda m: f'⚠ The dividend was cut within the past two years (${m[1]} → ${m[2]})'),
    (r'^⚠ 번 현금보다 배당이 많습니다 \((\d{4})년, 번 현금 100 가운데 (\d+)\)$', lambda m: f'⚠ Dividends exceed operating cash ({m[1]}: {m[2]} of every 100)'),
    (r'^장부 값 기준\((\d{4}-\d{2})\)\. 미국 리츠는 건물을 산 값으로 적습니다$', lambda m: f'At book value ({m[1]}). US REITs carry buildings at cost'),
    (r'^(오르막|정상 근처|내리막|골짜기 근처|Upslope|Uphill|Near the top|Downslope|Downhill|Near the valley|Near the bottom) · (채권으로 돈 빌리기가 쉬워지는 중|쉬워지던 것이 멈추는 중|채권으로 돈 빌리기가 어려워지는 중|어려워지던 것이 멈추는 중) · 낮은 등급 회사채와 국채 차이 ([\d.]+)%p\s*$', lambda m: {'오르막':'Uphill','정상 근처':'Near the top','내리막':'Downhill','골짜기 근처':'Near the bottom'}.get(m[1],m[1])+' · '+{'채권으로 돈 빌리기가 쉬워지는 중':'borrowing with bonds is getting easier','쉬워지던 것이 멈추는 중':'the easing is stalling','채권으로 돈 빌리기가 어려워지는 중':'borrowing with bonds is getting harder','어려워지던 것이 멈추는 중':'the tightening is stalling'}[m[2]]+f' · high-yield minus Treasury spread {m[3]}%p'),
]
RULES = USREIT + REIT + HOLD + [
    (r'^같은 종류 중 가장 싼 곳: (.+) ([\d.]+%)$', lambda m: f'Cheapest of its kind: {nm(m[1])} {m[2]}'),
    (r'^적자: (.+)$', lambda m: 'Losing money: ' + names(m[1])),
    (r'^상장 (\d+)년 안 됨: (.+)$', lambda m: f'Listed under {m[1]} years: {names(m[2])}'),
    (r'^([A-Z.\-]{1,6}) (' + NUM + r'%)일 때 (' + NUM + r'%)$', lambda m: f'{m[1]} {m[2]}, this ETF {m[3]}'),
    (r'^([A-Z.\-]{1,6}) (' + NUM + r'%)일 때 (' + NUM + r')배로$', lambda m: f'{m[1]} {m[2]}, this ETF {m[3]}x'),
    (r'^지수 (' + NUM + r'%)일 때 (' + NUM + r'%)$', lambda m: f'Index {m[1]}, this ETF {m[2]}'),
    (r'^(' + NUM + r')배로$', lambda m: f'{m[1]}x'),
    (r'^(Nifty\d+)과 담은 회사가 많이 겹치는 MSCI 인도 지수로 어림했습니다\. (.*)$', lambda m: f'Estimated with the MSCI India index, which holds mostly the same companies as {m[1]}. ' + tr(m[2])),
    (r'^(.+?) 지수의 PBR입니다\. (\S+) 값이고, 중국 투자 사이트 단주안\(蛋卷\)의 공개 자료입니다\.\s*(.*)$',
     lambda m: f'P/B of the {idx(m[1])} index as of {m[2]}, from Danjuan, a Chinese investing site (public data). ' + fx(m[3])),
    (r'^따르는 지수와 많이 겹치는 (.+?) 지수의 기록으로 어림했습니다\.$', lambda m: f'Estimated with the record of the {idx(m[1])} index, which overlaps heavily with the index this ETF follows.'),
    (r'^담은 회사가 많이 겹치는 코스피(\d+)의 PBR\(한국거래소\)로 어림했습니다\.$', lambda m: f'Estimated with the P/B of KOSPI {m[1]} (Korea Exchange), which holds mostly the same companies.'),
    (r'^코스피(\d+) 기록으로 어림 \(담은 회사가 거의 같음\)$', lambda m: f'Estimated with the KOSPI {m[1]} record (nearly the same companies)'),
    (r'^한국거래소가 낸 (.+?) ?지수의 PBR입니다\. 지금 값은 (\d+)년 (\d+)월 PBR에 그 뒤 가격 변화를 곱했습니다\.$',
     lambda m: f'P/B of the {kr(m[1])} index, published by Korea Exchange. Today\'s value is the {MON[int(m[3])]} {m[2]} P/B times the price change since.'),
    (r'^한국은 반도체처럼 업황을 타는 회사가 많아 이익 대신 재산으로 잽니다\. 한국거래소가 낸 코스피(\d+)의 PBR이고, 지금 값은 (\d+)년 (\d+)월 PBR에 그 뒤 가격 변화를 곱했습니다\.$',
     lambda m: f'Korea has many cyclical companies such as chipmakers, so this is measured by net assets, not earnings. It is the P/B of KOSPI {m[1]} from Korea Exchange; today\'s value is the {MON[int(m[3])]} {m[2]} P/B times the price change since.'),
    (r'^일본거래소가 달마다 내는 프라임 시장\(큰 회사 약 ([\d,]+)곳\) 전체의 PBR입니다\. 이 ETF가 따르는 지수와 담은 회사가 조금 다릅니다\. 지금 값은 (\d+)년 (\d+)월 값에 그 뒤 닛케이(\d+) 변화를 곱했습니다\.\s*(.*)$',
     lambda m: f'P/B of the whole Tokyo Prime market (about {m[1]} large companies), published monthly by Japan Exchange. Its companies differ a little from this ETF\'s index. Today\'s value is the {MON[int(m[3])]} {m[2]} figure times the change in the Nikkei {m[4]} since. ' + fx(m[5])),
    (r'^(\d+)달 동안 (.+?) (\d+)(년|일) 이자와 이 ETF가 같이 움직인 폭으로 쟀습니다\.( 환율이 움직인 몫은 빼고 쟀습니다\.)?$',
     lambda m: f'Measured from how this ETF moved with the {RATE.get(m[2], m[2])} {m[3]}-{"year" if m[4] == "년" else "day"} rate over {m[1]} months.' + (' Currency moves were taken out.' if m[5] else '')),
    (r'^(.+?) (\d+)(년|일) 이자$', lambda m: f'{RATE.get(m[1], m[1])} {m[2]}-{"year" if m[3] == "년" else "day"} rate'),
    (r'^이 ETF는 기록이 짧아, 같은 지수를 따르는 (.+?)[가이] 실제로 준 배당 기록으로 쟀습니다\.\s*(.*)$',
     lambda m: f'This ETF\'s record is short, so it was measured with dividends actually paid by {m[1].replace("슈왑 미국 배당 ETF(SCHD)", "SCHD")}, which follows the same index. ' + tr(m[2])),
    (r'^(' + '|'.join(map(re.escape, SECT)) + r') (' + NUM + r'%)$', lambda m: f'{SECT[m[1]]} {m[2]}'),
    (r'^([\d,]+)원 · (싼 편|비싼 편|중간|바닥 근처)$', lambda m: f'{m[1]} won · {VERD[m[2]]}'),
    (r'^(오르막|정상 근처|내리막|골짜기 근처) · (.+)$', lambda m: f'{tr(m[1])} · {tr(m[2])}'),
    (r'^(\S+) (.+?) 사이클( \(시험 중\))? · (.+)$', lambda m: f'{m[1]} {tr(m[2])} cycle{" (trial)" if m[3] else ""} · {tr(m[4])}'),
    (r'^출처: 가격과 거래량', lambda m: 'Sources: prices and volume from Yahoo; dividends and share counts from annual reports on DART; market value from Naver.'),
    (r'^출처: ', lambda m: SRC),
    (r'^우선주 ([\d,]+)원 · 보통주 ([\d,]+)원$', lambda m: f'Preferred {m[1]} won · Common {m[2]} won'),
    (r'^우선주 ([\d,]+)원 · (.+?) ([\d,]+)원$', lambda m: f'Preferred {m[1]} won · {nm(m[2])} {m[3]} won'),
    (r'^(\d{4})년$', lambda m: m[1]),
    (r'^우선주 (\S+) \(한 주에 (\S+)\) · 보통주 (\S+) \(한 주에 (\S+)\)$', lambda m: f'Preferred {m[1]} ({m[2].replace("원", " won")} a share) · Common {m[3]} ({m[4].replace("원", " won")} a share)'),
    (r'^(.+?) 자체가 싼지$', lambda m: f'Whether {nm(m[1])} itself is cheap'),
    (r'^([\d조억만,. ]+) 원$', lambda m: m[1].replace('조', ' trillion').replace('억', '00 million').strip() + ' won'),
    (r'^이 회사는 우선주가 여럿입니다\((.+?)\)\. .*$', lambda m: f'This company has several preferred issues ({m[1]}). The annual report gives preferred dividends on one line only, so the past year\'s dividend from Naver is shown.'),
    (r'^괴리율은 날마다 종가로 계산하고', lambda m: 'The discount uses daily closing prices; past values are month-end. Near-the-widest line = the widest discount in 10 years ÷ 1.1. The watch and delisting thresholds (200,000 shares, 2 billion won) and the single-price auction threshold (500,000 shares) are from the Financial Services Commission\'s 2020 investor-protection plan for preferred shares. They may have changed; check the exchange rules.'),
    (r'^(\d{4}-\d\d-\d\d) 종가 기준$', lambda m: f'Closing prices of {m[1]}'),
]
FX = {'한국 돈으로 산 ETF라 그 나라 돈이 오르내린 만큼도 함께 움직입니다.': 'Bought in won, so it also moves with that country\'s currency.',
      '달러로 산 ETF라 그 나라 돈이 달러에 견줘 오르내린 만큼도 함께 움직입니다.': 'Bought in dollars, so it also moves with that country\'s currency against the dollar.',
      '엔화가 오르내린 만큼도 함께 움직입니다.': 'It also moves with the yen.',
      '엔화가 달러에 견줘 오르내린 만큼도 함께 움직입니다.': 'It also moves with the yen against the dollar.',
      '환율을 막아 둔 ETF입니다.': 'This ETF is currency-hedged.'}
SRC = ('Sources: US index P/E from Danjuan (reported earnings, year-end values checked against Prof. Shiller\'s data); Korean index P/B from Korea Exchange (KOSIS); '
       'China and India index P/B from Danjuan; Japan P/B from Japan Exchange; company accounts from DART and the SEC; Korean ETF holdings from WiseReport; fees, index names and dividends from Naver; '
       'Korean ETF total cost from the Korea Financial Investment Association; US fund fees and holdings from SEC filings; prices and exchange rates from Yahoo; interest rates and prices from the Bank of Korea and FRED; '
       'TSMC monthly sales from FinMind. Figures read by a person (DRAM, lithium carbonate, S&amp;P 500 earnings, shipbuilding, defense) are in originals.json with dates and sources.')
fx = lambda s: FX.get(s.strip(), tr(s) if s.strip() else '')
names = lambda x: ', '.join(nm(y) for y in x.split(', '))
def kr(k): return re.sub(r'^코스피', 'KOSPI ', k).replace('반도체', 'Semiconductor').replace('은행', 'Banks').replace('자동차', 'Autos').replace('철강', 'Steel').strip()

def table():
    global _T
    if _T is None:
        _T = json.load(open(os.path.join(HERE, '..', 'data', 'en.json'), encoding='utf-8')); _T.pop('설명', None)
    return _T
def fmt(en, nums):
    def f(m):
        v = nums[int(m[1])]
        return MON[int(v)] if m[2] == ':mon' and v.isdigit() and 1 <= int(v) <= 12 else v
    return re.sub(r'\{(\d+)(:mon)?\}', f, en)
def tr(s):
    """글 조각 하나를 영어로. 못 찾으면 그대로."""
    t = s.strip()
    if not t or not HAN.search(t): return s
    T = table()
    if t in T: return s.replace(t, T[t])
    nums = re.findall(NUM, t); key = re.sub(NUM, '#', t)
    if key in T: return s.replace(t, fmt(T[key], nums))
    for p, f in RULES:
        m = re.match(p, t, re.S)
        if m: return s.replace(t, f(m))
    if t in NAME: return s.replace(t, NAME[t])
    if re.search(r'[A-Z]{2,}, |, [A-Z]{2,}', t) and HAN.search(t):   # 티커 사이에 섞인 한국어 회사 이름
        return s.replace(t, ', '.join(NAME.get(x, x) for x in t.split(', ')))
    if t in SECT: return s.replace(t, SECT[t])
    if t in IDX: return s.replace(t, IDX[t])
    if not re.search(r'[.!?:·%]|니다|습니', t):   # 남은 것은 이름: 영어 이름을 찾아본다
        e = nm(t)
        if e != t: return s.replace(t, e)
    return s
def page(html):
    """다 만든 카드 HTML의 글을 영어로 바꾼다."""
    parts = re.split(r'(<style.*?</style>|<script.*?</script>)', html, flags=re.S)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r'>([^<>]*[가-힣][^<>]*)<', lambda m: '>' + tr(m[1]) + '<', parts[i])
    return ''.join(parts).replace('<html lang="ko"', '<html lang="en"')
def left(html):
    h = re.sub(r'<style.*?</style>|<script.*?</script>', '', html, flags=re.S)
    return sorted({t.strip() for t in re.findall(r'>([^<>]*[가-힣][^<>]*)<', h)})
if __name__ == '__main__':
    import sys
    for t in left(page(open(sys.argv[1], encoding='utf-8').read())): print(t)
