# -*- coding: utf-8 -*-
"""自动抠图（纯 PIL 实现，零新增第三方依赖）。

设计目标：在不引入 opencv / numpy 的前提下，把「纯色背景证件照」的背景去掉，
使单文件 exe 完全离线、不增大体积、不依赖本机环境。

算法要点（相比上游 cv2 版的修正）：
  1. 等比缩放 + 居中裁剪到目标尺寸，不再粗暴拉伸变形；
  2. 背景色取四角样本均值，不再只看 (0,0) 一个像素；
  3. 用「从四边出发的连通区域」判定背景，避免把人物衣服/衬衫里
     与背景同色的部分挖穿（上游 inRange 是全局阈值，会挖空主体内部）；
  4. 贴入坐标统一为 (x, y) 语义：上游 numpy [y,x] 索引对应 (1500, 690)；
  5. 边缘羽化，避免锯齿；
  6. 自适应容差：抠掉过多 / 几乎没抠到时自动调整重来一次。
  7. 原图自带有效 alpha 时直接尊重原透明通道，不做二次抠图。

仅适用于纯色（或近似纯色）背景。复杂背景属于上游 ToDo，本模块不承诺效果，
会尽力处理并在 info 里给出提示。
"""

import PIL.Image as PImage
from PIL import ImageChops, ImageDraw, ImageFilter, ImageStat

_SENTINEL = (255, 0, 255)  # floodfill 哨兵色，正常照片极少出现


def _fit_cover(im, size):
    """等比缩放并居中裁剪，铺满 size（cover），不拉伸变形。"""
    tw, th = size
    sw, sh = im.size
    if sw <= 0 or sh <= 0:
        raise ValueError("头像尺寸非法")
    scale = max(tw / float(sw), th / float(sh))
    nw, nh = max(tw, int(round(sw * scale))), max(th, int(round(sh * scale)))
    im = im.resize((nw, nh), PImage.LANCZOS)
    left, top = (nw - tw) // 2, (nh - th) // 2
    return im.crop((left, top, left + tw, top + th))


def _corner_bg(im):
    """取四角小块均值作为背景色估计，返回 (r,g,b) 与四角离散度。"""
    w, h = im.size
    k = max(4, min(w, h) // 25)
    boxes = [(0, 0, k, k), (w - k, 0, w, k),
             (0, h - k, k, h), (w - k, h - k, w, h)]
    means = []
    for box in boxes:
        st = ImageStat.Stat(im.crop(box))
        means.append(tuple(int(round(v)) for v in st.mean[:3]))
    bg = tuple(int(round(sum(m[c] for m in means) / 4.0)) for c in range(3))
    spread = max(
        max(m[c] for m in means) - min(m[c] for m in means) for c in range(3)
    )
    return bg, spread


def _edge_seeds(size):
    """四边均匀取种子点 + 四角，保证任意方向的连通背景都能被填充到。"""
    w, h = size
    pts = []
    for t in (0, 1, 2, 3, 4):
        x = int((w - 1) * t / 4.0)
        pts.append((x, 0))
        pts.append((x, h - 1))
    for t in (1, 2, 3):
        y = int((h - 1) * t / 4.0)
        pts.append((0, y))
        pts.append((w - 1, y))
    return pts


def _flood_mask(im, tol, bg=None):
    """从边缘做连通填充，返回「背景=0 / 前景=255」的 L 图。

    种子点若与估计背景色相差过大（例如人物贴边），跳过该种子，
    避免把人物区域误判成背景。
    """
    probe = im.copy()
    sentinel = _SENTINEL
    if bg is not None and sum(abs(a - b) for a, b in zip(bg, sentinel)) <= tol:
        sentinel = (0, 255, 0)  # 极少数品红背景的兜底
    pix = probe.load()
    for pt in _edge_seeds(im.size):
        try:
            c = pix[pt][:3]
            if bg is not None and sum(abs(a - b) for a, b in zip(c, bg)) > tol:
                continue
            ImageDraw.floodfill(probe, pt, sentinel, thresh=tol)
        except Exception:
            continue
    # floodfill 后哨兵色像素即背景；列表推导在 500x670 上约 0.1~0.2s
    data = probe.getdata()
    mask = PImage.new("L", im.size)
    mask.putdata([0 if px[:3] == sentinel else 255 for px in data])
    return mask


def _has_real_alpha(im):
    """判断原图是否自带有效透明通道（避免对已抠好的 PNG 二次处理）。"""
    if im.mode not in ("RGBA", "LA") and "transparency" not in im.info:
        return False
    a = im.convert("RGBA").getchannel("A")
    return a.getextrema()[0] < 250


def auto_matte(avatar, size=(500, 670), tolerance=60, feather=0.8):
    """自动抠图，返回 (RGBA 头像, info dict)。全部只用 Pillow。

    tolerance —— 颜色容差（三通道绝对差之和，10~150，默认 60）；越大抠得越狠
    feather   —— 边缘羽化半径（像素），0 关闭
    info 含：transparent_ratio / bg_color / bg_spread / tolerance_used / note
    """
    if avatar is None:
        raise ValueError("avatar 不能为空")
    src = avatar.convert("RGBA")
    if _has_real_alpha(src):
        fitted = _fit_cover(src, size)
        return fitted, {
            "transparent_ratio": None,
            "bg_color": None,
            "bg_spread": 0,
            "tolerance_used": tolerance,
            "note": "原图已含透明通道，直接使用，未做二次抠图",
        }

    rgb = _fit_cover(src.convert("RGB"), size)
    bg, spread = _corner_bg(rgb)

    tol = max(5, min(200, int(tolerance)))
    mask = _flood_mask(rgb, tol, bg)
    ratio = 1.0 - (sum(mask.getdata()) / 255.0) / (size[0] * size[1])

    # 自适应：几乎全抠光 → 收紧；几乎没抠到 → 放宽；各重试一次
    note = ""
    if ratio > 0.94:
        tol = max(5, tol // 3)
        mask = _flood_mask(rgb, tol, bg)
        ratio = 1.0 - (sum(mask.getdata()) / 255.0) / (size[0] * size[1])
        note = "检测到抠除区域过大，已自动收紧容差"
    elif ratio < 0.02:
        tol = min(200, tol * 2)
        mask = _flood_mask(rgb, tol, bg)
        ratio = 1.0 - (sum(mask.getdata()) / 255.0) / (size[0] * size[1])
        note = "检测到几乎未抠除背景，已自动放宽容差"

    if spread > 45:
        note = (note + "；" if note else "") + \
               "四角颜色差异较大，可能不是纯色背景，抠图效果有限（建议先手动抠成透明 PNG）"

    if feather > 0:
        mask = mask.filter(ImageFilter.GaussianBlur(feather))

    out = rgb.convert("RGBA")
    out.putalpha(mask)
    return out, {
        "transparent_ratio": round(ratio, 4),
        "bg_color": bg,
        "bg_spread": spread,
        "tolerance_used": tol,
        "note": note or "纯色背景自动抠图完成",
    }
