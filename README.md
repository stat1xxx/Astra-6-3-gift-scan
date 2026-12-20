# ASTRA 6.3 Gift Scan: how the price terminal works

You walk through a store with the camera on. You point it at a box, and a second later the terminal tells you what this exact item costs in six other stores, whether it's cheaper anywhere, whether it arrives before Christmas, and whether to buy it here or walk away.

This is how a terminal like that works inside.

```
 camera frame
     │
     ▼
 ┌──────────────┐   ┌───────────────┐   ┌──────────────────────────────┐
 │ 1. SEE       │──▶│ 2. IDENTIFY   │──▶│ 3. ASK ALL STORES AT ONCE    │
 │ find the box │   │ exact model   │   │ Best Buy · Walmart · Amazon  │
 │ read the tag │   │ → UPC / GTIN  │   │ Target · Costco · eBay       │
 └──────────────┘   └───────────────┘   └──────────────┬───────────────┘
                                                       ▼
 ┌──────────────┐   ┌───────────────┐   ┌──────────────────────────────┐
 │ 6. VERDICT   │◀──│ 5. SCORE      │◀──│ 4. CLEAN UP THE OFFERS       │
 │ buy / walk   │   │ vs best price │   │ coupons · shipping date      │
 │ away         │   │ vs 90-day low │   │ new vs refurb · seller       │
 └──────────────┘   └───────────────┘   └──────────────────────────────┘
```

## 1. See: find the product in the frame

The camera sends frames to a vision model several times per second. It does three jobs:

- **Detects** product boxes and shelf tags and tracks the one in the centre of the frame while your hand moves (the brackets in the video).
- **Reads text** on the box and the shelf tag (OCR): brand, model, storage size, colour, the printed shelf price.
- **Reads the barcode** if one is visible. A barcode is the best case: it is the product's exact ID, no guessing.

## 2. Identify: turn "a box" into one exact product

Stores don't search by "PlayStation". They search by an ID. The engine turns what it saw into one:

- **UPC / GTIN:** the number under the barcode. It is the same in every store, so it is the key that links Best Buy's product to Walmart's, Amazon's and eBay's.
- **No barcode in view?** The text from the box ("PS5 Pro", "2TB", "Digital") is matched against a product catalogue to find the UPC. The match gets a confidence score, shown as `ITEM LOCKED 99%`. Below about 90% the terminal asks you to move closer instead of guessing.

This step is what stops the classic mistake: the PS5 Pro, the PS5 Pro bundle and the PS5 Slim are three products with three prices. Comparing them would be a lie.

## 3. Ask all stores at the same time

With the UPC in hand, the engine sends one request to every store **in parallel**, not one after another. That's why the whole check takes about a second instead of a minute.

Each store is reached through an **adapter**, a small module that knows how to talk to that one store:

| Store | How the adapter gets the price |
|---|---|
| Best Buy | official developer API, search by UPC |
| Walmart | affiliate API, lookup by UPC |
| Amazon | product advertising API, lookup by UPC/ASIN |
| eBay | Browse API, search by GTIN |
| Target | no public API, reads the public product page |
| Costco | no public API, reads the public product page, members-only price flagged |

Every adapter returns the same shape of answer, so the rest of the engine doesn't care where it came from:

```
store      Amazon
price      729.00
in_stock   yes
seller     Amazon (not a third-party reseller)
condition  new
arrives    Dec 23
link       …
```

These are the lines that run in the terminal: `GET amazon.com/…  200  41 ms  $729.00`.

Practical details that make this work in real life:

- **Timeout per store** (about 1.5 s). If one store is slow, the answer comes without it instead of everyone waiting.
- **Cache.** If the same item was checked a few minutes ago, the saved answer is reused. Stores limit how often you can ask.
- **Your ZIP code** is sent along, because stock and delivery dates depend on where you are.

## 4. Clean up the offers

Raw prices can't be compared as they are. Before comparing, each offer is adjusted:

- **Coupons and clip-on discounts** are applied if they work for this item (`coupon −$25 applied`).
- **Member prices** (Costco, Target Circle, Prime deals) are marked, so you see that you need a membership.
- **Shipping and tax** are added for your ZIP code.
- **Delivery date.** It's a gift: anything that can't arrive before Dec 25 is pushed down with `too late`, however cheap it is.
- **Condition and seller.** Refurbished, open-box and third-party resellers are labelled and never shown as the same thing as new from the store itself.

What's left is one fair number per store: "what it really costs to have this in your hands before Christmas".

## 5. Score the deal

Two questions decide the score:

**Is it cheaper somewhere else right now?**
`overpay = shelf price − best fair price`

**Is today's price normal for this item?**
The engine keeps a price history for every UPC it has seen (one price per store per day). It compares the shelf price with the last 90 days: the low, the average, how often it went on sale. This is the chart in the terminal with `low $749`.

Both go into a **deal score from 0 to 100**:

- 0–40, red: you're overpaying a lot, compared to other stores or to this item's own history;
- 40–60, yellow: okay, not great;
- 60–100, green: good price, close to the best you can get.

## 6. Verdict

One line, so you don't have to read the table:

- **BUY HERE:** the shelf price is within a few dollars of the best one.
- **BUY AT \<store\>:** another store is clearly cheaper and still delivers before Christmas.
- **SKIP THE AISLE:** the shelf price is far too high and there's a much better deal.

The overpay goes into the running total at the top: `SAVED SO FAR`.

## The whole loop in a few lines

```python
frame  = camera.read()
item   = vision.lock(frame)                   # box + text + barcode
upc    = catalog.resolve(item)                # exact product ID

offers = await gather(*[a.lookup(upc, zip) for a in adapters], timeout=1.5)
offers = [normalize(o, coupons, zip, deadline="Dec 25") for o in offers]

best   = min(o for o in offers if o.arrives_in_time and o.condition == "new")
hist   = history.last_90_days(upc)
score  = deal_score(item.shelf_price, best.total, hist)
print(verdict(item.shelf_price, best, score))
```

## This run

| Gift | For | In store | Best | Where | Saved |
|---|---|---|---|---|---|
| PS5 Pro | Dad | $899.99 | $729.00 | Amazon | $170.99 |
| Vizio 40" 4K TV | Mom | $138.00 | $89.99 | Target | $48.01 |
| GoPro HERO13 Black | Brother | $399.00 | $262.00 | Amazon | $137.00 |
| 4K GPS drone | Nephew | $79.00 | $34.99 | Amazon | $44.01 |
| **Total** | | **$1,515.99** | **$1,115.98** | | **$400.01** |

## Files

- `render.py`, `build.sh`: the code that draws the video.
- `POST.md`: the post.

---

<sub>For entertainment. The demo is staged: "ASTRA 6.3" is a presentation of the idea. The retailer queries, prices, coupons, price history and deal scores shown in the video were written for the demo and are deliberately lower than real prices; no live price checks were run. Product and retailer names are used only to illustrate the concept. Store footage belongs to its creators. Not shopping or financial advice.</sub>
