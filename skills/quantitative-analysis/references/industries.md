# 업종 분류와 비교할 회사 고르기
업종은 뉴욕대 [다모다란 교수의 업종 94개](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datacurrent.html)로만 나눈다. 전 세계 상장사 약 4만 8천 곳이 회사마다 어느 업종인지 적혀 있고, 업종 평균값도 같은 이름으로 나온다. 해마다 1월에 새로 나온다. 이름을 새로 짓거나 다른 분류와 섞지 않는다.

## 1. 업종 정하기
1. `python3 scripts/industry.py <종목코드> --data data/`를 돌린다. 업종, 같은 나라 같은 업종 회사, 업종 값이 나온다. 미국은 영문 코드(`KO`), 다른 나라는 시장까지 적는다(`005930.KS`, `002714.SZ`). 홍콩에도 상장된 중국 회사는 본토 종목코드로 찾는다.
2. 이익이 가장 많이 나는 사업이 그 업종과 다르면 아래 표에서 맞는 업종으로 바꾸고 보고서에 이유를 한 줄 적는다. 예: 파일은 삼성전자를 컴퓨터·스마트폰으로 적지만 이익이 반도체에서 가장 많이 난 해라면 반도체로 본다. 목원식품은 식품 제조로 적혀 있지만 돼지를 길러 판다면 농업·축산이다.
3. 파일에 없거나 내려받지 못하면 회사가 가장 많이 버는 사업으로 표에서 고르고 `직접 고름`이라고 적는다.
4. 한 번 정한 업종은 다음 분석에서도 그대로 쓴다. 바꾸면 바꾼 이유를 적는다.

## 2. 비교할 회사 고르기
같은 회사를 다시 분석해도 같은 비교 회사가 나오도록 이 순서를 지킨다.
1. 그 회사가 공시에서 **스스로 경쟁사로 이름을 적은** 상장사.
2. 그중 같은 나라에 상장됐고 이익의 대부분을 같은 사업에서 버는 곳만 남긴다.
3. 3곳이 안 되면 도구가 보여 준 '같은 나라 같은 업종' 목록에서 매출이 이 회사와 가장 가까운 순서로 채운다. 매출이 이 회사의 10분의 1보다 작은 곳은 뺀다. 목록에 있는 다른 회사를 통째로 거느린 지주회사도 같은 숫자를 두 번 세게 되므로 뺀다(예: 크리스챤 디올은 LVMH의 모회사다).
4. 3곳이 넘으면 매출이 큰 순서로 3곳. 2곳도 안 되면 업종 표의 값을 쓰고 미국 회사 숫자라고 밝힌다.
5. 보고서에 회사 이름, 고른 이유(회사가 적음 / 같은 업종), 몇 년 숫자인지 적는다. 결과를 보고 비교 회사를 바꾸지 않는다.

## 3. 업종 94개
'사이클 줄'은 `buy-sell`의 `references/cycles.md`에서 볼 줄이다. 비어 있으면 표에 맞는 줄이 아직 없다는 뜻이다. 사이클이 없는 업종이라는 뜻은 아니다.

| 업종 | 파일에 적힌 이름 | 사이클 줄 |
|---|---|---|
| 광고 | Advertising |  |
| 항공우주·방산 | Aerospace/Defense |  |
| 항공사 | Air Transport |  |
| 의류 | Apparel |  |
| 자동차 회사 | Auto & Truck |  |
| 자동차 부품 | Auto Parts |  |
| 대형 은행·금융지주 | Bank (Money Center) | 은행(나라별) |
| 지방·중소 은행 | Banks (Regional) | 은행(나라별) |
| 술 | Beverage (Alcoholic) |  |
| 음료 | Beverage (Soft) |  |
| 방송 | Broadcasting |  |
| 증권·투자은행 | Brokerage & Investment Banking | 증권 |
| 건축 자재 | Building Materials | 주택 건설(미국 회사) |
| 기업·생활 서비스 | Business & Consumer Services |  |
| 케이블 방송 | Cable TV |  |
| 기초 화학 | Chemical (Basic) |  |
| 종합 화학 | Chemical (Diversified) |  |
| 특수 화학 | Chemical (Specialty) |  |
| 석탄 | Coal & Related Energy |  |
| IT 서비스 | Computer Services |  |
| 컴퓨터·스마트폰·주변기기 | Computers/Peripherals |  |
| 시멘트·건설 자재 | Construction Supplies |  |
| 여러 사업을 가진 회사 | Diversified |  |
| 바이오 | Drugs (Biotechnology) |  |
| 제약 | Drugs (Pharmaceutical) |  |
| 교육 | Education |  |
| 전기 장비 | Electrical Equipment |  |
| 가전 | Electronics (Consumer & Office) |  |
| 전자 부품 | Electronics (General) |  |
| 건설·엔지니어링 | Engineering/Construction |  |
| 콘텐츠·엔터 | Entertainment |  |
| 폐기물·환경 | Environmental & Waste Services |  |
| 농업·축산 | Farming/Agriculture | 돼지, 소·돼지·닭, 계란 |
| 카드·캐피탈·결제 | Financial Svcs. (Non-bank & Insurance) | 신용 |
| 식품 제조 | Food Processing | 기르는 고기면 농업·축산 줄 |
| 식자재 유통 | Food Wholesalers |  |
| 가구·생활용품 | Furn/Home Furnishings |  |
| 신재생 에너지 | Green & Renewable Energy |  |
| 의료기기 | Healthcare Products |  |
| 의료 지원 서비스 | Healthcare Support Services |  |
| 의료 정보·기술 | Heathcare Information and Technology |  |
| 주택 건설 | Homebuilding | 주택 건설(미국 회사) |
| 병원 | Hospitals/Healthcare Facilities |  |
| 호텔·카지노 | Hotel/Gaming |  |
| 화장품·생활용품 | Household Products |  |
| 정보 서비스 | Information Services |  |
| 종합 보험 | Insurance (General) | 이익이 가장 큰 보험 줄 |
| 생명보험 | Insurance (Life) | 생명보험 |
| 손해보험 | Insurance (Prop/Cas.) | 손해보험·화재보험 |
| 자산운용 | Investments & Asset Management |  |
| 기계 | Machinery |  |
| 금속·광산 | Metals & Mining | 구리, 리튬 |
| 사무용품·서비스 | Office Equipment & Services |  |
| 종합 석유 | Oil/Gas (Integrated) | 원유 |
| 석유·가스 생산 | Oil/Gas (Production and Exploration) | 원유, 천연가스 |
| 송유관·가스 수송 | Oil/Gas Distribution |  |
| 유전 장비·서비스 | Oilfield Svcs/Equip. | 원유 |
| 포장재 | Packaging & Container |  |
| 종이·목재 | Paper/Forest Products |  |
| 전력 | Power |  |
| 금·은 광산 | Precious Metals | 금 |
| 출판·신문 | Publishing & Newspapers |  |
| 리츠 | R.E.I.T. |  |
| 부동산 개발 | Real Estate (Development) | 부동산(중국 회사) |
| 종합 부동산 | Real Estate (General/Diversified) | 부동산(중국 회사) |
| 부동산 운영·중개 | Real Estate (Operations & Services) |  |
| 레저 | Recreation |  |
| 재보험 | Reinsurance | 재보험 |
| 외식 | Restaurant/Dining |  |
| 자동차 판매 | Retail (Automotive) |  |
| 건축 자재 판매점 | Retail (Building Supply) |  |
| 도매 유통 | Retail (Distributors) |  |
| 종합 소매 | Retail (General) |  |
| 식료품점·편의점 | Retail (Grocery and Food) |  |
| 상가 리츠 | Retail (REITs) |  |
| 전문점 | Retail (Special Lines) |  |
| 타이어·고무 | Rubber& Tires |  |
| 반도체 | Semiconductor | 메모리 회사면 메모리 반도체 |
| 반도체 장비 | Semiconductor Equip | 메모리 반도체 줄을 참고로만 |
| 해운·조선 | Shipbuilding & Marine | 해운(배를 굴리는 회사만) |
| 신발 | Shoe |  |
| 게임·인터넷 플랫폼 | Software (Entertainment) |  |
| 인터넷 소프트웨어 | Software (Internet) |  |
| 기업용 소프트웨어 | Software (System & Application) |  |
| 철강 | Steel |  |
| 이동통신 | Telecom (Wireless) |  |
| 통신 장비 | Telecom. Equipment |  |
| 통신 서비스 | Telecom. Services |  |
| 담배 | Tobacco |  |
| 물류·운송 | Transportation |  |
| 철도 | Transportation (Railroads) | 화물(미국 회사) |
| 트럭 운송 | Trucking | 화물(미국 회사) |
| 종합 전기·가스 | Utility (General) |  |
| 수도 | Utility (Water) |  |
