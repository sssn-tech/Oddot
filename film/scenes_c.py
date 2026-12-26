"""Act three: the quiet review, the privacy line and the signature."""
import skia

from core import (BEAT, FPS, GREY, H, W, WHITE, Headline, Pose, app_icon, clamp, cover,
                  draw_text, eo, fill, image, land, mix, plate, ramp, rect, rrect, settle)

CELLS_X = [(669, 701), (707, 740), (745, 778), (784, 816), (822, 854), (860, 893), (899, 931),
           (937, 970), (975, 1008), (1013, 1046), (1052, 1084), (1090, 1123), (1128, 1161),
           (1167, 1200), (1204, 1239), (1244, 1276), (1282, 1314), (1319, 1354), (1358, 1391),
           (1397, 1430), (1435, 1468), (1474, 1506), (1511, 1544), (1550, 1583)]
CELLS_Y = [(345, 373), (383, 412), (422, 450), (460, 489), (498, 527), (537, 565)]
CARD_IN = (48, 48, 48)
DIM = (59, 59, 59)


def s_review(c, b, L):
    k = L["k"]
    if b < 4:
        img = image(f"{L['code']}-review")
        sc, al = land(b)
        pose = Pose((423, 261, 1684, 616), W / 2, 660, 1.2 * sc)
        sweep = mix(-1.0, 25.0, clamp(b / 2.6))  # the day fills in, hour by hour

        def inner(c):
            for ci, (x0, x1) in enumerate(CELLS_X):
                u = clamp(sweep - ci)
                if u >= 1:
                    continue
                for (y0, y1) in CELLS_Y:
                    c.drawRRect(rrect(x0 - 1, y0 - 1, x1 + 1, y1 + 1, 6), fill(DIM, 1 - u))
            a = 1 - eo(ramp(b, 2.6, 10))
            if a > 0:
                cover(c, (1596, 338, 1676, 572), CARD_IN, a)

        plate(c, img, pose, inner=inner, alpha=al, rsrc=31, border=0)
        Headline(L["review"], 78 * k, 250).draw(c, b)
        return
    Headline(L["private"], 124 * k, H / 2, accent=1).draw(c, b, nframes=8, lift=14)


def s_end(c, b, L, step=2.0, rest=3.1):
    """Icon, name, line. Everything is locked well before the last sound decays."""
    k = L["k"]
    f = b * BEAT * FPS
    p = clamp((f + 1) / 16)
    icon_y, name_y, tag_y = 398, 626, 732
    # the ribbon keeps turning the way it does in the app, then comes to rest
    turn = 1.05 - 1.25 * (1 - eo(clamp(b * BEAT / rest), 3.0))
    app_icon(c, W / 2, icon_y, 232, reveal=eo(clamp((f + 1) / 34), 2.2),
             alpha=clamp((f + 2.5) / 3), scale=mix(0.86, 1.0, settle(p)), t=turn)
    q = (b - step) * BEAT * FPS
    if q >= -0.5:
        u = eo(clamp((q + 1) / 10), 4)
        draw_text(c, "Jarvis", 112, W / 2, name_y, weight=650, alpha=clamp((q + 2.5) / 3),
                  dy=(1 - u) * 18, blur=(1 - u) * 5)
    q = (b - 2 * step) * BEAT * FPS
    if q >= -0.5:
        u = eo(clamp((q + 1) / 10), 4)
        draw_text(c, L["tagline"], 50 * k, W / 2, tag_y, weight=500, color=(168, 168, 174),
                  alpha=clamp((q + 2.5) / 3), dy=(1 - u) * 14, blur=(1 - u) * 4)
