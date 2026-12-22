# Exchange between qualitative and quantitative
The two skills **calculate independently**. When merging, confirm the same legal entity, reporting period, listing, segment and scope of consolidation. Adding measures to a qualitative hypothesis never changes the definitions of owner earnings, ROIC, ROIIC, retained earnings, TTM P/E or P/TBV.
Table:
`hypothesis ID | qualitative evidence | measure / period / formula | value in the original filing | fits / doesn't fit / not enough | missing data`.
- Qualitative: 5 Forces, VCPF, the custom 7 moats, CLC, value reaching management and ordinary shareholders.
- Quantitative: price and volume, margins of the same segment, OWC, IC, ROIC, ROIIC, reinvestment, renewals, dilution, dividends, share count.
- A value pointing the same way as the hypothesis is **not proof of cause**.
- Without segment data, don't use company-wide ROIC to prove a segment's moat.
- Separate ARR and orders from recognized sales, EBITDA from operating profit, and consolidated from attributable.
- Without a qualitative report, don't invent evidence. Suggest 3 to 5 `quantitative → qualitative questions`.
- Check the effect of subsidiary listings, affiliate deals, cancelled shares and convertibles in reported numbers, without guessing at illegality or intent.
- `rc-analysis-bridge/v1` is a document format, not an automatic call or API.

Both skills end by handing over qualitative → quantitative questions in this format:
```yaml
schema: rc-analysis-bridge/v1
company: ""
ticker: ""
as_of: ""
scope: ""
hypotheses:
  - id: "H1"
    claim: ""
    evidence: ""
    counterevidence: ""
    quantitative_checks: []
    missing_data: []
```
