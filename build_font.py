import math
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

UPM = 1000
H = 950          # Digit & cap height (95% of em for bigger clock scale)
HSC = 740        # Small-cap lowercase height (no descenders)
ADV = 418        # Uniform tabular advance for digits 0, 2-9
W = 368          # Digit ink width
X0 = 25          # Left sidebearing
SV = 96          # Vertical stem thickness
SH = 106         # Horizontal bar thickness
CH = 54          # Outer chamfer
ICH = 20         # Inner counter chamfer
ASC = 975        # Tight ascender
DESC = -25       # Tight descender


def chamfer_rect(x0, y0, x1, y1, ch_bl=0, ch_br=0, ch_tr=0, ch_tl=0):
    pts = []
    pts.append((x0 + ch_bl, y0) if ch_bl > 0 else (x0, y0))
    if ch_br > 0:
        pts.extend([(x1 - ch_br, y0), (x1, y0 + ch_br)])
    else:
        pts.append((x1, y0))
    if ch_tr > 0:
        pts.extend([(x1, y1 - ch_tr), (x1 - ch_tr, y1)])
    else:
        pts.append((x1, y1))
    if ch_tl > 0:
        pts.extend([(x0 + ch_tl, y1), (x0, y1 - ch_tl)])
    else:
        pts.append((x0, y1))
    if ch_bl > 0:
        pts.append((x0, y0 + ch_bl))
    return Polygon(pts).buffer(0)


def poly_bar(p1, p2, width, extend=0):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length == 0:
        return Polygon()
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    x1 -= ux * extend
    y1 -= uy * extend
    x2 += ux * extend
    y2 += uy * extend
    hw = width / 2.0
    return Polygon([
        (x1 + nx * hw, y1 + ny * hw),
        (x2 + nx * hw, y2 + ny * hw),
        (x2 - nx * hw, y2 - ny * hw),
        (x1 - nx * hw, y1 - ny * hw),
    ]).buffer(0)


def u_union(geoms, clip=None):
    valid = [g.buffer(0) for g in geoms if g is not None and not g.is_empty]
    if not valid:
        return Polygon()
    res = unary_union(valid).buffer(0)
    if clip is not None:
        res = res.intersection(clip).buffer(0)
    return res


def safe_poly(pts):
    return Polygon(pts).buffer(0)


def scale_to_smallcap(geom, adv, h_from=H, h_to=HSC):
    sy = h_to / h_from
    sx = 0.88
    scaled = affinity.scale(geom, xfact=sx, yfact=sy, origin=(0, 0)).buffer(0)
    new_adv = max(int(round(adv * sx)), 170)
    minx, _, maxx, _ = scaled.bounds
    dx = (new_adv - (maxx - minx)) / 2.0 - minx
    return affinity.translate(scaled, xoff=dx, yoff=0).buffer(0), new_adv


def build_glyphs():
    G = {}
    clip_d = box(0, 0, ADV, H)
    G[" "] = (Polygon(), 215)

    # Digits 0-9 (chamfered industrial style with slashed zero)
    outer0 = chamfer_rect(X0, 0, X0 + W, H, CH, CH, CH, CH)
    inner0 = chamfer_rect(X0 + SV, SH, X0 + W - SV, H - SH, ICH, ICH, ICH, ICH)
    slash0 = poly_bar((X0 + 28, 128), (X0 + W - 28, H - 128), 64, extend=24)
    G["0"] = (u_union([outer0.difference(inner0), slash0], box(8, 0, ADV - 8, H)), ADV)

    adv1, x1, cx1 = 318, 26, 182
    stem1 = safe_poly([
        (cx1 - SV / 2, 0), (cx1 + SV / 2, 0), (cx1 + SV / 2, H),
        (cx1 - SV / 2 + 22, H), (cx1 - SV / 2, H - 24),
    ])
    flag1 = safe_poly([
        (x1, H - 230), (x1, H - 118), (cx1 - SV / 2 + 22, H),
        (cx1 + SV / 2, H), (cx1 + SV / 2, H - 115),
        (cx1 - SV / 2 + 12, H - 115), (cx1 - SV / 2 + 12, H - 135),
        (x1 + 52, H - 230),
    ])
    elbow1 = safe_poly([(x1, H - 140), (cx1, H), (cx1, H - 140)])
    base1 = chamfer_rect(x1 + 4, 0, adv1 - 24, 96, 0, 0, 26, 26)
    G["1"] = (u_union([stem1, flag1, elbow1, base1], box(0, 0, adv1, H)), adv1)

    top2 = chamfer_rect(X0, H - 325, X0 + W, H, 0, 0, CH, CH).difference(
        chamfer_rect(X0 + SV, H - 340, X0 + W - SV, H - SH, 0, 0, ICH, ICH)
    ).difference(safe_poly([(X0 - 5, H - 250), (X0 + SV + 5, H - 205), (X0 + SV + 5, H - 340), (X0 - 5, H - 340)]))
    leg2 = box(X0 + W - SV, 520, X0 + W, H - CH)
    diag2 = safe_poly([
        (X0, 96), (X0, 225), (X0 + W - SV - 6, 610), (X0 + W, 610),
        (X0 + W, 485), (X0 + 118, SH - 10), (X0 + 118, 0), (X0, 0),
    ])
    bot2 = chamfer_rect(X0, 0, X0 + W, SH, 0, 0, 28, 0)
    G["2"] = (u_union([top2, leg2, diag2, bot2], clip_d), ADV)

    top3 = chamfer_rect(X0, H / 2 - SH / 2, X0 + W, H, 0, CH, CH, CH).difference(
        chamfer_rect(X0 + SV, H / 2 + SH / 2, X0 + W - SV, H - SH, 0, ICH, ICH, ICH)
    )
    bot3 = chamfer_rect(X0, 0, X0 + W, H / 2 + SH / 2, CH, CH, CH, 0).difference(
        chamfer_rect(X0 + SV, SH, X0 + W - SV, H / 2 - SH / 2, ICH, ICH, ICH, 0)
    )
    cuts3 = [
        box(X0 - 5, H / 2 + SH / 2 - 5, X0 + SV + 5, H - 220),
        box(X0 - 5, 220, X0 + SV + 5, H / 2 - SH / 2 + 5),
        safe_poly([(X0 - 5, H / 2 - SH / 2 - 5), (X0 + 96, H / 2 - SH / 2 - 5), (X0 + 132, H / 2 + SH / 2 + 5), (X0 - 5, H / 2 + SH / 2 + 5)]),
        safe_poly([(X0 + W + 5, H / 2 - 56), (X0 + W - 38, H / 2), (X0 + W + 5, H / 2 + 56)]),
        safe_poly([(X0 - 5, H - 220), (X0 + SV + 5, H - 175), (X0 + SV + 5, H - 250), (X0 - 5, H - 250)]),
        safe_poly([(X0 - 5, 220), (X0 + SV + 5, 175), (X0 + SV + 5, 250), (X0 - 5, 250)]),
    ]
    G["3"] = (u_union([top3, bot3], clip_d).difference(u_union(cuts3)).buffer(0), ADV)

    rx4 = X0 + W - 40
    stem4 = safe_poly([(rx4 - SV, 0), (rx4, 0), (rx4, H), (rx4 - SV + 26, H), (rx4 - SV, H - 30)])
    bar4 = chamfer_rect(X0, 260, X0 + W - 4, 260 + SH, 0, 18, 18, 0)
    diag4 = safe_poly([
        (X0, 260), (X0, 395), (rx4 - SV + 24, H), (rx4, H),
        (rx4, H - 155), (X0 + 104, 260 + SH - 5), (X0 + 104, 260),
    ])
    G["4"] = (u_union([stem4, bar4, diag4], clip_d), ADV)

    top5 = chamfer_rect(X0, H - SH, X0 + W, H, 0, 34, 0, 0)
    left5 = box(X0, 480, X0 + SV, H)
    bot5 = chamfer_rect(X0, 0, X0 + W, 570, CH, CH, CH, 0).difference(
        chamfer_rect(X0 + SV, SH, X0 + W - SV, 570 - SH, ICH, ICH, ICH, 0)
    ).difference(safe_poly([(X0 - 5, 220), (X0 + SV + 5, 175), (X0 + SV + 5, 570 - SH + 5), (X0 - 5, 570 - SH + 5)]))
    G["5"] = (u_union([top5, left5, bot5, box(X0, 570 - SH, X0 + SV + 24, 570)], clip_d), ADV)

    outer6 = chamfer_rect(X0, 0, X0 + W, H, CH, CH, CH, CH)
    ring6 = outer6.difference(u_union([
        chamfer_rect(X0 + SV, SH, X0 + W - SV, 480, ICH, ICH, ICH, ICH),
        chamfer_rect(X0 + SV, 480 + SH, X0 + W - SV, H - SH, 0, ICH, ICH, ICH),
    ]))
    open6 = safe_poly([(X0 + W - SV - 5, 480 + SH - 5), (X0 + W + 5, 480 + SH - 5), (X0 + W + 5, H - 220), (X0 + W - SV - 5, H - 175)])
    G["6"] = (ring6.difference(open6).intersection(clip_d).buffer(0), ADV)

    top7 = chamfer_rect(X0, H - SH, X0 + W, H, 0, 0, 0, 18)
    fang7 = chamfer_rect(X0, H - 210, X0 + 82, H, 0, 0, 0, 18)
    diag7 = safe_poly([(X0 + W, H - 140), (X0 + W, H), (X0 + W - 104, H), (X0 + W - 104, H - 135), (X0 + 78, 0), (X0 + 188, 0)])
    G["7"] = (u_union([top7, fang7, diag7], clip_d), ADV)

    outer8 = chamfer_rect(X0, 0, X0 + W, H, CH, CH, CH, CH)
    hmid = H / 2
    cuts8 = [
        chamfer_rect(X0 + SV, SH, X0 + W - SV, hmid - SH / 2 + 4, ICH, ICH, ICH, ICH),
        chamfer_rect(X0 + SV, hmid + SH / 2 - 4, X0 + W - SV, H - SH, ICH, ICH, ICH, ICH),
        safe_poly([(X0 - 5, hmid - 58), (X0 + 38, hmid), (X0 - 5, hmid + 58)]),
        safe_poly([(X0 + W + 5, hmid - 58), (X0 + W - 38, hmid), (X0 + W + 5, hmid + 58)]),
    ]
    G["8"] = (outer8.difference(u_union(cuts8)).intersection(clip_d).buffer(0), ADV)
    G["9"] = (affinity.rotate(G["6"][0], 180, origin=(ADV / 2, H / 2)).intersection(clip_d).buffer(0), ADV)

    # Colon, |-/ triad, and punctuation
    adv_c, adv_p = 198, 172
    cxc, cp = adv_c / 2, adv_p / 2
    bw, bh, sk = 104, 118, 42

    def slant_dot(yc):
        return safe_poly([
            (cxc - bw / 2 - sk / 2, yc - bh / 2), (cxc + bw / 2 - sk / 2, yc - bh / 2),
            (cxc + bw / 2 + sk / 2, yc + bh / 2), (cxc - bw / 2 + sk / 2, yc + bh / 2),
        ])

    G[":"] = (u_union([slant_dot(250), slant_dot(690)], box(0, 0, adv_c, H)), adv_c)
    G["."] = (safe_poly([(cp - 52, 0), (cp + 42, 0), (cp + 58, 116), (cp - 36, 116)]), adv_p)
    G[","] = (safe_poly([(cp - 56, -25), (cp + 16, -25), (cp + 58, 118), (cp - 36, 118)]), adv_p)
    G[";"] = (u_union([safe_poly([(cxc - 56, -25), (cxc + 18, -25), (cxc + 58, 118), (cxc - 36, 118)]), slant_dot(690)]), adv_c)
    G["|"] = (box(38, 0, 134, H), 172)
    G["-"] = (safe_poly([(24, H / 2 - 52), (242, H / 2 - 52), (266, H / 2 + 52), (48, H / 2 + 52)]), 290)
    G["/"] = (poly_bar((52, 0), (304, H), 96).intersection(box(0, 0, 356, H)).buffer(0), 356)
    G["\\"] = (poly_bar((304, 0), (52, H), 96).intersection(box(0, 0, 356, H)).buffer(0), 356)
    G["!"] = (u_union([
        safe_poly([(cp - 50, 225), (cp + 50, 225), (cp + 54, H), (cp - 54, H)]),
        safe_poly([(cp - 50, 0), (cp + 44, 0), (cp + 58, 118), (cp - 36, 118)]),
    ]), adv_p)
    topq = chamfer_rect(X0, 420, X0 + W, H, 0, CH, CH, CH).difference(
        chamfer_rect(X0 + SV, 420 + SH, X0 + W - SV, H - SH, 0, ICH, ICH, ICH)
    ).difference(u_union([box(X0 - 5, 420, X0 + SV + 5, H - 210), box(X0 - 5, 415, X0 + W / 2 - SV / 2, 420 + SH + 5)]))
    G["?"] = (u_union([topq, box(ADV / 2 - SV / 2, 225, ADV / 2 + SV / 2, 440), safe_poly([(ADV / 2 - 52, 0), (ADV / 2 + 42, 0), (ADV / 2 + 58, 118), (ADV / 2 - 36, 118)])], clip_d), ADV)
    G["+"] = (u_union([box(X0 + 20, H / 2 - 50, X0 + W - 20, H / 2 + 50), box(ADV / 2 - 50, H / 2 - 175, ADV / 2 + 50, H / 2 + 175)]), ADV)
    G["="] = (u_union([box(X0 + 20, H / 2 + 70, X0 + W - 20, H / 2 + 165), box(X0 + 20, H / 2 - 165, X0 + W - 20, H / 2 - 70)]), ADV)
    G["_"] = (box(10, 0, ADV - 10, 78), ADV)
    adv_par = 208
    G["("] = (chamfer_rect(34, 0, adv_par - 20, H, CH, 0, 0, CH).difference(chamfer_rect(116, 92, adv_par + 10, H - 92, ICH, 0, 0, ICH)), adv_par)
    G[")"] = (affinity.rotate(G["("][0], 180, origin=(adv_par / 2, H / 2)).buffer(0), adv_par)
    G["["] = (box(34, 0, adv_par - 20, H).difference(box(112, 86, adv_par + 10, H - 86)), adv_par)
    G["]"] = (affinity.rotate(G["["][0], 180, origin=(adv_par / 2, H / 2)).buffer(0), adv_par)
    G["'"] = (safe_poly([(40, H - 230), (104, H - 230), (120, H), (38, H)]), 148)
    G['"'] = (u_union([safe_poly([(28, H - 230), (90, H - 230), (104, H), (26, H)]), safe_poly([(138, H - 230), (200, H - 230), (214, H), (136, H)])]), 246)
    G["°"] = (chamfer_rect(30, H - 280, 220, H, 36, 36, 36, 36).difference(chamfer_rect(87, H - 223, 163, H - 57, 14, 14, 14, 14)), 250)
    G["%"] = (u_union([
        poly_bar((52, 0), (366, H), 76).intersection(clip_d),
        chamfer_rect(24, H - 300, 184, H, 32, 32, 32, 32).difference(chamfer_rect(76, H - 248, 132, H - 52, 12, 12, 12, 12)),
        chamfer_rect(234, 0, 394, 300, 32, 32, 32, 32).difference(chamfer_rect(286, 52, 342, 248, 12, 12, 12, 12)),
    ], clip_d), ADV)
    G["*"] = (u_union([box(ADV / 2 - 34, H - 320, ADV / 2 + 34, H), poly_bar((ADV / 2 - 115, H - 240), (ADV / 2 + 115, H - 80), 64), poly_bar((ADV / 2 - 115, H - 80), (ADV / 2 + 115, H - 240), 64)], clip_d), ADV)
    G["<"] = (u_union([poly_bar((X0 + W - 20, H / 2 + 230), (X0 + 30, H / 2), 92, extend=15), poly_bar((X0 + 30, H / 2), (X0 + W - 20, H / 2 - 230), 92, extend=15)], clip_d), ADV)
    G[">"] = (affinity.rotate(G["<"][0], 180, origin=(ADV / 2, H / 2)).buffer(0), ADV)
    G["#"] = (u_union([poly_bar((102, 0), (172, H), 68), poly_bar((246, 0), (316, H), 68), box(22, 260, ADV - 22, 345), box(22, 605, ADV - 22, 690)], clip_d), ADV)
    G["&"] = (u_union([
        chamfer_rect(X0, 0, X0 + W, 515, CH, CH, CH, CH).difference(chamfer_rect(X0 + SV, SH, X0 + W - SV, 515 - SH, ICH, ICH, ICH, ICH)),
        chamfer_rect(X0 + 16, 460, X0 + W - 42, H, CH, CH, CH, CH).difference(chamfer_rect(X0 + SV + 10, 460 + SH, X0 + W - SV - 30, H - SH, ICH, ICH, ICH, ICH)),
    ], clip_d), ADV)
    G["@"] = (chamfer_rect(X0, 0, X0 + W, H, CH, CH, CH, CH).difference(
        chamfer_rect(X0 + 80, 95, X0 + W - 80, H - 95, ICH, ICH, ICH, ICH)
    ).union(chamfer_rect(X0 + 120, 260, X0 + W - 120, H - 260, 26, 26, 26, 26).difference(box(X0 + 185, 340, X0 + W - 185, H - 340))).intersection(clip_d).buffer(0), ADV)

    # Uppercase A-Z + Ø
    ring_o = chamfer_rect(X0, 0, X0 + W, H, CH, CH, CH, CH).difference(
        chamfer_rect(X0 + SV, SH, X0 + W - SV, H - SH, ICH, ICH, ICH, ICH)
    )
    G["O"] = (ring_o, ADV)
    G["Ø"] = (u_union([ring_o, poly_bar((X0 + 28, 128), (X0 + W - 28, H - 128), 64, extend=24)], box(8, 0, ADV - 8, H)), ADV)
    G["I"] = (box(41, 0, 41 + SV, H), 178)
    G["H"] = (u_union([box(X0, 0, X0 + SV, H), box(X0 + W - SV, 0, X0 + W, H), box(X0, H / 2 - SH / 2, X0 + W, H / 2 + SH / 2)], clip_d), ADV)
    G["L"] = (u_union([box(X0, 0, X0 + SV, H), box(X0, 0, X0 + W, SH)], clip_d), ADV)
    G["E"] = (u_union([box(X0, 0, X0 + SV, H), box(X0, H - SH, X0 + W, H), box(X0, H / 2 - SH / 2, X0 + W - 38, H / 2 + SH / 2), box(X0, 0, X0 + W, SH)], clip_d), ADV)
    G["F"] = (u_union([box(X0, 0, X0 + SV, H), box(X0, H - SH, X0 + W, H), box(X0, H / 2 - SH / 2, X0 + W - 38, H / 2 + SH / 2)], clip_d), ADV)
    G["T"] = (u_union([box(X0 - 4, H - SH, X0 + W + 4, H), box(ADV / 2 - SV / 2, 0, ADV / 2 + SV / 2, H)], clip_d), ADV)
    G["A"] = (chamfer_rect(X0, 0, X0 + W, H, 0, 0, CH, CH).difference(u_union([
        chamfer_rect(X0 + SV, H / 2 + SH / 2 - 10, X0 + W - SV, H - SH, 0, 0, ICH, ICH),
        box(X0 + SV, -5, X0 + W - SV, H / 2 - SH / 2 - 10),
    ])), ADV)
    G["B"] = (chamfer_rect(X0, 0, X0 + W, H, 0, CH, CH, 0).difference(u_union([
        chamfer_rect(X0 + SV, SH, X0 + W - SV, H / 2 - SH / 2 + 6, 0, ICH, ICH, 0),
        chamfer_rect(X0 + SV, H / 2 + SH / 2 - 6, X0 + W - SV, H - SH, 0, ICH, ICH, 0),
        safe_poly([(X0 + W + 5, H / 2 - 52), (X0 + W - 38, H / 2), (X0 + W + 5, H / 2 + 52)]),
    ])), ADV)
    G["C"] = (ring_o.difference(box(X0 + W - SV - 5, 220, X0 + W + 5, H - 220)).buffer(0), ADV)
    G["D"] = (chamfer_rect(X0, 0, X0 + W, H, 0, CH, CH, 0).difference(chamfer_rect(X0 + SV, SH, X0 + W - SV, H - SH, 0, ICH, ICH, 0)), ADV)
    G["G"] = (ring_o.difference(box(X0 + W - SV - 5, 420, X0 + W + 5, H - 220)).union(box(X0 + W / 2 - 10, 390, X0 + W, 390 + SH)).intersection(clip_d).buffer(0), ADV)
    G["J"] = (chamfer_rect(X0, 0, X0 + W, H, CH, CH, 0, 0).difference(u_union([box(X0 + SV, SH, X0 + W - SV, H + 5), box(X0 - 5, 260, X0 + SV + 5, H + 5)])), ADV)
    G["K"] = (u_union([box(X0, 0, X0 + SV, H), poly_bar((X0 + SV - 15, H / 2 - 40), (X0 + W - 15, H), 90, extend=10), poly_bar((X0 + SV - 15, H / 2 + 40), (X0 + W - 15, 0), 90, extend=10)], clip_d), ADV)
    advm, wm = 506, 456
    G["M"] = (u_union([box(X0, 0, X0 + SV, H), box(X0 + wm - SV, 0, X0 + wm, H), poly_bar((X0 + 48, H - 15), (advm / 2, 315), 68, extend=15), poly_bar((X0 + wm - 48, H - 15), (advm / 2, 315), 68, extend=15)], box(0, 0, advm, H)), advm)
    G["N"] = (u_union([box(X0, 0, X0 + SV, H), box(X0 + W - SV, 0, X0 + W, H), poly_bar((X0 + 52, H - 10), (X0 + W - 52, 10), 82, extend=25)], clip_d), ADV)
    G["P"] = (u_union([box(X0, 0, X0 + SV, H), chamfer_rect(X0, 385, X0 + W, H, 0, CH, CH, 0).difference(chamfer_rect(X0 + SV, 385 + SH, X0 + W - SV, H - SH, 0, ICH, ICH, 0))], clip_d), ADV)
    G["Q"] = (u_union([ring_o, poly_bar((X0 + W / 2, 220), (X0 + W + 4, 8), 80)], clip_d), ADV)
    G["R"] = (u_union([G["P"][0], poly_bar((X0 + W - SV - 30, 415), (X0 + W - 18, 0), 90, extend=12)], clip_d), ADV)
    top_s = chamfer_rect(X0, H / 2 - SH / 2, X0 + W, H, CH, 0, CH, CH).difference(chamfer_rect(X0 + SV, H / 2 + SH / 2, X0 + W - SV, H - SH, ICH, 0, ICH, ICH)).difference(box(X0 + W - SV - 5, H / 2 + SH / 2 - 5, X0 + W + 5, H - 220))
    bot_s = chamfer_rect(X0, 0, X0 + W, H / 2 + SH / 2, CH, CH, CH, 0).difference(chamfer_rect(X0 + SV, SH, X0 + W - SV, H / 2 - SH / 2, ICH, ICH, ICH, 0)).difference(box(X0 - 5, 220, X0 + SV + 5, H / 2 - SH / 2 + 5))
    G["S"] = (u_union([top_s, bot_s], clip_d), ADV)
    G["U"] = (chamfer_rect(X0, 0, X0 + W, H, CH, CH, 0, 0).difference(chamfer_rect(X0 + SV, SH, X0 + W - SV, H + 5, ICH, ICH, 0, 0)), ADV)
    G["V"] = (u_union([poly_bar((X0 + 44, H), (ADV / 2 - 18, 0), 88, extend=20), poly_bar((X0 + W - 44, H), (ADV / 2 + 18, 0), 88, extend=20)], clip_d), ADV)
    G["W"] = (affinity.rotate(G["M"][0], 180, origin=(advm / 2, H / 2)).buffer(0), advm)
    G["X"] = (u_union([poly_bar((X0 + 46, 0), (X0 + W - 46, H), 86, extend=20), poly_bar((X0 + 46, H), (X0 + W - 46, 0), 86, extend=20)], clip_d), ADV)
    G["Y"] = (u_union([box(ADV / 2 - SV / 2, 0, ADV / 2 + SV / 2, H / 2 + 20), poly_bar((X0 + 46, H), (ADV / 2, H / 2 - 20), 84, extend=20), poly_bar((X0 + W - 46, H), (ADV / 2, H / 2 - 20), 84, extend=20)], clip_d), ADV)
    G["Z"] = (u_union([box(X0, H - SH, X0 + W, H), box(X0, 0, X0 + W, SH), poly_bar((X0 + 52, SH - 15), (X0 + W - 52, H - SH + 15), 90, extend=35)], clip_d), ADV)

    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        G[ch.lower()] = scale_to_smallcap(G[ch][0], G[ch][1])
    G["ø"] = scale_to_smallcap(G["Ø"][0], G["Ø"][1])
    return G


def orient_contour(coords, clockwise=True):
    pts = [(int(round(x)), int(round(y))) for x, y in coords]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    dedup = []
    for p in pts:
        if not dedup or p != dedup[-1]:
            dedup.append(p)
    if len(dedup) > 1 and dedup[0] == dedup[-1]:
        dedup.pop()
    if len(dedup) < 3:
        return []
    area = 0.5 * sum(dedup[i][0] * dedup[(i + 1) % len(dedup)][1] - dedup[(i + 1) % len(dedup)][0] * dedup[i][1] for i in range(len(dedup)))
    if abs(area) < 1.0:
        return []
    if (clockwise and area > 0) or (not clockwise and area < 0):
        dedup.reverse()
    return dedup


def geom_to_ttglyph(geom):
    pen = TTGlyphPen(None)
    if geom is None or geom.is_empty:
        return pen.glyph()
    polys = [geom] if isinstance(geom, Polygon) else [g for g in geom.geoms if isinstance(g, Polygon)]
    for poly in polys:
        ext = orient_contour(list(poly.exterior.coords), clockwise=True)
        if not ext:
            continue
        pen.moveTo(ext[0])
        for pt in ext[1:]:
            pen.lineTo(pt)
        pen.closePath()
        for hole in poly.interiors:
            hpts = orient_contour(list(hole.coords), clockwise=False)
            if not hpts:
                continue
            pen.moveTo(hpts[0])
            for pt in hpts[1:]:
                pen.lineTo(pt)
            pen.closePath()
    return pen.glyph()


GLYPH_NAMES = {
    " ": "space", ":": "colon", ";": "semicolon", ".": "period", ",": "comma",
    "!": "exclam", "?": "question", "-": "hyphen", "_": "underscore",
    "/": "slash", "\\": "backslash", "|": "bar", "+": "plus", "=": "equal",
    "(": "parenleft", ")": "parenright", "[": "bracketleft", "]": "bracketright",
    "'": "quotesingle", '"': "quotedbl", "°": "degree", "%": "percent",
    "&": "ampersand", "#": "numbersign", "@": "at", "*": "asterisk",
    "<": "less", ">": "greater", "Ø": "Oslash", "ø": "oslash",
    "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
    "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine",
}


def main():
    G = build_glyphs()
    glyph_order = [".notdef"] + [GLYPH_NAMES.get(ch, ch) for ch in G]
    cmap = {ord(ch): GLYPH_NAMES.get(ch, ch) for ch in G}
    notdef = box(30, 0, 340, H).difference(box(85, 55, 285, H - 55))
    glyf_dict = {".notdef": geom_to_ttglyph(notdef)}
    hmtx_dict = {".notdef": (370, 30)}
    for ch, (geom, adv) in G.items():
        gn = GLYPH_NAMES.get(ch, ch)
        glyf_dict[gn] = geom_to_ttglyph(geom)
        lsb = int(round(geom.bounds[0])) if geom is not None and not geom.is_empty else 0
        hmtx_dict[gn] = (int(adv), lsb)

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyf_dict)
    fb.setupHorizontalMetrics(hmtx_dict)
    fb.setupHorizontalHeader(ascent=ASC, descent=DESC, lineGap=0)
    fb.setupNameTable({
        "familyName": "Shenno Clock",
        "styleName": "Bold",
        "uniqueFontIdentifier": "1.000;SHEN;ShennoClock-Bold",
        "fullName": "Shenno Clock Bold",
        "psName": "ShennoClock-Bold",
        "version": "Version 1.000",
        "designer": "Custom for Shenno",
        "description": "Bold chamfered industrial display clock font with Twenty One Pilots vibes, tuned for big lock screen legibility.",
    })
    fb.setupOS2(
        version=4,
        usWeightClass=700,
        usWidthClass=4,
        fsType=0,
        fsSelection=0x0020 | 0x0080,
        sTypoAscender=ASC,
        sTypoDescender=DESC,
        sTypoLineGap=0,
        usWinAscent=ASC,
        usWinDescent=abs(DESC),
        sxHeight=HSC,
        sCapHeight=H,
        ulUnicodeRange1=0b11,
    )
    fb.setupPost(formatType=2.0)
    fb.font["head"].macStyle = 1
    out_path = "Shenno-Clock-Font.ttf"
    fb.save(out_path)
    print(f"Built {out_path} ({len(glyph_order)} glyphs)")


if __name__ == "__main__":
    main()
