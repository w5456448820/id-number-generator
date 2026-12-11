# -*- coding: utf-8 -*-
"""身份证照片绘制核心（解耦自 airob0t/idcardgenerator 的 generator.py / card.py）。

坐标、字号、字体与上游保持一致：
  模板 empty.png 2480x3508；姓名 hei.ttf 72；其他项 hei.ttf 60；
  出生日期 fzhei.ttf 60；证件号码 ocrb10bt.ttf 72；头像 500x670 贴到 (1500,690)。
上游只输出彩色版，本模块在保留彩色版的同时额外输出黑白版。

V3.1：自动抠图改为纯 Pillow 实现（idphoto/matting.py），不再依赖 opencv / numpy，
因此单文件 exe 完全离线、无需额外 DLL。
注意：上游 changeBackground(..., center=(690,1500)) 用 numpy 索引 [690+i, 1500+j]，
实际贴入位置是 x=1500, y=690；本模块统一为 Pillow 的 (x, y) 左上角语义。
"""

import os
import sys

import PIL.Image as PImage
from PIL import ImageDraw, ImageFont

# 允许「源码直接运行」与「作为子包导入」两种方式
try:
    from .resource import resource_path
    from .matting import auto_matte
except ImportError:  # pragma: no cover - 直接执行本文件时的兜底
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from id_generator import resource_path  # type: ignore
    from idphoto.matting import auto_matte  # type: ignore

# 资源目录：优先打包内置（idphoto/usedres），其次源码同目录
RES_DIR = os.path.join("idphoto", "usedres")

# 头像目标尺寸与贴入位置（Pillow paste 的左上角 (x, y)）。
# 等价于上游 numpy 索引 img_back[690:1360, 1500:2000]，落点是底图上部卡片右侧
# 的预留人像区（该区域底色均匀），不要写成 (690, 1500)——那会压住
# "公民身份号码" 一行并越出上卡片下边界 (y=1678)。
AVATAR_SIZE = (500, 670)
AVATAR_POS = (1500, 690)


class Card(object):
    """证件字段容器，字段与上游 card.py 保持一致。"""

    def __init__(self):
        self.name = ""      # 姓名
        self.sex = ""       # 性别（男 / 女）
        self.nation = "汉"  # 民族
        self.year = ""      # 出生年
        self.mon = ""       # 出生月
        self.day = ""       # 出生日
        self.addr = ""      # 住址
        self.idn = ""       # 公民身份号码
        self.org = ""       # 签发机关
        self.life = ""      # 有效期限


def _fonts():
    """加载字体；缺字体时退化为默认字体，保证不崩溃。"""
    hei = resource_path(os.path.join(RES_DIR, "hei.ttf"))
    fzhei = resource_path(os.path.join(RES_DIR, "fzhei.ttf"))
    ocrb = resource_path(os.path.join(RES_DIR, "ocrb10bt.ttf"))
    try:
        name_font = ImageFont.truetype(hei, 72)
        other_font = ImageFont.truetype(hei, 60)
    except Exception:
        name_font = other_font = ImageFont.load_default()
    try:
        bdate_font = ImageFont.truetype(fzhei, 60)
    except Exception:
        bdate_font = other_font
    try:
        id_font = ImageFont.truetype(ocrb, 72)
    except Exception:
        id_font = other_font
    return name_font, other_font, bdate_font, id_font


def load_avatar(avatar_path=None):
    """载入头像；未指定时用内置 ico.ico。"""
    p = avatar_path or resource_path(os.path.join(RES_DIR, "ico.ico"))
    return PImage.open(p).convert("RGBA")


def prepare_avatar(avatar, auto_cut=True, tolerance=60):
    """返回 (可直接贴入的 RGBA 头像, 抠图信息 dict)。

    自动抠图失败时降级为等比缩放后直接贴图，不中断出图。
    """
    try:
        if auto_cut:
            cut, info = auto_matte(avatar, AVATAR_SIZE, tolerance)
            return cut, info
    except Exception as e:
        return _plain_fit(avatar), {"note": "自动抠图跳过（%s），已直接贴图" % e}
    return _plain_fit(avatar), {"note": "未启用自动抠图"}


def _plain_fit(avatar):
    """不抠图时的等比缩放 + 居中裁剪（避免拉伸变形）。"""
    try:
        from .matting import _fit_cover
    except ImportError:  # 直接执行本文件时的兜底
        from idphoto.matting import _fit_cover  # type: ignore
    try:
        return _fit_cover(avatar.convert("RGBA"), AVATAR_SIZE)
    except Exception:
        return avatar.convert("RGBA").resize(AVATAR_SIZE)


def _wrap_addr(text, width=11):
    """按每行 width 字切分住址；切口落在连续 ASCII 数字/字母中间时回退到串首。

    中文地址按字切没问题，但「测试路 88 号」这类含门牌号的地址若硬切 11 字，
    会把 88 拆成两行。这里只做最小回退，不改变纯中文地址的原有行划分。
    """
    s = text or ""
    lines, i = [], 0
    while i < len(s):
        end = min(i + width, len(s))
        if end < len(s):
            a, b = s[end - 1], s[end]
            if a.isascii() and b.isascii() and a.isalnum() and b.isalnum():
                j = end
                while j > i and s[j - 1].isascii() and s[j - 1].isalnum():
                    j -= 1
                if j > i:
                    end = j
        lines.append(s[i:end])
        i = end
    return lines or [""]


def generate_card_image(card, avatar_path=None, color=True, auto_cut=True,
                        tolerance=60, return_info=False):
    """按给定字段绘制身份证图片，返回 PIL.Image（RGBA）。

    card        —— Card 实例
    avatar_path —— 头像图片路径；None 时用内置 ico.ico
    color       —— True 彩色；False 黑白
    auto_cut    —— 是否自动抠图（纯 Pillow 实现，默认开启）
    tolerance   —— 抠图容差 10~150，默认 60
    return_info —— True 时返回 (image, info)
    """
    im = PImage.open(resource_path(os.path.join(RES_DIR, "empty.png"))).convert("RGBA")
    avatar = load_avatar(avatar_path)

    name_font, other_font, bdate_font, id_font = _fonts()
    draw = ImageDraw.Draw(im)

    draw.text((630, 690), card.name, fill=(0, 0, 0), font=name_font)
    draw.text((630, 840), card.sex, fill=(0, 0, 0), font=other_font)
    draw.text((1030, 840), card.nation, fill=(0, 0, 0), font=other_font)
    draw.text((630, 980), card.year, fill=(0, 0, 0), font=bdate_font)
    draw.text((950, 980), card.mon, fill=(0, 0, 0), font=bdate_font)
    draw.text((1150, 980), card.day, fill=(0, 0, 0), font=bdate_font)

    # 住址每行 11 字，逐行下移 100px（与上游一致）
    # 住址：每行最多 11 字。V3.1.2 起避免把连续数字/字母（如门牌「88」）
    # 从中间切开——自定义地址里带数字很常见，硬切会出现「…路 8」+「8 号」。
    for _line_no, _line in enumerate(_wrap_addr(card.addr, 11)):
        draw.text((630, 1120 + _line_no * 100), _line,
                  fill=(0, 0, 0), font=other_font)

    draw.text((950, 1475), card.idn, fill=(0, 0, 0), font=id_font)
    draw.text((1050, 2750), card.org, fill=(0, 0, 0), font=other_font)
    draw.text((1050, 2895), card.life, fill=(0, 0, 0), font=other_font)

    # 头像：V3.1 纯 PIL 抠图后按 alpha 合成，(1500, 690) 为左上角
    fitted, info = prepare_avatar(avatar, auto_cut, tolerance)
    im.paste(fitted, AVATAR_POS, fitted)

    if not color:
        im = im.convert("L").convert("RGBA")
    return (im, info) if return_info else im


def save_card_images(card, out_dir, avatar_path=None, auto_cut=True,
                     tolerance=60, prefix=None, return_info=False):
    """生成彩色与黑白两张图片，返回文件路径列表（或 (列表, info)）。"""
    import datetime

    os.makedirs(out_dir, exist_ok=True)
    tag = prefix or ("%s_%s" % (datetime.datetime.now().strftime("%Y%m%d_%H%M%S"),
                                (card.idn or "nocode")))
    saved, info = [], {}
    for color, suffix in ((True, "彩色"), (False, "黑白")):
        img, info = generate_card_image(card, avatar_path=avatar_path,
                                        color=color, auto_cut=auto_cut,
                                        tolerance=tolerance, return_info=True)
        path = os.path.join(out_dir, "%s_%s.png" % (tag, suffix))
        img.save(path)
        saved.append(path)
    return (saved, info) if return_info else saved
