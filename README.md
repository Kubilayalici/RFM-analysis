# RFM Customer Segmentation

Splits the customers of an online retailer into 10 segments using RFM (Recency, Frequency, Monetary), so marketing can treat "champions" and "about to sleep" customers differently instead of sending everyone the same campaign.

Data: [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (UCI), sheet `Year 2009-2010`. A UK-based online gift shop, one row per invoice line.

## How it works

1. **Cleaning:** rows without a customer ID, cancelled invoices (`C...`) and non-positive quantities/prices are removed. `TotalPrice = Quantity * Price`.
2. **Metrics per customer:**
   - Recency: days since last purchase (analysis date = last invoice date + 2 days, can be overridden with `--date`)
   - Frequency: number of unique invoices
   - Monetary: total spend
3. **Scores:** each metric is split into quintiles (1-5). Frequency is ranked first because many customers share the same value.
4. **Segments:** the R and F scores are mapped to segment names:

| Segment | R | F | Typical action |
|---|---|---|---|
| champions | 5 | 4-5 | early access, referral offers |
| loyal_customers | 3-4 | 4-5 | upsell, loyalty program |
| potential_loyalists | 4-5 | 2-3 | membership / bundle offers |
| new_customers | 5 | 1 | onboarding emails |
| promising | 4 | 1 | second-purchase coupon |
| need_attention | 3 | 3 | personalised recommendations |
| about_to_sleep | 3 | 1-2 | limited-time discount |
| at_risk | 1-2 | 3-4 | win-back campaign |
| cant_loose | 1-2 | 5 | direct contact, special offer |
| hibernating | 1-2 | 1-2 | low-cost reactivation or exclude |

## Run

```bash
pip install -r requirements.txt
python rfm.py --data online_retail_II.xlsx
```

Options:

- `--sheet "Year 2010-2011"` to use the second year
- `--date 2010-12-11` to fix the analysis date
- `--segment at_risk` to export a different customer list

Outputs:

- `rfm.csv`: recency, frequency, monetary, scores and segment for every customer
- `<segment>_customers.csv`: customer IDs of the chosen segment (default `need_attention`), ready to hand over to the CRM team
- segment summary (customer count, share, average R/F/M) printed to the console

The dataset is not included in the repo; download it from the UCI link above.
