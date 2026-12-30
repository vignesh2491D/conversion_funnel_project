# A/B test plan: a discount 10 minutes after the cart

## Question

Does a 5% discount, offered to shoppers who have not bought 10 minutes after adding a product to their cart, increase profit?

The project data has no discounts in it, so it cannot answer this. It only shows that the idea is worth testing.

## Why this offer

- 90% of products bought within 24 hours of being added to a cart are bought in the first 10 minutes.
- Of the products not bought by then, only 9% are bought later that day, so few discounts go to people who would have paid full price.
- With a 20% margin and a 5% discount, the offer needs to win over about 3.3% of non-buyers to break even.

## Design

| | |
|---|---|
| **Who** | Shoppers who have not bought the product 10 minutes after adding it to the cart |
| **Assigned by** | User, not session, so nobody sees both versions |
| **Control** | No offer |
| **Treatment** | 5% off that product, valid for 24 hours |
| **Split** | 50/50 |
| **Counted** | Everyone who reaches the 10-minute mark, from their first eligible cart, whether or not they notice the offer |

## Measures

- **Decision measure:** profit per eligible user within 24 hours, after the discount.
- **Supporting measure:** share of eligible users who buy the product within 24 hours.
- **Watch for harm:**
  - fewer purchases in the first 10 minutes, which would mean shoppers are learning to wait
  - lower full-price sales over the following two weeks
  - more returns

## Sample size

For 80% power at a 5% significance level (two-sided), using 27–29 November as the baseline:

| Real win-over rate | Users per group to detect a change in purchases | Users per group to detect a change in profit |
|---|---|---|
| 5% | 678 | 10,269 |
| 10% | 202 | 1,203 |

Profit needs far more users because order values vary so much. **Plan for at least 10,300 users per group.**

About 21,400 users a day became eligible in the baseline, so that number could be reached in about a day. Run the test for **two full weeks** anyway, to cover every weekday twice and to see whether shoppers start waiting. The baseline includes Black Friday, so recalculate these numbers from a normal week before starting.

## Decision

- **Launch** if profit per user is higher, the 95% confidence interval is above zero, and none of the harm measures worsen.
- **Do not launch** if the interval is below zero or shoppers start waiting for the offer.
- **Otherwise** the result is inconclusive: consider a smaller discount, or limit the offer to one product group in a new test.

Set the end date before starting, and do not stop early because the result looks good.
