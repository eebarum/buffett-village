# Buffett Village

**English** | [한국어](README.ko.md)

**Most AI stock tools tell you what to buy. This one knows when to stop.**

Name a company, and Claude works through it in the order a value investor would. Most people find a cheap stock first and then look for reasons to like it. Buffett Village goes the other way: is it a good company, is it cheap, *why* is it cheap, and only then, is the price right.

<table>
<tr><th>Quality</th><th>Numbers</th><th>Buy/sell card</th></tr>
<tr><td valign="top"><a href="examples/quality.en.png"><img src="examples/quality.en.top.png" width="260" alt="Quality page for a fictional shipping company"></a></td><td valign="top"><a href="examples/report.en.png"><img src="examples/report.en.top.png" width="260" alt="Numbers page for a fictional shipping company"></a></td><td valign="top"><a href="examples/card.en.png"><img src="examples/card.en.top.png" width="260" alt="Buy/sell card page for a fictional shipping company"></a></td></tr>
</table>

*A fictional company with made-up numbers. Click a picture to see the whole page.*

## Five questions

| | Question | What it does |
|---|---|---|
| 1 | Is it a good company? | Looks for an edge rivals can't easily copy (a moat), and checks management's ability, interests and integrity |
| 2 | Which yardstick? | A company with an edge is measured by its future earnings. One without an edge, but with plenty of factories or ships, is measured against what it owns |
| 3 | Is it cheap? | Compares today's price with the company's own history |
| 4 | Why is it cheap? | Separates a rough patch from a broken business |
| 5 | Is now the time? | Checks whether the price has reached the rule's buy line, where the industry cycle stands, and whether people are scared |

If the company has neither an edge nor real assets, or looks broken at question 4, it stops there and tells you why. Investing terms are explained in plain words as they come up.

## Install

**Claude on the web or desktop**

1. Open **Plugins** in the sidebar ([claude.ai/plugins](https://claude.ai/plugins)).
2. Choose **Add → Add marketplace** and paste the address below.
3. Add `buffett` from the list. All four skills come with it.

```
https://github.com/eebarum/buffett-village
```

**Claude Code**: paste one line into your terminal. You need [Node.js](https://nodejs.org).

```
npx skills add eebarum/buffett-village
```

**On the free version of Claude**, there is nothing to set up. Claude finds and reads the company's reports one by one, so you usually see about the last six years. For a longer record, say "make it ten years". That takes more time and more of your free usage. ETF and REIT cards aren't available.

**On a paid plan**, turn on one setting, once.

Claude then gets ten years of numbers in one go. It is faster and also shows when the stock was cheap or expensive over those ten years. Paste `https://claude.ai/settings/capabilities` into your browser's address bar (on a phone, tapping it opens the app, which doesn't show this option). Under **Create and edit files**, turn on internet access (network egress), set the allowed websites to all, and start a new chat. On company accounts only an admin can change it.

**Getting a new version**: on claude.ai, open **Customize → Plugins**, choose **Check for updates** in the buffett-village menu (⋯), and start a new chat. From 0.22.1 on, you are told in one line when a new version is out. If you have 0.22.0 or older, check once yourself.

<details>
<summary>Other ways to install</summary>

**Inside Claude Code**

```
/plugin marketplace add eebarum/buffett-village
/plugin install buffett@buffett-village
```

To update later, run `/plugin marketplace update buffett-village`, then `/reload-plugins`.

**If the app has no "Add marketplace"**: download this repository, zip each of the four folders inside `skills`, and upload them one by one with **Add → Upload plugin**. You need all four. On a company account, an admin may have turned this off.

</details>

### DART key (free, once)

A key for Korea's disclosure system (DART) lets Claude read Korean filings quickly. Most things work without it.

| | Without a key |
|---|---|
| ETFs, preferred shares, US REITs | Works. No key is used |
| Korean REITs, holding companies | Works, but a company seen for the first time takes more than 10 minutes |
| Asset-rich stocks | Does not work |

To get one: sign up at [opendart.fss.or.kr](https://opendart.fss.or.kr), request an API key, and you receive a 40-character key by email. Tell Claude "my DART key is …" when you use it. Claude uses it only while running and does not write it into files or replies.

## Use

```
buffett village Coca-Cola
```

It asks one thing at a time.

1. **What should we look at?** Full analysis, qualitative, quantitative, or the buy/sell card.
2. **What yearly return do you want?** The higher you set it, the cheaper the price you wait for. The qualitative analysis doesn't need it, so it won't ask.

To skip the questions, add the answers:

```
buffett village Coca-Cola 10% full analysis
```

From year 11 on, companies are assumed to grow 3% a year forever. To change that, add `terminal growth 2%` (0 to 4%).

- In Claude Code you can also type `/buffett:village Coca-Cola`.
- It answers in the language you write in. The card comes in English and Korean.
- US companies are read from SEC filings, Korean companies from DART. A free DART key makes Korean companies, holding companies, asset-rich stocks and Korean REITs much faster; see "DART key" above.
- In Claude Code the card prints as text and opens as a picture in your browser. In the Claude app it shows in the chat.
- It reads a lot of filings, so it uses a fair amount of your quota. One company at a time works best.

### ETFs

```
etf analysis SPY SCHD 069500
```

Give a US ticker or a Korean code or name. Indexes are measured by P/E, baskets of companies by adding up each holding's net assets (P/B), dividend funds by yield, bond funds by how far they move when rates change. Gold, crypto, currencies, leveraged and covered-call funds get no cheap-or-expensive verdict. When numbers don't match a second source the card says "not verified"; when the record is too short it says "cannot measure". Official filings come first (SEC, DART, Korea Exchange, KOFIA); where none exist the card names the public source it used. Cheap does not mean buy.

### Korean preferred shares

```
preferred analysis 005935
```

Shows the discount to the common share (1 − preferred price ÷ common price) against its own 10-year record, the dividend gap from the annual report, and warnings for thin trading or issues small enough to be delisted. Whether the common share itself is cheap is a separate question for the buy/sell card. A wide discount is not advice to buy.

### Korean holding companies

```
holding analysis LG
```

Shows how far the market value sits below the value of what the company owns (its own equity, with listed subsidiaries at market price), against its own 10-year record. Unlisted subsidiaries stay at book value and are never estimated: the card lists their stake, book value, total assets and net profit so you can judge. Where the ruler does not work (mostly unlisted holdings, or a company whose market value has often been above what the books show), the card says so and still shows what can be measured. Needs a free OpenDART key in `DART_KEY`. A wide discount is not advice to buy.

### Korean asset-rich stocks

```
asset analysis 000050
```

Shows sellable assets (net cash + listed shares at market price + investment property at book value) as a percentage of market value, against the company's own 10-year record. Plant, land and head-office buildings are left out and shown separately at book value; land is never re-valued. The card also shows whether the business makes money and whether anything comes back to shareholders, because many Korean companies have stayed below their asset value for over a decade. Needs a free OpenDART key in `DART_KEY`. A high ratio is not advice to buy.

### REITs (Korea and US)

```
REIT analysis 293940
REIT analysis O
```

Shows how far the share price sits below net assets at appraised building value, against the REIT's own record, with pictures of when its debt falls due, the rent already promised by contract, its dividend yield and the rate cycle. If the report carries a warning sentence (long-term debt moved to current, rent locked up, going-concern doubt), the card gives the warning and no cheap-or-expensive verdict. It never says a REIT is safe or that its dividend will continue: balance-sheet ratios did not tell apart the REIT that failed in 2026 from the ones that did not. REITs that hold their buildings through funds are measured against the value those funds report instead of building appraisals, and the card says so. US REITs do not disclose appraised values, so for them the card measures the dividend yield against the REIT's own 10-year record, with debt, lease income already contracted, and the US rate cycle; a recent dividend cut or dividends above operating cash give a warning instead of a verdict.

You can also just say `buffett village` plus a name. An ETF or a REIT gets its card straight away. A preferred share, holding company or asset-rich stock follows the same order as any company (is it good, is it cheap, is it time), and its own card appears at the price step. Asking for `holding analysis LG` by name gives the card alone.

## What's inside

| Skill | Role |
|---|---|
| [`village`](skills/village/SKILL.md) | The one door. Walks through the five questions for a company, and builds a single card for ETFs, REITs (Korea and US), Korean preferred shares, holding companies and asset-rich stocks ([ETF](skills/village/references/etf.md) · [REIT](skills/village/references/reit.md) · [preferred](skills/village/references/preferred.md) · [holding](skills/village/references/holding.md) · [asset](skills/village/references/asset.md)) |
| [`qualitative-analysis`](skills/qualitative-analysis/SKILL.md) | What kind of company it is, whether its edge will last, whether management can be trusted |
| [`quantitative-analysis`](skills/quantitative-analysis/SKILL.md) | Five parts: profitability, growth, safety, capital allocation, price. Sets the buy line |
| [`buy-sell`](skills/buy-sell/SKILL.md) | The rule's cheap and expensive prices, the industry cycle and the market mood on one card |

The industry cycle uses a fixed table: [30 industries, one headline number each and where to find it](docs/en/buy-sell/cycles.md). Yours is missing? Add a row and open a pull request.

Where to look is fixed too, so everyone starts from the same documents: [by question](docs/en/qualitative-analysis/sources.md) · [by number](docs/en/quantitative-analysis/sources.md) · [94 industries and how to choose peers](docs/en/quantitative-analysis/industries.md).

Price lines and signals are calculated by Python scripts, not guessed by the model. There is nothing extra to install, except `xlrd` if you want industries looked up automatically; without it they are picked from a table. The skill instructions are written in Korean; Claude reads them and answers in your language.

**For developers**: every rule is also in English in [`docs/en`](docs/en/README.md).

## Ideas behind it

The rules combine work by other people. The thresholds and the way it all fits together are my own.

| Idea | From | Used for |
|---|---|---|
| Owner earnings, the one-dollar test | Warren Buffett, Berkshire Hathaway shareholder letters | Cash left for owners, and whether retained money created value |
| Reading the growth built into a share price | Alfred Rappaport and Michael Mauboussin, *Expectations Investing* | Reverse DCF: how fast must profit grow to justify today's price? |
| A different yardstick for each stage | Brian Feroldi, Valuation by Stage | Companies that don't earn steadily yet are measured by sales, with no buy line |
| Normal earnings and maintenance spending | Bruce Greenwald, *Value Investing* | The starting profit in the reverse DCF |
| H-model | Russell Fuller and Chi-Cheng Hsia, 1984 | the "slowing down" buy line, where fast growth cools year by year |
| Five Forces | Michael Porter | Is this an easy market to make money in? |
| Sources of lasting advantage | Hamilton Helmer, *7 Powers* (this list differs from his) | The seven moats |
| Corporate life cycle, industry averages | Aswath Damodaran | How old is the business, and is it better than its industry? |
| Measuring a company by profitability, stability, growth and financial position | Benjamin Graham, *The Intelligent Investor* | The basis of the five-part quantitative report |
| Profitability, growth and safety as quality | Asness, Frazzini and Pedersen, *Quality Minus Junk* | The first three parts of the quantitative report |
| Fear and turning-point signals | Larry Williams | The three stages on the card |

None of these authors has reviewed or endorsed this project.

## Limits

- The two tests behind "why is it cheap?" (the one-dollar test and the return on new money) only filter. They don't prove a company will recover.
- For companies measured by sales, the answer leans on an assumed future margin (US industry averages). Read it as a range.
- Returns from following these rules have not been backtested.
- This is not investment advice. [Please read this](DISCLAIMER.md).

## Who made it

Bareum Lee (이바름), a value investor in Korea who isn't a developer. X [@eebarum](https://x.com/eebarum) · Threads [@eebarum](https://www.threads.net/@eebarum)

If a number or verdict looks wrong, or you get stuck, open an Issue (English or Korean) or use the [feedback form](https://forms.gle/wMiXbCTw6SY4s1C38) (in Korean).

Released under the [MIT License](LICENSE).

Not affiliated with, or endorsed by, Warren Buffett or Berkshire Hathaway.
