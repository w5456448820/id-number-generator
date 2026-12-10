# -*- coding: utf-8 -*-
"""
证件号生成器 V2.9.5（ZhengJianHaoGenerator）
基于原作者 V1.0.0 扩展的单文件 Tkinter 桌面工具，可离线生成六类随机虚构号码：
统一社会信用代码、营业执照注册号、组织机构代码、居民身份证号码、手机号码、银行卡号。

文件结构（按功能分区，自上而下）：
    一、常量与配置          算法权重、数据源地址、内存数据、配色与界面文案
    二、运行时目录          资源定位、位于程序目录下的临时数据目录及其清理
    三、数据加载            三类离线数据的读取、规整与启动加载
    四、号码生成算法        六类号码的生成与校验（GB 11714 / GB 11643 / ISO 7064 / Luhn）
    五、联网数据更新        民政部区划解析、银行卡 BIN 与手机号段加工、更新主流程
    六、界面基础            DPI 感知、缩放与配色、通用控件工厂、外链打开
    七、事件处理            生成、清空、地区与日期联动、银行模糊搜索、重置
    八、数据状态窗口        内置数据版本、数据来源窗口、关于窗口
    九、界面构建            主窗口各卡片的控件创建与事件绑定（模块级脚本）
    十、程序入口            退出清理协议、首屏联动刷新、进入事件循环

版本演进：V1.0.0 起扩展身份证与三级行政区划；V2.4 加营业执照注册号；
V2.5 企业类号码独立地区；V2.6 三类企业号码合并为同一区域；V2.7 加手机号、
银行卡号与联网数据更新；V2.8 全界面 DPI 自适应、银行模糊搜索、离线数据内置、
运行时目录改为程序目录 temp（正常退出自动清理）；V2.9 顶部蓝框高度收紧、窗口
高度同步缩减 16px、底部合规声明滚动文字改为红色；V2.9.1 身份证卡片改为「地区 /
出生日期 / 性别」三行，三行标签首尾分散对齐、三列输入框边缘逐列对齐；V2.9.2 该
对齐方式推广到全部卡片——企业类号码三个长字段名与各地区行、手机号码、银行卡号
标签首尾分散对齐，地区行控件列与身份证卡逐列对齐；V2.9.3 手机号卡（运营商独立成行）
与银行卡卡（行名 / 卡类型 / 卡号各占一行）改为「输入在上、输出在下」，银行卡「行名」
改为与「卡类型」同款下拉框；V2.9.4 支持手动拖动缩放窗口，全部控件按比例重排、
字号同步缩放；V2.9.5 修复手动缩放无反应与底部被任务栏遮挡、修正字号单位混用导致
文字发虚缩得过头的问题，最小客户区改为基准的 72%，
字号随窗口缩放，标签分散对齐字距随字号重算（仅用于测试，禁止伪造证件）。

【用途声明】本程序生成的号码均为随机虚构，仅供软件开发测试、系统联调、
数据脱敏演示等合法场景使用。严禁用于伪造证件、冒用他人身份、绕过实名认证
或任何其他违法违规用途，使用者须自行承担全部法律责任。
"""


# =============================================================================
# 依赖导入
# =============================================================================
import os
import re
import sys
import json
import random
import ctypes
import shutil
import tempfile
import threading
import io
import time
import zlib
import struct
import zipfile
import urllib.request
import urllib.error
import webbrowser
from datetime import date, timedelta
from tkinter import *
from tkinter import ttk, messagebox
from tkinter import font as tkfont


# =============================================================================
# 一、常量与配置
# =============================================================================


# ---- 1.1 组织机构代码 / 统一社会信用代码 ----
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


# ---- 1.2 居民身份证号码 ----
ID_WEIGHT = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
ID_CHECK = "10X98765432"


MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


# 出生年份允许范围：下限 1900，上限 = 系统当前年份 + 10 年（下拉框最大年份同此值）
YEAR_MIN = 1900
YEAR_MAX = date.today().year + 10


# ---- 1.3 应用标识与运行时目录 ----
APP_NAME = "ZhengJianHaoGenerator"

# 数据不再写入 %APPDATA%，改为程序所在目录下 temp\data；
# 正常退出时删除整个 temp，进程异常退出的残留由下次启动清理。
RUNTIME_ROOT = ""      # 运行时临时根目录（程序目录\temp，或退化目录）
DATA_DIR = ""          # 实际数据目录（RUNTIME_ROOT\data）


# ---- 1.4 行政区划数据源（官方） ----
# 页面为两列表格：6 位行政区划代码 + 单位名称，按码长 2 / 4 / 6 构建省-市-县三级。
MCA_URL = "https://www.mca.gov.cn/mzsj/xzqh/2023/202301xzqh.html"
MCA_SOURCE = "中华人民共和国民政部官网"
MCA_SOURCE_DETAIL = "民政部《中华人民共和国县以上行政区划代码》（2023 年版）"

# 直辖市 / 省直辖县级行政区划在民政部数据中若缺少 4 位市级记录，
# 则按 6 位码前 4 位合成市级节点，名称与既有 pca-code.json 保持一致。
DIRECT_CITY_NAMES = {
    "1101": "市辖区", "1102": "县",
    "1201": "市辖区", "1202": "县",
    "3101": "市辖区", "3102": "县",
    "5001": "市辖区", "5002": "县",
    "4190": "省直辖县级行政区划",
    "4290": "省直辖县级行政区划",
    "4690": "省直辖县级行政区划",
    "6590": "自治区直辖县级行政区划",
}


# ---- 1.5 行政区划内存数据与索引 ----
DISTRICTS = []
PROVINCES = []
PROV_BY_NAME = {}
ALL_DISTRICT_CODES = []
PROV_CODES = {}
CITY_CODES = {}


# ---- 1.6 银行卡 BIN 数据 ----
BANKS = []
CARD_TYPES = {"DC": "借记卡", "CC": "信用卡", "SCC": "准贷记卡", "PC": "预付费卡"}

CARD_TYPE_CODE = {v: k for k, v in CARD_TYPES.items()}


# ---- 1.7 手机号段数据 ----
PHONE_DATA = {}
PHONE_ISPS = ["移动", "联通", "电信", "广电", "虚拟"]
PHONE_LIMIT = 40
ISP_MAP = {"移动": "移动", "联通": "联通", "电信": "电信", "广电": "广电",
           "移动虚拟": "虚拟", "联通虚拟": "虚拟", "电信虚拟": "虚拟"}


# ---- 1.8 第三方数据下载地址（非官方） ----
# 第三方数据下载：GitHub raw 直连失败时依次尝试公共镜像
GH_MIRRORS = ("https://raw.githubusercontent.com/%s",
              "https://ghproxy.net/https://raw.githubusercontent.com/%s",
              "https://gh-proxy.com/https://raw.githubusercontent.com/%s",
              "https://raw.gitmirror.com/%s")

# 第三方（非官方）数据文件路径
BANKS_BIN_PATH = "conf2t/bcbc/master/data/bin.csv"
BANKS_NAME_PATH = "conf2t/bcbc/master/data/name.csv"
PHONE_TXT_PATH = "ALI1416/phone2region/master/data/phone2region.txt"
PHONE_ZDB_PATH = "ALI1416/phone2region/master/data/phone2region.zdb"


# ---- 1.9 数据来源说明 ----
# 三类数据随程序内置：断网即可用；联网更新为可选增强，只用于补数据新鲜度。
DISTRICT_VERSION = "2023 年版"          # 民政部《县以上行政区划代码》2023 年版
DATA_FILES = ("pca-code.json", "banks.json", "phonearea.json")
OFFLINE_NOTE = ("以上三类数据随程序内置，断网可用；联网更新为可选增强，"
                "不联网也能生成全部六类号码。")


# ---- 1.10 界面配色与字体 ----
# 统一配色
BG        = "#EEF2F8"    # 窗口底色
CARD      = "#FFFFFF"    # 卡片底色
CARD_BD   = "#D8E0EC"    # 卡片描边
SHADOW    = "#DFE6F1"    # 卡片投影
PRIMARY   = "#2F6FD0"    # 主色
PRIMARY_D = "#2559A8"    # 主色悬停
HDR_BTN   = "#4E88DC"    # 标题栏按钮
HDR_BTN_H = "#3C74C8"
TXT       = "#1F2A38"    # 正文
SUB       = "#6B7C90"    # 次要文字
F_UI      = "Microsoft YaHei"
F_MONO    = "Consolas"
DANGER    = "#C0392B"
SUCCESS   = "#1F7A4D"
LINK      = "#1A5FB4"    # 链接文字（下划线 + 手型光标）
LINK_H    = "#0B4A94"    # 链接悬停色


# ---- 1.11 界面文案与项目仓库地址 ----
# 项目仓库地址：主界面底部（水平居中，位于合规声明滚动区上方）与关于窗口展示，
# 点击调用系统默认浏览器打开
REPO_URL = "https://github.com/w5456448820/id-number-generator"


RANDOM_TEXT = "随机"

BANK_HINT_DEFAULT = "下拉选择银行，「随机」为不限"

ID_HINT_DEFAULT = "年 / 月 / 日可手输，留空随机"

TIP_TEXT = ("【声明】本工具生成的证件号、手机号、银行卡号均为随机虚构，仅供软件测试与系统联调使用；"
            "严禁用于伪造证件、冒用他人身份、绕过实名认证、骗取账号等任何非法用途，"
            "由此产生的一切法律责任由使用者自行承担。行政区划数据来自国家民政部官网（官方来源），"
            "手机号段与银行卡 BIN 为第三方开源数据（非官方来源），仅供参考。")


# ---- 1.12 银行模糊检索表 ----
BANK_PY_KEYS = {
    "中国工商银行": ("gongshangyinhang", "gsyh"),
    "中国农业银行": ("nongyeyinhang", "nyyh"),
    "中国银行": ("zhongguoyinhang", "zgyh"),
    "中国建设银行": ("jiansheyinhang", "jsyh"),
    "交通银行": ("jiaotongyinhang", "jtyh"),
    "中国邮政储蓄银行": ("youzhengchuxuyinhang", "yzccsyh", "yzcx"),
    "招商银行": ("zhaoshangyinhang", "zsyh"),
    "中信银行": ("zhongxinyinhang", "zxyh"),
    "中国光大银行": ("guangdayinhang", "gdyh"),
    "中国民生银行": ("minshengyinhang", "msyh"),
    "平安银行": ("pinganyinhang", "payh"),
    "华夏银行": ("huaxiayinhang", "hxyh"),
    "兴业银行": ("xingyeyinhang", "xyyh"),
    "上海浦东发展银行": ("pudongfazhanyinhang", "pdfzyh", "pfyh"),
    "广发银行": ("guangfayinhang", "gfyh"),
    "广东发展银行": ("guangdongfazhanyinhang", "gdfzyh"),
    "上海银行": ("shanghaiyinhang", "shyh"),
    "北京银行": ("beijingyinhang", "bjyh"),
    "北京农商银行": ("beijingnongshangyinhang", "bjnsyh"),
    "北京农村商业银行": ("beijingnongcunshangyeyinhang", "bjncsyyh"),
    "上海农商银行": ("shanghainongshangyinhang", "shnsyh"),
    "广州农商银行": ("guangzhounongshangyinhang", "gznsyh"),
    "深圳农商银行": ("shenzhennongshangyinhang", "sznsyh"),
    "重庆农村商业银行": ("chongqingnongcunshangyeyinhang", "cqncsyyh"),
    "江苏银行": ("jiangsubank", "jsbank"),
    "南京银行": ("nanjingyinhang", "njyh"),
    "宁波银行": ("ningboyinhang", "nbyh"),
    "杭州银行": ("hangzhouyinhang", "hzyh"),
    "浙商银行": ("zheshangyinhang", "zsyh"),
    "渤海银行": ("bohaiyinhang", "bhyh"),
    "天津银行": ("tianjinyinhang", "tjyh"),
    "齐鲁银行": ("qiluyinhang", "qlyh"),
    "青岛银行": ("qingdaoyinhang", "qdyh"),
    "恒丰银行": ("hengfengyinhang", "hfyh"),
    "中原银行": ("zhongyuanyinhang", "zyyh"),
    "徽商银行": ("huishangyinhang", "hsyh"),
    "湖北银行": ("hubeiyinhang", "hbyh"),
    "长沙银行": ("changshayinhang", "csyh"),
    "广州银行": ("guangzhouyinhang", "gzyh"),
    "成都银行": ("chengduyinhang", "cdyh"),
    "重庆银行": ("chongqingyinhang", "cqyh"),
    "西安银行": ("xianyinhang", "xayh"),
    "兰州银行": ("lanzhouyinhang", "lzyh"),
    "盛京银行": ("shengjingyinhang", "sjyh"),
    "哈尔滨银行": ("haerbinyinhang", "hebyh"),
    "吉林银行": ("jilinyinhang", "jlyh"),
    "大连银行": ("dalianyinhang", "dlyh"),
    "郑州银行": ("zhengzhouyinhang", "zzyh"),
    "贵阳银行": ("guiyangyinhang", "gyyh"),
    "江西银行": ("jiangxiyinhang", "jxyh"),
    "南昌银行": ("nanchangyinhang", "ncyh"),
    "厦门银行": ("xiamenyinhang", "xmyh"),
    "福建海峡银行": ("fujianhaixiayinhang", "fjhxyh"),
    "桂林银行": ("guilinyinhang", "glyh"),
    "北部湾银行": ("beibuwanyinhang", "bbwyh"),
    "昆仑银行": ("kunlunyinhang", "klyh"),
    "中国进出口银行": ("jinchukouyinhang", "jckyh"),
    "国家开发银行": ("guojiakaifayinhang", "gjkfyh"),
    "中国农业发展银行": ("nongyefazhanyinhang", "nyfzyh"),
    "渣打银行": ("zhadayinhang", "zdyh"),
    "汇丰银行": ("huifengyinhang", "hfyh"),
    "花旗银行": ("huaqiyinhang", "hqyh"),
    "东亚银行": ("dongyayinhang", "dyyh"),
}

BANK_CAT_KEYS = (
    ("农村商业银行", ("nongshangyinhang", "nsyh", "ncsyyh")),
    ("农商银行", ("nongshangyinhang", "nsyh", "ncsyyh")),
    ("农村信用社", ("nongcunxinyongshe", "ncxys", "xys")),
    ("信用社", ("xinyongshe", "xys")),
    ("村镇银行", ("cunzhenyinhang", "czyh")),
    ("城市商业银行", ("chengshishangyeyinhang", "cssyyh")),
)


# =============================================================================
# 二、运行时目录与资源定位
# =============================================================================


# ---- 2.1 资源与程序目录 ----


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


def program_dir():
    """程序所在目录：打包后为 exe 目录，源码运行时为脚本目录"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


# ---- 2.2 运行时数据目录（程序目录 temp，退出清理） ----


def _dir_writable(d):
    """探测目录是否可写（不存在则尝试创建）"""
    try:
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, ".write_test")
        with open(probe, "w", encoding="utf-8") as f:
            f.write("1")
        os.remove(probe)
        return True
    except Exception:
        return False


def _rmtree(path):
    """静默删除目录树（失败不抛异常）"""
    try:
        shutil.rmtree(path, ignore_errors=True)
    except Exception:
        pass


def init_runtime_dir():
    """
    启动时初始化运行时数据目录，并清理上次进程残留：
      1) 优先 程序目录\temp\data；
      2) 程序目录不可写（如放在 Program Files）时退化到
         %LOCALAPPDATA%\Temp\ZhengJianHaoGenerator\data；
    每次启动都先清空旧 data 目录，避免沿用上次异常退出的残留数据。
    """
    global RUNTIME_ROOT, DATA_DIR
    root = os.path.join(program_dir(), "temp")
    if not _dir_writable(root):
        root = os.path.join(os.environ.get("LOCALAPPDATA")
                            or os.path.expanduser("~"), "Temp", APP_NAME)
        if not _dir_writable(root):
            root = os.path.join(tempfile.gettempdir(), APP_NAME)
            _dir_writable(root)
    data = os.path.join(root, "data")
    if os.path.isdir(data):
        _rmtree(data)                      # 上次异常退出的残留
    try:
        os.makedirs(data, exist_ok=True)
    except Exception:
        pass
    RUNTIME_ROOT, DATA_DIR = root, data
    return data


def cleanup_runtime_dir():
    """正常退出：删除 data 与整个 temp 运行时目录（目录混有用户文件则保留）"""
    try:
        if DATA_DIR and os.path.isdir(DATA_DIR):
            _rmtree(DATA_DIR)
        if RUNTIME_ROOT and os.path.isdir(RUNTIME_ROOT):
            os.rmdir(RUNTIME_ROOT)         # 仅空目录可删，非空时自动跳过
    except Exception:
        pass


def user_data_dir():
    """运行时数据目录（V2.9：程序目录 temp\data，退出自动清理）"""
    if not DATA_DIR:
        init_runtime_dir()
    return DATA_DIR


# ---- 2.3 数据文件定位 ----


def data_path(name):
    """数据文件查找顺序：运行时数据目录 -> 打包内置资源 -> 源码目录"""
    up = os.path.join(user_data_dir(), name)
    if os.path.exists(up):
        return up
    return resource_path(name)


# =============================================================================
# 三、数据加载
# =============================================================================


# ---- 3.1 JSON 读取与区划规整 ----


def load_json(name, default):
    """读取数据目录下的 JSON 文件，失败或内容非法时返回 default"""
    try:
        with open(data_path(name), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def load_districts():
    """读取内置行政区划数据 pca-code.json，返回省级列表"""
    raw = load_json("pca-code.json", [])
    return raw if isinstance(raw, list) else []


def normalize_districts(raw):
    """
    规整行政数据：只保留合法的 6 位区县码作为身份证地址码。
    东莞、中山、三沙、儋州、嘉峪关等不设区的地级市没有 6 位区县码，
    统一补一个“市本级”选项（市码 + 00，如 441900），保证这些市仍可选中。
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
            if not valid or len(valid) != len(raw_children):
                dists.append({"code": ccode + "00", "name": "（市本级）" + c.get("name", "")})
            dists.extend({"code": d["code"], "name": d["name"]} for d in valid)
            cities.append({"code": ccode, "name": c.get("name", ""), "children": dists})
        out.append({"code": pcode, "name": p.get("name", ""), "children": cities})
    return out


# ---- 3.2 三类数据加载入口 ----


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


def reload_phone():
    """加载手机号段数据"""
    global PHONE_DATA
    raw = load_json("phonearea.json", {})
    data = raw.get("data") if isinstance(raw, dict) else None
    PHONE_DATA = data if isinstance(data, dict) else {}


# ---- 3.3 启动即加载（必须在界面构建之前执行） ----
# V2.9：启动即初始化运行时数据目录（程序目录 temp\data），顺带清理上次异常退出的残留
init_runtime_dir()

reload_regions()
reload_banks()
reload_phone()


# =============================================================================
# 四、号码生成算法
# =============================================================================


# ---- 4.1 组织机构代码 / 统一社会信用代码 ----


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


# ---- 4.2 营业执照注册号（15 位，ISO 7064 MOD 11-2） ----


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


# ---- 4.3 居民身份证号码（GB 11643-1999） ----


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


def days_in_month(y, m):
    """返回指定年月的天数（含闰年判断）"""
    if m == 2 and y % 4 == 0 and (y % 100 != 0 or y % 400 == 0):
        return 29
    return MONTH_DAYS[m - 1]


def valid_date(y, m, d):
    """判断年月日是否为真实存在的日期（含闰年、大小月）"""
    try:
        date(y, m, d)
        return True
    except ValueError:
        return False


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


# ---- 4.4 银行卡号（Luhn 校验） ----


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


# ---- 4.5 手机号码（按号段归属地） ----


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


# =============================================================================
# 五、联网数据更新
# =============================================================================


# ---- 5.1 HTTP 下载与落地 ----


def _http_get(url, timeout=180):
    """带 UA 的 HTTP GET（部分站点会拒绝默认 Python UA）"""
    req = urllib.request.Request(url, headers={
        "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "ZhengJianHaoGenerator/2.9.5"),
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _gh_get(path, timeout=300):
    """下载 GitHub 文件：直连失败时依次尝试公共镜像"""
    last = None
    for tpl in GH_MIRRORS:
        try:
            return _http_get(tpl % path, timeout)
        except Exception as e:      # 当前源不可用则换下一个
            last = e
    raise RuntimeError("网络下载失败（%s）" % last)


def _write_json(target, name, obj):
    """把数据写入运行时数据目录"""
    p = os.path.join(target, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    return p


# ---- 5.2 民政部行政区划页面解析 ----


def _clean_cell(cell):
    """把表格单元格清洗为纯文本（去标签、去空白、去星号标注）"""
    t = re.sub(r"(?is)<[^>]+>", "", cell)
    t = (t.replace("&nbsp;", " ").replace("&#160;", " ")
          .replace("\u3000", " ").replace("\xa0", " ")
          .replace("&amp;", "&"))
    return t.strip().strip("*").strip()


def parse_mca_html(html):
    """
    解析民政部页面，返回三张映射表：
      prov {2位省级码: 名称} / city {4位市级码: 名称} / dist {6位区县码: 名称}
    """
    prov, city, dist = {}, {}, {}
    for row in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", html or ""):
        cells = [_clean_cell(c) for c in re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", row)]
        cells = [c for c in cells if c]
        if len(cells) < 2:
            continue
        m = re.fullmatch(r"(\d{6})", cells[0].replace(" ", ""))
        if not m:
            continue
        code, name = m.group(1), cells[1]
        if not name:
            continue
        if code.endswith("0000"):
            prov[code[:2]] = name
        elif code.endswith("00"):
            city[code[:4]] = name
        else:
            dist[code] = name
    return prov, city, dist


def build_pca_from_mca(html):
    """
    把民政部两列数据组装为与 pca-code.json 完全一致的三级结构：
      [{"code": "11", "name": "北京市", "children": [{"code": "1101", ...}]}]
    仅保留存在合法 6 位区县码的省级节点（台港澳无大陆 6 位区县码，
    不能作为身份证地址码，自动跳过）。
    """
    prov, city, dist = parse_mca_html(html)
    if not prov or not dist:
        raise RuntimeError("民政部页面解析为空，页面结构可能已调整")
    out = []
    for pcode in sorted(prov):
        city_nodes = []
        for ccode in sorted([c for c in city if c[:2] == pcode]):
            subs = sorted([d for d in dist if d[:4] == ccode])
            # 东莞、中山、三沙、儋州、嘉峪关等不设区的地级市没有 6 位区县码，
            # 仍保留市级节点，由 normalize_districts 补「市本级」（市码 + 00）。
            city_nodes.append({"code": ccode, "name": city[ccode],
                               "children": [{"code": d, "name": dist[d]} for d in subs]})
        groups = {}
        for d in sorted([x for x in dist if x[:2] == pcode and x[:4] not in city]):
            groups.setdefault(d[:4], []).append(d)
        for gcode in sorted(groups):
            gname = DIRECT_CITY_NAMES.get(gcode)
            if not gname:
                gname = ("市辖区" if pcode in ("11", "12", "31", "50")
                         else "省直辖县级行政区划")
            city_nodes.append({"code": gcode, "name": gname,
                               "children": [{"code": d, "name": dist[d]}
                                            for d in groups[gcode]]})
        if not city_nodes:
            continue
        out.append({"code": pcode, "name": prov[pcode], "children": city_nodes})
    if len(out) < 25:
        raise RuntimeError("解析到的省级行政区数量异常：%d 个" % len(out))
    return out


# ---- 5.3 银行卡 BIN 加工 ----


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
    return {"meta": {"updated": date.today().isoformat(), "source": "conf2t/bcbc",
                     "source_label": "GitHub 开源库 conf2t/bcbc（第三方）",
                     "official": False},
            "banks": [{"code": k, "name": v["name"], "bins": v["bins"]} for k, v in table.items()]}


# ---- 5.4 手机号段加工 ----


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
                     "source": "ALI1416/phone2region",
                     "source_label": "GitHub 开源库 ALI1416/phone2region（第三方）",
                     "official": False, "segments": total},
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
                     "source": "ALI1416/phone2region",
                     "source_label": "GitHub 开源库 ALI1416/phone2region（第三方）",
                     "official": False, "segments": total},
            "data": per}


# ---- 5.5 联网更新主流程 ----


def do_update(notify=None):
    """
    联网更新三类数据：
      1) 行政区划：国家民政部官网（官方来源），下载 HTML 后解析为三级结构；
      2) 银行卡 BIN、手机号段：第三方 GitHub 开源库（非官方来源）。
    返回 (已更新列表, 失败列表)
    """
    def say(msg):
        if notify:
            try:
                notify(msg)
            except Exception:
                pass

    done, failed = [], []
    target = user_data_dir()

    # 1) 行政区划：国家民政部官网
    say("正在下载国家民政部行政区划代码…")
    try:
        raw = _http_get(MCA_URL, 240)
        html = None
        for enc in ("utf-8", "gb18030", "gbk"):
            try:
                html = raw.decode(enc)
                break
            except Exception:
                continue
        if html is None:
            raise RuntimeError("页面编码无法识别")
        pca = build_pca_from_mca(html)
        _write_json(target, "pca-code.json", pca)
        done.append("地区（民政部官网）")
    except Exception as e:
        failed.append("地区：%s" % e)

    # 2) 银行卡 BIN：第三方开源库
    say("正在下载银行卡 BIN 数据（第三方）…")
    try:
        bin_csv = _gh_get(BANKS_BIN_PATH).decode("utf-8", "ignore")
        name_csv = _gh_get(BANKS_NAME_PATH).decode("utf-8", "ignore")
        banks = build_banks(bin_csv, name_csv)
        if not banks.get("banks"):
            raise RuntimeError("银行数据为空")
        _write_json(target, "banks.json", banks)
        done.append("银行（非官方）")
    except Exception as e:
        failed.append("银行：%s" % e)

    # 3) 手机号段：第三方开源库（优先二进制库，失败退回文本库）
    say("正在下载手机号段数据（第三方）…")
    try:
        try:
            phone = build_phone_zdb(_gh_get(PHONE_ZDB_PATH))
        except Exception:
            phone = build_phone(_gh_get(PHONE_TXT_PATH).decode("utf-8", "ignore"))
        if not phone.get("data"):
            raise RuntimeError("号段数据为空")
        _write_json(target, "phonearea.json", phone)
        done.append("手机号段（非官方）")
    except Exception as e:
        failed.append("手机号段：%s" % e)

    say("更新完成")
    return done, failed


# =============================================================================
# 六、界面基础
# =============================================================================


# ---- 6.1 进程 DPI 感知与缩放比例 ----
# 让 Windows 任务栏把本程序识别为独立应用，图标取进程图标（与 exe 内嵌图标一致）
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        "Marvis.ZhengJianHaoGenerator.V28")
except Exception:
    pass


def _enable_dpi_awareness():
    """声明进程 DPI 感知，避免系统位图拉伸导致界面文字发虚"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        return
    except Exception:
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def _get_dpi_scale():
    """读取系统缩放比例（100% = 1.0，125% = 1.25，150% = 1.5，200% = 2.0）"""
    ov = os.environ.get("ZJH_DPI_SCALE")          # 调试用：强制指定缩放比例
    if ov:
        try:
            return max(0.5, min(4.0, float(ov)))
        except Exception:
            pass
    try:
        dpi = ctypes.windll.user32.GetDpiForSystem()
        if dpi and dpi > 0:
            return dpi / 96.0
    except Exception:
        pass
    try:
        hdc = ctypes.windll.user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)      # LOGPIXELSX
        ctypes.windll.user32.ReleaseDC(0, hdc)
        if dpi:
            return dpi / 96.0
    except Exception:
        pass
    return 1.0


_enable_dpi_awareness()
DPI_SCALE = _get_dpi_scale()


# ---- 6.2 主窗口、布局缩放系数与缩放函数 ----
window = Tk()
try:
    _scr_w = window.winfo_screenwidth()
    _scr_h = window.winfo_screenheight()
except Exception:
    _scr_w, _scr_h = 1920, 1080

# S：最终布局缩放系数。按系统 DPI 放大；屏幕高度不足时按高度收缩，
# 保证 560x896 的基准窗口（卡片区 + 底部仓库链接行 + 合规声明滚动区）在
# 1366x768 加 150% 等组合下也能完整显示。
# V2.9.5：可用高度需同时扣掉任务栏与标题栏/边框，否则 200% 等高分屏下
# 外框高度会超出工作区，窗口底部（仓库链接与合规声明）被任务栏压住。
_FRAME_H = 100                                  # 标题栏 + 边框 + 上下留白预留（物理像素）
_WORK_H = max(240, _scr_h - 96)                 # 屏幕可用工作区高度（扣任务栏）
S = min(DPI_SCALE, max(0.80, (_WORK_H - _FRAME_H) / 896.0))
S = max(0.80, S)


def sp(v):
    """缩放布局坐标与尺寸（基准像素 -> 实际像素）"""
    return int(round(v * S))


def FS(size):
    """缩放字号：返回负值像素字号，保证不同 DPI 下字形与布局同步变化"""
    return -max(7, int(round(size * S * 96.0 / 72.0)))


WW, WH = sp(560), sp(896)
# 初始落位：垂直方向不越出工作区底边（V2.9.5）
_win_x = max(0, (_scr_w - WW) // 2)
_win_y = max(0, (_WORK_H - WH) // 3)
_win_y = min(_win_y, max(0, _WORK_H - WH - _FRAME_H))
window.title("证件号生成器 V2.9.5")
window.geometry("%dx%d+%d+%d" % (WW, WH, _win_x, _win_y))
window.resizable(False, False)
window.configure(bg=BG)


# ---- 6.3 程序图标与 ttk 下拉框样式 ----


def apply_icon(win):
    """套用程序图标（文件缺失则忽略）"""
    try:
        ico = resource_path("app.ico")
        if os.path.exists(ico):
            win.iconbitmap(ico)
    except Exception:
        pass


apply_icon(window)

# ttk 控件样式：字号随布局缩放，边框跟随配色
style = ttk.Style(window)
try:
    style.theme_use("clam")
except Exception:
    pass
style.configure("TCombobox",
                fieldbackground="#F7FAFD", background=CARD, foreground=TXT,
                bordercolor=CARD_BD, lightcolor=CARD_BD, darkcolor=CARD_BD,
                arrowcolor=SUB, padding=sp(2))
style.map("TCombobox",
          fieldbackground=[("readonly", "#F7FAFD")],
          foreground=[("readonly", TXT)],
          bordercolor=[("focus", PRIMARY)])
window.option_add("*TCombobox*Listbox.background", CARD)
window.option_add("*TCombobox*Listbox.foreground", TXT)
window.option_add("*TCombobox*Listbox.selectBackground", PRIMARY)
window.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")
window.option_add("*TCombobox*Listbox.font", (F_UI, FS(9)))


# ---- 6.4 通用控件工厂 ----


def make_card(y, h, accent=PRIMARY):
    """创建白色卡片：投影层 + 卡片本体 + 左侧强调条"""
    Frame(window, bg=SHADOW).place(x=sp(14), y=sp(y) + sp(2),
                                   width=sp(532), height=sp(h))
    card = Frame(window, bg=CARD, highlightbackground=CARD_BD, highlightthickness=1)
    card.place(x=sp(14), y=sp(y), width=sp(532), height=sp(h))
    Frame(card, bg=accent).place(x=0, y=0, width=sp(4), height=sp(h))
    return card


def card_title(parent, title, note):
    """卡片标题行：标题 + 右侧说明（说明固定右移，避免与标题重叠）"""
    Label(parent, text=title, font=(F_UI, FS(10), "bold"), bg=CARD, fg=TXT
          ).place(x=sp(16), y=sp(7))
    Label(parent, text=note, font=(F_UI, FS(7)), bg=CARD, fg=SUB
          ).place(x=sp(116), y=sp(10))


# V2.9.4：记录所有「两端分散对齐」标签组，窗口手动缩放时按新字号重算字距，
# 保证放大 / 缩小后各行字段名首尾仍然严格对齐（字距需跟随字号重新均分）。
SPREAD_GROUPS = []


def spread_label(parent, text, bx, by, bwidth, size=9, fg=None, bg=CARD):
    """字段名「两端分散对齐」：首字左缘固定在 bx、末字右缘固定在 bx+bwidth，
    字数少于槽宽时把缺口均分到字间距（Tk 无字距参数，故逐字排布实现），
    使同一卡片内各行字段名首尾严格对齐。"""
    fnt = tkfont.Font(family=F_UI, size=FS(size))
    chars = list(text)
    ws = [fnt.measure(c) for c in chars]
    x0, wid = sp(bx), sp(bwidth)
    gap = (wid - sum(ws)) / (len(chars) - 1) if len(chars) > 1 else 0
    pos = x0
    labels = []
    for c, wc in zip(chars, ws):
        lbl = Label(parent, text=c, font=(F_UI, FS(size)), bg=bg, fg=fg or TXT,
                    padx=0, bd=0)
        lbl.place(x=int(round(pos)), y=sp(by), anchor="w")
        labels.append(lbl)
        pos += wc + gap
    SPREAD_GROUPS.append({"text": text, "chars": chars, "x0": x0, "y": sp(by),
                          "wid": wid, "size": size, "labels": labels})
    return labels


def flat_btn(parent, text, cmd, x, y, w, h, bg=PRIMARY, hover=PRIMARY_D, font=None):
    """扁平按钮（Label 实现，无系统边框，尺寸完全可控）"""
    lbl = Label(parent, text=text, font=font or (F_UI, FS(9)), bg=bg, fg="#FFFFFF",
                cursor="hand2", bd=0)
    lbl.place(x=sp(x), y=sp(y), width=sp(w), height=sp(h))
    lbl.bind("<Button-1>", lambda e: cmd())
    lbl.bind("<Enter>", lambda e: lbl.configure(bg=hover))
    lbl.bind("<Leave>", lambda e: lbl.configure(bg=bg))
    return lbl


def out_box(parent, x, y, w, h, right=None):
    """结果输出框

    right 不为 None 时按右边缘（逻辑像素）定位宽度：宽度 = sp(right) - sp(x)。
    这样各卡片输出框右边缘在高 DPI 下也不受 sp() 逐项取整累积误差影响，
    可与同排「生 成」按钮保持完全一致的间距。
    """
    box = Text(parent, font=(F_MONO, FS(9)), bg="#F7FAFD", fg=TXT, bd=0,
               highlightthickness=1, highlightbackground=CARD_BD,
               highlightcolor=PRIMARY, wrap="none",
               padx=sp(6), pady=sp(4))
    w_px = sp(w) if right is None else (sp(right) - sp(x))
    box.place(x=sp(x), y=sp(y), width=w_px, height=sp(h))
    return box


def make_combo(parent, var, values, x, y, w, h=28, readonly=True):
    """统一样式的下拉框"""
    cb = ttk.Combobox(parent, textvariable=var, values=values,
                      state="readonly" if readonly else "normal",
                      font=(F_UI, FS(9)))
    cb.place(x=sp(x), y=sp(y), width=sp(w), height=sp(h))
    return cb


def _draw_hyphen_box(*_):
    """重绘勾选框：纯黑边框 + 选中时纯黑粗勾"""
    hyphen_box.delete("all")
    hyphen_box.create_rectangle(1, 1, CHK_SIDE - 1, CHK_SIDE - 1,
                               outline="#000000", width=CHK_LW, fill=CARD)
    if hyphen_var.get():
        hyphen_box.create_line(CHK_SIDE * 0.24, CHK_SIDE * 0.52,
                               CHK_SIDE * 0.44, CHK_SIDE * 0.72,
                               CHK_SIDE * 0.78, CHK_SIDE * 0.28,
                               fill="#000000", width=CHK_LW + 1,
                               capstyle="round", joinstyle="round")


def _toggle_hyphen(*_):
    """切换“带横线显示组织机构代码”复选框状态"""
    hyphen_var.set(not hyphen_var.get())


# ---- 6.5 外部链接 ----


def open_repo(_event=None):
    """用系统默认浏览器打开项目仓库地址"""
    try:
        if webbrowser.open(REPO_URL):
            return "break"
    except Exception:
        pass
    try:
        os.startfile(REPO_URL)      # Windows 兜底
    except Exception:
        pass
    return "break"


# =============================================================================
# 七、事件处理
# =============================================================================


# ---- 7.1 生成动作包装 ----


def _gen(box, func):
    """清空目标框并重新生成"""
    box.delete(1.0, END)
    func()


# ---- 7.2 企业类号码生成 ----


def printtext1():
    """生成统一社会信用代码并写入结果框（企业类地址码）"""
    EditText.insert(0.0, create_social_credit(biz_area()))


def printtext2():
    """生成组织机构代码并写入结果框，按复选框决定是否加横线"""
    code = create_organization().replace("-", "")
    EditText1.insert(0.0, (code[:8] + "-" + code[-1]) if hyphen_var.get() else code)


def printtext4():
    """生成营业执照注册号并写入结果框（企业类地址码）"""
    EditText3.insert(0.0, create_business_license(biz_area()))


# ---- 7.3 身份证号码生成 ----


def printtext3():
    """生成居民身份证号码并写入结果框，参数非法时给出提示"""
    num, err = create_id_number(current_area(), get_birthday(), sex_var.get())
    if err:
        messagebox.showwarning("生成失败", err)
        return
    EditText2.insert(0.0, num)


# ---- 7.4 手机号与银行卡号生成 ----


def printtext5():
    """生成手机号码并写入结果框，参数非法时给出提示"""
    prov = phone_prov_var.get()
    city = phone_city_var.get()
    isp = phone_isp_var.get()
    num, err = create_phone("" if prov == RANDOM_TEXT else prov,
                            "" if city == RANDOM_TEXT else city,
                            "" if isp == RANDOM_TEXT else isp)
    if err:
        messagebox.showwarning("生成失败", err)
        return
    EditText4.insert(0.0, num)


def printtext6():
    """银行卡：先解析手输的银行（模糊匹配），无匹配按随机处理并给出可见提示"""
    bank, tip = resolve_bank(bank_var.get())
    if bank is not None:
        bank_hint_var.set(tip or ("已匹配：%s" % bank["name"]))
        bank_hint.configure(fg=SUCCESS)
    elif tip:
        bank_hint_var.set(tip)
        bank_hint.configure(fg=DANGER)
    else:
        bank_hint_var.set(BANK_HINT_DEFAULT)
        bank_hint.configure(fg=SUB)
    ctype = card_type_var.get()
    num, err = create_bank_card(bank["code"] if bank else "",
                                "" if ctype == RANDOM_TEXT else CARD_TYPE_CODE.get(ctype, ""))
    if err:
        messagebox.showwarning("生成失败", err)
        return
    EditText5.insert(0.0, num)


# ---- 7.5 结果框清空 ----


def deleteValue1():
    """清空统一社会信用代码结果框"""
    EditText.delete(1.0, END)


def deleteValue2():
    """清空组织机构代码结果框"""
    EditText1.delete(1.0, END)


def deleteValue3():
    """清空身份证号码结果框"""
    EditText2.delete(1.0, END)


def deleteValue4():
    """清空营业执照注册号结果框"""
    EditText3.delete(1.0, END)


def deleteValue5():
    """清空手机号码结果框"""
    EditText4.delete(1.0, END)


def deleteValue6():
    """清空银行卡号结果框"""
    EditText5.delete(1.0, END)


# ---- 7.6 地区三级联动 ----


def _area_of(prov, city, dist):
    """把三级下拉的名称转换为 2 / 4 / 6 位代码，未选（随机）返回空串"""
    pcode = ccode = dcode = ""
    for pc, pn, cs in PROVINCES:
        if pn == prov:
            pcode = pc
            for c in cs:
                if c["name"] == city:
                    ccode = c["code"]
                    for d in (c.get("children") or []):
                        if d["name"] == dist:
                            dcode = d["code"]
                    break
            break
    return pcode, ccode, dcode


def current_area():
    """身份证地址码"""
    return build_area6(*_area_of(prov_var.get(), city_var.get(), dist_var.get()))


def biz_area():
    """企业类号码地址码"""
    return build_area6(*_area_of(bprov_var.get(), bcity_var.get(), bdist_var.get()))


def refresh_area(*_):
    """地区选择变化后更新身份证卡片内的地址码提示"""
    try:
        _pc, _cc, _dc = _area_of(prov_var.get(), city_var.get(), dist_var.get())
        code = _dc or _cc or _pc
        id_hint_var.set(("地址码 %s · 年/月/日可手输" % code) if code else ID_HINT_DEFAULT)
    except Exception:
        id_hint_var.set(ID_HINT_DEFAULT)


def on_prov_change(*_):
    """身份证卡片：省份变化后重建市级下拉并刷新地址码"""
    prov = prov_var.get()
    cities = []
    for pc, pn, cs in PROVINCES:
        if pn == prov:
            cities = [c["name"] for c in cs]
            break
    city_box["values"] = [RANDOM_TEXT] + cities
    city_var.set(RANDOM_TEXT)
    dist_box["values"] = [RANDOM_TEXT]
    dist_var.set(RANDOM_TEXT)
    refresh_area()


def on_city_change(*_):
    """身份证卡片：城市变化后重建区县下拉并刷新地址码"""
    prov, city = prov_var.get(), city_var.get()
    dists = []
    for pc, pn, cs in PROVINCES:
        if pn == prov:
            for c in cs:
                if c["name"] == city:
                    dists = [d["name"] for d in (c.get("children") or [])]
                    break
            break
    dist_box["values"] = [RANDOM_TEXT] + dists
    dist_var.set(RANDOM_TEXT)
    refresh_area()


def on_dist_change(*_):
    """身份证卡片：区县变化后刷新地址码提示"""
    refresh_area()


def on_bprov_change(*_):
    """企业类卡片：省份变化后重建市级下拉并刷新地址码"""
    prov = bprov_var.get()
    cities = []
    for pc, pn, cs in PROVINCES:
        if pn == prov:
            cities = [c["name"] for c in cs]
            break
    bcity_box["values"] = [RANDOM_TEXT] + cities
    bcity_var.set(RANDOM_TEXT)
    bdist_box["values"] = [RANDOM_TEXT]
    bdist_var.set(RANDOM_TEXT)


def on_bcity_change(*_):
    """企业类卡片：城市变化后重建区县下拉并刷新地址码"""
    prov, city = bprov_var.get(), bcity_var.get()
    dists = []
    for pc, pn, cs in PROVINCES:
        if pn == prov:
            for c in cs:
                if c["name"] == city:
                    dists = [d["name"] for d in (c.get("children") or [])]
                    break
            break
    bdist_box["values"] = [RANDOM_TEXT] + dists
    bdist_var.set(RANDOM_TEXT)


def on_phone_prov_change(*_):
    """手机号卡片：省份变化后重建城市下拉"""
    prov = phone_prov_var.get()
    cities = list((PHONE_DATA.get(prov) or {}).keys()) if prov != RANDOM_TEXT else []
    phone_city_box["values"] = [RANDOM_TEXT] + cities
    phone_city_var.set(RANDOM_TEXT)
    isp_box["values"] = [RANDOM_TEXT] + PHONE_ISPS
    phone_isp_var.set(RANDOM_TEXT)


def on_phone_city_change(*_):
    """手机号卡片：城市变化后刷新号段归属地提示"""
    prov, city = phone_prov_var.get(), phone_city_var.get()
    isps = list(PHONE_ISPS)
    if prov != RANDOM_TEXT and city != RANDOM_TEXT:
        m = (PHONE_DATA.get(prov) or {}).get(city) or {}
        sub = [i for i in PHONE_ISPS if i in m]
        if sub:
            isps = sub
    isp_box["values"] = [RANDOM_TEXT] + isps
    if phone_isp_var.get() not in ([RANDOM_TEXT] + isps):
        phone_isp_var.set(RANDOM_TEXT)


# ---- 7.7 出生日期输入与规范化 ----


def _norm_year(raw):
    """年份规范化：支持 4 位年与 2 位年；非法返回 None，空返回空串"""
    t = (raw or "").strip()
    if not t or t == RANDOM_TEXT:
        return ""
    if not t.isdigit():
        return None
    if len(t) == 2:
        y = (1900 if int(t) > 40 else 2000) + int(t)
    elif len(t) == 4:
        y = int(t)
    else:
        return None
    return y if YEAR_MIN <= y <= YEAR_MAX else None


def on_date_change(*_):
    """年 / 月变化后刷新“日”的可选范围"""
    try:
        y = int(year_var.get())
    except Exception:
        y = 2000
    try:
        m = int(month_var.get())
    except Exception:
        m = 1
    if m < 1 or m > 12:
        m = 1
    nmax = days_in_month(y, m)
    day_box["values"] = [RANDOM_TEXT] + ["%02d" % d for d in range(1, nmax + 1)]
    d = day_var.get()
    if d.isdigit() and int(d) > nmax:
        day_var.set(RANDOM_TEXT)


def commit_year(*_):
    """年份输入规范化：支持整串日期（19900101 / 1990-1-1 / 1990年1月1日）自动拆分"""
    raw = (year_var.get() or "").strip()
    if raw and raw != RANDOM_TEXT:
        whole = normalize_birth(raw)
        if whole and len(whole) == 8:
            year_var.set(whole[:4])
            month_var.set(whole[4:6])
            day_var.set(whole[6:8])
            on_date_change()
            refresh_area()
            return
    y = _norm_year(raw)
    if y is None:
        messagebox.showwarning("出生日期", "年份需在 %d 至 %d 之间，已恢复为随机。"
                               % (YEAR_MIN, YEAR_MAX))
        year_var.set(RANDOM_TEXT)
    elif y == "":
        year_var.set(RANDOM_TEXT)
    else:
        year_var.set(str(y))
    on_date_change()
    refresh_area()


def commit_month(*_):
    """月份输入规范化"""
    raw = (month_var.get() or "").strip()
    if not raw or raw == RANDOM_TEXT:
        month_var.set(RANDOM_TEXT)
        on_date_change()
        return
    if raw.isdigit() and 1 <= int(raw) <= 12:
        month_var.set("%02d" % int(raw))
    else:
        messagebox.showwarning("出生日期", "月份需在 1 至 12 之间，已恢复为随机。")
        month_var.set(RANDOM_TEXT)
    on_date_change()


def commit_day(*_):
    """日期输入规范化（按年月校验天数）"""
    raw = (day_var.get() or "").strip()
    if not raw or raw == RANDOM_TEXT:
        day_var.set(RANDOM_TEXT)
        return
    try:
        y = int(year_var.get())
    except Exception:
        y = 2000
    try:
        m = int(month_var.get())
    except Exception:
        m = 1
    if m < 1 or m > 12:
        m = 1
    nmax = days_in_month(y, m)
    if raw.isdigit() and 1 <= int(raw) <= nmax:
        day_var.set("%02d" % int(raw))
    else:
        messagebox.showwarning("出生日期", "该月日期需在 1 至 %d 之间，已恢复为随机。" % nmax)
        day_var.set(RANDOM_TEXT)


def get_birthday():
    """读取年 / 月 / 日控件，返回 8 位 YYYYMMDD；未完整填写返回空串（随机）"""
    y = (year_var.get() or "").strip()
    m = (month_var.get() or "").strip()
    d = (day_var.get() or "").strip()
    # 仅当「年」框内是整串日期（19900101 / 1990-1-1 / 900101 等）时才整体解析；
    # 纯 4 位年份必须与月 / 日下拉框组合，否则选 1990 会被当成 1990-01-01
    if y and y != RANDOM_TEXT and not (y.isdigit() and len(y) == 4):
        whole = normalize_birth(y)
        if whole:
            return whole
    yi = _norm_year(y)
    if not yi:
        return ""
    # 月 / 日为「随机」时，在「年」范围内随机取月、在当月天数内随机取日（不再固定为 1 月 1 日）
    mi = int(m) if (m and m != RANDOM_TEXT and m.isdigit()) else 0
    if not (1 <= mi <= 12):
        mi = random.randint(1, 12)
    nmax = days_in_month(yi, mi)
    di = int(d) if (d and d != RANDOM_TEXT and d.isdigit()) else 0
    if not (1 <= di <= nmax):
        di = random.randint(1, nmax)
    return "%04d%02d%02d" % (yi, mi, di)


# ---- 7.8 银行模糊搜索 ----


def bank_keys(bank):
    """某银行的拼音检索键（全拼与首字母），无映射时仅按中文与代码匹配"""
    keys = []
    name = bank.get("name", "")
    if name in BANK_PY_KEYS:
        keys.extend(BANK_PY_KEYS[name])
    for cat, cat_keys in BANK_CAT_KEYS:
        if cat in name:
            for k in cat_keys:
                if k not in keys:
                    keys.append(k)
    return keys


def bank_match(bank, query):
    """检索词是否命中银行：中文名 / 银行代码 / 拼音全拼与首字母"""
    if not query:
        return True
    name = bank.get("name", "").lower()
    code = str(bank.get("code", "")).lower()
    if query in name or query in code:
        return True
    for k in bank_keys(bank):
        k = k.lower()
        if k.startswith(query) or query in k:
            return True
    return False


def bank_names(query=""):
    """候选银行名称（去重保序），首项固定为「随机」"""
    q = (query or "").strip().lower().replace(" ", "")
    if not q or q in ("随机", "不限"):
        names = [b["name"] for b in BANKS]
    else:
        names = [b["name"] for b in BANKS if bank_match(b, q)]
    seen, out = set(), []
    for n in names:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return [RANDOM_TEXT] + out


def resolve_bank(text):
    """
    解析用户输入：
      完全匹配名称或银行代码 -> 直接命中；否则按模糊匹配取最接近的一家；
      无匹配 -> (None, 提示)，生成时按「随机 / 不限」处理。
    返回 (银行 dict 或 None, 提示文本)
    """
    t = (text or "").strip()
    if not t or t in (RANDOM_TEXT, "不限"):
        return None, ""
    low = t.lower().replace(" ", "")
    for b in BANKS:
        if b.get("name") == t or str(b.get("code", "")).lower() == low:
            return b, ""
    hits, seen = [], set()
    for b in BANKS:
        if bank_match(b, low) and b["name"] not in seen:
            seen.add(b["name"])
            hits.append(b)
    if not hits:
        return None, "未匹配到「%s」，将按随机银行生成" % t
    if len(hits) == 1:
        return hits[0], "已匹配：%s" % hits[0]["name"]
    prefix = [b for b in hits if b["name"].lower().startswith(low)]
    pick = (prefix or sorted(hits, key=lambda x: len(x["name"])))[0]
    return pick, "「%s」命中 %d 家，已取：%s" % (t, len(hits), pick["name"])


def bank_hint_update(text=None):
    """银行输入变化时实时给出匹配结果或无匹配提示"""
    if text is None:
        text = bank_var.get()
    bank, tip = resolve_bank(text)
    if bank is not None:
        bank_hint_var.set(tip or ("已匹配：%s" % bank["name"]))
        bank_hint.configure(fg=SUCCESS)
    elif tip:
        bank_hint_var.set(tip)
        bank_hint.configure(fg=DANGER)
    else:
        bank_hint_var.set(BANK_HINT_DEFAULT)
        bank_hint.configure(fg=SUB)


class BankSearch:
    """可手输的银行模糊搜索控件：输入即过滤 + 下拉候选浮层"""

    ROW_H = 23
    MAX_ROWS = 8

    def __init__(self, parent, x, y, w, h, var):
        self.var = var
        self.pop = None
        self.listbox = None
        self.frame = Frame(parent, bg="#F7FAFD",
                           highlightbackground=CARD_BD, highlightthickness=1)
        self.frame.place(x=sp(x), y=sp(y), width=sp(w), height=sp(h))
        self.entry = Entry(self.frame, textvariable=var, bd=0, relief="flat",
                           bg="#F7FAFD", fg=TXT, insertbackground=TXT,
                           font=(F_UI, FS(9)))
        self.entry.place(x=sp(8), y=sp(4), width=sp(w) - sp(46), height=sp(h) - sp(9))
        self.arrow = Label(self.frame, text="▾", bg="#F7FAFD", fg=SUB,
                           font=(F_UI, FS(9)), cursor="hand2")
        self.arrow.place(x=sp(w) - sp(34), y=sp(2), width=sp(30), height=sp(h) - sp(4))
        self.entry.bind("<KeyRelease>", self._on_key)
        self.entry.bind("<Button-1>", lambda e: self._on_click())
        self.entry.bind("<Down>", self._on_down)
        self.entry.bind("<Return>", self._on_return)
        self.entry.bind("<Escape>", lambda e: self.hide())
        self.entry.bind("<FocusOut>", lambda e: window.after(200, self._auto_hide))
        self.arrow.bind("<Button-1>", lambda e: self._on_arrow())

    def _ensure_popup(self):
        if self.pop is not None:
            return
        self.pop = Toplevel(window)
        self.pop.overrideredirect(True)
        self.pop.configure(bg=CARD_BD)
        try:
            self.pop.attributes("-topmost", True)
        except Exception:
            pass
        self.listbox = Listbox(self.pop, bd=0, highlightthickness=0,
                               bg=CARD, fg=TXT, font=(F_UI, FS(9)),
                               activestyle="none", selectbackground=PRIMARY,
                               selectforeground="#FFFFFF")
        self.listbox.pack(fill="both", expand=True, padx=1, pady=1)
        self.listbox.bind("<ButtonRelease-1>", self._on_pick)
        self.listbox.bind("<Return>", self._on_pick)
        self.listbox.bind("<Escape>",
                          lambda e: (self.hide(), self.entry.focus_set()))

    def show(self):
        items = bank_names(self.var.get())
        if len(items) <= 1:
            self.hide()
            return
        self._ensure_popup()
        self.listbox.delete(0, END)
        for it in items[:120]:
            self.listbox.insert(END, it)
        rows = min(len(items), self.MAX_ROWS)
        px = self.frame.winfo_rootx()
        py = self.frame.winfo_rooty() + self.frame.winfo_height()
        self.pop.geometry("%dx%d+%d+%d" % (self.frame.winfo_width(),
                                           sp(self.ROW_H) * rows + 2, px, py))
        self.pop.deiconify()
        self.pop.lift()

    def hide(self):
        if self.pop is not None:
            try:
                self.pop.withdraw()
            except Exception:
                pass

    def _auto_hide(self):
        try:
            focus = window.focus_get()
        except Exception:
            focus = None
        if focus is not None and focus is self.listbox:
            return
        self.hide()

    def _on_click(self):
        if self.var.get() == RANDOM_TEXT:
            self.entry.select_range(0, END)
        self.entry.focus_set()
        self.show()

    def _on_key(self, event=None):
        if event is not None and event.keysym in ("Up", "Down", "Return", "Escape",
                                                  "Tab", "Shift_L", "Shift_R",
                                                  "Control_L", "Control_R",
                                                  "Left", "Right", "Home", "End"):
            return None
        self.show()
        bank_hint_update()
        return None

    def _on_down(self, event=None):
        self.show()
        if self.listbox is not None and self.listbox.size() > 0:
            self.listbox.focus_set()
            self.listbox.selection_clear(0, END)
            self.listbox.selection_set(0)
            self.listbox.activate(0)
        return "break"

    def _on_return(self, event=None):
        items = bank_names(self.var.get())
        if len(items) > 1:
            self.var.set(items[1])
        self.hide()
        bank_hint_update()
        self.entry.icursor(END)
        return "break"

    def _on_pick(self, event=None):
        if self.listbox is not None:
            sel = self.listbox.curselection()
            if sel:
                self.var.set(self.listbox.get(sel[0]))
        self.hide()
        bank_hint_update()
        self.entry.focus_set()
        self.entry.icursor(END)

    def _on_arrow(self, event=None):
        if self.pop is not None and self.pop.winfo_viewable():
            self.hide()
        else:
            self.entry.focus_set()
            self.show()


# ---- 7.9 全局重置 ----


def reset_all():
    """重置：清空全部结果并恢复所有选择为随机"""
    for box in (EditText, EditText1, EditText2, EditText3, EditText4, EditText5):
        box.delete(1.0, END)
    year_var.set(RANDOM_TEXT)
    month_var.set(RANDOM_TEXT)
    day_var.set(RANDOM_TEXT)
    sex_var.set(RANDOM_TEXT)
    prov_var.set(RANDOM_TEXT)
    on_prov_change()
    bprov_var.set(RANDOM_TEXT)
    on_bprov_change()
    phone_prov_var.set(RANDOM_TEXT)
    on_phone_prov_change()
    bank_var.set(RANDOM_TEXT)
    card_type_var.set(RANDOM_TEXT)
    bank_hint_var.set(BANK_HINT_DEFAULT)
    bank_hint.configure(fg=SUB)
    refresh_area()


# ---- 7.10 底部合规声明滚动 ----


def tip_scroll():
    """底部合规声明滚动动画，鼠标悬停时暂停"""
    if not tip_paused[0]:
        try:
            tip_canvas.move(tip_item, -1, 0)
            bbox = tip_canvas.bbox(tip_item)
            if bbox and bbox[2] < 0:
                # V2.9.4：回到右边缘时取当前画布宽度与当前文字中线，
                # 窗口手动缩放后仍从可视区右侧重新滚入，不跑到窗口外
                tip_canvas.coords(tip_item, tip_canvas.winfo_width(), TIP_CY[0])
        except Exception:
            pass
    window.after(30, tip_scroll)


# =============================================================================
# 八、数据状态与功能窗口
# =============================================================================


# ---- 8.1 内置数据与本地更新文件状态 ----


def _file_mdate(name):
    """数据文件修改日期（取自运行时目录或内置资源）"""
    try:
        p = data_path(name)
        return time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(p)))
    except Exception:
        return "—"


def _read_json_file(path):
    """读取指定路径的 JSON 文件，失败返回 None"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def bundled_path(name):
    """内置数据文件路径（打包内置资源 / 源码目录），不含运行时更新文件"""
    return resource_path(name)


def bundled_meta(name):
    """内置数据文件自带的 meta（第三方数据含 updated 字段）"""
    raw = _read_json_file(bundled_path(name))
    if isinstance(raw, dict) and isinstance(raw.get("meta"), dict):
        return raw["meta"]
    return {}


def bundled_date(name):
    """内置数据版本日期：行政区划取民政部版本号，其余取数据文件 meta.updated"""
    if name == "pca-code.json":
        return DISTRICT_VERSION
    return str(bundled_meta(name).get("updated") or "—")


def runtime_file(name):
    """运行时（联网更新后）的数据文件路径，未更新过则为空串"""
    try:
        p = os.path.join(user_data_dir(), name)
    except Exception:
        return ""
    return p if os.path.exists(p) else ""


def current_date(name):
    """当前生效数据的版本日期：已联网更新取更新文件，否则与内置相同"""
    p = runtime_file(name)
    if not p:
        return bundled_date(name)
    raw = _read_json_file(p)
    meta = raw.get("meta") if isinstance(raw, dict) and isinstance(raw.get("meta"), dict) else {}
    return str(meta.get("updated") or bundled_date(name))


def _payload_equal(name, pa, pb):
    """比对两份数据文件的数据体（忽略 meta 字段与排版差异）"""
    a, b = _read_json_file(pa), _read_json_file(pb)
    if a is None or b is None:
        return False
    if name == "pca-code.json":
        try:
            return normalize_districts(a) == normalize_districts(b)
        except Exception:
            return False
    key = "banks" if isinstance(a, dict) and "banks" in a else "data"
    try:
        return a.get(key) == b.get(key)
    except Exception:
        return False


def data_status(name):
    """内置数据与本地更新数据的关系：内置（未更新）/ 一致 / 已更新"""
    p = runtime_file(name)
    if not p:
        return "内置"
    return "一致" if _payload_equal(name, bundled_path(name), p) else "已更新"


def bins_total_all():
    """当前生效的银行卡 BIN 条数"""
    return sum(len(b.get("bins") or []) for b in BANKS)


def seg_total_all():
    """当前生效的手机号段条数"""
    total = 0
    for prov in (PHONE_DATA or {}).values():
        for city in (prov or {}).values():
            for segs in (city or {}).values():
                total += len(segs or [])
    return total


def offline_baseline_note():
    """内置离线数据的一致性说明（数据窗口与关于窗口共用）"""
    dates = tuple(current_date(n) for n in DATA_FILES)
    changed = [n for n in DATA_FILES if data_status(n) == "已更新"]
    if changed:
        return ("当前生效：本机联网更新的数据（区划 %s、银行 %s、号段 %s），"
                "与内置版本存在差异，按本机更新数据生效。" % dates)
    return ("当前生效：内置数据（区划 %s、银行 %s、号段 %s）；"
            "与联网更新版本比对：一致，无需更新即可使用。" % dates)


def baseline_status_text():
    """整体一致性状态（关于窗口用）"""
    sts = [data_status(n) for n in DATA_FILES]
    if "已更新" in sts:
        return "本机联网更新数据与内置版本存在差异，当前按更新数据生效。"
    return "内置数据与本机联网更新后的版本已比对一致（地区 31 省 / 342 市 / %d 个区县、"\
           "银行 %d 家 / %d 个 BIN、号段 %d 个）。" % (
               len(ALL_DISTRICT_CODES), len(BANKS), bins_total_all(), seg_total_all())


# ---- 8.2 数据来源窗口 ----


def data_manager():
    """数据来源窗口：展示来源性质、记录数、内置数据版本日期与离线可用性"""
    win = Toplevel(window)
    win.title("数据来源与内置离线数据")
    win.configure(bg=BG)
    win.resizable(False, False)
    win.transient(window)
    apply_icon(win)
    W, H = sp(620), sp(404)
    win.geometry("%dx%d+%d+%d" % (W, H,
                                  window.winfo_rootx() + sp(24),
                                  window.winfo_rooty() + sp(70)))

    Label(win, text="数据来源与内置离线数据", font=(F_UI, FS(12), "bold"),
          bg=BG, fg=TXT).place(x=sp(16), y=sp(12))
    Label(win, text="行政区划取国家民政部官网（官方来源）；手机号段与银行卡 BIN 为第三方开源库"
                    "（非官方来源），仅供参考。",
          font=(F_UI, FS(8)), bg=BG, fg=SUB, justify="left"
          ).place(x=sp(16), y=sp(38))

    frame = Frame(win, bg=CARD, highlightbackground=CARD_BD, highlightthickness=1)
    frame.place(x=sp(16), y=sp(64), width=sp(588), height=sp(146))

    cols = ((14, "数据类别"), (92, "来源名称"), (266, "性质"), (318, "记录数"), (502, "内置版本日期"))
    for cx, ct in cols:
        Label(frame, text=ct, font=(F_UI, FS(8), "bold"), bg=CARD, fg=SUB
              ).place(x=sp(cx), y=sp(8))
    Frame(frame, bg=CARD_BD).place(x=sp(8), y=sp(27), width=sp(572), height=1)

    row_labels = []

    def add_row(idx, cat, src, official, cnt, bdate):
        y = 34 + idx * 32
        cells = []
        cells.append(Label(frame, text=cat, font=(F_UI, FS(9), "bold"),
                           bg=CARD, fg=TXT, anchor="w"))
        cells[-1].place(x=sp(14), y=sp(y), width=sp(74))
        cells.append(Label(frame, text=src, font=(F_UI, FS(8)),
                           bg=CARD, fg=TXT, anchor="w"))
        cells[-1].place(x=sp(92), y=sp(y + 2), width=sp(170))
        cells.append(Label(frame, text=("官方" if official else "非官方"),
                           font=(F_UI, FS(8), "bold"), bg=CARD,
                           fg=(SUCCESS if official else "#B9770E"), anchor="w"))
        cells[-1].place(x=sp(266), y=sp(y + 2), width=sp(46))
        cells.append(Label(frame, text=cnt, font=(F_UI, FS(8)),
                           bg=CARD, fg=SUB, anchor="w"))
        cells[-1].place(x=sp(318), y=sp(y + 2), width=sp(180))
        cells.append(Label(frame, text=bdate, font=(F_UI, FS(8)),
                           bg=CARD, fg=SUB, anchor="w"))
        cells[-1].place(x=sp(502), y=sp(y + 2), width=sp(78))
        row_labels.append(cells)

    def rebuild_rows():
        for cells in row_labels:
            for c in cells:
                c.destroy()
        del row_labels[:]
        add_row(0, "行政区划", "中华人民共和国民政部官网", True,
                "%d 省 / %d 市 / %d 区县" % (len(PROVINCES),
                                             sum(len(cs) for _c, _n, cs in PROVINCES),
                                             len(ALL_DISTRICT_CODES)),
                bundled_date("pca-code.json"))
        add_row(1, "银行卡 BIN", "GitHub · conf2t/bcbc", False,
                "%d 家 / %d 个 BIN" % (len(BANKS), bins_total_all()),
                bundled_date("banks.json"))
        add_row(2, "手机号段", "GitHub · ALI1416/phone2region", False,
                "%d 个号段" % seg_total_all(), bundled_date("phonearea.json"))

    rebuild_rows()

    info = Frame(win, bg=CARD, highlightbackground=CARD_BD, highlightthickness=1)
    info.place(x=sp(16), y=sp(218), width=sp(588), height=sp(84))
    Label(info, text="内置离线数据", font=(F_UI, FS(9), "bold"),
          bg=CARD, fg=TXT).place(x=sp(12), y=sp(6))
    Label(info, text=OFFLINE_NOTE, font=(F_UI, FS(8)), bg=CARD, fg=SUB,
          justify="left", anchor="w", wraplength=sp(560)
          ).place(x=sp(12), y=sp(26), width=sp(560), height=sp(18))
    base_lbl = Label(info, text=offline_baseline_note(), font=(F_UI, FS(8)),
                     bg=CARD, fg=SUCCESS, justify="left", anchor="w",
                     wraplength=sp(560))
    base_lbl.place(x=sp(12), y=sp(46), width=sp(560), height=sp(32))

    st_var = StringVar(value="更新结果写入程序目录下的临时数据目录，退出程序时自动清理，不改动程序本体。")
    st = Label(win, textvariable=st_var, font=(F_UI, FS(8)), bg=BG, fg=SUB,
               justify="left", anchor="w", wraplength=sp(586))
    st.place(x=sp(18), y=sp(308), width=sp(586), height=sp(40))

    upd_btn = flat_btn(win, "立即更新", None, 16, 356, 118, 34)
    flat_btn(win, "打开数据目录",
             lambda: os.startfile(user_data_dir()) if os.path.isdir(user_data_dir()) else None,
             142, 356, 126, 34, bg=HDR_BTN, hover=HDR_BTN_H)
    flat_btn(win, "关 闭", win.destroy, 500, 356, 96, 34, bg="#8A9AAB", hover="#768697")

    def do_update_click():
        try:
            upd_btn.unbind("<Button-1>")
            upd_btn.configure(bg="#B9C6D6")
        except Exception:
            pass
        st.configure(fg=PRIMARY)
        st_var.set("正在连接数据源，请稍候…")

        def notify(msg):
            def apply_msg():
                st_var.set(msg)
            try:
                win.after(0, apply_msg)
            except Exception:
                pass

        def worker():
            try:
                done, failed = do_update(notify)
            except Exception as e:
                done, failed = [], ["更新异常：%s" % e]

            def finish():
                if done:
                    try:
                        apply_data_reload()
                    except Exception:
                        pass
                    rebuild_rows()
                    try:
                        base_lbl.configure(text=offline_baseline_note(),
                                           fg=("#B9770E" if "存在差异" in offline_baseline_note()
                                               else SUCCESS))
                    except Exception:
                        pass
                parts = []
                if done:
                    parts.append("已更新：" + "、".join(done))
                if failed:
                    parts.append("失败：" + "；".join(failed))
                st_var.set("  ".join(parts) if parts else "没有可更新的数据")
                st.configure(fg=(DANGER if failed else SUCCESS))
                try:
                    upd_btn.configure(bg=PRIMARY)
                    upd_btn.bind("<Button-1>", lambda e: do_update_click())
                except Exception:
                    pass

            try:
                win.after(0, finish)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    upd_btn.bind("<Button-1>", lambda e: do_update_click())
    return win


def apply_data_reload():
    """数据更新完成后刷新内存数据与全部下拉候选"""
    try:
        reload_regions()
        reload_banks()
        reload_phone()
    except Exception:
        return
    prov_values = [RANDOM_TEXT] + [name for _, name, _ in PROVINCES]
    prov_box["values"] = prov_values
    bprov_box["values"] = prov_values
    phone_prov_box["values"] = [RANDOM_TEXT] + list(PHONE_DATA.keys())
    bank_var.set(RANDOM_TEXT)
    bank_hint_var.set(BANK_HINT_DEFAULT)
    bank_hint.configure(fg=SUB)
    prov_var.set(RANDOM_TEXT)
    on_prov_change()
    bprov_var.set(RANDOM_TEXT)
    on_bprov_change()
    phone_prov_var.set(RANDOM_TEXT)
    on_phone_prov_change()
    refresh_area()


# ---- 8.3 关于窗口 ----


def about_text():
    """关于窗口正文：记录数与内置版本日期按当前内置数据动态生成"""
    prov_n = len(PROVINCES)
    city_n = sum(len(cs) for _c, _n, cs in PROVINCES)
    dist_n = len(ALL_DISTRICT_CODES)
    bank_n, bin_n, seg_n = len(BANKS), bins_total_all(), seg_total_all()
    bd, pd = bundled_date("banks.json"), bundled_date("phonearea.json")
    return f"""证件号生成器 V2.9.5

【用途】
生成统一社会信用代码、营业执照注册号、组织机构代码、居民身份证号、手机号、
银行卡号这六类“格式合法”的随机号码，用于软件测试、系统联调、数据脱敏演示。
所有号码均为随机虚构，不代表任何真实主体或真实账户。

【内置离线数据】
三类数据（行政区划 / 银行卡 BIN / 手机号段）随程序内置，断网可用；联网更新为
可选增强，不联网也能生成全部六类号码。本版内置基线：
   · 行政区划：民政部官网（官方），{prov_n} 省 / {city_n} 市 / {dist_n} 个区县，
     内置版本 {DISTRICT_VERSION}；
   · 银行卡 BIN：第三方（非官方），{bank_n} 家银行 / {bin_n} 个 BIN，内置版本 {bd}；
   · 手机号段：第三方（非官方），{seg_n} 个号段，内置版本 {pd}。
内置数据与本机联网更新后的版本已比对一致（省市区三级结构、银行 BIN、号段逐项相
同），无需联网更新即可完整使用；未联网的电脑可把程序连同三份内置数据一起拷走
直接运行。

【V2.9.5 更新】
1. 版本号同步为 2.9.5，界面标题、标题栏、关于窗口与本说明一并更新；
2. 修复手动缩小窗口无反应：最小尺寸原先锁在已按 DPI 放大后的基准客户区上，现改
   为基准客户区的 72%，可正常拖动边缘 / 角点缩小；
3. 修复高分屏下界面底部看不到：初始窗口高度原先只扣了任务栏、未扣标题栏与边框，
   200% 缩放下窗口底边会越出工作区被任务栏压住，现按工作区可用高度计算缩放系数
   并按底边约束落位，底部项目仓库链接与合规声明始终完整可见；
4. 修复缩小窗口后文字发虚、被裁切：字号缩放原先把磅值当成像素值，缩放后字号会远
   小于应有大小，现保留字号单位语义等比缩放，并设下限 6 磅 / 9 像素。

【V2.9.4 更新】
1. 版本号同步为 2.9.4，界面标题、标题栏、关于窗口与本说明一并更新；
2. 支持手动拖动调整窗口大小：取消固定尺寸锁定，最小尺寸锁定为 560 × 896；
3. 窗口缩放时全部卡片、控件按比例重排，横向与纵向分别按窗口宽高比缩放，非等比
   拉伸下也不越界、不重叠；
4. 字号随窗口等比放大（系数上限 2 倍），分散对齐标签按新字号重新测量字宽并重算
   字间距，首字左缘与末字右缘恒与基准一致；
5. 底部声明滚动区随画布宽高缩放，文字始终从右侧滚入并保持垂直居中。

【V2.9.3 更新】
1. 版本号同步为 2.9.3，界面标题、标题栏、关于窗口与本说明一并更新；本版合并
   V2.9.2 的全部改动；
2. 手机号卡改为「输入在上、输出在下」：省 / 市 一行，运营商独立一行，手机号码
   输出框在下，与生成按钮同高对齐；
3. 银行卡卡改为「输入在上、输出在下」：行名、卡类型、银行卡号各占一行，行名与
   卡类型输入框统一左缘 sp(80)、右缘 sp(324)，左右边缘逐像素对齐；
4. 银行卡「行名」由自定义模糊搜索控件改为与「卡类型」同款下拉框（同一 make_combo、
   同一高度 sp(28)、同一左右边界），候选为「随机」+ 全部银行名，选中后自动刷新
   匹配提示，两者边框风格与下拉箭头完全一致；
5. 手机号卡与银行卡卡增高，卡片区底边 sp(732) → sp(842)，窗口总高 786 → 896，
   底部项目仓库链接、分隔线与合规声明滚动区同步下移且互不重叠。

【V2.9.2 更新】
1. 版本号同步为 2.9.2，界面标题、标题栏、关于窗口与本说明一并更新；
2. 「首尾分散对齐」推广到全部卡片字段名：企业类号码的「统一社会信用代码 / 营业执照
   注册号 / 组织机构代码」共用标签有效宽度 sp(88)（首字左缘 sp(16)、末字右缘
   sp(104)），「手机号码」「银行卡号」与身份证卡四个字段共用 sp(52)（右缘 sp(68)），
   字符间距按字数自动均分；
3. 企业类号码的「地区」行与身份证卡地区行改为同一列网格：控件列左缘 sp(80) /
   sp(216) / sp(356)、列宽统一 sp(108)，省 / 市 / 区 单位字紧跟各自输入框右侧；
4. 手机号卡「省 / 市 / 运营商」行同步到该列网格（运营商框右缘 sp(456)、单位字右缘
   sp(493) 收在卡片内边之内），"运营商"三字不再挤压下拉框；
5. 六张卡片的字段名标签列、输入框列（左缘 sp(116)、右缘 sp(388)）、生成按钮列
   （sp(398)、120×32）在全部卡片间保持一致，跨卡片横向对齐。

【V2.9.1 更新】
1. 版本号改为三段式（2.9.1），界面标题、标题栏、关于窗口与本说明同步更新；
2. 身份证卡片由「地区 / 出生日期」两行扩展为「地区 / 出生日期 / 性别」三行，性别
   独立成行，其输入框与首列输入框同宽同坐标（左缘 sp(80)、宽 sp(108)）；
3. 「身份证号码 / 地区 / 出生日期 / 性别」四个标签改为首尾分散对齐：标签有效宽度
   统一 sp(52)，首字左缘固定在 sp(16)、末字右缘固定在 sp(68)，字符间距按字数自动
   均分（「地区」两字适度拉开，「出生日期」四字自动收紧），不靠空格硬凑；
4. 三行控件统一为三列网格：列左缘 sp(80) / sp(216) / sp(356)，列宽统一 sp(108)，
   首列输入框左缘、末列输入框右缘逐行对齐；省 / 市 / 区、年 / 月 / 日 单位字紧跟
   各自输入框右侧并逐列对齐；
5. 身份证卡片高度 172 → 212，手机号 / 银行卡卡片、底部仓库链接、分隔线与合规声明
   滚动区随之下移，窗口总高 746 → 786，底部元素互不重叠。

【V2.9 更新】
1. 版本号、界面文案与本说明同步更新为 V2.9；
2. 顶部标题栏蓝框高度由 96 收紧至 80（宽度保持满宽），标题、版本号、副标题与右上
   “数据更新 / 关于 / 重置”三个按钮在新高度内上下垂直居中且互不重叠；卡片区整体
   上移 16px，窗口总高由 762 缩减至 746，底部仓库链接与合规声明滚动区同步上移；
3. 底部合规声明滚动区文字改为红色（#C0392B），滚动与省略号逻辑保持不变。

【V2.8 更新】
1. 界面按系统 DPI 缩放（100% / 125% / 150% / 200%），修复标题栏副标题、卡片
   标题、各类标签、下拉框与按钮的遮挡、截断与溢出；
2. 银行卡“银行”字段改为可手输的模糊搜索：支持中文名、银行代码（如 ICBC）、
   拼音首字母（如 gsyh）实时过滤，保留“随机”项；无匹配时按“随机 / 不限”
   处理，并在卡片内给出可见提示；
3. 运行时数据目录改为程序所在目录的 temp 子目录，正常退出时自动删除整个
   temp；异常退出的残留由下次启动清理；程序目录不可写时退化到系统用户临时
   目录下的 ZhengJianHaoGenerator；
4. 行政区划数据改由国家民政部官网下载解析（官方来源）；手机号段与银行卡
   BIN 保留第三方开源库，界面与更新结果均标注“非官方来源”，并显示各数据源
   名称与更新时间；
5. 数据窗口与关于窗口新增“内置离线数据”展示：数据类别、来源性质、记录数、
   内置版本日期，并标注“随程序内置，断网可用；联网更新为可选增强”；
6. 版本号、界面文案与本说明同步更新为 V2.8，合规声明完整保留；
7. 主界面底部（水平居中，位于合规声明滚动区上方）及关于窗口新增“项目仓库”链接
   （完整地址 + 下划线 + 手型光标），点击调用系统默认浏览器打开 {REPO_URL} 。

【项目仓库】
{REPO_URL}
开源地址见上方链接，问题反馈与版本更新请以仓库页面为准。

【数据来源】
一、行政区划（官方来源）
   中华人民共和国民政部官网
   https://www.mca.gov.cn/mzsj/xzqh/2023/202301xzqh.html
   页面为两列表格（6 位区划代码 + 单位名称），程序按码长 2 / 4 / 6 构建
   省 - 市 - 县三级结构，仅保留可作为身份证地址码的合法 6 位区县码；
   东莞、中山等不设区的地级市沿用“市本级”规则。

二、银行卡 BIN（第三方，非官方来源）
   GitHub 开源库 conf2t/bcbc

三、手机号段（第三方，非官方来源）
   GitHub 开源库 ALI1416/phone2region

【使用说明】
1. 三类数据已随程序内置，离线即可用；顶部“数据更新”是可选的联网增强，用于
   刷新数据新鲜度，更新结果显示各类数据的来源性质、来源名称与版本日期；更新
   结果写入运行时临时目录，下载完成后立即生效，退出程序自动清理；
2. 银行卡“银行”框可直接输入：输入即过滤候选，回车选中首个匹配项，点击下拉
   箭头或候选行也可选择；“随机”表示不限银行；
3. 出生日期支持直接输入 19900101、1990-1-1、1990年1月1日等整串格式，留空
   则随机；只填年份时按该年 1 月 1 日处理；
4. 地区下拉支持省 / 市 / 区三级联动，选到区县时地址码精确到 6 位。

【合规声明】
本程序仅用于合法的软件测试、系统联调与教学演示。严禁将生成结果用于伪造证件、
冒用他人身份、绕过实名认证、注册虚假账号、骗取补贴或任何其他违法用途。生成
号码与任何真实个人、企业、账户无关，由此产生的一切法律责任由使用者自行承担。
如用于对外发布的测试数据，请自行替换或标注为“虚构数据”。

【版本历史】
V1.0.0  原作者版本：统一社会信用代码 / 组织机构代码
V2.0    新增营业执照注册号，支持地区选择
V2.3    界面重排，统一配色与卡片式布局
V2.4    新增居民身份证号码（GB 11643-1999）
V2.5    出生日期支持手输与日历选择，地区码按真实行政区划联动
V2.6    新增数据联网更新（行政区划 / 银行 / 手机号段）
V2.7    新增手机号码与银行卡号生成
V2.8    高 DPI 界面自适应；银行字段模糊搜索；运行时临时数据目录；行政区划
        改由国家民政部官网下载解析，第三方数据明确标注非官方来源；内置离线
        数据可见化（记录数 / 内置版本日期 / 断网可用说明）
V2.9    版本号升级 V2.9；顶部蓝框高度 96 → 80（标题 / 版本号 / 副标题与三个按钮
        垂直居中、互不重叠），卡片区与窗口高度同步上移 16px（762 → 746）；底部合规
        声明滚动文字改为红色，滚动与省略号逻辑不变
V2.9.1  版本号改三段式 2.9.1；身份证卡片改为「地区 / 出生日期 / 性别」三行，性别
        独立成行；四个字段标签首尾分散对齐（有效宽 sp(52)，字符间距自动均分）；
        三行控件统一三列网格（左缘 sp(80) / sp(216) / sp(356)，列宽 sp(108)），
        首列左缘与末列右缘逐行对齐；身份证卡片 172 → 212，窗口 746 → 786
V2.9.2  分散对齐推广到全部卡片：企业类号码三个字段名有效宽 sp(88)、右缘 sp(104)；
        「手机号码」「银行卡号」有效宽 sp(52)、右缘 sp(68)；企业卡与手机号卡的地区行
        改用与身份证卡同一三列网格（sp(80) / sp(216) / sp(356)，列宽 sp(108)），
        六卡字段名标签列、输入框列（116 / 388）、按钮列（398）横向一致
V2.9.4  支持手动拖动调整窗口大小：取消固定尺寸锁定，最小尺寸 560 × 896；全部控件
        按窗口宽高分别等比重排，非等比拉伸不越界不重叠；字号随窗口缩放（上限 2 倍），
        分散对齐标签按新字号重算字距；底部声明滚动区随画布缩放
V2.9.3  手机号卡与银行卡卡改「输入在上、输出在下」：运营商独立成行、行名 / 卡类型 /
        卡号各占一行；银行卡「行名」改为与「卡类型」同款下拉框（随机 + 全部银行名，
        选中后刷新匹配提示），两者左右边缘与高度逐像素对齐；卡片区底边 732 → 842，
        窗口 786 → 896
V2.9.5  修复收缩：最小客户区由基准（DPI 放大后）改为基准 × 72%，可正常拖小；初始
        高度按工作区可用高度扣标题栏 / 边框计算并按底边约束落位，高分屏底部不再被
        任务栏压住；字号缩放保留磅值 / 像素单位语义，缩小后不再发虚或被裁切
"""


def about1():
    """关于 / 使用说明窗口"""
    win = Toplevel(window)
    win.title("关于 / 使用说明")
    win.configure(bg=BG)
    win.resizable(False, False)
    win.transient(window)
    apply_icon(win)
    W = sp(640)

    Label(win, text="关于 / 使用说明", font=(F_UI, FS(12), "bold"),
          bg=BG, fg=TXT).place(x=sp(16), y=sp(12))

    holder = Frame(win, bg=CARD, highlightbackground=CARD_BD, highlightthickness=1)
    box = Text(holder, font=(F_UI, FS(9)), bg=CARD, fg=TXT, bd=0,
               highlightthickness=0, wrap="word", padx=sp(12), pady=sp(8))
    bar = ttk.Scrollbar(holder, orient="vertical", command=box.yview)
    box.configure(yscrollcommand=bar.set)
    box.insert("1.0", about_text())
    box.configure(state="disabled")
    bar.pack(side="right", fill="y")
    box.pack(side="left", fill="both", expand=True)
    holder.place(x=sp(16), y=sp(44), width=W - sp(32), height=sp(430))

    H = sp(44) + sp(430) + sp(56)
    win.geometry("%dx%d+%d+%d" % (W, H,
                                  window.winfo_rootx() + sp(24),
                                  window.winfo_rooty() + sp(40)))
    flat_btn(win, "关 闭", win.destroy, 16, 44 + 430 + 12, 96, 32)

    # 项目仓库链接：完整地址 + 下划线 + 手型光标，点击用系统默认浏览器打开
    repo_win_lbl = Label(win, text="项目仓库：" + REPO_URL,
                         font=(F_UI, FS(8), "underline"), bg=BG, fg=LINK,
                         anchor="w", bd=0, cursor="hand2")
    repo_win_lbl.place(x=sp(124), y=sp(494))
    repo_win_lbl.bind("<Button-1>", open_repo)
    repo_win_lbl.bind("<Enter>", lambda e: repo_win_lbl.configure(fg=LINK_H))
    repo_win_lbl.bind("<Leave>", lambda e: repo_win_lbl.configure(fg=LINK))


# =============================================================================
# 九、界面构建（主窗口布局与事件绑定）
# =============================================================================


# ---- 9.1 顶部标题栏 ----
hdr = Frame(window, bg=PRIMARY)
# 蓝框高度 sp(80)（V2.9 由 sp(96) 收紧，宽度仍为满宽 WW）；
# 内部左侧标题 / 版本号 / 副标题与右上三按钮整组上下垂直居中，互不重叠。
hdr.place(x=0, y=0, width=WW, height=sp(80))
Label(hdr, text="证件号生成器", font=(F_UI, FS(15), "bold"),
      bg=PRIMARY, fg="#FFFFFF").place(x=sp(20), y=sp(12))
Label(hdr, text="V2.9.5", font=(F_UI, FS(9), "bold"),
      bg=PRIMARY, fg="#9FC3F0").place(x=sp(150), y=sp(25))
Label(hdr, text="信用代码 · 营业执照 · 身份证 · 手机号 · 银行卡",
      font=(F_UI, FS(8)), bg=PRIMARY, fg="#C9DDF7").place(x=sp(22), y=sp(49))

# ---- 9.2 企业类号码卡片（地区 + 三类号码） ----
cardBiz = make_card(84, 200)
card_title(cardBiz, "企业类号码", "三类号码共用下方地区")

hyphen_var = BooleanVar(value=True)
# 「机构代码带横线」：勾选框本体加大、边框加粗、纯黑；文字保持加粗纯黑。
# 原生 Checkbutton 的指示器尺寸由字体高度决定且边框固定 1px，各档 DPI 下偏小偏细，
# 因此改用自绘 Canvas 作为勾选框本体：边长 sp(17)、边框 / 勾线 min 2px 纯黑。
CHK_SIDE = max(sp(17), 17)            # 勾选框边长（不小于 17px，保证“加大”）
CHK_LW = max(2, sp(2))                # 边框与勾线粗细（不小于 2px，保证“加粗”）

hyphen_grp = Frame(cardBiz, bg=CARD)
hyphen_grp.place(relx=1.0, x=-sp(16), y=sp(2), anchor="ne")
hyphen_box = Canvas(hyphen_grp, width=CHK_SIDE, height=CHK_SIDE, bg=CARD,
                    bd=0, highlightthickness=0, cursor="hand2")


hyphen_box.pack(side="left")
# 文字保持加粗纯黑，点击文字同样切换勾选，扩大可点区域
hyphen_chk = Label(hyphen_grp, text="机构代码带横线",
                   font=(F_UI, FS(8), "bold"), bg=CARD, fg="#000000",
                   bd=0, padx=0, pady=0, cursor="hand2", anchor="w")
hyphen_chk.pack(side="left", padx=(sp(4), 0))
hyphen_box.bind("<Button-1>", _toggle_hyphen)
hyphen_chk.bind("<Button-1>", _toggle_hyphen)
hyphen_var.trace_add("write", _draw_hyphen_box)
_draw_hyphen_box()

bprov_var = StringVar(value=RANDOM_TEXT)
bcity_var = StringVar(value=RANDOM_TEXT)
bdist_var = StringVar(value=RANDOM_TEXT)

# V2.9.2：企业卡地区行与身份证卡地区行采用同一列网格——标签列 x=sp(16)、
# 控件列 x=sp(80)/sp(216)/sp(356)、列宽统一 sp(108)，单位字紧跟各自框右侧
spread_label(cardBiz, "地区", 16, 47, 52, size=9)
bprov_box = make_combo(cardBiz, bprov_var,
                       [RANDOM_TEXT] + [name for _, name, _ in PROVINCES], 80, 32, 108)
Label(cardBiz, text="省", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(192), y=sp(47), anchor="w")
bcity_box = make_combo(cardBiz, bcity_var, [RANDOM_TEXT], 216, 32, 108)
Label(cardBiz, text="市", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(328), y=sp(47), anchor="w")
bdist_box = make_combo(cardBiz, bdist_var, [RANDOM_TEXT], 356, 32, 108)
Label(cardBiz, text="区", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(468), y=sp(47), anchor="w")

Frame(cardBiz, bg=CARD_BD).place(x=sp(16), y=sp(70), width=sp(500), height=1)

# 三个长字段名进标签列并「首尾分散对齐」：首字左缘 sp(16)、末字右缘 sp(104)，
# 缺口均分到字间距；输入框列 / 按钮列沿用三列网格（左缘 sp(116)、右缘 sp(388)、按钮 sp(398)）
spread_label(cardBiz, "统一社会信用代码", 16, 96, 88, size=8)
EditText = out_box(cardBiz, 116, 80, 272, 32, right=388)

spread_label(cardBiz, "营业执照注册号", 16, 136, 88, size=8)
EditText3 = out_box(cardBiz, 116, 120, 272, 32, right=388)

spread_label(cardBiz, "组织机构代码", 16, 176, 88, size=8)
EditText1 = out_box(cardBiz, 116, 160, 272, 32, right=388)


# ---- 9.3 身份证号码卡片（地区 + 出生日期 + 性别 → 号码输出） ----
card3 = make_card(290, 212)
# 卡片小标题只作分区标识，不占用三列网格；字段名统一进标签列
card_title(card3, "身份证", "18 位 · GB 11643-1999，含校验位")
# V2.9.2：本卡统一为「输入在上、输出在下」—— 地区 / 出生日期 / 性别三行输入在上，
# 身份证号码结果行置于末行（y=sp(152)），与其余卡片保持同一字段顺序。
# 三列网格：标签列 x=sp(16)、输入框列 x=sp(116) 右边缘 sp(388)、按钮列 x=sp(398) 宽 sp(120)
prov_var = StringVar(value=RANDOM_TEXT)
city_var = StringVar(value=RANDOM_TEXT)
dist_var = StringVar(value=RANDOM_TEXT)
# V2.9.1：身份证区改为「地区 / 出生日期 / 性别」三行，三行共用同一列网格：
# 标签列 x=sp(16)；控件列 x=sp(74)/sp(210)/sp(350)，列宽统一 sp(108)，
# 单位字（省 / 市 / 区、年 / 月 / 日）紧跟各自输入框右侧、末列单位字右缘收在 sp(482)。
# 三行首列输入框左缘（sp(74)）、各列框坐标与末列输入框右缘（sp(458)）逐行对齐，
# 形成「标签列 + 三列控件」的分散对齐版式；性别独立成行，输入框与首列严格同宽同坐标。
spread_label(card3, "地区", 16, 46, 52, size=9)
prov_box = make_combo(card3, prov_var,
                      [RANDOM_TEXT] + [name for _, name, _ in PROVINCES], 80, 32, 108)
Label(card3, text="省", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(192), y=sp(46), anchor="w")
city_box = make_combo(card3, city_var, [RANDOM_TEXT], 216, 32, 108)
Label(card3, text="市", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(328), y=sp(46), anchor="w")
dist_box = make_combo(card3, dist_var, [RANDOM_TEXT], 356, 32, 108)
Label(card3, text="区", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(468), y=sp(46), anchor="w")

# 出生日期行：标签与控件列完全沿用地区行的列坐标（74 / 210 / 350，宽 sp(108)），
# 年 / 月 / 日 单位字与地区行的省 / 市 / 区 逐列对齐；三个框均保留手输与整串日期拆分能力
spread_label(card3, "出生日期", 16, 82, 52, size=9)
year_var = StringVar(value=RANDOM_TEXT)
month_var = StringVar(value=RANDOM_TEXT)
day_var = StringVar(value=RANDOM_TEXT)
year_box = make_combo(card3, year_var,
                      [RANDOM_TEXT] + [str(y) for y in range(YEAR_MAX, YEAR_MIN - 1, -1)],
                      80, 68, 108, readonly=False)
Label(card3, text="年", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(192), y=sp(82), anchor="w")
month_box = make_combo(card3, month_var,
                       [RANDOM_TEXT] + ["%02d" % m for m in range(1, 13)],
                       216, 68, 108, readonly=False)
Label(card3, text="月", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(328), y=sp(82), anchor="w")
day_box = make_combo(card3, day_var,
                     [RANDOM_TEXT] + ["%02d" % d for d in range(1, 32)],
                     356, 68, 108, readonly=False)
Label(card3, text="日", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(468), y=sp(82), anchor="w")

# 性别行：单独一行，标签进标签列、输入框占首列（x=sp(80)、宽 sp(108)），
# 与地区 / 出生日期两行首列输入框左缘、右缘逐像素对齐
spread_label(card3, "性别", 16, 118, 52, size=9)
sex_var = StringVar(value=RANDOM_TEXT)
sex_box = make_combo(card3, sex_var, [RANDOM_TEXT, "男", "女"], 80, 104, 108)

# 输出行置于末行：分隔线 → 字段名 → 结果框（右侧同一列挂「生 成」按钮）
Frame(card3, bg=CARD_BD).place(x=sp(16), y=sp(140), width=sp(500), height=1)
spread_label(card3, "身份证号码", 16, 168, 52, size=8)
EditText2 = out_box(card3, 116, 152, 272, 32, right=388)

id_hint_var = StringVar(value=ID_HINT_DEFAULT)
id_hint = Label(card3, textvariable=id_hint_var, font=(F_UI, FS(7)), bg=CARD, fg=SUB)
id_hint.place(x=sp(16), y=sp(190))


# ---- 9.4 手机号码卡片 ----
# V2.9.2：地区名与身份证卡同网格（标签列 sp(16)、三列控件 sp(80) / sp(216) / sp(356)），
# 运营商独立成行；「地区 / 运营商 / 手机号码」字段名首尾分散对齐（有效宽 sp(52)，
# 首字左缘 sp(16)、末字右缘 sp(68)，字符间距按字数自动均分）。
cardPhone = make_card(508, 160)
card_title(cardPhone, "手机号", "11 位 · 归属地随地区 / 运营商")
spread_label(cardPhone, "地区", 16, 46, 52, size=9)
phone_prov_var = StringVar(value=RANDOM_TEXT)
phone_prov_box = make_combo(cardPhone, phone_prov_var,
                            [RANDOM_TEXT] + list(PHONE_DATA.keys()), 80, 32, 108)
Label(cardPhone, text="省", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(192), y=sp(46), anchor="w")
phone_city_var = StringVar(value=RANDOM_TEXT)
phone_city_box = make_combo(cardPhone, phone_city_var, [RANDOM_TEXT], 216, 32, 108)
Label(cardPhone, text="市", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(328), y=sp(46), anchor="w")
# 运营商行：下拉框占首列（sp(80)、宽 sp(108)），与地区行首列同坐标
spread_label(cardPhone, "运营商", 16, 82, 52, size=9)
phone_isp_var = StringVar(value=RANDOM_TEXT)
isp_box = make_combo(cardPhone, phone_isp_var,
                     [RANDOM_TEXT] + PHONE_ISPS, 80, 68, 108)
spread_label(cardPhone, "手机号码", 16, 118, 52, size=9)
EditText4 = out_box(cardPhone, 116, 104, 272, 32, right=388)


# ---- 9.5 银行卡号卡片 ----
# V2.9.2：行名 / 卡类型 / 银行卡号 各占一行，字段名首尾分散对齐（有效宽 sp(52)）；
# 行名框与卡类型框同起止（sp(80) ~ sp(324)、宽 sp(244)），两行输入框左右边缘逐像素对齐。
cardBank = make_card(674, 168)
card_title(cardBank, "银行卡", "BIN 前缀 + Luhn 校验，随机虚构")
spread_label(cardBank, "行名", 16, 46, 52, size=9)
bank_var = StringVar(value=RANDOM_TEXT)
bank_hint_var = StringVar(value=BANK_HINT_DEFAULT)
# 行名与卡类型使用同一款下拉框（同 make_combo、同高 sp(28)、同起止 sp(80) ~ sp(324)），
# 下拉候选为「随机」+ 全部银行名；选中后即时刷新下方匹配提示
bank_box = make_combo(cardBank, bank_var, bank_names(), 80, 32, 244)
bank_box.bind("<<ComboboxSelected>>", lambda e: bank_hint_update())
spread_label(cardBank, "卡类型", 16, 82, 52, size=9)
card_type_var = StringVar(value=RANDOM_TEXT)
type_box = make_combo(cardBank, card_type_var,
                      [RANDOM_TEXT, "借记卡", "信用卡", "准贷记卡", "预付费卡"],
                      80, 68, 244)
spread_label(cardBank, "银行卡号", 16, 118, 52, size=9)
EditText5 = out_box(cardBank, 116, 104, 272, 32, right=388)
bank_hint = Label(cardBank, textvariable=bank_hint_var, font=(F_UI, FS(7)),
                  bg=CARD, fg=SUB, anchor="w", justify="left")
bank_hint.place(x=sp(16), y=sp(144), width=sp(500))


# ---- 9.6 各卡片生成按钮 ----
# 六个「生 成」按钮统一规格：x=sp(398)、宽 sp(120)、高 sp(32)，右边缘固定在 sp(518)，
# 距卡片右内边缘 sp(14)（卡片宽 sp(532)）；y 与同行输出框完全一致，天然垂直居中。
flat_btn(cardBiz, "生 成", lambda: _gen(EditText, printtext1), 398, 80, 120, 32)
flat_btn(cardBiz, "生 成", lambda: _gen(EditText3, printtext4), 398, 120, 120, 32)
flat_btn(cardBiz, "生 成", lambda: _gen(EditText1, printtext2), 398, 160, 120, 32)
flat_btn(card3, "生 成", lambda: _gen(EditText2, printtext3), 398, 152, 120, 32)
flat_btn(cardPhone, "生 成", lambda: _gen(EditText4, printtext5), 398, 104, 120, 32)
flat_btn(cardBank, "生 成", lambda: _gen(EditText5, printtext6), 398, 104, 120, 32)


# ---- 9.7 标题栏按钮 ----
# 蓝框高度 sp(80)，蓝框垂直中线 y = sp(40)；按钮高 sp(28)，故按钮 y = sp(40 - 14) = sp(26)，
# 三个按钮因此在蓝框内上下垂直居中（靠右排布，与左侧标题 / 副标题互不重叠）
flat_btn(hdr, "数据更新", data_manager, 344, 26, 78, 28,
         bg=HDR_BTN, hover=HDR_BTN_H, font=(F_UI, FS(8)))
flat_btn(hdr, "关 于", about1, 428, 26, 56, 28,
         bg=HDR_BTN, hover=HDR_BTN_H, font=(F_UI, FS(8)))
flat_btn(hdr, "重 置", reset_all, 490, 26, 56, 28,
         bg=HDR_BTN, hover=HDR_BTN_H, font=(F_UI, FS(8)))


# ---- 9.8 下拉联动事件绑定 ----
# 下拉联动事件
prov_box.bind("<<ComboboxSelected>>", on_prov_change)
city_box.bind("<<ComboboxSelected>>", on_city_change)
dist_box.bind("<<ComboboxSelected>>", on_dist_change)
bprov_box.bind("<<ComboboxSelected>>", on_bprov_change)
bcity_box.bind("<<ComboboxSelected>>", on_bcity_change)
phone_prov_box.bind("<<ComboboxSelected>>", on_phone_prov_change)
phone_city_box.bind("<<ComboboxSelected>>", on_phone_city_change)


# ---- 9.9 出生日期事件绑定 ----
# 出生日期：失焦与回车时统一规范化
for _wb in (year_box, month_box, day_box):
    _wb.bind("<FocusOut>", lambda e: (commit_year(), commit_month(), commit_day()))
    _wb.bind("<Return>", lambda e: (commit_year(), commit_month(), commit_day()))
# 下拉选值后立即刷新「日」的可选范围（年 / 月决定当月天数）
year_box.bind("<<ComboboxSelected>>", on_date_change)
month_box.bind("<<ComboboxSelected>>", on_date_change)


# ---- 9.10 底部项目仓库链接（水平居中，位于合规声明滚动区上方） ----
# 卡片区底边 sp(842) -> 链接 y=sp(844)（标签高约 sp(18)）-> 分隔线 sp(862)
# -> 滚动区 y=sp(866) 高 sp(24)，窗口高按 sp(896) 收口，最紧凑且互不重叠。
# 完整地址 + 下划线 + 手型光标，relx=0.5 + anchor="n" 保证窗口内水平居中。
repo_lbl = Label(window, text="项目仓库：" + REPO_URL,
                 font=(F_UI, FS(8), "underline"), bg=BG, fg=LINK,
                 bd=0, cursor="hand2", anchor="n")
repo_lbl.place(relx=0.5, y=sp(844), anchor="n")
repo_lbl.bind("<Button-1>", open_repo)
repo_lbl.bind("<Enter>", lambda e: repo_lbl.configure(fg=LINK_H))
repo_lbl.bind("<Leave>", lambda e: repo_lbl.configure(fg=LINK))


# ---- 9.11 底部合规声明滚动区 ----
Frame(window, bg=CARD_BD).place(x=sp(16), y=sp(862), width=sp(528), height=1)
tip_canvas = Canvas(window, bg=BG, highlightthickness=0, bd=0)
tip_canvas.place(x=0, y=sp(866), width=WW, height=sp(24))
# 滚动文字的垂直中线（随窗口高度缩放，见 9.12）
TIP_CY = [sp(12)]
# V2.9：滚动声明文字改为红色（DANGER #C0392B），滚动 / 省略号逻辑不变
tip_item = tip_canvas.create_text(WW, sp(12), text=TIP_TEXT, anchor="w",
                                  font=(F_UI, FS(8)), fill=DANGER)
tip_paused = [False]


tip_canvas.bind("<Enter>", lambda e: tip_paused.__setitem__(0, True))
tip_canvas.bind("<Leave>", lambda e: tip_paused.__setitem__(0, False))


# ---- 9.12 窗口手动调整大小（可拉伸 + 全界面按比例重排） ----
# V2.9.4：窗口由固定尺寸改为可手动拖动 / 最大化。全部控件仍以基准客户区
# WW×WH 作为布局基准（sp() 算出的像素坐标），窗口尺寸变化时按
# kx = 现宽 / 基准宽、ky = 现高 / 基准高 重新落位；
# 字号按 kf = min(kx, ky) 缩放（可缩小到基准的 62%、放大上限 2 倍）；
# 「两端分散对齐」的字段名按新字号重新测量并重新均分字距，放大后依旧首尾对齐。
# V2.9.5：修复两处问题——① 最小尺寸原先锁在已按 DPI 放大后的基准客户区上，
# 拖动缩小会被弹回，现改为基准 × MIN_SCALE；② 字号原先只放大不缩小
# （K_FONT_MIN = 1.0），缩小窗口时文字会溢出控件，现允许同步缩小。
# 下限取 72%：再小时微软雅黑小字号会发虚、标签文字被控件宽度裁掉。
BASE_W, BASE_H = WW, WH
K_FONT_MIN, K_FONT_MAX = 0.72, 2.0
MIN_SCALE = 0.72                                  # 窗口最小客户区 = 基准 × 72%
LAST_SIZE = [WW, WH]
LAST_KF = [1.0]
LAYOUT_SNAP = []
_RESIZE_JOB = [None]


def _place_num(v):
    """place_info 取数值；未设置返回 None"""
    try:
        s = str(v).strip()
        return None if s == "" else float(s)
    except Exception:
        return None


def _widgets(root):
    """递归遍历全部子控件"""
    for c in root.winfo_children():
        yield c
        for sub in _widgets(c):
            yield sub


def _font_parts(widget):
    """读取控件当前字体：family / size / weight / slant / underline / overstrike"""
    try:
        f = tkfont.Font(font=widget.cget("font"))
        return (f.actual("family"), f.actual("size"), f.actual("weight"),
                f.actual("slant"), f.actual("underline"), f.actual("overstrike"))
    except Exception:
        return None


def _font_tuple(parts, kf):
    """按缩放系数生成新字体元组；保留原字号的单位语义（正=磅值，负=像素值）"""
    fam, size, weight, slant, under, over = parts
    if not size:
        return None
    if size > 0:
        # 正数字号是磅值，等比缩放后仍用磅值，否则会被当成像素而急剧变小
        nsize = max(6, int(round(size * kf)))
    else:
        nsize = -max(9, int(round(abs(size) * kf)))
    spec = [fam, nsize]
    if weight == "bold":
        spec.append("bold")
    if slant == "italic":
        spec.append("italic")
    if under:
        spec.append("underline")
    if over:
        spec.append("overstrike")
    return tuple(spec)


def snapshot_layout():
    """记录全部控件的基准几何与基准字体，作为缩放重排的还原基准"""
    snap = []
    for w in _widgets(window):
        info = w.place_info()
        rec = {"w": w, "geom": None, "font": _font_parts(w)}
        if info:
            rec["geom"] = {
                "x": _place_num(info.get("x")), "y": _place_num(info.get("y")),
                "width": _place_num(info.get("width")),
                "height": _place_num(info.get("height")),
                "relx": info.get("relx"), "rely": info.get("rely"),
                "relwidth": info.get("relwidth"),
                "relheight": info.get("relheight"),
                "anchor": info.get("anchor"),
            }
        snap.append(rec)
    return snap


def _spread_relayout(kx, ky, kf):
    """分散对齐字段名：按新字号重新测量字宽并重新均分字间距"""
    for grp in SPREAD_GROUPS:
        chars = grp["chars"]
        px = max(9, int(round(abs(FS(grp["size"])) * kf)))
        fnt = tkfont.Font(family=F_UI, size=-px)
        ws = [fnt.measure(c) for c in chars]
        wid = grp["wid"] * kx
        gap = (wid - sum(ws)) / (len(chars) - 1) if len(chars) > 1 else 0
        pos = grp["x0"] * kx
        y = int(round(grp["y"] * ky))
        for lbl, wc in zip(grp["labels"], ws):
            try:
                lbl.configure(font=(F_UI, -px))
                lbl.place_configure(x=int(round(pos)), y=y)
            except Exception:
                pass
            pos += wc + gap


def relayout(width, height):
    """按当前客户区尺寸重排全部控件（基准 WW×WH -> width×height）"""
    if width <= 1 or height <= 1:
        return
    kx = width / float(BASE_W)
    ky = height / float(BASE_H)
    kf = max(K_FONT_MIN, min(K_FONT_MAX, min(kx, ky)))
    # 缩小时字号同样需要重设（V2.9.5）；仅在 kf 明显变化时才批量改字体，避免拖动卡顿
    do_font = abs(kf - LAST_KF[0]) > 0.005
    if do_font:
        LAST_KF[0] = kf
    for rec in LAYOUT_SNAP:
        g = rec["geom"]
        if g:
            kw = {}
            if g["x"] is not None:
                kw["x"] = int(round(g["x"] * kx))
            if g["y"] is not None:
                kw["y"] = int(round(g["y"] * ky))
            if g["width"] is not None:
                kw["width"] = max(1, int(round(g["width"] * kx)))
            if g["height"] is not None:
                kw["height"] = max(1, int(round(g["height"] * ky)))
            if kw:
                try:
                    rec["w"].place_configure(**kw)
                except Exception:
                    pass
        if do_font and rec["font"] is not None:
            spec = _font_tuple(rec["font"], kf)
            if spec:
                try:
                    rec["w"].configure(font=spec)
                except Exception:
                    pass
    _spread_relayout(kx, ky, kf)
    # 底部声明滚动文字随画布高度重新垂直居中
    TIP_CY[0] = int(round(sp(12) * ky))
    try:
        tip_canvas.coords(tip_item, tip_canvas.winfo_width(), TIP_CY[0])
    except Exception:
        pass
    LAST_SIZE[0], LAST_SIZE[1] = width, height


def _apply_resize(w, h):
    """防抖后真正执行重排"""
    _RESIZE_JOB[0] = None
    if (w, h) == (LAST_SIZE[0], LAST_SIZE[1]):
        return
    try:
        relayout(w, h)
    except Exception:
        pass


def _on_resize(event):
    """主窗口尺寸变化（拖动边框 / 双击标题栏 / 最大化 / 还原）"""
    if event.widget is not window:
        return
    if (event.width, event.height) == (LAST_SIZE[0], LAST_SIZE[1]):
        return
    # 拖动过程会连续触发 Configure，合并成一次重排，避免逐像素重排造成迟滞
    if _RESIZE_JOB[0] is not None:
        try:
            window.after_cancel(_RESIZE_JOB[0])
        except Exception:
            pass
    _RESIZE_JOB[0] = window.after(40, lambda: _apply_resize(event.width, event.height))


window.update_idletasks()
# 最小尺寸 = 基准客户区 × MIN_SCALE：允许拖动缩小，又保证卡片内文字不挤压（V2.9.5）
window.minsize(max(320, int(round(BASE_W * MIN_SCALE))),
               max(480, int(round(BASE_H * MIN_SCALE))))
window.resizable(True, True)
LAST_SIZE[0], LAST_SIZE[1] = window.winfo_width(), window.winfo_height()
LAYOUT_SNAP = snapshot_layout()
window.bind("<Configure>", _on_resize)


# =============================================================================
# 十、程序入口
# =============================================================================


# ---- 10.1 退出清理、首屏刷新与事件循环 ----
# 退出时清理运行时临时目录（正常退出路径）
window.protocol("WM_DELETE_WINDOW", lambda: (cleanup_runtime_dir(), window.destroy()))

refresh_area()
on_prov_change()
on_bprov_change()
on_phone_prov_change()
tip_scroll()
window.mainloop()
