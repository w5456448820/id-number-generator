# -*- coding: utf-8 -*-
"""
证件号生成器 V2.7
基于原作者 V1.0.0（统一社会信用代码 / 组织机构代码）扩展：
  1) 新增居民身份证号码生成（GB 11643-1999 校验）；
  2) 地区码改为按真实行政区划三级联动选择（省 / 市 / 区县，GB/T 2260）；
  3) V2.4 新增营业执照注册号（15 位，ISO 7064 MOD 11-2 校验），
     组织机构代码可选“带横线 / 不带横线”两种输出；
  4) V2.5 企业类号码（统一社会信用代码 / 营业执照注册号）新增独立的
     地区三级联动，可按指定省 / 市 / 区县生成对应登记机关区划码；
  5) V2.6 将统一社会信用代码、营业执照注册号、组织机构代码整合为同一
     “企业类号码”区域，地区选择与三类号码同卡片呈现，界面更紧凑；
  6) V2.7 新增手机号码（按号段归属地选择省 / 市 / 运营商）与银行卡号
     （按银行 BIN 前缀 + Luhn 校验）生成；地区、银行、手机号段数据
     均支持联网更新，更新结果写入用户数据目录，不修改程序本体。

【用途声明】本程序生成的号码均为随机虚构，仅供软件开发测试、系统联调、
数据脱敏演示等合法场景使用。严禁用于伪造证件、冒用他人身份、绕过实名认证
或任何其他违法违规用途，使用者须自行承担全部法律责任。
"""
import os
import re
import sys
import json
import random
import ctypes
import threading
import io
import time
import zlib
import struct
import zipfile
import urllib.request
import urllib.error
from datetime import date, timedelta
from tkinter import *
from tkinter import ttk, messagebox

# ---------------- 统一社会信用代码 / 组织机构代码 ----------------
check_dict = {
    '0': 0, '1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
    'A': 10, 'B': 11, 'C': 12, 'D': 13, 'E': 14, 'F': 15, 'G': 16, 'H': 17, 'J': 18, 'K': 19,
    'L': 20, 'M': 21, 'N': 22, 'P': 23, 'Q': 24, 'R': 25, 'T': 26, 'U': 27, 'W': 28,
    'X': 29, 'Y': 30}
dict_check = {value: key for key, value in check_dict.items()}
area_code = [
    110000, 120000, 130000, 140000, 150000, 210000, 220000, 230000, 310000,
    320000, 330000, 340000, 350000, 360000, 370000, 410000, 420000, 430000,
    440000, 450000, 460000, 500000, 510000, 520000, 530000, 540000, 610000,
    620000, 630000, 640000, 650000, 710000, 810000, 820000]
manage_code = [9]
type_code = [1, 2, 3, 9]

weight_code = [1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28]


def create_organization():
    """生成 9 位组织机构代码（8 位本体 + 1 位校验码）"""
    ww = [3, 7, 9, 10, 5, 8, 4, 2]
    cc = []
    dd = 0
    for i in range(8):
        cc.append(random.randint(1, 9))
        dd = dd + cc[i] * ww[i]
    for i in range(len(cc)):
        cc[i] = str(cc[i])
    C9 = 11 - dd % 11
    if C9 == 10:
        C9 = "X"
    elif C9 == 11:
        # 修正原版缺陷：GB11714 规定校验码为 11 时应取 "0"，原版返回空串导致后续越界
        C9 = "0"
    else:
        C9 = str(C9)
    cc.append(C9)
    return "".join(cc)


def create_social_credit(area6=""):
    """
    生成 18 位统一社会信用代码。
    area6：可选的 6 位登记管理机关行政区划码（第 3~8 位）；
           留空或非法时随机取一个省级区划码，保持随机生成的原有行为。
    """
    area6 = str(area6 or "").strip()
    if len(area6) != 6 or not area6.isdigit():
        area6 = str(random.choice(area_code))
    org_code = create_organization().replace("-", "")
    total = 0
    code = (str(random.choice(manage_code)) + str(random.choice(type_code))
            + area6 + org_code)
    for i in range(17):
        total = total + check_dict[code[i]] * weight_code[i]
    # 修正原版缺陷：total % 31 == 0 时 31-0=31 会触发 KeyError
    C18 = dict_check[(31 - total % 31) % 31]
    return code + C18


def Org_code():
    """生成 8 位-1 位格式的组织机构代码，如 12345678-X"""
    org_code = create_organization().replace("-", "")
    return org_code[:8] + "-" + org_code[-1]


# ---------------- 营业执照注册号（15 位，ISO 7064:1983 MOD 11-2） ----------------
def biz_check_code(body14):
    """
    计算 15 位工商登记注册号的第 15 位校验码。
    算法即 ISO 7064:1983 MOD 11-2（混合系统）：模数 11、基数 2，
    逐位做 n = ((d + n) % 10) * 2 % 11 迭代，末值换算为校验码。
    """
    n = 10
    for ch in body14:
        n = (int(ch) + n) % 10
        if n == 0:
            n = 10
        n = (n * 2) % 11
    if n == 0:
        return "1"
    if n == 1:
        return "0"
    return str(11 - n)


def biz_verify(code15):
    """校验 15 位营业执照注册号：长度、纯数字、校验位一致"""
    code15 = str(code15 or "").strip()
    if len(code15) != 15 or not code15.isdigit():
        return False
    return biz_check_code(code15[:14]) == code15[-1]


def create_business_license(area6=""):
    """
    生成 15 位营业执照注册号：
      6 位登记机关行政区划码 + 8 位顺序码 + 1 位校验码。
      顺序码首位不为 0；区划码默认取真实区县码，也可由界面地区选择传入。
    """
    area6 = str(area6 or "").strip()
    if len(area6) != 6 or not area6.isdigit():
        area6 = build_area6("", "", "")
    body = (area6 + str(random.randint(1, 9))
            + "".join(str(random.randint(0, 9)) for _ in range(7)))
    return body + biz_check_code(body)


# ---------------- 居民身份证号码（GB 11643-1999） ----------------
ID_WEIGHT = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
ID_CHECK = "10X98765432"


def id_check_code(body17):
    """按 GB 11643-1999 计算第 18 位校验码"""
    total = 0
    for i in range(17):
        total += int(body17[i]) * ID_WEIGHT[i]
    return ID_CHECK[total % 11]


def build_area6(prov, city, dist):
    """
    由三级选择的行政区划代码拼出 6 位地址码：
    prov/city/dist 分别为 2 / 4 / 6 位代码。
    选“随机”（空）时，从该层级下真实存在的区县码中随机抽取，不再拼凑随机数字，
    保证生成的地址码在 GB/T 2260 中有对应行政区划。
    """
    if dist:
        return dist
    if city:
        pool = CITY_CODES.get(city) or []
        if pool:
            return random.choice(pool)
        return city + "00"
    if prov:
        pool = PROV_CODES.get(prov) or []
        if pool:
            return random.choice(pool)
        return prov + "0000"
    if ALL_DISTRICT_CODES:
        return random.choice(ALL_DISTRICT_CODES)
    return "110101"


# ---------------- 出生日期：随机默认值 / 手输自规范化 / 日历选择 ----------------
MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def days_in_month(y, m):
    """返回指定年月的天数（含闰年判断）"""
    if m == 2 and y % 4 == 0 and (y % 100 != 0 or y % 400 == 0):
        return 29
    return MONTH_DAYS[m - 1]


def valid_date(y, m, d):
    try:
        date(y, m, d)
        return True
    except ValueError:
        return False


# 出生年份允许范围：下限 1900，上限 = 系统当前年份 + 10 年（下拉框最大年份同此值）
YEAR_MIN = 1900
YEAR_MAX = date.today().year + 10


def random_birthday():
    """随机生日（1960-01-01 ~ 2005-12-31），8 位 YYYYMMDD"""
    start = date(1960, 1, 1)
    span = (date(2005, 12, 31) - start).days
    return (start + timedelta(days=random.randint(0, span))).strftime("%Y%m%d")


def normalize_birth(raw):
    """
    把手输的多种日期写法规范为 8 位 YYYYMMDD：
      19900101 / 1990-1-1 / 1990.1.1 / 1990/01/01 / 1990年1月1日 / 900101（两位年）/ 1990（仅年份）
    空串返回 ""（表示随机生成）；无法识别返回 None
    """
    t = (raw or "").strip()
    if not t or t == "随机":
        return ""
    for sep in ("年", "月", "/", ".", "。", "\\", "－", "—", "_", "－"):
        t = t.replace(sep, "-")
    t = t.replace("日", "")
    groups = [g for g in re.split(r"[-\s,，、]+", t) if g]
    y = m = d = None
    if len(groups) >= 3 and all(g.isdigit() for g in groups[:3]):
        y, m, d = int(groups[0]), int(groups[1]), int(groups[2])
        if y < 100:
            y += 1900 if y > 40 else 2000
    elif len(groups) == 1 and groups[0].isdigit():
        dig = groups[0]
        if len(dig) == 8:
            y, m, d = int(dig[:4]), int(dig[4:6]), int(dig[6:8])
        elif len(dig) == 6:
            yy = int(dig[:2])
            y, m, d = (1900 if yy > 40 else 2000) + yy, int(dig[2:4]), int(dig[4:6])
        elif len(dig) == 4:
            y, m, d = int(dig), 1, 1
    if y is None:
        return None
    if not (YEAR_MIN <= y <= YEAR_MAX):
        return None
    if not valid_date(y, m, d):
        return None
    return "%04d%02d%02d" % (y, m, d)


def create_id_number(area="", birthday="", sex="随机"):
    """
    生成 18 位居民身份证号码（随机虚构，仅测试用）
    area     : 6 位地址码，留空则随机
    birthday : 8 位出生日期 YYYYMMDD，留空则随机 1960-01-01 ~ 2005-12-31
    sex      : "随机" / "男" / "女"，决定顺序码第 3 位的奇偶
    返回 (号码, 错误信息)
    """
    area = str(area).strip()
    if area == "":
        area = build_area6("", "", "")
    elif len(area) == 2 and area.isdigit():
        area = build_area6(area, "", "")
    elif len(area) == 4 and area.isdigit():
        area = build_area6("", area, "")
    elif not (len(area) == 6 and area.isdigit()):
        return "", "地区码需为 6 位数字"

    # 出生日期
    birthday = str(birthday).strip()
    if birthday == "":
        start = date(1960, 1, 1)
        span = (date(2005, 12, 31) - start).days
        d = start + timedelta(days=random.randint(0, span))
        birthday = d.strftime("%Y%m%d")
    else:
        if len(birthday) != 8 or not birthday.isdigit():
            return "", "出生日期需为 8 位数字，格式 YYYYMMDD"
        try:
            date(int(birthday[0:4]), int(birthday[4:6]), int(birthday[6:8]))
        except ValueError:
            return "", "出生日期不是有效日期"
        if not (YEAR_MIN <= int(birthday[0:4]) <= YEAR_MAX):
            return "", "出生年份超出合理范围"

    # 顺序码（第 17 位奇数为男、偶数为女）
    order = random.randint(1, 999)
    if sex == "男" and order % 2 == 0:
        order = order - 1 if order > 1 else order + 1
    elif sex == "女" and order % 2 == 1:
        order = order + 1 if order < 999 else order - 1
    body = area + birthday + "%03d" % order
    return body + id_check_code(body), ""


# ---------------- 行政区划数据（GB/T 2260） ----------------
def resource_path(rel):
    """按优先级查找资源：onefile 解压目录 -> exe 所在目录 -> 源码目录。"""
    cands = []
    mei = getattr(sys, "_MEIPASS", None)
    if mei:
        cands.append(mei)
    if getattr(sys, "frozen", False):
        cands.append(os.path.dirname(os.path.abspath(sys.executable)))
    cands.append(os.path.dirname(os.path.abspath(__file__)))
    for b in cands:
        p = os.path.join(b, rel)
        if os.path.exists(p):
            return p
    return os.path.join(cands[-1], rel)


APP_NAME = "ZhengJianHaoGenerator"


def user_data_dir():
    """联网更新后的数据目录：%APPDATA%\\ZhengJianHaoGenerator\\data"""
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    d = os.path.join(base, APP_NAME, "data")
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


def data_path(name):
    """数据文件查找顺序：用户更新目录 -> 打包内置资源 -> 源码目录"""
    up = os.path.join(user_data_dir(), name)
    if os.path.exists(up):
        return up
    return resource_path(name)


def load_json(name, default):
    try:
        with open(data_path(name), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def load_districts():
    raw = load_json("pca-code.json", [])
    return raw if isinstance(raw, list) else []


def normalize_districts(raw):
    """
    规整行政数据：只保留合法的 6 位区县码作为身份证地址码。
    东莞、中山等不设区的地级市，原始数据下挂的是 9 位街道码（如 441900003），
    这类不能作为身份证地址码，统一替换为“市本级”选项（市码 + 00，即 441900）。
    """
    out = []
    for p in raw:
        pcode = str(p.get("code", ""))
        if len(pcode) != 2 or not pcode.isdigit():
            continue
        cities = []
        for c in p.get("children") or []:
            ccode = str(c.get("code", ""))
            if len(ccode) != 4 or not ccode.isdigit():
                continue
            raw_children = c.get("children") or []
            valid = [d for d in raw_children
                     if len(str(d.get("code", ""))) == 6 and str(d.get("code")).isdigit()]
            dists = []
            if len(valid) != len(raw_children):
                dists.append({"code": ccode + "00", "name": "（市本级）" + c.get("name", "")})
            dists.extend({"code": d["code"], "name": d["name"]} for d in valid)
            cities.append({"code": ccode, "name": c.get("name", ""), "children": dists})
        out.append({"code": pcode, "name": p.get("name", ""), "children": cities})
    return out


DISTRICTS = []
PROVINCES = []
PROV_BY_NAME = {}
ALL_DISTRICT_CODES = []
PROV_CODES = {}
CITY_CODES = {}


def reload_regions():
    """（重新）加载行政区划数据并重建索引，联网更新地区数据后调用"""
    global DISTRICTS, PROVINCES, ALL_DISTRICT_CODES, PROV_CODES, CITY_CODES
    DISTRICTS = normalize_districts(load_districts())
    PROVINCES = [(p["code"], p["name"], p["children"]) for p in DISTRICTS]

    # 真实区县地址码索引：随机选择时只在真实存在的层级代码中抽取
    ALL_DISTRICT_CODES = [d["code"]
                          for _pc, _pn, _cs in PROVINCES
                          for _c in _cs
                          for d in (_c.get("children") or [])
                          if len(str(d.get("code", ""))) == 6 and str(d.get("code")).isdigit()]
    PROV_CODES = {}
    CITY_CODES = {}
    for _pc, _pn, _cs in PROVINCES:
        _prov_pool = []
        for _c in _cs:
            _dpool = [d["code"] for d in (_c.get("children") or [])
                      if len(str(d.get("code", ""))) == 6 and str(d.get("code")).isdigit()]
            if _dpool:
                CITY_CODES[_c["code"]] = _dpool
                _prov_pool.extend(_dpool)
        if _prov_pool:
            PROV_CODES[_pc] = _prov_pool

    PROV_BY_NAME.clear()
    for _pc, _pn, _cs in PROVINCES:
        PROV_BY_NAME[_pn] = (_pc, _cs)


# ---------------- 银行卡 BIN 数据（银联卡号前缀） ----------------
BANKS = []
CARD_TYPES = {"DC": "借记卡", "CC": "信用卡", "SCC": "准贷记卡", "PC": "预付费卡"}


def build_banks(bin_csv, name_csv):
    """把 bcbc 的 bin.csv / name.csv 加工成本程序使用的紧凑结构"""
    names = {}
    for line in name_csv.splitlines()[1:]:
        parts = [x.strip() for x in line.split(",")]
        if len(parts) >= 2 and parts[0]:
            names[parts[0]] = parts[1]
    table = {}
    for line in bin_csv.splitlines()[1:]:
        parts = [x.strip() for x in line.split(",")]
        if len(parts) != 4:
            continue
        bin6, bank, typ, ln = parts
        if not bin6.isdigit() or not ln.isdigit():
            continue
        item = table.setdefault(bank, {"name": names.get(bank, bank), "bins": []})
        item["bins"].append([bin6, typ, int(ln)])
    return {"meta": {"updated": date.today().isoformat(), "source": "conf2t/bcbc"},
            "banks": [{"code": k, "name": v["name"], "bins": v["bins"]} for k, v in table.items()]}


def reload_banks():
    """加载银行卡 BIN 数据"""
    global BANKS
    raw = load_json("banks.json", {})
    lst = raw.get("banks") if isinstance(raw, dict) else None
    out = []
    for b in lst or []:
        bins = []
        for x in b.get("bins") or []:
            try:
                bin6, typ, ln = str(x[0]), str(x[1]), int(x[2])
            except Exception:
                continue
            if bin6.isdigit() and ln > len(bin6):
                bins.append((bin6, typ, ln))
        if bins:
            out.append({"code": str(b.get("code") or b.get("name") or ""),
                        "name": str(b.get("name") or b.get("code") or ""),
                        "bins": bins})
    out.sort(key=lambda x: x["name"])
    BANKS = out


# ---------------- 手机号段数据（号段 -> 省 / 市 / 运营商） ----------------
PHONE_DATA = {}
PHONE_ISPS = ["移动", "联通", "电信", "广电", "虚拟"]
PHONE_LIMIT = 40
ISP_MAP = {"移动": "移动", "联通": "联通", "电信": "电信", "广电": "广电",
           "移动虚拟": "虚拟", "联通虚拟": "虚拟", "电信虚拟": "虚拟"}


def build_phone(txt):
    """把 phone2region.txt（号段7位|省|市|邮编|区号|运营商）加工成省市两级号段表"""
    per = {}
    for line in txt.splitlines():
        parts = line.split("|")
        if len(parts) < 6 or len(parts[0]) != 7:
            continue
        isp = ISP_MAP.get(parts[5])
        if not isp:
            continue
        prov = per.setdefault(parts[1], {})
        city = prov.setdefault(parts[2], {})
        segs = city.setdefault(isp, [])
        if len(segs) < PHONE_LIMIT and parts[0] not in segs:
            segs.append(parts[0])
    total = sum(len(v) for p in per.values() for c in p.values() for v in c.values())
    return {"meta": {"updated": date.today().isoformat(),
                     "source": "ALI1416/phone2region", "segments": total},
            "data": per}


def build_phone_zdb(raw):
    """
    解析 phone2region.zdb（ZIP 内的二进制索引库，约 0.9MB，解压后 2.6MB）
    构建与 build_phone 相同结构的号段表。二进制格式：
      前 4 字节 CRC32，偏移 4 版本号，偏移 12 二级索引区指针，偏移 16 一级索引区指针；
      二级索引按 high8 定位记录区间，一级索引为 5 字节记录（1 字节号段尾 + 4 字节记录偏移），
      记录区首字节为长度，其后为 “省|市|邮编|区号|运营商”。
    """
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            names = zf.namelist()
            if not names:
                raise RuntimeError("手机号段库为空")
            db = zf.read(names[0])
    except Exception as e:
        raise RuntimeError("手机号段库解压失败（%s）" % e)
    if len(db) < 32:
        raise RuntimeError("手机号段库过短")
    crc32, _ver = struct.unpack_from("<II", db, 0)
    if (zlib.crc32(db[4:]) & 0xFFFFFFFF) != crc32:
        raise RuntimeError("手机号段库校验失败")
    vec2, vec1 = struct.unpack_from("<II", db, 12)

    un = struct.unpack_from
    per = {}
    for k in range(700000):
        left, right = un("<II", db, vec2 + ((k >> 8) << 2))
        if left == right:
            continue
        right -= 5
        target = k & 0xFF
        num = -1
        mid = left
        while left <= right:
            mid = (left + right) >> 1
            remain = (mid - vec1) % 5
            if mid - vec1 < 5:
                mid -= remain
            elif remain:
                mid += 5 - remain
            num = db[mid]
            if target < num:
                right = mid - 5
            elif target > num:
                left = mid + 5
            else:
                break
        if num != target:
            continue
        off = un("<I", db, mid + 1)[0]
        ln = db[off]
        try:
            rec = db[off + 1:off + 1 + ln].decode("utf-8")
        except Exception:
            continue
        parts = rec.split("|")
        if len(parts) < 5:
            continue
        isp = ISP_MAP.get(parts[4])
        if not isp:
            continue
        seg = "%07d" % (1300000 + k)
        prov = per.setdefault(parts[0], {})
        city = prov.setdefault(parts[1], {})
        segs = city.setdefault(isp, [])
        if len(segs) < PHONE_LIMIT and seg not in segs:
            segs.append(seg)
    total = sum(len(v) for p in per.values() for c in p.values() for v in c.values())
    if not per or not total:
        raise RuntimeError("手机号段库解析为空")
    return {"meta": {"updated": date.today().isoformat(),
                     "source": "ALI1416/phone2region", "segments": total},
            "data": per}


def reload_phone():
    """加载手机号段数据"""
    global PHONE_DATA
    raw = load_json("phonearea.json", {})
    data = raw.get("data") if isinstance(raw, dict) else None
    PHONE_DATA = data if isinstance(data, dict) else {}


reload_regions()
reload_banks()
reload_phone()


# ---------------- 银行卡号（Luhn 校验，随机虚构） ----------------
def luhn_digit(body):
    """计算 Luhn（ISO/IEC 7812）校验位：body 为不含校验位的卡号数字串"""
    total = 0
    for i, ch in enumerate(reversed(body)):
        d = int(ch)
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return str((10 - total % 10) % 10)


def luhn_valid(num):
    """校验完整卡号的 Luhn 校验位"""
    num = str(num or "").strip()
    if not num.isdigit() or len(num) < 8:
        return False
    return luhn_digit(num[:-1]) == num[-1]


def create_bank_card(bank_code="", card_type=""):
    """
    生成一张通过 Luhn 校验的银行卡号（随机虚构，不对应任何真实账户）。
    bank_code : 银行代码（如 ICBC），留空则从全部银行中随机
    card_type : DC / CC / SCC / PC，留空则不限卡类型
    返回 (卡号, 错误信息)
    """
    if not BANKS:
        return "", "缺少银行卡 BIN 数据（banks.json），请先联网更新数据"
    pool = BANKS if not bank_code else [b for b in BANKS if b["code"] == bank_code]
    cands = []
    for b in pool:
        for bin6, typ, ln in b["bins"]:
            if not card_type or typ == card_type:
                cands.append((bin6, ln))
    if not cands:
        return "", "该银行没有所选卡类型的卡号前缀数据，请调整后重试"
    bin6, ln = random.choice(cands)
    body = bin6 + "".join(str(random.randint(0, 9)) for _ in range(max(ln, len(bin6) + 1) - 1 - len(bin6)))
    return body + luhn_digit(body), ""


# ---------------- 手机号码（按号段归属地，随机虚构） ----------------
def create_phone(prov="", city="", isp=""):
    """
    按号段归属地生成 11 位手机号（随机虚构，不对应任何真实用户）。
    prov / city : 省 / 市名称（取自手机号段数据），留空则不限
    isp         : 移动 / 联通 / 电信 / 广电 / 虚拟，留空则不限
    返回 (号码, 错误信息)
    """
    if not PHONE_DATA:
        return "", "缺少手机号段数据（phonearea.json），请先联网更新数据"
    provinces = [prov] if prov else list(PHONE_DATA.keys())
    pool = []
    for p in provinces:
        for c, cos in (PHONE_DATA.get(p) or {}).items():
            if city and c != city:
                continue
            for name, segs in cos.items():
                if isp and name != isp:
                    continue
                pool.extend(segs)
    if not pool:
        return "", "该地区没有可用的号段数据，请调整地区或运营商"
    return random.choice(pool) + "".join(str(random.randint(0, 9)) for _ in range(4)), ""

# ---------------- 界面 ----------------
# 让 Windows 任务栏把本程序识别为独立应用，图标取进程图标（与 exe 内嵌图标一致）
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        "Marvis.ZhengJianHaoGenerator.V27")
except Exception:
    pass

window = Tk()
window.title("证件号生成器 V2.7")

# 统一配色 / 字体
BG        = "#EEF2F8"    # 窗口底色
CARD      = "#FFFFFF"    # 卡片底色
CARD_BD   = "#D8E0EC"    # 卡片描边
SHADOW    = "#DFE6F1"    # 卡片投影
PRIMARY   = "#2F6FD0"    # 主色
PRIMARY_D = "#2559A8"    # 主色悬停
HDR_BTN   = "#4E88DC"    # 标题栏按钮
HDR_BTN_H = "#3C74C8"
TXT       = "#2C3E50"    # 主文字
SUB       = "#7A8899"    # 次要文字
DANGER    = "#C0392B"    # 声明文字
F_UI      = "Microsoft YaHei"
F_MONO    = "Consolas"

WW, WH = 560, 706
sw = window.winfo_screenwidth()
sh = window.winfo_screenheight()
window.geometry("%dx%d+%d+%d" % (WW, WH, (sw - WW) / 2, (sh - WH) / 2))
window.resizable(False, False)
window.configure(bg=BG)

# 窗口图标：统一使用程序图标 app.ico（标题栏 / 任务栏 / Alt+Tab 一致）
_icon = resource_path("app.ico")


def apply_icon(win):
    if not _icon or not os.path.exists(_icon):
        return
    try:
        win.iconbitmap(default=_icon)
    except TclError:
        try:
            win.iconbitmap(_icon)
        except TclError:
            pass


apply_icon(window)

# 下拉框风格：扁平、圆润、与整体配色统一
style = ttk.Style(window)
try:
    style.theme_use("clam")
except TclError:
    pass
style.configure("TCombobox", fieldbackground="#F7FAFD", background=CARD, foreground=TXT,
                bordercolor=CARD_BD, lightcolor=CARD_BD, darkcolor=CARD_BD,
                arrowcolor="#8496A8", arrowsize=12, padding=4, relief="flat",
                selectbackground="#F7FAFD", selectforeground=TXT)
style.map("TCombobox",
          fieldbackground=[("readonly", "#F7FAFD"), ("disabled", "#F0F2F6")],
          selectbackground=[("readonly", "#F7FAFD")],
          selectforeground=[("readonly", TXT)],
          bordercolor=[("focus", "#9BC0EE"), ("hover", "#B8CFEC")])
window.option_add("*TCombobox*Listbox.background", CARD)
window.option_add("*TCombobox*Listbox.foreground", TXT)
window.option_add("*TCombobox*Listbox.selectBackground", PRIMARY)
window.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")
window.option_add("*TCombobox*Listbox.font", (F_UI, 9))


def make_card(y, h, accent=PRIMARY):
    """白底卡片：底部浅色投影 + 1px 描边 + 左侧色条"""
    Frame(window, bg=SHADOW).place(x=15, y=y + 2, width=532, height=h)
    body = Frame(window, bg=CARD, highlightbackground=CARD_BD, highlightthickness=1)
    body.place(x=14, y=y, width=532, height=h)
    Frame(body, bg=accent).place(x=1, y=1, width=4, height=h - 2)
    return body


def flat_btn(parent, text, cmd, x, y, w, h, bg=PRIMARY, hover=PRIMARY_D, font=None):
    """扁平按钮，鼠标悬停变色"""
    b = Button(parent, text=text, command=cmd, bg=bg, fg="#FFFFFF",
               activebackground=hover, activeforeground="#FFFFFF",
               relief="flat", bd=0, highlightthickness=0, cursor="hand2",
               font=font or (F_UI, 9, "bold"))
    b.place(x=x, y=y, width=w, height=h)
    b.bind("<Enter>", lambda e: b.configure(bg=hover))
    b.bind("<Leave>", lambda e: b.configure(bg=bg))
    return b


def out_box(parent, x, y, w, h):
    """号码展示框：浅底色 + 等宽字体，便于逐位核对"""
    holder = Frame(parent, bg="#F7FAFD", highlightbackground=CARD_BD, highlightthickness=1)
    holder.place(x=x, y=y, width=w, height=h)
    t = Text(holder, bd=0, highlightthickness=0, bg="#F7FAFD", fg="#1B2B3A",
             font=(F_MONO, 12), padx=9, pady=4, wrap="none", cursor="xterm")
    t.place(x=0, y=0, width=w - 2, height=h - 2)
    return t


def card_title(parent, title, note):
    """卡片标题：主标题 + 灰色规格说明"""
    row = Frame(parent, bg=CARD)
    row.place(x=14, y=8)
    Label(row, text=title, font=(F_UI, 9, "bold"), bg=CARD, fg=TXT).pack(side=LEFT)
    Label(row, text=note, font=(F_UI, 7), bg=CARD, fg=SUB).pack(side=LEFT, padx=(8, 0), pady=(2, 0))



# ---------------- 数据来源与联网更新 ----------------
def _http_get(url, timeout=180):
    """下载整份文件；与 Content-Length 不符视为下载不完整，直接报错重试"""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 " + APP_NAME})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        expect = r.headers.get("Content-Length")
        buf = []
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            buf.append(chunk)
        raw = b"".join(buf)
    if expect and str(expect).isdigit() and len(raw) != int(expect):
        raise RuntimeError("下载不完整（%d/%s 字节）" % (len(raw), expect))
    if not raw:
        raise RuntimeError("下载内容为空")
    return raw


GH_MIRRORS = ["https://raw.githubusercontent.com/%s",
              "https://ghproxy.net/https://raw.githubusercontent.com/%s",
              "https://gh-proxy.com/https://raw.githubusercontent.com/%s",
              "https://raw.gitmirror.com/%s"]


def _gh_get(path, timeout=300):
    """下载 GitHub 文件：直连失败时依次尝试公共镜像"""
    last = None
    for tpl in GH_MIRRORS:
        try:
            return _http_get(tpl % path, timeout)
        except Exception as e:
            last = e
    raise RuntimeError("网络下载失败（%s）" % last)


PCA_PATH = "modood/Administrative-divisions-of-China/master/dist/pca-code.json"
BANKS_BIN_PATH = "conf2t/bcbc/master/data/bin.csv"
BANKS_NAME_PATH = "conf2t/bcbc/master/data/name.csv"
PHONE_TXT_PATH = "ALI1416/phone2region/master/data/phone2region.txt"
PHONE_ZDB_PATH = "ALI1416/phone2region/master/data/phone2region.zdb"


def do_update(notify):
    """联网更新地区 / 银行 / 手机号段数据，写入用户数据目录；notify 回报进度"""
    d = user_data_dir()
    done = []

    notify("正在下载行政区划数据…")
    raw = _gh_get(PCA_PATH, 120)
    data = json.loads(raw.decode("utf-8"))
    if not (isinstance(data, list) and data and isinstance(data[0], dict) and "code" in data[0]):
        raise RuntimeError("行政区划数据格式异常，已放弃本次更新")
    with open(os.path.join(d, "pca-code.json"), "wb") as f:
        f.write(raw)
    done.append("地区")

    notify("正在下载银行卡 BIN 数据…")
    banks = build_banks(_gh_get(BANKS_BIN_PATH, 120).decode("utf-8-sig"),
                        _gh_get(BANKS_NAME_PATH, 120).decode("utf-8-sig"))
    if not banks["banks"]:
        raise RuntimeError("银行卡 BIN 数据为空，已放弃本次更新")
    with open(os.path.join(d, "banks.json"), "w", encoding="utf-8") as f:
        json.dump(banks, f, ensure_ascii=False, separators=(",", ":"))
    done.append("银行")

    notify("正在下载手机号段数据（约 1MB）…")
    phone, why = None, ""
    for attempt in (1, 2):
        try:
            phone = build_phone_zdb(_gh_get(PHONE_ZDB_PATH, 180))
            break
        except Exception as e:
            phone = None
            why = "%s" % e
            if attempt == 1:
                notify("压缩号段库下载失败（%s），重试中…" % why)
    if not phone or not phone.get("data"):
        notify("压缩号段库不可用（%s），改为下载完整号段库（约 20MB，请稍候）…" % why)
        phone = build_phone(_gh_get(PHONE_TXT_PATH, 1800).decode("utf-8"))
    seg_n = phone["meta"].get("segments") if isinstance(phone.get("meta"), dict) else 0
    if not phone.get("data") or (seg_n or 0) < 30000:
        raise RuntimeError("手机号段数据不完整（%s 段），已放弃本次更新，原数据保持不变" % (seg_n or 0))
    with open(os.path.join(d, "phonearea.json"), "w", encoding="utf-8") as f:
        json.dump(phone, f, ensure_ascii=False, separators=(",", ":"))
    done.append("手机号段")
    return done


def apply_data_reload():
    """更新完成后重新加载数据并刷新各下拉框"""
    reload_regions()
    reload_banks()
    reload_phone()
    pnames = [RANDOM_TEXT] + [name for _c, name, _s in PROVINCES]
    prov_box["values"] = pnames
    bprov_box["values"] = pnames
    prov_var.set(RANDOM_TEXT)
    on_prov_change()
    bprov_var.set(RANDOM_TEXT)
    on_bprov_change()
    phone_prov_box["values"] = [RANDOM_TEXT] + list(PHONE_DATA.keys())
    phone_prov_var.set(RANDOM_TEXT)
    on_phone_prov_change()
    bank_box["values"] = [RANDOM_TEXT] + [b["name"] for b in BANKS]
    bank_var.set(RANDOM_TEXT)


def data_manager():
    """数据来源与联网更新窗口"""
    win = Toplevel(window)
    win.title("数据来源与联网更新")
    win.configure(bg=CARD)
    win.resizable(False, False)
    try:
        apply_icon(win)
    except Exception:
        pass
    W2, H2 = 536, 300
    win.geometry("%dx%d+%d+%d" % (W2, H2, (sw - W2) / 2, (sh - H2) / 2))

    Label(win, text="数据来源与联网更新", font=(F_UI, 11, "bold"),
          bg=CARD, fg=TXT).place(x=18, y=12)
    Label(win, text="更新结果写入用户数据目录，不改动程序本体，下载完成后立即生效。",
          font=(F_UI, 8), bg=CARD, fg=SUB).place(x=18, y=38)
    Frame(win, bg=CARD_BD).place(x=18, y=58, width=W2 - 36, height=1)

    city_cnt = sum(len(v) for v in PHONE_DATA.values())
    seg_cnt = sum(len(s) for v in PHONE_DATA.values() for c in v.values() for s in c.values())
    bin_cnt = sum(len(b["bins"]) for b in BANKS)
    rows = [("地区数据", "pca-code.json",
             "%d 个省级 · %d 个区县" % (len(PROVINCES), len(ALL_DISTRICT_CODES)),
             "modood/Administrative-divisions-of-China"),
            ("银行数据", "banks.json",
             "%d 家银行 · %d 个卡号前缀" % (len(BANKS), bin_cnt), "conf2t/bcbc"),
            ("手机号段", "phonearea.json",
             "%d 个城市 · %d 个号段" % (city_cnt, seg_cnt), "ALI1416/phone2region")]
    y = 68
    for name, fname, stat, src in rows:
        p = data_path(fname)
        try:
            ts = time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(p)))
        except Exception:
            ts = "缺失"
        Label(win, text=name, font=(F_UI, 9, "bold"), bg=CARD, fg=TXT).place(x=18, y=y)
        Label(win, text=stat, font=(F_UI, 8), bg=CARD, fg=PRIMARY_D).place(x=88, y=y)
        Label(win, text="文件时间 %s · 来源 %s" % (ts, src),
              font=(F_UI, 7), bg=CARD, fg=SUB).place(x=88, y=y + 18)
        y += 46

    Frame(win, bg=CARD_BD).place(x=18, y=y + 2, width=W2 - 36, height=1)
    status = StringVar(value="点“立即更新”可从 GitHub 获取最新数据（需联网，手机号段约 1MB）。")
    Label(win, textvariable=status, font=(F_UI, 8), bg=CARD, fg=SUB,
          wraplength=W2 - 40, justify=LEFT).place(x=18, y=y + 12)

    def start_update():
        upd_btn.configure(state=DISABLED)
        status.set("正在连接 GitHub，请稍候…")
        threading.Thread(target=_worker, daemon=True).start()

    def _worker():
        try:
            done = do_update(lambda m: win.after(0, lambda mm=m: status.set(mm)))
        except Exception as e:
            err = "%s" % e
            win.after(0, lambda: (status.set("更新失败：%s" % err),
                                  upd_btn.configure(state=NORMAL)))
            return

        def _ok():
            try:
                apply_data_reload()
            except Exception as e:
                status.set("数据已下载，但刷新界面失败：%s" % e)
                upd_btn.configure(state=NORMAL)
                return
            status.set("更新完成：%s。已立即生效。" % "、".join(done))
            upd_btn.configure(state=NORMAL)
            messagebox.showinfo(title="更新完成",
                                message="已更新：%s" % "、".join(done), parent=win)
        win.after(0, _ok)

    def open_dir():
        try:
            os.startfile(user_data_dir())
        except Exception as e:
            messagebox.showwarning(title="提示", message="无法打开目录：%s" % e, parent=win)

    upd_btn = flat_btn(win, "立即更新", start_update, 300, y + 44, 100, 30)
    flat_btn(win, "打开目录", open_dir, 200, y + 44, 94, 30, bg="#8496A8", hover="#6F8091")
    flat_btn(win, "关 闭", win.destroy, 406, y + 44, 112, 30, bg="#8496A8", hover="#6F8091")


def about1():
    no_love = Toplevel(window)
    no_love.geometry("448x630+%d+%d" % ((sw - 448) / 2, (sh - 630) / 2))
    no_love.title("关于本程序")
    no_love.configure(bg=CARD)
    no_love.resizable(False, False)
    apply_icon(no_love)
    Label(no_love, text="证件号生成器 V2.7.0", font=(F_UI, 12, "bold"),
          bg=CARD, fg=TXT).place(x=20, y=14)
    Label(no_love, text="仅供软件测试与系统联调使用", font=(F_UI, 8),
          bg=CARD, fg=SUB).place(x=20, y=42)
    Frame(no_love, bg=CARD_BD).place(x=20, y=64, width=408, height=1)
    EditText0 = Text(no_love, bd=0, highlightthickness=1, highlightbackground=CARD_BD,
                     bg="#F7FAFD", fg=TXT, font=(F_UI, 8), padx=10, pady=8, wrap="word")
    EditText0.place(x=18, y=72, width=412, height=468)
    EditText0.insert(1.0, "【使用说明】\n"
                          "    本程序为单文件绿色版，双击即可运行，无需安装 Python。\n"
                          "    生成的号码均为随机虚构，仅供软件测试与系统联调。\n"
                          "    身份证地区码按真实行政区划（省 / 市 / 区县）选择；\n"
                          "    出生日期为“年 / 月 / 日”三个下拉框，也可直接手工输入：\n"
                          "      可整串粘贴 19900101 / 1990-1-1 / 1990年1月1日 自动拆分；\n"
                          "      也可单独在年 / 月 / 日框内输入数字；“随机”即自动取值。\n"
                          "    “企业类号码”区域把地区选择与三类企业号码集中在同一卡片：\n"
                          "      统一社会信用代码（第 3~8 位登记管理机关区划码）、\n"
                          "      营业执照注册号（前 6 位区划码）随所选省 / 市 / 区县生成；\n"
                          "      组织机构代码（GB 11714）不含行政区划位，不受地区选择影响，\n"
                          "      可勾选“机构代码带横线”，输出 64216828-6 或 642168286；\n"
                          "      “随机”即三类企业号码每次随机取真实地区。\n"
                          "    手机号码：省 / 市 / 运营商三级选择，号段取自公开号段库，\n"
                          "      后 4 位随机，号段归属地与所选地区一致，不对应真实用户。\n"
                          "    银行卡号：按所选银行的银联 BIN 前缀生成，长度与卡类型随 BIN，\n"
                          "      末位为 Luhn 校验位，不对应任何真实账户。\n"
                          "    “数据更新”：联网刷新地区 / 银行 / 手机号段数据，\n"
                          "      结果写入用户数据目录，不改动程序本体，更新后立即生效。\n"
                          "    严禁用于伪造证件、冒用他人身份或绕过实名认证。\n"
                          "\n"
                          "【版本历史】\n"
                          "V1.2 新增：身份证号码生成，地区码按真实行政区划选择\n"
                          "V1.3 改进：性别改为下拉框，与地区选择样式统一\n"
                          "V1.4 改进：地区选“随机”时只从真实区县中抽取\n"
                          "V1.5 改进：软件更名为“证件号生成器”，底部改为滚动声明\n"
                          "V1.6 改进：移除原作者与联系方式信息\n"
                          "V1.7 改进：出生日期默认随机，支持多种手输格式自动规范化\n"
                          "V1.8 改进：点击输入框直接弹出日历；“全部清空”改为“重置”\n"
                          "V1.9 改进：地区下拉框后标注“省”“市”“区”；去除日历控件\n"
                          "V2.0 改进：全新界面（卡片式分区、统一配色与微软雅黑字体、\n"
                          "          扁平按钮、号码等宽显示、悬停反馈）；更换程序图标\n"
                          "V2.1 改进：身份证号码与地区信息合并为同一区域；标签“地区”；\n"
                          "          输入框统一对齐；出生日期改为年/月/日下拉框；\n"
                          "          使用说明并入本窗口，取消“帮助”按钮\n"
                          "V2.2 改进：出生日期支持手工输入（整串日期自动拆分）；\n"
                          "          年份下拉框最大年份改为系统年份 +10 年\n"
                          "V2.3 修正：窗口与任务栏图标统一为程序图标\n"
                          "V2.4 新增：营业执照注册号（15 位，含校验位）；\n"
                          "          组织机构代码可选“带横线 / 不带横线”两种输出\n"
                          "V2.5 新增：企业类号码独立地区选择（省 / 市 / 区县）；\n"
                          "          统一社会信用代码、营业执照注册号可按指定地区生成\n"
                          "V2.6 改进：统一社会信用代码、营业执照注册号、组织机构代码\n"
                          "          整合为同一“企业类号码”区域，地区选择与三类号码同卡片\n"
                          "V2.7 新增：手机号码（按号段归属地）、银行卡号（按银行 BIN）生成；\n"
                          "          地区 / 银行 / 手机号段数据支持联网更新")
    # 按实际排版行数自动适配窗口与文本框高度，避免版本历史被裁切
    EditText0.update_idletasks()
    info = EditText0.dlineinfo("1.0")
    line_h = info[3] if info else 16
    try:
        disp_lines = int(EditText0.count("1.0", "end-1c", "displaylines")[0])
    except Exception:
        disp_lines = 30
    text_h = (disp_lines + 1) * line_h + 24
    win_h = 72 + text_h + 16 + 28 + 18
    no_love.geometry("448x%d+%d+%d" % (win_h, (sw - 448) / 2, (sh - win_h) / 2))
    EditText0.place(x=18, y=72, width=412, height=text_h)
    EditText0.configure(state="disabled")
    flat_btn(no_love, "确 定", no_love.destroy, 354, 72 + text_h + 16, 76, 28)


RANDOM_TEXT = "随机"

# ===== 顶部标题栏 =====
hdr = Frame(window, bg=PRIMARY)
hdr.place(x=0, y=0, width=WW, height=62)
Label(hdr, text="证件号生成器", font=(F_UI, 15, "bold"), bg=PRIMARY, fg="#FFFFFF").place(x=20, y=9)
Label(hdr, text="统一社会信用代码 · 营业执照 · 组织机构代码 · 身份证 · 手机号 · 银行卡   V2.7",
      font=(F_UI, 8), bg=PRIMARY, fg="#C9DDF7").place(x=22, y=38)

# ===== 企业类号码区域：地区选择 + 三类企业号码集中在同一张卡片内 =====
cardBiz = make_card(68, 200)
card_title(cardBiz, "企业类号码", "三类号码共用下方地区选择")
hyphen_var = BooleanVar(value=True)
Checkbutton(cardBiz, text="机构代码带横线", variable=hyphen_var, bg=CARD, fg=SUB,
            activebackground=CARD, activeforeground=TXT, selectcolor=CARD,
            bd=0, highlightthickness=0, font=(F_UI, 8), cursor="hand2"
            ).place(x=372, y=7)

bprov_var = StringVar(value=RANDOM_TEXT)
bcity_var = StringVar(value=RANDOM_TEXT)
bdist_var = StringVar(value=RANDOM_TEXT)
Label(cardBiz, text="地区", font=(F_UI, 9), bg=CARD, fg=TXT).place(x=14, y=35)
bprov_box = ttk.Combobox(cardBiz, textvariable=bprov_var, state="readonly",
                         values=[RANDOM_TEXT] + [name for _, name, _ in PROVINCES],
                         font=(F_UI, 9))
bprov_box.place(x=74, y=30, width=104, height=26)
Label(cardBiz, text="省", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=182, y=35)
bcity_box = ttk.Combobox(cardBiz, textvariable=bcity_var, state="readonly",
                         values=[RANDOM_TEXT], font=(F_UI, 9))
bcity_box.place(x=196, y=30, width=104, height=26)
Label(cardBiz, text="市", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=304, y=35)
bdist_box = ttk.Combobox(cardBiz, textvariable=bdist_var, state="readonly",
                         values=[RANDOM_TEXT], font=(F_UI, 9))
bdist_box.place(x=318, y=30, width=116, height=26)
Label(cardBiz, text="区", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=438, y=35)

Frame(cardBiz, bg=CARD_BD).place(x=14, y=66, width=504, height=1)

# 三类企业号码同一区域分行排列
Label(cardBiz, text="统一社会信用代码", font=(F_UI, 8), bg=CARD, fg=TXT).place(x=14, y=82)
EditText = out_box(cardBiz, 108, 74, 280, 32)

Label(cardBiz, text="营业执照注册号", font=(F_UI, 8), bg=CARD, fg=TXT).place(x=14, y=122)
EditText3 = out_box(cardBiz, 108, 114, 280, 32)

Label(cardBiz, text="组织机构代码", font=(F_UI, 8), bg=CARD, fg=TXT).place(x=14, y=162)
EditText1 = out_box(cardBiz, 108, 154, 280, 32)

# ===== 身份证号码卡片 =====
card3 = make_card(276, 176)
card_title(card3, "身份证号码", "18 位 · GB 11643-1999，含校验位")
EditText2 = out_box(card3, 14, 30, 384, 32)

# ===== 手机号码卡片 =====
cardPhone = make_card(460, 100)
card_title(cardPhone, "手机号码", "11 位 · 号段归属地随所选地区 / 运营商")
Label(cardPhone, text="省", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=14, y=35)
phone_prov_var = StringVar(value=RANDOM_TEXT)
phone_prov_box = ttk.Combobox(cardPhone, textvariable=phone_prov_var, state="readonly",
                              values=[RANDOM_TEXT] + list(PHONE_DATA.keys()), font=(F_UI, 9))
phone_prov_box.place(x=36, y=30, width=106, height=26)
Label(cardPhone, text="市", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=146, y=35)
phone_city_var = StringVar(value=RANDOM_TEXT)
phone_city_box = ttk.Combobox(cardPhone, textvariable=phone_city_var, state="readonly",
                              values=[RANDOM_TEXT], font=(F_UI, 9))
phone_city_box.place(x=168, y=30, width=106, height=26)
Label(cardPhone, text="运营商", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=278, y=35)
phone_isp_var = StringVar(value=RANDOM_TEXT)
isp_box = ttk.Combobox(cardPhone, textvariable=phone_isp_var, state="readonly",
                       values=[RANDOM_TEXT] + PHONE_ISPS, font=(F_UI, 9))
isp_box.place(x=324, y=30, width=106, height=26)
EditText4 = out_box(cardPhone, 14, 64, 404, 30)

# ===== 银行卡号卡片 =====
cardBank = make_card(568, 100)
card_title(cardBank, "银行卡号", "银联 BIN 前缀 + Luhn 校验，随机虚构")
Label(cardBank, text="银行", font=(F_UI, 9), bg=CARD, fg=TXT).place(x=14, y=35)
bank_var = StringVar(value=RANDOM_TEXT)
bank_box = ttk.Combobox(cardBank, textvariable=bank_var, state="readonly",
                        values=[RANDOM_TEXT] + [b["name"] for b in BANKS], font=(F_UI, 9))
bank_box.place(x=74, y=30, width=196, height=26)
Label(cardBank, text="卡类型", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=280, y=35)
card_type_var = StringVar(value=RANDOM_TEXT)
type_box = ttk.Combobox(cardBank, textvariable=card_type_var, state="readonly",
                        values=[RANDOM_TEXT, "借记卡", "信用卡", "准贷记卡", "预付费卡"],
                        font=(F_UI, 9))
type_box.place(x=330, y=30, width=86, height=26)
Label(cardBank, text="随机为不限", font=(F_UI, 7), bg=CARD, fg=SUB).place(x=422, y=35)
EditText5 = out_box(cardBank, 14, 64, 404, 30)


def deleteValue1():
    """清空三证合一文本框"""
    EditText.delete(1.0, END)


def deleteValue2():
    """清空组织机构代码文本框"""
    EditText1.delete(1.0, END)


def deleteValue3():
    """清空身份证号文本框"""
    EditText2.delete(1.0, END)


def deleteValue4():
    """清空营业执照注册号文本框"""
    EditText3.delete(1.0, END)


def deleteValue5():
    """清空手机号文本框"""
    EditText4.delete(1.0, END)


def deleteValue6():
    """清空银行卡号文本框"""
    EditText5.delete(1.0, END)


def printtext1():
    """三证合一文本框：区划码跟随企业类号码地区选择"""
    EditText.insert(0.0, create_social_credit(biz_area()))


def printtext2():
    """组织机构代码文本框：按“带横线”勾选输出 8-1 或 9 位连写"""
    code = create_organization().replace("-", "")
    EditText1.insert(0.0, (code[:8] + "-" + code[-1]) if hyphen_var.get() else code)


def printtext3():
    """身份证号码文本框"""
    birthday = get_birthday()
    if birthday is None:
        return
    num, err = create_id_number(current_area(), birthday, sex_var.get())
    if err:
        messagebox.showwarning(title="提示", message=err)
        return
    EditText2.insert(0.0, num)


def printtext4():
    """营业执照注册号文本框：登记机关区划码跟随企业类号码地区选择"""
    EditText3.insert(0.0, create_business_license(biz_area()))


def printtext5():
    """手机号文本框：按手机号段的省 / 市与运营商生成"""
    prov = phone_prov_var.get()
    city = phone_city_var.get()
    isp = phone_isp_var.get()
    num, err = create_phone("" if prov == RANDOM_TEXT else prov,
                            "" if city == RANDOM_TEXT else city,
                            "" if isp == RANDOM_TEXT else isp)
    if err:
        messagebox.showwarning(title="提示", message=err)
        return
    EditText4.insert(0.0, num)


CARD_TYPE_CODE = {v: k for k, v in CARD_TYPES.items()}


def printtext6():
    """银行卡号文本框：按所选银行（及卡类型）的 BIN 前缀生成"""
    name = bank_var.get()
    code = ""
    if name != RANDOM_TEXT:
        for b in BANKS:
            if b["name"] == name:
                code = b["code"]
                break
    ctype = card_type_var.get()
    num, err = create_bank_card(code, "" if ctype == RANDOM_TEXT else CARD_TYPE_CODE.get(ctype, ""))
    if err:
        messagebox.showwarning(title="提示", message=err)
        return
    EditText5.insert(0.0, num)


Bu1 = flat_btn(cardBiz, "生 成", (lambda: [deleteValue1(), printtext1()]), 394, 74, 122, 32)
Bu4 = flat_btn(cardBiz, "生 成", (lambda: [deleteValue4(), printtext4()]), 394, 114, 122, 32)
Bu2 = flat_btn(cardBiz, "生 成", (lambda: [deleteValue2(), printtext2()]), 394, 154, 122, 32)
Bu3 = flat_btn(card3, "生 成", (lambda: [deleteValue3(), printtext3()]), 410, 30, 108, 32)
Bu5 = flat_btn(cardPhone, "生 成", (lambda: [deleteValue5(), printtext5()]), 436, 64, 80, 30)
Bu6 = flat_btn(cardBank, "生 成", (lambda: [deleteValue6(), printtext6()]), 436, 64, 80, 30)
prov_var = StringVar(value=RANDOM_TEXT)
city_var = StringVar(value=RANDOM_TEXT)
dist_var = StringVar(value=RANDOM_TEXT)
area_var = StringVar(value="")          # 最终 6 位地址码
year_var = StringVar(value=RANDOM_TEXT)
month_var = StringVar(value=RANDOM_TEXT)
day_var = StringVar(value=RANDOM_TEXT)
sex_var = StringVar(value="随机")

# 号码框与下方参数之间的分隔线（同一卡片内分区）
Frame(card3, bg=CARD_BD).place(x=14, y=70, width=504, height=1)

# ---------------- 地区：省 / 市 / 区县 三级联动 ----------------
Label(card3, text="地区", font=(F_UI, 9), bg=CARD, fg=TXT).place(x=14, y=83)
prov_box = ttk.Combobox(card3, textvariable=prov_var, state="readonly",
                        values=[RANDOM_TEXT] + [name for _, name, _ in PROVINCES],
                        font=(F_UI, 9))
prov_box.place(x=74, y=78, width=104, height=26)
Label(card3, text="省", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=182, y=83)
city_box = ttk.Combobox(card3, textvariable=city_var, state="readonly",
                        values=[RANDOM_TEXT], font=(F_UI, 9))
city_box.place(x=196, y=78, width=104, height=26)
Label(card3, text="市", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=304, y=83)
dist_box = ttk.Combobox(card3, textvariable=dist_var, state="readonly",
                        values=[RANDOM_TEXT], font=(F_UI, 9))
dist_box.place(x=318, y=78, width=116, height=26)
Label(card3, text="区", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=438, y=83)

# ---------------- 出生日期（年 / 月 / 日 下拉，与地区样式一致）+ 性别 ----------------
Label(card3, text="出生日期", font=(F_UI, 9), bg=CARD, fg=TXT).place(x=14, y=117)
year_box = ttk.Combobox(card3, textvariable=year_var, state="normal",
                        values=[RANDOM_TEXT] + [str(y) for y in range(YEAR_MAX, YEAR_MIN - 1, -1)],
                        font=(F_UI, 9))
year_box.place(x=74, y=112, width=104, height=26)
Label(card3, text="年", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=182, y=117)
month_box = ttk.Combobox(card3, textvariable=month_var, state="normal",
                         values=[RANDOM_TEXT] + ["%02d" % m for m in range(1, 13)],
                         font=(F_UI, 9))
month_box.place(x=196, y=112, width=104, height=26)
Label(card3, text="月", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=304, y=117)
day_box = ttk.Combobox(card3, textvariable=day_var, state="normal",
                       values=[RANDOM_TEXT] + ["%02d" % d for d in range(1, 32)],
                       font=(F_UI, 9))
day_box.place(x=318, y=112, width=116, height=26)
Label(card3, text="日", font=(F_UI, 8), bg=CARD, fg=SUB).place(x=438, y=117)
Label(card3, text="可直接输入", font=(F_UI, 7), bg=CARD, fg=SUB).place(x=458, y=117)
Label(card3, text="性别", font=(F_UI, 9), bg=CARD, fg=TXT).place(x=14, y=151)
sex_box = ttk.Combobox(card3, textvariable=sex_var, state="readonly",
                       values=["随机", "男", "女"], font=(F_UI, 9))
sex_box.place(x=74, y=146, width=104, height=26)
def _area_of(prov, city, dist):
    """
    按一组三级下拉选择即时计算 6 位地址码并返回。
    三级均为“随机”时，每次生成都会重新从真实区县中抽取一个，
    因此连续生成会出现不同的真实地区码，而不是固定同一个。
    """
    pcode, children = (PROV_BY_NAME.get(prov, ("", [])))
    ccode, dchildren = ("", [])
    for c in children:
        if c["name"] == city:
            ccode, dchildren = c["code"], c.get("children") or []
            break
    dcode = ""
    for d in dchildren:
        if d["name"] == dist:
            dcode = d["code"]
            break
    return build_area6(pcode if prov != RANDOM_TEXT else "",
                       ccode if city != RANDOM_TEXT else "",
                       dcode)


def current_area():
    """身份证地区：按身份证卡片的三级下拉即时计算 6 位地址码"""
    return _area_of(prov_var.get(), city_var.get(), dist_var.get())


def biz_area():
    """企业类号码地区：按企业类号码地区卡片的三级下拉即时计算 6 位地址码"""
    return _area_of(bprov_var.get(), bcity_var.get(), bdist_var.get())


def refresh_area(*_):
    """刷新地址码显示状态（生成时以 current_area() 实时计算为准）"""
    area_var.set(current_area())


def _pick_int(raw):
    """把下拉框 / 输入框文本解析为整数；“随机”、空串、无数字字符返回 None"""
    t = (raw or "").strip()
    if t in ("", RANDOM_TEXT):
        return None
    dg = re.sub(r"\D", "", t)
    return int(dg) if dg else None


def _birth_warn(alert, msg):
    if alert:
        messagebox.showwarning(title="提示", message=msg)
    return None


def on_date_change(*_):
    """年 / 月变化（含手输）时收窄“日”的候选范围，避免出现 2 月 30 日之类的组合"""
    yi = _pick_int(year_var.get())
    mi = _pick_int(month_var.get())
    days = 31
    if mi is not None and 1 <= mi <= 12:
        base_y = yi if (yi is not None and YEAR_MIN <= yi <= YEAR_MAX) else 2000
        days = days_in_month(base_y, mi)
    day_box["values"] = [RANDOM_TEXT] + ["%02d" % d for d in range(1, days + 1)]
    cur = _pick_int(day_var.get())
    if cur is not None and cur > days:
        day_var.set("%02d" % days)


def _split_whole_date():
    """年份框里若被整串粘入日期（19900101 / 1990-1-1 / 1990年1月1日），自动拆分到月 / 日"""
    raw = year_var.get().strip()
    if raw in ("", RANDOM_TEXT):
        return False
    digits = re.sub(r"\D", "", raw)
    if len(digits) < 6 and not re.search(r"[^\d]", raw):
        return False
    nb = normalize_birth(raw)
    if nb and len(nb) == 8:
        year_var.set(nb[0:4])
        month_var.set(nb[4:6])
        day_var.set(nb[6:8])
        on_date_change()
        return True
    return False


def commit_year(*_):
    """年份框提交：整串日期自动拆分；只填年份则保留；两位年份按 1940 分界补全"""
    if _split_whole_date():
        return
    raw = year_var.get().strip()
    if raw in ("", RANDOM_TEXT):
        year_var.set(RANDOM_TEXT)
        on_date_change()
        return
    dg = re.sub(r"\D", "", raw)
    if len(dg) == 2:
        year_var.set("%04d" % ((1900 if int(dg) > 40 else 2000) + int(dg)))
    elif dg:
        year_var.set(dg)
    else:
        year_var.set(RANDOM_TEXT)
    on_date_change()


def commit_month(*_):
    """月份框提交：数字自动补零为两位，越界值保留待生成时提示"""
    raw = month_var.get().strip()
    if raw in ("", RANDOM_TEXT):
        month_var.set(RANDOM_TEXT)
        on_date_change()
        return
    dg = re.sub(r"\D", "", raw)
    if dg and 1 <= int(dg) <= 12:
        month_var.set("%02d" % int(dg))
    elif not dg:
        month_var.set(RANDOM_TEXT)
    on_date_change()


def commit_day(*_):
    """日框提交：数字自动补零为两位，超出当月天数时夹到当月最后一天"""
    raw = day_var.get().strip()
    if raw in ("", RANDOM_TEXT):
        day_var.set(RANDOM_TEXT)
        on_date_change()
        return
    dg = re.sub(r"\D", "", raw)
    if dg and 1 <= int(dg) <= 31:
        day_var.set("%02d" % int(dg))
    elif not dg:
        day_var.set(RANDOM_TEXT)
    on_date_change()


for _b in (year_box, month_box, day_box):
    _b.bind("<<ComboboxSelected>>", on_date_change)
    _b.bind("<FocusOut>", lambda e: (commit_year(), commit_month(), commit_day()))
    _b.bind("<Return>", lambda e: (commit_year(), commit_month(), commit_day()))


def get_birthday(alert=True):
    """
    读取出生日期（支持下拉选择与手工输入）：
      三框均为“随机” → 返回 ""（由生成逻辑随机取整段生日）
      只填了部分       → 未填的年份 / 月份 / 日在合法范围内随机补齐
      组合非法 / 年份越界 → 返回 None（已弹提示）
    返回 8 位 YYYYMMDD 字符串
    """
    _split_whole_date()
    yi = _pick_int(year_var.get())
    mi = _pick_int(month_var.get())
    di = _pick_int(day_var.get())
    if yi is None and mi is None and di is None:
        return ""
    if mi is not None and not (1 <= mi <= 12):
        return _birth_warn(alert, "出生月份请填写 1 ~ 12 之间的数字。")
    if yi is not None and not (YEAR_MIN <= yi <= YEAR_MAX):
        return _birth_warn(alert, "出生年份请填写 %d ~ %d 之间的四位年份。"
                                  % (YEAR_MIN, YEAR_MAX))
    if mi is None:
        base_y = yi if yi is not None else 2000
        months = [m for m in range(1, 13) if di is None or valid_date(base_y, m, di)]
        mi = random.choice(months or list(range(1, 13)))
    if yi is None:
        lo, hi = 1960, min(2005, YEAR_MAX)
        years = [y for y in range(lo, hi + 1) if valid_date(y, mi, di if di is not None else 1)]
        yi = random.choice(years or [random.randint(lo, hi)])
    if di is None:
        di = random.randint(1, days_in_month(yi, mi))
    if not valid_date(yi, mi, di):
        return _birth_warn(alert, "%d 年 %d 月没有 %d 日，请调整出生日期。" % (yi, mi, di))
    return "%04d%02d%02d" % (yi, mi, di)



def on_prov_change(*_):
    prov = prov_var.get()
    children = PROV_BY_NAME.get(prov, ("", []))[1]
    city_box["values"] = [RANDOM_TEXT] + [c["name"] for c in children]
    city_var.set(RANDOM_TEXT)
    dist_box["values"] = [RANDOM_TEXT]
    dist_var.set(RANDOM_TEXT)
    refresh_area()


def on_city_change(*_):
    prov = prov_var.get()
    city = city_var.get()
    children = PROV_BY_NAME.get(prov, ("", []))[1]
    dchildren = []
    for c in children:
        if c["name"] == city:
            dchildren = c.get("children") or []
            break
    dist_box["values"] = [RANDOM_TEXT] + [d["name"] for d in dchildren]
    dist_var.set(RANDOM_TEXT)
    refresh_area()


prov_box.bind("<<ComboboxSelected>>", on_prov_change)
city_box.bind("<<ComboboxSelected>>", on_city_change)
dist_box.bind("<<ComboboxSelected>>", refresh_area)



# ---------------- 企业类号码地区：省 / 市 / 区县 三级联动 ----------------
def on_bprov_change(*_):
    """省变化：刷新市候选，市 / 区复位为“随机”"""
    children = PROV_BY_NAME.get(bprov_var.get(), ("", []))[1]
    bcity_box["values"] = [RANDOM_TEXT] + [c["name"] for c in children]
    bcity_var.set(RANDOM_TEXT)
    bdist_box["values"] = [RANDOM_TEXT]
    bdist_var.set(RANDOM_TEXT)


def on_bcity_change(*_):
    """市变化：刷新区县候选，区复位为“随机”"""
    children = PROV_BY_NAME.get(bprov_var.get(), ("", []))[1]
    dchildren = []
    for c in children:
        if c["name"] == bcity_var.get():
            dchildren = c.get("children") or []
            break
    bdist_box["values"] = [RANDOM_TEXT] + [d["name"] for d in dchildren]
    bdist_var.set(RANDOM_TEXT)


bprov_box.bind("<<ComboboxSelected>>", on_bprov_change)
bcity_box.bind("<<ComboboxSelected>>", on_bcity_change)



def on_phone_prov_change(*_):
    """手机号地区：省变化时刷新市候选（取自手机号段数据）"""
    prov = phone_prov_var.get()
    cities = list((PHONE_DATA.get(prov) or {}).keys()) if prov != RANDOM_TEXT else []
    phone_city_box["values"] = [RANDOM_TEXT] + cities
    phone_city_var.set(RANDOM_TEXT)


phone_prov_box.bind("<<ComboboxSelected>>", on_phone_prov_change)


def reset_all():
    """重置：清空六个号码框，生日 / 性别 / 各地区与运营商 / 银行恢复随机"""
    deleteValue1()
    deleteValue2()
    deleteValue3()
    deleteValue4()
    deleteValue5()
    deleteValue6()
    hyphen_var.set(True)
    year_var.set(RANDOM_TEXT)
    month_var.set(RANDOM_TEXT)
    day_var.set(RANDOM_TEXT)
    on_date_change()
    sex_var.set("随机")
    prov_var.set(RANDOM_TEXT)
    on_prov_change()
    bprov_var.set(RANDOM_TEXT)
    on_bprov_change()
    phone_prov_var.set(RANDOM_TEXT)
    on_phone_prov_change()
    phone_isp_var.set(RANDOM_TEXT)
    bank_var.set(RANDOM_TEXT)
    card_type_var.set(RANDOM_TEXT)


# 标题栏右侧按钮
flat_btn(hdr, "数据更新", data_manager, 304, 16, 80, 30, bg=HDR_BTN, hover=HDR_BTN_H, font=(F_UI, 9))
flat_btn(hdr, "关 于", about1, 390, 16, 78, 30, bg=HDR_BTN, hover=HDR_BTN_H, font=(F_UI, 9))
flat_btn(hdr, "重 置", reset_all, 476, 16, 70, 30, bg=HDR_BTN, hover=HDR_BTN_H, font=(F_UI, 9))

# ---------------- 底部声明：滚动字幕 ----------------
TIP_TEXT = ("【声明】本工具生成的证件号、手机号、银行卡号均为随机虚构，仅供软件测试与系统联调使用。"
            "严禁用于伪造证件、冒用他人身份、绕过实名认证或金融欺诈等违法违规用途，违者责任自负。")
Frame(window, bg=CARD_BD).place(x=14, y=676, width=532, height=1)
tip_canvas = Canvas(window, height=26, bg=BG, highlightthickness=0, bd=0)
tip_canvas.place(x=0, y=680, width=WW, height=26)
tip_item = tip_canvas.create_text(WW, 13, text=TIP_TEXT, anchor="w",
                                  font=(F_UI, 8), fill=DANGER)
tip_paused = [False]
tip_canvas.bind("<Enter>", lambda e: tip_paused.__setitem__(0, True))
tip_canvas.bind("<Leave>", lambda e: tip_paused.__setitem__(0, False))
def tip_scroll():
    try:
        if not tip_paused[0]:
            tip_canvas.move(tip_item, -1, 0)
            box = tip_canvas.bbox(tip_item)
            if box and box[2] < 0:
                tip_canvas.coords(tip_item, WW + 20, 13)
        window.after(30, tip_scroll)
    except TclError:
        pass


tip_scroll()

refresh_area()
window.mainloop()
