# ASTRA 6.3 Gift Scan: a price engine in your camera

Five days before Christmas, walk through Best Buy and Walmart with the camera on. Every gift you point at gets checked against six retailers in real time, and ASTRA 6.3 tells you whether to buy it here or walk away.

This run: **4 gifts, $1,515.99 at the shelf, $1,115.98 with Astra, $400 saved in one walk.**

## How it works

The engine runs the same six steps for every item.

### 1. Lock the item

The camera frame goes to a vision model that does three things at once:

- **Detect** the product box on the shelf and track it while the camera moves (the cyan brackets in the video).
- **Read** the box and the shelf tag: brand, model name, capacity, the printed shelf price.
- **Match** that to one exact product (SKU, UPC). A confidence score is shown as `ITEM LOCKED 99%`. Below a threshold the engine asks for a closer look instead of guessing.

Exact matching matters: "PS5 Pro 2TB digital" and "PS5 Pro bundle" are different products with different prices.

### 2. Query every retailer at once

The matched SKU is sent in parallel to the retailers' product pages and APIs: Best Buy, Walmart, Amazon, Target, Costco, eBay, the brand's own store. Each answer comes back with:

- price;
- stock status (in stock, sold out, ships on a date);
- seller type (sold by the retailer, third-party marketplace seller);
- condition (new, certified refurbished, used).

These are the `GET …  200  $899.99` lines in the terminal.

### 3. Normalize the offers

Raw prices are not comparable until they are cleaned:

- **Coupons and cashback** are applied where they're valid (`coupon −$25 applied`).
- **Membership prices** (Costco, Target Circle) are flagged.
- **Delivery cutoff:** any offer that can't arrive before Dec 25 is pushed down the list (`arrives Jan 6 · too late`).
- **Condition and seller** are labelled, so a refurbished console or a marketplace reseller is never presented as the same thing as new from the store.

### 4. Price history

Ninety days of prices for the in-store retailer are pulled to answer one question: is today's shelf price normal, high, or a real discount? The low of the window is marked on the chart (`low $749`).

### 5. Deal score

The shelf price gets a score from 0 to 100:

- how far it is above the best price you can actually get before Christmas;
- how far it is above the 90-day low.

Red under 40, yellow 40–60, green above 60. Every item in this run scored red (18–27): the shelf was the worst place to buy all four gifts.

### 6. Verdict

One line per item:

- **BUY HERE:** the shelf price is within a few dollars of the best deliverable price.
- **BUY AT \<store\>:** a cheaper offer arrives in time.
- **SKIP THE AISLE:** the shelf price is far above what you can get.

The overpay is shown on the camera side (`OVERPAY +$170.99`) and added to the running total.

## This run

| Gift | For | In store | Best | Where | Saved |
|---|---|---|---|---|---|
| PS5 Pro | Dad | $899.99 | $729.00 | Amazon | $170.99 |
| Vizio 40" 4K TV | Mom | $138.00 | $89.99 | Target | $48.01 |
| GoPro HERO13 Black | Brother | $399.00 | $262.00 | Amazon | $137.00 |
| 4K GPS drone | Nephew | $79.00 | $34.99 | Amazon | $44.01 |
| **Total** | | **$1,515.99** | **$1,115.98** | | **$400.01** |

## What's in the video

16:9 split screen, 23 s.

- **Left, camera:** the store footage, graded brighter, with the locked item lit like a spotlight, neon brackets, an `ITEM LOCKED` tag, a scan line sweeping the box, a price tag that strikes the shelf price and shows the best one, a pulsing red `OVERPAY` banner and a short glitch on every new item.
- **Right, terminal:** `ASTRA 6.3 · PRICE ENGINE · GIFT MODE` with a live request counter and latency.
  - boot sequence (retailer adapters, price history, coupon database, shipping cutoffs, vision model);
  - `TARGET IDENTIFIED` with the gift recipient and match score;
  - `LIVE QUERIES` typed out one retailer at a time;
  - `COMPARE` bars, best in green, the store you're standing in in red;
  - `90-DAY PRICE` chart and the deal-score gauge;
  - `VERDICT`, the running `SAVED SO FAR` counter and a ticker with prices of other popular gifts.
- **Intro:** `🎄 5 DAYS TO CHRISTMAS 🎁 · I let Astra 6.3 price-check every gift for my family`.
- **Finale:** the gift table on a blurred store background and `SAVED $400 IN ONE WALK THROUGH THE STORE`.

## How the video was made

[`render.py`](render.py) builds every frame:

1. The two vertical store clips are cut into five pieces (intro, then one per gift) and scaled to the left panel.
2. Each frame is colour-graded and the locked item is spotlighted. Bracket positions are keyframed so they follow the box as the camera moves.
3. The overlay is drawn with cairo, then a neon glow is added from its bright pixels, plus scan lines on the terminal and a glitch on item changes.
4. Frames are piped to ffmpeg. [`build.sh`](build.sh) can lay a track under it with its first big hit on 3.4 s.

Emoji come from Noto Color Emoji ([`assets/`](assets)).

## Run it

```bash
pip install -r requirements.txt     # also needs ffmpeg, DejaVu Sans Mono and Inter fonts
./build.sh walmart_electronics.mp4 bestbuy_ps5.mp4                 # no music
./build.sh walmart_electronics.mp4 bestbuy_ps5.mp4 beat.m4a 39.93  # with a track
```

Test stills: `WALMART_CLIP=… BESTBUY_CLIP=… python3 render.py stills 2.0 6.2 21.8`.

The store footage is not included in this repo. It comes from TikTok creators @newdealsforu (Walmart electronics) and @retrovideogamepickups (Best Buy PS5 Pro).

## Prompts we used

1. **The format**
   > Look at this flea-market post: the guy walks around and instantly sees prices on watches. Same thing, but in Walmart for Christmas gifts.

2. **The footage**
   > Here's a video about the PlayStation and one about the TVs. Cut out the inserts, make it short: cameras, drones, PlayStation, TVs.

3. **The terminal**
   > Make it wider: products on the left, a terminal on the right with a running ticker that analyses different links, so you can see whether it's cheaper here or not.

4. **Make it pop**
   > Brighter, more highlight on the products, more features in the console.

5. **Bigger savings**
   > Make the savings much bigger, around $400.

6. **Write it up**
   > Put everything on GitHub: how it works, the principle.

---

<sub>For entertainment. The demo is staged: "ASTRA 6.3" is a presentation of the idea, the retailer queries, prices, coupons, price history and deal scores shown in the video were written for the demo and are deliberately lower than real prices, and no live price checks were run. Product names and retailer names are used only to illustrate the concept. Store footage belongs to its creators. Not shopping or financial advice.</sub>
