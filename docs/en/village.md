# One company, step by step

> **Language**: answer in the user's language. If the request is not in Korean, read `references/language.md` first and use its terms, headings and data sources.

**Where this sits**: the door, `skills/village/SKILL.md`, is a short table. ETFs and REITs get one card straight away (`references/etf.md`, `references/reit.md`). Every other stock, including preferred shares, holding companies and asset-rich stocks, follows this file, `references/company.md`.

## No stops, and check the connection first
- **Once the choices are made, go straight to the end.** There are only two questions: which analysis, and the required return. After that, never ask "Shall I go on?" or offer numbered options. Show each step's card and move on. If data is missing, do what can be done and list what wasn't found.
- **Before question 1, run `python3 scripts/check_net.py US`** (KR, HK or CN for other markets). If it prints `OK`, say nothing. If it prints `BLOCKED`, don't add a question and don't ask which plan they have. Put one line inside question 1: "On a paid Claude plan? Type **settings** instead. Turn it on once and you get ten years of records." Use plain words for people new to AI.
  - **If they type "settings"**, don't analyze. Show the steps and stop: paste `https://claude.ai/settings/capabilities` into a browser's address bar (tapping it on a phone may open the app, which may not show the option); turn on internet access (network egress) under **Create and edit files**; set the allowed websites to all; start a new chat and ask again. If the website list isn't there, it's the free version and there is nothing to change. On company accounts only an admin can change it.
  - **If they pick a number**, carry on, and say only: "I'll find and read this company's reports online. It takes a few minutes."
  - **After the analysis**, say how many years it covers. On the free version, nothing needs changing; say "make it ten years" for a longer record, which takes longer and may use up the day's free usage. On a paid plan, say "show me the settings".
  - **If they say "make it ten years"**, read two older annual reports three years apart (four in all), add them, and run the calculators and cards again.
  - To do the analysis, copy the numbers from at least two annual reports into `filings/hand_US_KO.json` and run the calculators with `--cache filings`. The format is in `skills/village/references/offline.md`. **Always make the cards**, even with gaps, and mark them as a short analysis. ETF and REIT cards can't be made without a connection.
- **Write what the user must see last.** Text written before or between commands may be folded away. Run the commands first, then put the notice and question 1 in one reply. If there is no tool for clickable choices, ask with a numbered list. Never end a turn without text.
- **If a second line says `NEW`**, add one line at the top of the first reply and carry on: a new version is out; after this analysis, open Customize → Plugins on claude.ai, choose **Check for updates** in the buffett-village menu, and start a new chat. Say it once per conversation. Never download and run the new version yourself.

## Start: ask one thing at a time
If there is no company name, ask for it first. Then **ask only question 1 and wait. Ask question 2 after the answer arrives. If the choice is qualitative, skip question 2 and start.** Never show both questions on one screen or in one reply, and don't announce what comes next. Do no research until the needed answers are in. If a question tool with clickable options exists (such as AskUserQuestion in Claude Code), call it once per question. If not, ask in short text with numbered options, and accept a bare number as the answer.

In English: question 1 is "What should we look at?" (Full analysis / Qualitative: what kind of company, will its edge last / Quantitative: how well it earns, is it cheap / Buy-sell card: has the price reached the rule's buy line). Question 2 is "What yearly return do you want?" (10% / 12% / 15% / other. "The higher you set it, the cheaper the price you wait for.").

**Question 1. What should we look at?**
1. **Full analysis**: from "is it a good company" to today's price, in order. Takes the longest
2. **Qualitative**: what kind of company it is and whether its edge will last
3. **Quantitative**: how well it earns and whether it is cheap now
4. **Buy/sell**: one card showing whether the price has reached the rule's cheap price

**Question 2. What yearly return do you want?** (required return; not asked if only the qualitative analysis was chosen)
- 10% / 12% / 15% / type your own. Say in one line that a higher number means waiting for a cheaper price.

Don't ask again for anything already said. `buffett village Coca-Cola 10%` needs only question 1, and `buffett village Coca-Cola quantitative` needs only question 2. `buffett village Coca-Cola qualitative` and `buffett village Coca-Cola 10% full analysis` start at once. Where asking is impossible (a scheduled run, for example), go ahead with 12% (example value) and the full analysis, and say so.

**Can be changed without being asked**: `terminal growth 2%` at the end sets the growth rate used forever from year 11 (default 3%, range 0 to 4%). Above 4%, explain that this means outgrowing the whole economy forever, and use 4%. It applies only to companies valued on future earnings. End the result with one line, "Assumptions used: required return _%, growth after year 10 _%, yardstick", and say how to change them. Don't ask about this on the first screen.

| Choice | What runs |
|---|---|
| Full analysis | Steps 1 to 4 below, in order |
| Qualitative | `qualitative-analysis` only. The required return isn't used |
| Quantitative | `quantitative-analysis` only, including "why is it cheap" (16-1) |
| Buy/sell | `buy-sell` only. Earlier steps were skipped, so choose the yardstick by the `buy-sell` rules and write "Is it a good company: not checked" and "Is it a trap: not checked" under "Checked first" on the card |

If the user picks a single analysis, run that one and stop. Suggest in one line what could come next, but don't continue by yourself. If the user does continue, reuse the same required return without asking again. When continuing after a qualitative analysis, ask question 2 then.

## Order of the full analysis
Keep the order below. **Don't move on before the previous step has an answer.** This prevents finding something cheap first and then attaching reasons. Write in the user's language and in plain words, explaining each term the first time. Assume the reader has never heard of the company, and follow the "Writing for a first-time reader" section of each skill.

| Step | Question | Skill | Handed to the next step |
|---|---|---|---|
| 0 | What yearly return do you want? | none | required return r |
| 1 | Is it a good company, and which yardstick? | `qualitative-analysis` | view on moat and management, provisional yardstick |
| 2 | Is it cheap? | `quantitative-analysis` | confirmed yardstick, buy and sell lines (`lines.json`), warnings. For a company measured by sales, the sales growth needed instead of buy lines |
| 3 | Why is it cheap? | `quantitative-analysis` 16-1 | healthy / rough patch / weakening / trap / can't be judged |
| 4 | Has the price arrived today? | `buy-sell` | one card |

## 0. Required return
This is the answer to question 2, set before looking at the price. Every later step uses the same r, and no skill asks for it again.

## 1. Is it a good company?
Run `qualitative-analysis`. Look at the moat, the seven management checks and major events, and set a **provisional** yardstick. First check that the business can be understood; if not, stop.
- Financial company, or one whose price the market sets → P/TBV (even at a loss)
- Fewer than 5 profitable years in the last 10, with losses → **sales** (no buy line) if sales are growing, otherwise **stop**. The same holds if a moat is not verified yet
- Has a moat → reverse DCF
- No moat, but tangible assets produce the profit → P/TBV
- No moat and few tangible assets → **stop**. Say why, and continue only if the user wants to.

If any management item is `evidence against`, don't stop, but carry the warning through to the final card.

## 2. Is it cheap?
The report has five parts: profitability, growth, safety, capital allocation and price. The buy and sell lines are set here. Run `quantitative-analysis` with the chosen yardstick, and test the `rc-analysis-bridge/v1` hypotheses from step 1 against reported numbers. If the numbers contradict the moat hypothesis (for example ROIC has stayed below r), go back to step 1 and choose the yardstick again. Go back only once. If they still disagree, call it `yardstick not settled` and show both methods.

For a preferred share, a holding company or an asset-rich stock, read `references/kinds.md` after the report and build that kind's card as well. Put it beside the ordinary yardstick's result, and say so if the two disagree.

## 3. Why is it cheap?
A company measured by sales is never called cheap or expensive, so skip this step and answer "no buy line, so not asked" in the five questions.

Run the calculation even if step 2 says it isn't cheap. The verdict comes from the one-dollar test and incremental ROE (table in `quantitative-analysis` 16-1).
- `Possible value trap`: **stop**. Give the evidence, and continue only if the user wants to.
- `Possible rough patch`: write what went wrong and what would end it, with evidence from filings. If there is none, write "no evidence found that this is temporary".

## 4. Is now the time?
Use `buy-sell` to build the card from the price lines of step 2, today's price, the industry cycle and the three-stage signals. Copy earlier warnings onto the card. For a company measured by sales, finish with the "Companies measured by sales" card in `buy-sell`.

## Final answer (full analysis)
1. One sentence on who the company sells what to. Then one plain line for each of the five questions: `Is it a good company? / Which yardstick? / Is it cheap? / Why is it cheap? / Is now the time?` If a step stopped the run, write only up to there and say why. Detailed tables go below.
2. The card, if step 4 was reached.
3. Three reasons this view could be wrong, and the numbers to check next.
4. "This is a check against fixed rules, not investment advice."

Never recommend buying or selling. Numbers that couldn't be checked are written `not verified`, never invented. If another skill isn't installed, say which one is missing and don't make up its result. A run reads many filings, so do one company at a time.
