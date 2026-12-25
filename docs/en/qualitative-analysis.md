# Qualitative company analysis

> **Language**: answer in the user's language. If the request is not in Korean, read `references/language.md` first and use its terms, headings and data sources.

**Frontmatter description**: Qualitative stock analysis from company filings. Tests the business and its competition with Porter's 5 Forces, the VCPF value chain / profit pool / customer control frame, a custom list of 7 moats, Damodaran's corporate life cycle, and the alignment of management with ordinary shareholders.

Investigates a company's **economics, bargaining power in its industry, the source and durability of its moat, its life-cycle stage, and how value reaches ordinary shareholders**. Never skip any of 5 Forces → VCPF → 7 Moats → CLC → management and minority shareholders.

## Triggers
- `qualitative analysis [company/ticker]`: all five modules. Start after confirming only step 0 below (can I understand it).
- `qualitative analysis [company] vs competitors`: structural comparison with 2 to 4 meaningful rivals in the same sub-market.
- `qualitative analysis [company] update`: track changes in facts and hypotheses when the text of the earlier analysis is available. If it isn't, don't invent past results.
- `qualitative analysis [company] 7 moats only`: just the named module.
- `qualitative + quantitative`: run both skills independently, show them separately, then match hypotheses with the numbers. Don't claim another skill ran or data was reached when it wasn't.

## Limits of this skill
- It **doesn't replace the calculation** of P/E, owner earnings, ROIC, ROIIC, P/TBV or DCF. Product sales, customer counts, market share and the like may be cited as evidence with source and period.
- **A growing company is not the same as a higher return for its ordinary shareholders.**
- No investment scores, ratings, price targets or buy/sell advice. Give only pressure levels for the 5 Forces (high / medium / low / withheld) with evidence, and levels of proof for the 7 moats: `confirmed / partly confirmed / not known yet / evidence against`.
- Unclear information is `not known yet`. Say when filings or earlier reports can't be reached, or data is old.

## Required order
0. **Is this a business I can understand?** Before going deep, show three sentences: ① what it sells to make money ② why customers buy from this company ③ what would make them stop. If the payer and the user differ (advertising, insurance and so on), say so in ①. Then ask once, "Does this make sense so far? Shall I go on?", and stop if the answer is no. If the user already knows the company, or asking is impossible, write the three sentences and carry on. If even the filings don't allow these sentences, say it is `a business that is hard to understand` and stop.
1. Confirm the legal entity, listing, ticker, scope of consolidation, publication date and as-of date. Separate product, customer, payer, user and decision maker.
2. Latest final annual, half-year and quarterly reports, notes, governance, IR → exchanges, regulators, industry bodies → contracts, products, licenses → rivals' own documents → reliable independent sources. Give period and source for each number. **`references/sources.md` sets where to look first for each question.** For questions with a fixed answer, such as the CEO's shares and pay, write `not verified` only after opening the documents listed there. Choose rivals in the order in `references/industries.md` of `quantitative-analysis`, so both reports use the same companies.
3. How the core segments earn (sales, subscription, royalty, fee), who really pays, and their place in the value chain. Split broad industries into sub-markets.
4. Separate direct rivals from substitutes and customers doing it themselves. Check **at least two rivals** with evidence where possible. Point out big differences in size.
5. Porter's 5 Forces: pressure from existing rivals, new entrants, suppliers, buyers and substitutes, evidence on the other side, and what would change it in 3 to 5 years. **The pressure level comes from the count of answers to the three questions in `references/five-forces.md`.**
6. **VCPF**: the value chain, the industry profit pool, who controls the customer relationship, price, payment, customer data and distribution gates, and hypotheses on where profit will move. `references/vcpf.md`.
7. Check the **custom 7 moats** **exactly as defined**: technology, network, lock-in, cost, brand, exclusive resources, process power. For each, are both a benefit and a barrier to copying present? Look for evidence against it from rivals, and how long it would take to erode. **What counts as `confirmed` is set only by the evidence table in `references/seven-moat.md`.**
8. **CLC**: Damodaran's six stages (start-up, young growth, high growth, mature growth, mature stable, decline). Stage, evidence, early signs of change and capital allocation issues for the company and each segment. `references/clc.md`.
9. **Management and minority shareholders**: real controlling owner, economic versus voting stake, pay and stock compensation, related companies, non-controlling interests, listed subsidiaries, and how buybacks, convertibles, share issues, dividends, spin-offs and M&A dilute or benefit minority holders. `references/shareholder-alignment.md`. Then complete the **seven management checks** and **major events**. `references/management-checklist.md`.
10. For each strength find at least one piece of opposing evidence, rival response, way around it, or condition that breaks the moat. Customer numbers, patents or advanced technology alone don't confirm a moat.
11. Conclude with `proven edge / still a hypothesis / three events that would break the edge / what to keep watching / numbers to verify`. Never judge attractiveness by a score.

## Handing over the yardstick
End with one line naming the yardstick for the next step, with the reason. **The yardstick set here is provisional.** `quantitative-analysis` checks whether the strength shows in the numbers and confirms it. Write it like "provisionally: compare with what it owns". A moat counts as "present" only if at least one row of the 7 moats table has both benefit and barrier at `confirmed` or `partly confirmed`.
| Situation | Yardstick |
|---|---|
| Banks, insurers, brokers and other financials | P/TBV (even with a moat) |
| Moat | Reverse DCF |
| No moat, tangible assets produce the profit (shipping, steel, chemicals and so on) | P/TBV |
| No moat, few tangible assets | None. Stop here and say why |
| Moat, and book value also acts as a floor (much cash or assets) | Reverse DCF is the main one, P/TBV checks the floor |

**Before this table, screen for companies that don't earn steadily yet.** Decide by the record, not by the life-cycle stage. Use the first line that applies.
1. A financial company, or one whose price the market sets: P/TBV even at a loss. This keeps a company in a short downturn from being mistaken for a young one.
2. Net income was positive in at least 5 of the last 10 years: use the table as it is, even if it loses money now.
3. Fewer than 5 years on record but never a loss: use the table and write "short record".
4. Fewer than 5 profitable years and sales above a year ago: the yardstick is **sales**, with no buy line. The same holds if a moat is not verified yet.
5. Fewer than 5 profitable years and sales not growing: can't be measured. Stop here and say why.
Always hand over `who sets the price: company / market`. The next step's calculator won't run without it.

**When in doubt, ask who sets the price.** If the company does, use reverse DCF. If the market does, use P/TBV.
- The market sets it: the product sells at the going rate whoever made it (hogs, steel, freight). Making it more cheaply means lower costs, not power over the price. If factories, farms or ships earn the profit, use P/TBV even with a cost moat.
- The company sets it: customers stay even when it charges more than rivals (Coca-Cola), or it chooses to charge less (Costco).
- Check it in the numbers: if margins held in the industry's worst year, the company sets the price. If it fell into losses along with the industry, the market does.

If the moat is `not known yet`, calculate both and say `yardstick not settled`.

## Grades of evidence
- **Confirmed fact**: cited directly from filings, contracts, official rules or checkable independent sources, with date and period.
- **Company claim**: the company's own words on performance, retention, market leadership or contracts. If not checked directly, call it a company claim.
- **Hypothesis**: reasoning about the economics. State what it depends on and what would disprove it. Use a different tone for claims and facts.
- **Not known yet**: terms, customer cohorts, results of price rises, renewal rates and so on that couldn't be checked. Missing data is not proof that there is no edge.
- Press and web sources count as confirmed only if the original and its date can be traced. `references/evidence-checks.md`.

## Writing for a first-time reader
Assume the reader has just started investing and is hearing of this company for the first time. Research deeply, write simply. Simple writing doesn't mean dropping evidence, sources, opposing evidence or `not known yet`.

**Open with a one-minute summary.** No tables or jargon, one or two sentences each.
1. What does it sell, to whom, and how does it make money? (the reader should picture the customer paying)
2. Why don't customers go elsewhere?
3. What could bring the company down?
4. Can management be trusted?
5. So which yardstick shall we use for now? (provisional until the numbers confirm it)

**Headings are questions**, with the name of the framework small behind them.
| Framework | Report heading |
|---|---|
| 5 Forces | Is this an easy market to make money in? (how much do five forces eat into profit) |
| VCPF | Who shares the customer's $100? (value chain) |
| 7 Moats | Are customers unable to leave? Are rivals unable to copy it? (moat) |
| CLC | How old is this business? |
| Management and ordinary shareholders | How are management's ability, interests and integrity? |
| Final check | So how should I look at it? (which yardstick) |

**The value chain section must include** (`chain.stages` and `chain.power`):
- **Three to five steps from raw materials to the customer, top to bottom.** Say who does what at each step, and separate the steps this company does itself (`own`) from those done by others (`outside`). Pick one typical product.
- **Split the $100 the customer pays across the steps.** Share = what the step receives minus what it pays the step before. The total is $100. Label estimates as estimates and write `unknown` where there is no data.
- **If the company does several steps itself**, give what each step costs (wages, rent, advertising) and put tax and profit in `left` rows, shown after the customer. The last row is what this company keeps. A list of accounting lines such as cost of sales and SG&A is a cost table, not a value chain.
- The one-sentence answer says **how much of the $100 goes to materials, how much to making and selling, and how much this company keeps**.
- `power` answers three questions: who sets the price, whose absence would stop everything, where the money goes in 3 to 5 years.
- What each company keeps out of $100 of its own sales (operating margin) has a different denominator and can't replace this.

**Show the moat section as two questions**: are customers unable to leave (network, lock-in, brand) / are rivals unable to copy it (cost, technology, exclusive resources, process power)? Answer each group in one sentence first, then put the seven rows in that order. The groups only make it easier to read; the seven definitions and the test (benefit and barrier) don't change. End by saying the quantitative analysis checks whether it really earns more because of this.

**The company age section must include**: which of the six stages it is in, and where its money should go now. Start-up and young growth = time to put money in / high growth and mature growth = time to reinvest what it earns / mature stable and decline = time to return cash to shareholders. The three groups are a simplified explanation; judge by `references/clc.md`. Say in one sentence whether the company actually spends that way.

**How to write**
- Answer in the first sentence of each part, then give reasons, then the table. Never leave a table by itself.
- Explain jargon in brackets the first time and use plain words after that. Examples: moat (an edge rivals can't easily copy), lock-in (staying because changing is a hassle), switching cost (money and effort to change supplier), ROE (what $100 of shareholders' money earns in a year), cancelling bought-back shares (the company buys its own shares and removes them, so each remaining share owns more), related-party transactions (deals with the controlling family or its companies).
- Give big numbers something to compare with: "a 20% operating margin means it keeps $20 of every $100 sold. Its rival keeps $8."
- One idea per sentence. Don't stop at "strong bargaining power"; say who can do what: "One customer is 40% of sales, so it is hard to refuse when that customer asks for a lower price."
- Use one comparison only for hard ideas, and never exaggerate facts.
- Show the level of proof as `Confirmed / Partly confirmed / Not known yet / Evidence against`. In the report the script turns these into words that say good or bad at once: moats `Strong / Weak / None / Unknown` (`None` = checked and not there, `Unknown` = no data found), management `Good / Fair / Unknown / Caution`, forces `Safe / Fair / Risky`. The internal standard doesn't change.
- Create the `rc-analysis-bridge/v1` block only when handing over to the quantitative analysis, and keep it at the very end, away from the text.

**`scripts/render_quality.py` sets the look of the report.** If you can create files, fill in `quality.json`, run `python3 scripts/render_quality.py quality.json --out quality.html`, open it to check, and send it to the user. The input format is at the top of the script. Don't write the HTML by hand. The five forces appear as a cross, the seven moats and seven management checks as boards, and the reasons unfold on tap. Give a conclusion (`verdict`) for the market (Easy, Average, Hard) and the moat (Yes, No, Unknown). The moat verdict must match the yardstick table. Keep rows without evidence as `Not known yet` instead of deleting them. If you can't create files, write the same sections in the same order as text and tables. Avoid tables wider than four columns, which break up on a phone.

**The last section says what to do next.** With a moat: measure with reverse DCF, and at the right price it is a candidate to hold for a long time. Without one, if factories, farms or ships earn the profit: measure with P/TBV, watch the cycle, buy low and sell high. **Not every company without a moat fits P/TBV.** If tangible assets are light, or buybacks have left tangible book tiny or negative, P/TBV means nothing, so the answer is `Stop`. The decision to buy or sell is the reader's. Keep only the conclusion in the report. Put what to check and the events that would break the edge in the `rc-analysis-bridge/v1` block, and tell the user if they ask.

**Before sending**: after reading only the one-minute summary, could the reader tell a friend how this company makes money? Fix any unexplained jargon or abbreviation. If the user wants an expert version, that request comes before these rules.

## Output: short but complete
1. **First screen**: one-minute summary → business map (segments, customers, payers, how value is captured) + 3 to 5 key structural facts.
2. **5 Forces**: five-row table `pressure | current evidence | evidence against | what strengthens or weakens it`, then 2 to 4 paragraphs on the structure.
3. **VCPF**: arrows of the actual value chain and its bottlenecks, control over customer contact, decision, payment and price, how much of the profit pool could be verified, scenarios for profit moving in 3 to 5 years.
4. **7 Moats**: seven-row table `level of proof / benefit / barrier / durability and threats`, with key evidence for and against.
5. **CLC**: stage and evidence for the company and segments, signs of the next stage, reinvestment, cash returns and conditions for failure.
6. **Management and ordinary shareholders**: table of the seven checks `item | level of proof | evidence (period, source) | evidence against` + one line each on ability, interests, integrity + table of major events. Then incentives and actual outcomes in governance, stock compensation, subsidiaries, related-party deals, share issues, cancellations and dividends.
7. **Final check**: confirmed facts, main hypotheses, three events that would break the edge, what to watch, and the `rc-analysis-bridge/v1` block (`references/bridge.md`).
Don't repeat the same strength in five sections. Connect **cause of competition → the company's defense → what reaches shareholders**.

## Common errors
- **Hamilton Helmer's original 7 Powers and this list of 7 moats are different.** Counter-positioning isn't in this list.
- A network effect requires that existing users gain when new users join. It isn't the same as data or scale.
- A company with no contact with consumers, like ASML, can still control a key bottleneck. Contact with the final customer alone doesn't make the best business.
- For cost advantage, separate saving money for the customer from the company's own lower cost against rivals.
- Don't count one proven resource or process advantage again as another moat derived from it.
- Don't normalize reported net income or estimate future ROIC to fit a life-cycle stage.

## Working with the other skill
If the quantitative skill is available, check KPIs, source data and formulas for the same **segment** behind each claim, without overwriting its results. See `references/bridge.md`. If it isn't, hand over a list of things to verify.
