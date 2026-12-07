# Demo script (5 to 6 minutes)

Before you start: backend running on port 8000, frontend on port 3000, the top bar set to **FastAPI Live**.

## The one-sentence pitch

"DemandShock AI predicts tomorrow's sales for every product in every city, shows how sure it is, flags products behaving unusually, and explains why in plain language."

## Click path

**1. Overview (60 seconds)**
- Point at the cards under **What to expect tomorrow**: total expected sales, products to watch, biggest expected jump and fall. Tomorrow is 31 Dec 2025 because the data ends on 30 Dec; the quick-pick chips on the Predictor page jump to other dates.
- Point at **How accurate are the forecasts?**
  - "One product on one day is noisy, so the error there is 26%."
  - "Add it up and it drops fast: 11% per product per week, under 5% per city and category per day, about 3% for the whole network."
  - "It makes 40% fewer errors than just repeating last week's sales."
- Say: "The data is simulated, and I generated it noisy on purpose, like real retail."

- Point at **Total demand: forecast vs actual**: "This adds up every product. The dashed model line sits almost on top of the real sales." Then pick a city and a product type from the two dropdowns to show it still tracks.

**2. Demand Predictor (90 seconds)**
- Pick a product and a city, press **Predict Demand**.
- Point at the forecast card: "It gives a number and a likely range. About 8 in 10 real days land inside the range, and I checked that on months the model never saw."
- Point at the chart: orange dashed line is the model, blue is what really sold, shaded band is the likely range.
- Pick a December date before the 31st to show a backtest. The blue line usually stays inside the band, and an occasional dip outside it is normal randomness.

**3. Explainability (60 seconds)**
- Click **Explain this forecast**. The **Why this forecast** card gives a product-specific reading in plain sentences.
- "Each bar is one factor and how many units it pushed the forecast up or down. The average of the last 7 days of sales matters most, then longer-term averages and yesterday's sales, and the discount also matters."
- Hover a bar to show the score.

**4. Shock Monitor (60 seconds)**
- "This ranks products whose forecast is far from what is normal for them. It catches demand spikes and drops early, for example a sale starting or a festival."
- Click the top row to show the details.

**5. What-if (45 seconds)**
- Move the discount slider and show the forecast change.
- Say: "This is the model's prediction with your change, not a guarantee. It learned the pattern from simulated data."

## Honest numbers to quote

| Claim | Number |
|---|---|
| Error, one product-city-day | 26.0% |
| Error, whole network per day | 2.9% |
| Fewer errors than "same as last week" | 40% |
| Real days inside the forecast range | about 80% |
| Promotion shocks caught | 95% of events |
| Shock events caught overall | 44% of events |
| Shock alert precision | 23% (many alerts are normal ups and downs) |

## Questions you may get

**Why is this day's forecast so far from what sold?**
Daily sales of one product are random in this dataset. Even a model that knew the true average would be off by about 23% per product-day. The range band shows that spread. Across many products the errors cancel out, which is why the totals are accurate.

**Why does the total forecast drop on the last day (31 Dec)?**
The Year-End Sale runs 19 to 30 Dec and ends on the last day of data. When the earlier Black Friday sale ended, total sales fell 22% the next day, so a drop is expected. The model forecasts a smaller fall of about 12%.

**Is this real data?**
No. It is a simulated Indian retail dataset (real brand names, generated sales). So the results say nothing about real stores. It is built so that the model can be tested against known events.

**Why only one day ahead?**
The model uses recent sales as its strongest input, and those are only known up to yesterday. Forecasting further ahead would need the model to feed on its own guesses, which makes errors grow. It is listed as future work.

**How do you know it isn't cheating by peeking at the answer?**
Every feature for a day is built only from earlier days, plus things known in advance such as the calendar and planned sales. A test checks this automatically. The model is also scored on Oct to Dec 2025, which it never saw in training.

**Why are many shock alerts wrong?**
Many ordinary days already swing by 40% or more, so a rule that flags "unusual" will flag some normal days. Detection works best for promotions (95% of events). The limits are written in the README.

**What would you improve next?**
Forecast several days ahead, use real sales data, add alerts by email or chat, and deploy it so the team can open a link.

## If something breaks

- Pages show errors: the backend is not running. Start it with `python3 -m uvicorn backend.main:app --port 8000` and refresh.
- Overview has no accuracy card: run `python3 -m ml.intervals` once and restart the backend.
- Last resort: click **Demo Data** in the top bar. It shows made-up example values, so say so out loud.
