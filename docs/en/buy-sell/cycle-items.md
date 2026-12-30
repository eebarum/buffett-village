# Choosing a price index (for industries not in the table)
Used by "Industries not in the table" in `cycles.md`. Find the row that fits the company's main product (main cycle) and main raw material (added cycle) and use **that item as it is**. Don't pick a different item each time. Item names are given as they appear in the Bank of Korea database.

Source: [Bank of Korea ECOS](https://ecos.bok.or.kr/), in dollars (`D`), monthly. Without a key, `https://ecos.bok.or.kr/api/StatisticSearch/sample/json/kr/1/10/<table>/M/<start YYYYMM>/<end YYYYMM>/<item code>/D` returns ten months at a time.

## Main: the price of what it sells (export price index, basic groups, `402Y014`)
For products sold mainly at home (cement, rebar and so on), use the same item in the producer price index (basic groups).

| What the company mainly makes | Item | Code |
|---|---|---|
| Steel plate and sheet (hot-rolled, heavy plate) | 열연강판 | 307125AA |
| Cold-rolled and coated sheet | 냉간압연강재 | 307131AA |
| Rebar and bars | 철근및봉강 | 307121AA |
| Steel pipe | 철강관 | 307127AA |
| Copper smelting and products | 동제련,정련및합금제품 | 307211AA |
| Zinc and lead smelting | 연및아연제련,정련및합금제품 | 307213AA |
| Aluminium rolling and extrusion | 알루미늄1차제품 | 307222AA |
| Basic olefins (ethylene, propylene) | 지방족기초유분 | 305111AA |
| Aromatics (benzene, xylene) | 방향족기초유분 | 305112AA |
| Synthetic rubber | 합성고무 | 305212AA |
| Polyester, nylon, aramid, tyre cord, spandex | 화학섬유 | 305311AA |
| Yarn | 천연및화학섬유사 | 302111AA |
| Fabric | 천연및화학섬유직물 | 302121AA |
| Refining (petrol, diesel) | 경유 | 304125AA |
| Lubricants | 윤활유및그리스 | 304131AA |
| Tyres | 타이어및튜브 | 305811AA |
| Paper (printing paper) | 인쇄용지 | 303221AA |
| Cement | 시멘트 | 306221AA |
| Fertiliser | 비료및질소화합물 | 305511AA |
| Paint | 도료 | 305611AA |
| Plastic film and sheet | 플라스틱1차제품 | 305711AA |
| Display panels | LCD평판디스플레이 | 309211AA |
| Printed circuit boards | 인쇄회로기판및실장기판 | 309311AA |
| Capacitors and other electronic parts | 축전기,저항기,전자코일및변성기 | 309321AA |
| Batteries | 전지 | 310131AA |
| Wire and cable | 전선및케이블 | 310141AA |
| Transformers | 변압기 | 310121AA |
| Construction machinery | 건설및광물처리기계 | 311212AA |
| Machine tools | 금속가공용기계 | 311221AA |
| Car parts | 자동차부분품 | 312132AA |

- A plastic resin maker (polyethylene, polypropylene) uses the petrochemicals row in `cycles.md`, not this table. So does any industry that has its own row there, such as memory chips, shipping or copper mining.

## Added: the price of what it buys (import price index, basic groups, `401Y015`)
Crude oil, copper and corn have rows in `cycles.md`; use those.

| Main raw material | Item | Code |
|---|---|---|
| Iron ore | 철광석 | 201211AA |
| Coal (coking and thermal) | 유연탄 | 201112AA |
| Pulp | 펄프 | 303211AA |
| Natural rubber | 천연고무 | 101134AA |
| Naphtha | 나프타 | 304121AA |
| Plastic resins (PET chips and the like) | 합성수지 | 305211AA |

## Other countries ⚗
For a US company choose the same way from the Bureau of Labor Statistics producer price indexes by industry; for other countries, from the item-level producer price indexes of the statistics office or central bank. This hasn't been tried on a real company yet; say so on the card. If the source won't open, write `No source`.
