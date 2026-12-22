# Buffett Village

**English** | [한국어](README.ko.md)

**Most AI stock tools tell you what to buy. This one knows when to stop.**

Name a company, and Claude works through it in the order a value investor would. Most people find a cheap stock first and then look for reasons to like it. Buffett Village goes the other way: is it a good company, is it cheap, *why* is it cheap, and only then, is the price right.

<img src="examples/card.en.png" width="380" alt="A buy/sell card for a fictional shipping company">

*A fictional company with made-up numbers.*

## Five questions

| | Question | What it does |
|---|---|---|
| 1 | Is it a good company? | Looks for an edge rivals can't easily copy (a moat), and whether management works for shareholders |
| 2 | Which yardstick? | A company with an edge is measured by its future earnings. One without an edge, but with plenty of factories or ships, is measured against what it owns |
| 3 | Is it cheap? | Compares today's price with the company's own history |
| 4 | Why is it cheap? | Separates a rough patch from a broken business |
| 5 | Is now the time? | Checks whether the price has reached the rule's buy line, where the industry cycle stands, and whether people are scared |

If the company has neither an edge nor real assets, or looks broken at question 4, it stops there and tells you why. Investing terms are explained in plain words as they come up.

## Install

Paste one line into your terminal. You need [Node.js](https://nodejs.org).

```
npx skills add eebarum/buffett-village
```

<details>
<summary>Other ways to install</summary>

**Inside Claude Code**

```
/plugin marketplace add eebarum/buffett-village
/plugin install buffett@buffett-village
```

To update later, run `/plugin marketplace update buffett-village`, then `/reload-plugins`.

**Claude app or web**: download this repository, zip each of the four folders inside `skills`, and upload them one by one in the skills settings. You need all four. If an upload fails because of `user-invocable`, delete that line and try again.

</details>

## Use

```
buffett village Coca-Cola
```

It asks two things, one at a time.

1. **What yearly return do you want?** The higher you set it, the cheaper the price you wait for.
2. **What should we look at?** Full analysis, qualitative, quantitative, or the buy/sell card.

To skip the questions, add the answers:

```
buffett village Coca-Cola 10% full analysis
```

From year 11 on, companies are assumed to grow 3% a year forever. To change that, add `terminal growth 2%` (0 to 4%).

- In Claude Code you can also type `/buffett:village Coca-Cola`.
- It answers in the language you write in. The card comes in English and Korean.
- US companies are read from SEC filings, Korean companies from DART (a free [API key](https://opendart.fss.or.kr) makes those more accurate).
- In Claude Code the card prints as text and opens as a picture in your browser. In the Claude app it shows in the chat.
- It reads a lot of filings, so it uses a fair amount of your quota. One company at a time works best.

## What's inside

| Skill | Role |
|---|---|
| [`village`](skills/village/SKILL.md) | Walks through the five questions in order |
| [`qualitative-analysis`](skills/qualitative-analysis/SKILL.md) | What kind of company it is, whether its edge will last, whether management can be trusted |
| [`quantitative-analysis`](skills/quantitative-analysis/SKILL.md) | Five parts: profitability, growth, safety, capital allocation, price. Sets the buy line |
| [`buy-sell`](skills/buy-sell/SKILL.md) | The rule's cheap and expensive prices, the industry cycle and the market mood on one card |

The industry cycle uses a fixed table: [18 industries, one headline number each](skills/buy-sell/references/cycles.md). Yours is missing? Add a row and open a pull request.

Price lines and signals are calculated by Python scripts, not guessed by the model. There is nothing extra to install. The skill instructions themselves are written in Korean; Claude reads them and answers in your language.

## Limits

- The two tests behind "why is it cheap?" (the one-dollar test and the return on new money) only filter. They don't prove a company will recover.
- Returns from following these rules have not been backtested.
- This is not investment advice. [Please read this](DISCLAIMER.md).

## Who made it

Bareum Lee (이바름), a value investor in Korea who isn't a developer. X [@eebarum](https://x.com/eebarum) · Threads [@eebarum](https://www.threads.net/@eebarum)

Released under the [MIT License](LICENSE). Suggestions are welcome in Issues, in English or Korean.

Not affiliated with, or endorsed by, Warren Buffett or Berkshire Hathaway.
