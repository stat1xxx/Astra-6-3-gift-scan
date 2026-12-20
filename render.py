"""16:9 split: store footage on the left, ASTRA price-engine terminal on the right."""
import cv2, numpy as np, math, os, subprocess, sys, cairocffi as cairo
W, H, FPS = 1920, 1080, 30
VW = 608                     # left video panel width (1080x1920 scaled to 608x1080)
A = os.environ.get('WALMART_CLIP', 'walmart_electronics.mp4')   # vertical walk through Walmart electronics
B = os.environ.get('BESTBUY_CLIP', 'bestbuy_ps5.mp4')           # vertical Best Buy PlayStation run

ITEMS = [
    dict(src=B, st=22.8, du=3.6, boxk=[(0.0,(590,1010,880,370)),(0.7,(560,760,820,760)),(1.3,(560,760,820,760)),(2.4,(700,1010,660,340)),(3.6,(700,1010,660,340))], who='DAD', score=18, name='PS5 PRO CONSOLE', short='PS5 Pro', sku='CFI-7020 · 2TB', here_store='BEST BUY',
         box=(560, 760, 820, 760), conf=99.1,
         offers=[('bestbuy.com/site/ps5-pro', 'Best Buy', 899.99, 'in stock · this aisle'),
                 ('walmart.com/ip/ps5-pro', 'Walmart', 899.00, 'sold out'),
                 ('amazon.com/dp/ps5-pro', 'Amazon', 729.00, 'lightning deal · Prime'),
                 ('target.com/p/ps5-pro', 'Target', 899.99, 'ships Dec 23'),
                 ('direct.playstation.com', 'PS Direct', 849.00, 'certified refurb'),
                 ('ebay.com/sch/ps5-pro', 'eBay', 1024.00, 'avg of 14 listings')],
         hist=[899, 899, 899, 919, 899, 749, 949, 899, 899, 899, 899, 899], best='Amazon', verdict='SKIP THE AISLE'),
    dict(src=A, st=21.0, du=4.0, who='MOM', score=22, name='VIZIO 40" 4K SMART TV', short='Vizio 40" 4K TV', sku='V405-M · 2026', here_store='WALMART',
         box=(850, 850, 440, 460), conf=97.4,
         offers=[('walmart.com/ip/vizio-40', 'Walmart', 138.00, 'in stock · this aisle'),
                 ('target.com/p/vizio-40', 'Target', 89.99, 'Circle deal · ends 12/24'),
                 ('amazon.com/dp/vizio-40', 'Amazon', 129.99, 'Prime · Dec 22'),
                 ('bestbuy.com/site/vizio-40', 'Best Buy', 139.99, 'pickup today'),
                 ('costco.com/vizio-40', 'Costco', 134.99, 'members only')],
         hist=[148, 148, 144, 138, 138, 119, 138, 138, 132, 138, 138, 138], best='Target', verdict='BUY AT TARGET'),
    dict(src=A, st=49.2, du=4.0, who='BROTHER', score=24, name='GOPRO HERO13 BLACK', short='GoPro HERO13', sku='CHDHX-131', here_store='WALMART',
         box=(540, 1080, 700, 640), conf=98.2,
         offers=[('walmart.com/ip/gopro-hero13', 'Walmart', 399.00, 'in stock · this aisle'),
                 ('amazon.com/dp/gopro-hero13', 'Amazon', 262.00, 'holiday deal · Prime Dec 22'),
                 ('gopro.com/hero13', 'GoPro', 379.00, '+ free SD card'),
                 ('bestbuy.com/site/hero13', 'Best Buy', 399.99, 'pickup today'),
                 ('bhphotovideo.com/hero13', 'B&H', 369.00, 'ships Dec 21')],
         hist=[399, 399, 379, 329, 399, 399, 369, 399, 349, 399, 399, 399], best='Amazon', verdict='BUY ON AMAZON'),
    dict(src=A, st=60.8, du=4.0, who='NEPHEW', score=27, name='4K GPS DRONE', short='4K GPS drone', sku='foldable · 2 batt.', here_store='WALMART',
         box=(675, 720, 720, 480), conf=95.8,
         offers=[('walmart.com/ip/4k-gps-drone', 'Walmart', 79.00, 'in stock · this aisle'),
                 ('amazon.com/dp/4k-gps-drone', 'Amazon', 34.99, 'coupon −$25 applied'),
                 ('target.com/p/4k-gps-drone', 'Target', 84.99, 'ships Dec 23'),
                 ('temu.com/4k-gps-drone', 'Temu', 44.00, 'arrives Jan 6 · too late')],
         hist=[89, 89, 79, 79, 69, 79, 79, 74, 79, 79, 79, 79], best='Amazon', verdict='BUY ON AMAZON'),
]
for it in ITEMS:
    it['here'] = it['offers'][0][2]
    it['bestp'] = [o for o in it['offers'] if o[1] == it['best']][0][2]
INTRO = (B, 0.0, 3.4)
FINAL = 4.2
TOT_HERE = sum(i['here'] for i in ITEMS); TOT_BEST = sum(i['bestp'] for i in ITEMS)
TICK = ('PS5 PRO 899.99 ▲  ·  AIRPODS PRO 2 189.00 ▼  ·  MACBOOK AIR M4 899.00 ▼  ·  DYSON V15 549.99 ▼  ·  NINTENDO SWITCH 2 449.00 =  ·  '
        'SAMSUNG 65" QLED 797.99 ▼  ·  DUALSENSE 54.00 ▼  ·  KINDLE PAPERWHITE 129.99 ▼  ·  META QUEST 3S 249.00 ▼  ·  DYSON AIRWRAP 499.99 ▼  ·  '
        'IPAD 11" 299.00 ▼  ·  BOSE QC ULTRA 329.00 ▼  ·  ')

CY = (0.1, 0.95, 1.0); GRN = (0.3, 1.0, 0.45); WHITE = (1, 1, 1); RED = (1, 0.35, 0.3); GOLD = (1, 0.8, 0.25); DIM = (0.55, 0.62, 0.7)
MONO = 'DejaVu Sans Mono'; SANS = 'Inter'
EMO = {n: cairo.ImageSurface.create_from_png(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', f'em_{n}.png')) for n in ('tree', 'gift', 'santa')}
def ss(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def txt(c, s, x, y, size, col=WHITE, a=1, font=MONO, bold=False, anchor='l'):
    if a <= 0: return 0
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size); e = c.text_extents(s)
    if anchor == 'c': x -= e[4] / 2
    elif anchor == 'r': x -= e[4]
    c.set_source_rgba(*col, a); c.move_to(x, y); c.show_text(s); c.new_path(); return e[4]
def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def box(c, x, y, w, h, title=None, a=1):
    c.set_source_rgba(0.03, 0.05, 0.07, 0.95 * a); c.rectangle(x, y, w, h); c.fill()
    c.set_source_rgba(*CY, 0.35 * a); c.set_line_width(1.5); c.rectangle(x + 0.5, y + 0.5, w - 1, h - 1); c.stroke()
    if title:
        c.set_source_rgba(*CY, 0.12 * a); c.rectangle(x, y, w, 30); c.fill()
        txt(c, title, x + 14, y + 21, 15, CY, a, MONO, True)

X0 = VW + 20; TW = W - X0 - 20   # terminal area

def terminal(c, t, it, lt, saved, intro=False):
    # header
    box(c, X0, 16, TW, 56, None)
    txt(c, 'ASTRA 6.3', X0 + 20, 54, 26, CY, 1, MONO, True)
    txt(c, '· PRICE ENGINE · GIFT MODE', X0 + 190, 54, 20, WHITE, 0.75)
    txt(c, f'● LIVE   req {1180 + int(140 * abs(math.sin(t * 1.7))):,}/s   latency 0.{int(300 + 40 * math.sin(t * 3)):03d}s', X0 + TW - 20, 54, 18, RED if int(t * 2) % 2 else WHITE, 0.95, MONO, False, 'r')
    # spinner
    c.set_source_rgba(*CY, 0.9); c.set_line_width(3)
    c.new_sub_path(); c.arc(X0 + TW - 430, 47, 9, t * 8, t * 8 + 4.2); c.stroke()
    if intro:
        box(c, X0, 88, TW, 890, 'BOOT')
        lines = ['loading retailer adapters ............ bestbuy walmart amazon target costco ebay',
                 'syncing price history ................ 41,882 SKUs · 90 days',
                 'coupon + cashback db ................. 12,407 active codes',
                 'shipping cutoffs ..................... Christmas delivery: Dec 22',
                 'vision model ......................... astra-6.3-retail · ready',
                 'camera feed .......................... LOCKED']
        for k, s in enumerate(lines):
            a = ss(0.2 + 0.4 * k, 0.35 + 0.4 * k, t)
            col = GRN if k == len(lines) - 1 else WHITE
            txt(c, '> ' + s[:int(len(s) * a)], X0 + 24, 140 + 44 * k, 19, col, 0.9)
        a = ss(0.4, 0.8, t) * (1 - ss(3.0, 3.4, t))
        txt(c, '5 DAYS TO CHRISTMAS', X0 + TW / 2, 640, 72, WHITE, a, SANS, True, 'c')
        if a > 0:
            c.select_font_face(SANS, 0, 1); c.set_font_size(72); tw_ = c.text_extents('5 DAYS TO CHRISTMAS')[4]
            for nm, ex, ey, sz in (('tree', X0 + TW / 2 - tw_ / 2 - 110, 560, 96), ('gift', X0 + TW / 2 + tw_ / 2 + 30, 560, 92)):
                em = EMO[nm]; sc = sz / em.get_height()
                c.save(); c.translate(ex, ey); c.scale(sc, sc); c.set_source_surface(em, 0, 0); c.paint_with_alpha(a); c.restore()
        txt(c, 'I let Astra 6.3 price-check every gift for my family', X0 + TW / 2, 704, 30, WHITE, 0.8 * a, SANS, False, 'c')
        ticker(c, t, saved)
        return
    # identified
    a = ss(0.05, 0.3, lt)
    box(c, X0, 88, TW, 112, 'TARGET IDENTIFIED', a)
    txt(c, it['name'], X0 + 20, 158, 36, WHITE, a, SANS, True)
    txt(c, it['sku'], X0 + 20, 188, 17, DIM, a)
    rrect(c, X0 + TW - 330, 112, 150, 34, 17); c.set_source_rgba(*GOLD, 0.2 * a); c.fill()
    txt(c, f'FOR {it["who"]}', X0 + TW - 255, 135, 16, GOLD, a, MONO, True, 'c')
    txt(c, f'match {it["conf"] * min(1, lt / 0.6):.1f}%', X0 + TW - 20, 135, 18, GRN, a, MONO, True, 'r')
    # live queries (left half) + offers table (right half)
    lw = 700
    box(c, X0, 214, lw, 430, 'LIVE QUERIES')
    for k, (url, store, p, note) in enumerate(it['offers']):
        t0 = 0.35 + 0.28 * k; g = ss(t0, t0 + 0.18, lt)
        if g <= 0: continue
        s = f'GET {url}'
        s = (s + ' ' + '.' * 40)[:40]
        txt(c, '> ' + s[:int(len(s) * g)], X0 + 16, 266 + 60 * k, 17, WHITE, 0.85)
        if g >= 1:
            txt(c, '200', X0 + 486, 266 + 60 * k, 17, GRN, 1, MONO, True)
            txt(c, f'${p:,.2f}', X0 + lw - 16, 266 + 60 * k, 18, WHITE, 1, MONO, True, 'r')
            txt(c, note, X0 + 34, 290 + 60 * k, 14, DIM, 0.9)
    g = ss(0.35 + 0.28 * len(it['offers']), 0.6 + 0.28 * len(it['offers']), lt)
    txt(c, f'> coupons · cashback · price-match · shipping cutoffs ... {"done" if g >= 1 else ""}', X0 + 16, 266 + 60 * len(it['offers']), 15, CY, g)
    # comparison bars
    bx = X0 + lw + 16; bw = TW - lw - 16
    box(c, bx, 214, bw, 430, 'COMPARE')
    done = ss(0.35 + 0.28 * len(it['offers']), 0.5 + 0.28 * len(it['offers']), lt)
    offs = sorted(it['offers'], key=lambda o: o[2])
    pmax = max(o[2] for o in offs)
    for k, (url, store, p, note) in enumerate(offs):
        yy = 268 + 60 * k
        if done <= 0: break
        isbest = store == it['best']; ishere = store == it['offers'][0][1]
        col = GRN if isbest else (RED if ishere else WHITE)
        txt(c, store + (' · here' if ishere else ''), bx + 16, yy, 17, col, done, MONO, isbest or ishere)
        L = (bw - 360) * (p / pmax) * done
        c.set_source_rgba(*col, 0.55 * done); c.rectangle(bx + 210, yy - 14, L, 16); c.fill()
        txt(c, f'${p:,.2f}', bx + bw - 16, yy, 17, col, done, MONO, True, 'r')
    # price history
    hy = 660; hh = 230
    box(c, X0, hy, lw, hh, '90-DAY PRICE · ' + it['offers'][0][1].upper())
    hs = it['hist']; lo, hi = min(hs) * 0.97, max(hs) * 1.03
    prog = ss(0.5, 1.6, lt)
    c.set_source_rgba(*CY, 1); c.set_line_width(2.5)
    n = len(hs); m = max(2, int(n * prog))
    for k in range(m):
        xx = X0 + 20 + k / (n - 1) * (lw - 230); yy = hy + hh - 18 - (hs[k] - lo) / (hi - lo) * (hh - 60)
        (c.move_to if k == 0 else c.line_to)(xx, yy)
    c.stroke()
    lowp = min(hs); txt(c, f'low ${lowp:,.0f}', X0 + 20, hy + 56, 15, GRN, prog)
    txt(c, f'now ${it["here"]:,.2f}', X0 + lw - 210, hy + 56, 15, WHITE, prog, MONO, False, 'r')
    # verdict
    vy = hy; vx = X0 + lw + 16; vw = TW - lw - 16
    va = ss(2.4, 2.8, lt)
    box(c, vx, vy, vw, hh, 'VERDICT')
    if va > 0:
        sv = it['here'] - it['bestp']
        txt(c, it['verdict'], vx + 20, vy + 100, 40, GRN, va, SANS, True)
        txt(c, f'{it["best"]} ${it["bestp"]:,.2f}  ·  save ${sv:,.2f}', vx + 20, vy + 150, 22, WHITE, va)
        txt(c, 'arrives before Dec 25', vx + 20, vy + 186, 16, DIM, va)
    ga = ss(0.6, 1.2, lt)
    if ga > 0:
        gx, gy, gr = X0 + lw - 100, hy + 160, 62
        c.set_source_rgba(1, 1, 1, 0.12 * ga); c.set_line_width(12)
        c.new_sub_path(); c.arc(gx, gy, gr, math.pi, 2 * math.pi); c.stroke()
        sc = it['score'] * ss(0.8, 1.8, lt)
        col = RED if sc < 40 else GOLD if sc < 60 else GRN
        c.set_source_rgba(*col, ga); c.new_sub_path(); c.arc(gx, gy, gr, math.pi, math.pi + math.pi * sc / 100); c.stroke()
        txt(c, f'{sc:.0f}', gx, gy - 10, 40, col, ga, MONO, True, 'c')
        txt(c, 'STORE DEAL SCORE', gx, gy + 26, 12, DIM, ga, MONO, True, 'c')
    # running total
    box(c, X0, 904, TW, 74, None)
    txt(c, 'GIFT RUN · SAVED SO FAR', X0 + 20, 950, 18, WHITE, 0.7)
    txt(c, f'${saved:,.2f}', X0 + TW - 20, 956, 40, GRN, 1, MONO, True, 'r')
    ticker(c, t, saved)

def ticker(c, t, saved):
    y = 992
    c.set_source_rgba(0.02, 0.03, 0.05, 0.95); c.rectangle(X0, y, TW, 46); c.fill()
    c.set_source_rgba(*CY, 0.4); c.set_line_width(1.5); c.rectangle(X0 + 0.5, y + 0.5, TW - 1, 45); c.stroke()
    c.save(); c.rectangle(X0, y, TW, 46); c.clip()
    c.select_font_face(MONO, 0, 1); c.set_font_size(19)
    wtxt = c.text_extents(TICK)[4]
    off = (t * 160) % wtxt
    for rep in range(3):
        x = X0 + 16 - off + rep * wtxt
        c.set_source_rgba(1, 0.85, 0.35, 0.95); c.move_to(x, y + 30); c.show_text(TICK); c.new_path()
    c.restore()
    txt(c, 'Prices checked live across retailers · Dec 20', X0 + 4, 1064, 14, DIM, 0.7)

def left_overlay(c, it, lt):
    k = VW / 1080
    if it is None:
        return
    bb = it['box']
    if 'boxk' in it:
        ks = it['boxk']
        for (t1, b1), (t2, b2) in zip(ks, ks[1:]):
            if t1 <= lt <= t2:
                u = (lt - t1) / (t2 - t1); bb = tuple(p + (q - p) * u for p, q in zip(b1, b2)); break
        else: bb = ks[-1][1]
    bx, by, bw, bh = [v * k for v in bb]
    g = ss(0.0, 0.35, lt)
    w = bw * (1.25 - 0.25 * g); h = bh * (1.25 - 0.25 * g)
    x0, y0, q = bx - w / 2, by - h / 2, 34
    global SPOT; SPOT = (x0, y0, w, h, g)
    c.set_source_rgba(*CY, g); c.set_line_width(6)
    for (x, y, dx, dy) in ((x0, y0, 1, 1), (x0 + w, y0, -1, 1), (x0, y0 + h, 1, -1), (x0 + w, y0 + h, -1, -1)):
        c.move_to(x, y + dy * q); c.line_to(x, y); c.line_to(x + dx * q, y); c.stroke()
    # mini price tag near item
    a = ss(1.0, 1.3, lt)
    if a > 0:
        tx, ty = 24, 40
        rrect(c, tx, ty, VW - 48, 120, 18); c.set_source_rgba(0.03, 0.05, 0.08, 0.78 * a); c.fill()
        txt(c, it['short'], tx + 20, ty + 40, 24, WHITE, a, SANS, True)
        wd = txt(c, f'${it["here"]:,.2f}', tx + 20, ty + 90, 32, WHITE, a, MONO, True)
        e = ss(2.4, 2.7, lt)
        if e > 0:
            c.set_source_rgba(*RED, e); c.set_line_width(4); c.move_to(tx + 16, ty + 79); c.line_to(tx + 24 + wd * e, ty + 79); c.stroke()
            txt(c, f'→ ${it["bestp"]:,.2f}', tx + 40 + wd, ty + 90, 32, GRN, e, MONO, True)
    ob = ss(2.4, 2.6, lt)
    if ob > 0:
        pulse = 0.75 + 0.25 * math.sin(lt * 14)
        rrect(c, 24, H - 150, VW - 48, 96, 18); c.set_source_rgba(*RED, 0.85 * ob * pulse); c.fill()
        txt(c, f'OVERPAY  +${it["here"] - it["bestp"]:,.2f}', VW / 2, H - 90, 34, WHITE, ob, MONO, True, 'c')
    # sweep line inside the bracket
    if 0.25 < lt < 1.25:
        u = (lt - 0.25) / 1.0; yy = y0 + h * u
        c.set_source_rgba(*CY, 0.9 * math.sin(math.pi * u)); c.set_line_width(4); c.move_to(x0, yy); c.line_to(x0 + w, yy); c.stroke()
        gr = cairo.LinearGradient(0, yy - 60, 0, yy); gr.add_color_stop_rgba(0, *CY, 0); gr.add_color_stop_rgba(1, *CY, 0.25 * math.sin(math.pi * u))
        c.set_source(gr); c.rectangle(x0, yy - 60, w, 60); c.fill()
    # label on the bracket
    lb = ss(0.3, 0.5, lt)
    rrect(c, x0, y0 - 40, 210, 32, 8); c.set_source_rgba(*CY, 0.9 * lb); c.fill()
    txt(c, f'ITEM LOCKED {it["conf"]:.0f}%', x0 + 12, y0 - 18, 16, (0, 0, 0), lb, MONO, True)
    # connector line from bracket to terminal
    c.set_source_rgba(*CY, 0.5 * g); c.set_line_width(1.5)
    c.move_to(bx + w / 2, by); c.line_to(VW, by); c.line_to(X0, 145); c.stroke()

def final_overlay(c, lt):
    a = ss(0.0, 0.5, lt)
    c.set_source_rgba(0.02, 0.03, 0.05, 0.85 * a); c.rectangle(0, 0, W, H); c.fill()
    txt(c, 'ASTRA 6.3 · GIFT RUN COMPLETE', W / 2, 140, 40, CY, a, MONO, True, 'c')
    y = 230
    txt(c, 'GIFT', 380, y, 18, DIM, a); txt(c, 'IN STORE', 1180, y, 18, DIM, a, MONO, False, 'r')
    txt(c, 'BEST', 1400, y, 18, DIM, a, MONO, False, 'r'); txt(c, 'WHERE', 1460, y, 18, DIM, a)
    y += 60
    for k, it in enumerate(ITEMS):
        b = ss(0.3 + 0.25 * k, 0.6 + 0.25 * k, lt)
        txt(c, it['who'], 380, y, 20, GOLD, b, MONO, True)
        txt(c, it['short'], 540, y, 30, WHITE, b, SANS, True)
        txt(c, f'${it["here"]:,.2f}', 1180, y, 26, WHITE, 0.6 * b, MONO, False, 'r')
        txt(c, f'${it["bestp"]:,.2f}', 1400, y, 28, GRN, b, MONO, True, 'r')
        txt(c, it['best'], 1460, y, 24, GRN, b, MONO)
        y += 78
    d = ss(1.6, 2.0, lt)
    c.set_source_rgba(1, 1, 1, 0.25 * d); c.set_line_width(2); c.move_to(380, y - 30); c.line_to(1700, y - 30); c.stroke()
    txt(c, 'TOTAL', 380, y + 20, 26, WHITE, d, MONO, True)
    txt(c, f'${TOT_HERE:,.2f}', 1180, y + 20, 28, WHITE, 0.6 * d, MONO, False, 'r')
    txt(c, f'${TOT_BEST:,.2f}', 1400, y + 20, 32, GRN, d, MONO, True, 'r')
    e = ss(2.3, 2.7, lt)
    txt(c, f'SAVED ${TOT_HERE - TOT_BEST:,.0f} IN ONE WALK THROUGH THE STORE', W / 2, 900, 48, GRN, e, SANS, True, 'c')

SPOT = None
_lut = np.clip(((np.arange(256) / 255.0) ** 0.85) * 255 * 1.08, 0, 255).astype(np.uint8)
_scan = np.ones((H, W - VW, 1), np.float32); _scan[::3] = 0.9
def grade(fr):
    f = cv2.LUT(fr, _lut)
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); hsv[..., 1] = cv2.multiply(hsv[..., 1], 1.3)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
def compose(vframe, t, it, lt, saved, mode):
    global SPOT
    SPOT = None
    img = np.zeros((H, W, 3), np.uint8); img[:] = (16, 11, 7)
    img[:, :VW] = grade(vframe)
    if mode == 'final':
        bl = cv2.GaussianBlur(cv2.resize(grade(vframe), (W // 6, H // 6)), (0, 0), 3)
        img = cv2.resize(bl, (W, H))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    if mode == 'final':
        final_overlay(c, lt)
    else:
        left_overlay(c, it, lt)
        terminal(c, t, it, lt, saved, intro=(mode == 'intro'))
        # divider
        c.set_source_rgba(*CY, 0.6); c.set_line_width(2); c.move_to(VW + 1, 0); c.line_to(VW + 1, H); c.stroke()
    surf.flush()
    if SPOT is not None and mode == 'scan':
        x0, y0, w, h, g = SPOT
        m = np.full((H, VW), 1 - 0.45 * g, np.float32)
        xa, ya, xb, yb = [int(v) for v in (max(0, x0), max(0, y0), min(VW, x0 + w), min(H, y0 + h))]
        m[ya:yb, xa:xb] = 1 + 0.12 * g
        m = cv2.GaussianBlur(m, (0, 0), 25)
        img[:, :VW] = np.clip(img[:, :VW].astype(np.float32) * m[..., None], 0, 255).astype(np.uint8)
    o = np.ndarray((H, W, 4), np.uint8, surf.get_data()); al = o[..., 3:4].astype(np.uint16)
    out = (img.astype(np.uint16) * (255 - al) // 255 + o[..., :3]).astype(np.uint8)
    # neon glow from bright overlay pixels
    sm = cv2.resize(o[..., :3], (W // 3, H // 3), interpolation=cv2.INTER_AREA)
    sm = cv2.threshold(sm, 120, 255, cv2.THRESH_TOZERO)[1]
    glow = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 4), (W, H))
    out = cv2.add(out, (glow * 0.7).astype(np.uint8))
    if mode != 'final':
        out[:, VW:] = (out[:, VW:].astype(np.float32) * _scan).astype(np.uint8)
    # glitch on segment entry
    if mode == 'scan' and lt < 0.14:
        k = 1 - lt / 0.14
        for _ in range(6):
            y = np.random.randint(0, H - 40); hh = np.random.randint(8, 40); dx = int(np.random.randint(-40, 40) * k)
            out[y:y + hh] = np.roll(out[y:y + hh], dx, axis=1)
        out[..., 2] = np.roll(out[..., 2], int(8 * k), axis=1)
    return out

def frames_of(src, start, dur):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(start), '-t', str(dur), '-i', src, '-vf', f'scale={VW}:{H},fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); n = VW * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(H, VW, 3)
    p.wait()

def main(out, stills=None):
    enc = None if stills else subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    def emit(img, t):
        if stills is None: enc.stdin.write(img.tobytes())
        elif any(abs(t - s) < 0.5 / FPS for s in stills): cv2.imwrite(f'still_{t:05.2f}.jpg', img)
    t0 = 0.0; saved = 0.0; last = None
    src, st, du = INTRO
    for k, fr in enumerate(frames_of(src, st, du)):
        if k >= int(round(du * FPS)): break
        emit(compose(fr, k / FPS, None, k / FPS, 0, 'intro'), k / FPS); last = fr
    t0 += du
    for it in ITEMS:
        for k, fr in enumerate(frames_of(it['src'], it['st'], it['du'])):
            if k >= int(round(it['du'] * FPS)): break
            lt = k / FPS
            cur = saved + (it['here'] - it['bestp']) * ss(2.4, 2.8, lt)
            emit(compose(fr, t0 + lt, it, lt, cur, 'scan'), t0 + lt); last = fr
        saved += it['here'] - it['bestp']; t0 += it['du']
    for k in range(int(round(FINAL * FPS))):
        lt = k / FPS
        emit(compose(last, t0 + lt, None, lt, saved, 'final'), t0 + lt)
    if enc: enc.stdin.close(); enc.wait()
    print('dur', t0 + FINAL)

if __name__ == '__main__':
    if sys.argv[1] == 'stills': main(None, [float(x) for x in sys.argv[2:]])
    else: main(sys.argv[1])
