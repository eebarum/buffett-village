# Industry classification and choosing peers
Use only the [94 industries of Professor Damodaran, NYU](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datacurrent.html). His files list the industry of about 48,000 listed companies worldwide, and the industry averages use the same names. They are updated every January. Don't invent names or mix in another system.

## 1. Set the industry
1. Run `python3 scripts/industry.py <ticker> --data data/`. It shows the industry, companies in the same industry and country, and the industry values. US companies: the ticker (`KO`). Elsewhere, add the market (`005930.KS`, `002714.SZ`). For Chinese companies also listed in Hong Kong, use the mainland ticker.
2. If the business that earns the most belongs elsewhere, switch to the right row below and give the reason in one line of the report. Example: the file lists Samsung Electronics under Computers/Peripherals; in a year when chips earn the most, use Semiconductor. Muyuan Foods is listed under Food Processing, but a company that raises and sells hogs belongs in Farming/Agriculture.
3. If the company isn't in the file or the file can't be downloaded, pick the row for its most profitable business and write `chosen by hand`.
4. Keep the same industry in later analyses. If you change it, say why.

## 2. Choose peers
Follow this order so that a second analysis of the same company gives the same peers.
1. Listed companies that the company itself **names as competitors** in its filings.
2. Keep those listed in the same country that earn most of their profit from the same business.
3. If fewer than 3 remain, fill up from the tool's list of the same industry and country, closest in sales first. Skip companies with less than one tenth of this company's sales, and skip a holding company that consolidates another company on the list, since that counts the same numbers twice (example: Christian Dior is the parent of LVMH).
4. If more than 3, take the 3 with the largest sales. If fewer than 2, use the industry table and say these are US numbers.
5. In the report, give the names, why each was chosen (named by the company / same industry) and the year of the numbers. Never change peers after seeing the result.

## 3. The 94 industries
"Cycle row" is the row to use in the [industry cycle table](../buy-sell/cycles.md). Blank means the table has no matching row yet, not that the industry has no cycle.

| Industry | Cycle row |
|---|---|
| Advertising |  |
| Aerospace/Defense |  |
| Air Transport |  |
| Apparel |  |
| Auto & Truck |  |
| Auto Parts |  |
| Bank (Money Center) | Banks (by country) |
| Banks (Regional) | Banks (by country) |
| Beverage (Alcoholic) |  |
| Beverage (Soft) |  |
| Broadcasting |  |
| Brokerage & Investment Banking | Brokers |
| Building Materials | Home building (US companies) |
| Business & Consumer Services |  |
| Cable TV |  |
| Chemical (Basic) |  |
| Chemical (Diversified) |  |
| Chemical (Specialty) |  |
| Coal & Related Energy |  |
| Computer Services |  |
| Computers/Peripherals |  |
| Construction Supplies |  |
| Diversified |  |
| Drugs (Biotechnology) |  |
| Drugs (Pharmaceutical) |  |
| Education |  |
| Electrical Equipment |  |
| Electronics (Consumer & Office) |  |
| Electronics (General) |  |
| Engineering/Construction |  |
| Entertainment |  |
| Environmental & Waste Services |  |
| Farming/Agriculture | Hogs; cattle, hogs and chicken; eggs |
| Financial Svcs. (Non-bank & Insurance) | Credit |
| Food Processing | Use the farming row if it raises its own animals |
| Food Wholesalers |  |
| Furn/Home Furnishings |  |
| Green & Renewable Energy |  |
| Healthcare Products |  |
| Healthcare Support Services |  |
| Heathcare Information and Technology |  |
| Homebuilding | Home building (US companies) |
| Hospitals/Healthcare Facilities |  |
| Hotel/Gaming |  |
| Household Products |  |
| Information Services |  |
| Insurance (General) | The insurance row that earns the most |
| Insurance (Life) | Life insurance |
| Insurance (Prop/Cas.) | Property and casualty insurance |
| Investments & Asset Management |  |
| Machinery |  |
| Metals & Mining | Copper, lithium |
| Office Equipment & Services |  |
| Oil/Gas (Integrated) | Crude oil |
| Oil/Gas (Production and Exploration) | Crude oil, natural gas |
| Oil/Gas Distribution |  |
| Oilfield Svcs/Equip. | Crude oil |
| Packaging & Container |  |
| Paper/Forest Products |  |
| Power |  |
| Precious Metals | Gold |
| Publishing & Newspapers |  |
| R.E.I.T. |  |
| Real Estate (Development) | Property (Chinese companies) |
| Real Estate (General/Diversified) | Property (Chinese companies) |
| Real Estate (Operations & Services) |  |
| Recreation |  |
| Reinsurance | Reinsurance |
| Restaurant/Dining |  |
| Retail (Automotive) |  |
| Retail (Building Supply) |  |
| Retail (Distributors) |  |
| Retail (General) |  |
| Retail (Grocery and Food) |  |
| Retail (REITs) |  |
| Retail (Special Lines) |  |
| Rubber& Tires |  |
| Semiconductor | Memory chips, for memory makers |
| Semiconductor Equip | Memory chips, for reference only |
| Shipbuilding & Marine | Shipping (ship operators only) |
| Shoe |  |
| Software (Entertainment) |  |
| Software (Internet) |  |
| Software (System & Application) |  |
| Steel |  |
| Telecom (Wireless) |  |
| Telecom. Equipment |  |
| Telecom. Services |  |
| Tobacco |  |
| Transportation |  |
| Transportation (Railroads) | Freight (US companies) |
| Trucking | Freight (US companies) |
| Utility (General) |  |
| Utility (Water) |  |
