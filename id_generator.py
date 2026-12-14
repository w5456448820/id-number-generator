# -*- coding: utf-8 -*-
"""
证件号生成器 V3.2.5（ZhengJianHaoGenerator）
基于原作者 V1.0.0 扩展的单文件 Tkinter 桌面工具，可离线生成六类随机虚构号码：
统一社会信用代码、营业执照注册号、组织机构代码、居民身份证号码、手机号码、银行卡号。

文件结构（按功能分区，自上而下）：
    一、常量与配置          算法权重、数据源地址、内存数据、配色与界面文案
    二、程序与数据路径      资源定位、程序目录、用户保存文件夹与更新数据目录
    三、数据加载            四类离线数据的读取、规整与启动加载
    四、号码生成算法        六类号码的生成与校验（GB 11714 / GB 11643 / ISO 7064 / Luhn）
    五、联网数据更新        民政部区划解析、银行卡 BIN、手机号段与民族代码表加工、更新主流程
    六、界面基础            DPI 感知、缩放与配色、通用控件工厂、外链打开
    七、事件处理            生成、清空、地区与日期联动、银行模糊搜索、重置
    八、数据状态窗口        内置数据版本、数据来源窗口、关于窗口
    九、界面构建            主窗口各卡片的控件创建与事件绑定（模块级脚本）
    十、程序入口            首屏联动刷新、进入事件循环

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
字号随窗口缩放，标签分散对齐字距随字号重算；V3.1.6 版本号收敛到唯一常量
APP_VERSION（界面 / 构建 / 说明统一）、界面基准宽度 560 → 660、证件照分区与身份证
卡上半区共用性别与出生日期控件（仅用于测试，禁止伪造证件）；V3.1.10 底部声明的
浮动全文改为跟随鼠标指针定位，指针移动时浮层连续平移、贴边只做收敛；
V3.1.11 数据来源加「官方优先」口径与来源链接列，民族代码纳入数据更新；
V3.1.12 修复身份证卡跨列遮挡与提示归位；V3.2.0 生成结果保存位置改由用户指定
（首次保存时选择目录、之后可随时更改，未指定时提示先设置保存位置）；V3.2.1 取消
程序目录 temp 运行时目录——启动不再创建任何临时文件夹、不写可写性探测文件，只读
随程序内置数据与用户保存文件夹内已更新的数据，并清理全项目死代码、失效常量与未
用导入；V3.2.2 仓库许可文件去重（上游 idcardgenerator 与本项目同为 GPL-3.0，
删除重复的 LICENSE.upstream-idcardgenerator 副本，许可全文统一以 LICENSE 为准），
功能与界面不变；V3.2.3 新增软件自动联网更新（启动后台查询 GitHub Releases 最新
正式版，发现更高版本提示并可在程序内下载、SHA256 + 字节数双重校验后替换重启）与
「检查更新」入口；V3.2.4 新增「问题反馈」入口（主界面底部与关于窗口，一键打开
GitHub Issue 新建页并预填软件版本 / 操作系统 / Python 版本），并修复关于窗口
「项目仓库」链接被底部按钮行遮挡的问题（链接改为按钮行下方独占一行）。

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
import threading
import io
import zlib
import struct
import zipfile
import hashlib
import urllib.request
import urllib.error
import socket
import webbrowser
import subprocess

# 合并自 airob0t/idcardgenerator（GPL-3.0）：身份证照片生成
# 保留真实异常：过去一律吞掉后只给一条笼统的依赖提示，会把
# 「打包漏收 idphoto」「模块文件缺失」等完全不同的原因误导成缺 pillow。
try:
    import idphoto
    IDPHOTO_IMPORT_ERROR = None
except Exception as _idphoto_exc:  # 依赖缺失时不影响主功能
    idphoto = None
    IDPHOTO_IMPORT_ERROR = _idphoto_exc
from datetime import date, timedelta
from tkinter import *
from tkinter import ttk, messagebox
from tkinter import font as tkfont


# =============================================================================
# 一、常量与配置
# =============================================================================
# -----------------------------------------------------------------------------
# 版本号唯一来源（V3.1.6 起）
#
# 规则：每次对程序做任何调整（界面 / 功能 / 文案 / 数据），都必须把下面这处
# 版本号递增一次补丁号（3.1.6 -> 3.1.7 -> ...），并同步 exe 名 / spec 名 / README。
# 程序内所有可见版本号一律引用这两个常量，禁止再写裸字符串，避免出现
# 「界面 V3.1、构建产物 3.1.1、源码注释 V3.1.5」这类多轨并存。
# -----------------------------------------------------------------------------
APP_VERSION = "3.2.5"               # 语义版本号：exe / spec / README / 关于窗口
APP_VERSION_TAG = "V" + APP_VERSION  # 界面显示用（带 V 前缀）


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

# 数据不再写入 %APPDATA%，也不在程序目录下创建任何运行时 temp 目录：
# 启动只读取随程序内置的 JSON 与（若已联网更新）用户保存文件夹的数据，
# 不产生临时文件夹、不写探测文件。
# 联网更新数据的持久目录：<用户保存文件夹>\data，退出程序不清除，下次启动优先加载，
# 手动清理或点「恢复内置数据」即回到随程序内置的四份 JSON。
UPD_DIR = ""


# ---- 1.4 行政区划数据源（官方） ----
# 页面为两列表格：6 位行政区划代码 + 单位名称，按码长 2 / 4 / 6 构建省-市-县三级。
MCA_URL = "https://www.mca.gov.cn/mzsj/xzqh/2023/202301xzqh.html"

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

# ---- 1.7.1 民族数据（GB/T 3304-1991 全部 56 个民族，身份证件面用简称） ----
# 证件面上的民族一律书写简称（「汉」「蒙古」「回」…），与二代身份证实际排版一致，
# 不写「汉族」「蒙古族」。
# V3.1.11：民族纳入「数据更新」体系 —— 内置 nations.json 随程序打包，运行时由
# reload_nations() 从数据文件加载（本机联网更新 > 程序内置）；下面这份常量只在
# 数据文件缺失或损坏时兜底，保证下拉候选永不为空。
NATIONS_DEFAULT = ["汉", "蒙古", "回", "藏", "维吾尔", "苗", "彝", "壮", "布依", "朝鲜",
                   "满", "侗", "瑶", "白", "土家", "哈尼", "哈萨克", "傣", "黎", "傈僳",
                   "佤", "畲", "高山", "拉祜", "水", "东乡", "纳西", "景颇", "柯尔克孜",
                   "土", "达斡尔", "仫佬", "羌", "布朗", "撒拉", "毛南", "仡佬", "锡伯",
                   "阿昌", "普米", "塔吉克", "怒", "乌孜别克", "俄罗斯", "鄂温克", "德昂",
                   "保安", "裕固", "京", "塔塔尔", "独龙", "鄂伦春", "赫哲", "门巴",
                   "珞巴", "基诺"]
NATIONS = list(NATIONS_DEFAULT)     # 当前生效的民族简称列表（reload_nations 填充）
NATION_ITEMS = []                   # 当前生效的民族明细 [{code, name, short}]

# 第三方转载的民族代码表里仍有个别旧标准用字，统一归一为现行民族名称
NATION_ALIAS = {"毛难族": "毛南", "毛南族": "毛南",
                "崩龙族": "德昂", "德昂族": "德昂"}
# 非民族条目（部分代码表附带「其他」「外国血统」等占位项）
NATION_SKIP = ("其他", "外国血统", "其他民族", "未知")


def nation_short(full):
    """把「蒙古族」等全称归一成证件面简称（「蒙古」）；非民族占位项返回空串"""
    name = str(full or "").strip()
    if not name or name in NATION_SKIP:
        return ""
    if name in NATION_ALIAS:
        return NATION_ALIAS[name]
    return name[:-1] if name.endswith("族") else name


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
# 民族代码表（GB/T 3304-1991）第三方转载源：按顺序尝试，首个可用即采用
NATION_GH_PATHS = (
    "Lingtin/json-in-common-use/master/"
    "56%E4%B8%AA%E5%90%8D%E6%97%8F%E6%95%B0%E6%8D%AE.json",
    "percy507/useful_DB/master/"
    "%E4%B8%AD%E5%9B%BD-%E6%B0%91%E6%97%8F.json",
)


# ---- 1.9 数据来源说明 ----
# 四类数据随程序内置：断网即可用；联网更新为可选增强，只用于补数据新鲜度。
DISTRICT_VERSION = "2023 年版"          # 民政部《县以上行政区划代码》2023 年版
NATION_VERSION = "GB/T 3304-1991"       # 民族名称与代码国家标准（1991 年版）
DATA_FILES = ("pca-code.json", "banks.json", "phonearea.json", "nations.json")
OFFLINE_NOTE = ("内置离线数据：四类数据随程序内置，断网即可生成全部六类号码；"
                "联网更新为可选增强，可随时点「立即更新」刷新，更新失败自动回落内置版本。")


# ---- 1.9.1 数据源优先级（V3.1.11） ----
# 统一口径：以中国官方数据为主，其他数据源为辅；官方数据不全时，由辅助数据补充。
SOURCE_POLICY = "数据以中国官方数据为主，其他数据源为辅；官方数据不全时，由辅助数据补充。"
# 四类数据的来源层级：
#   official      官方发布，整类数据直接取自国家部委官网（行政区划）
#   official_aux  以官方标准为准，官方未提供的明细由辅助源补齐（民族：GB/T 3304-1991）
#   aux_fill      官方未公开发布该类明细，仅能用辅助源补充（手机号段：工信部只核发网号）
#   aux           官方从未公开发布（银行卡 BIN：银联分配结果不公开）
TIER_OFFICIAL = "official"
TIER_OFFICIAL_AUX = "official_aux"
TIER_AUX_FILL = "aux_fill"
TIER_AUX = "aux"
TIER_TEXT = {TIER_OFFICIAL: "官方", TIER_OFFICIAL_AUX: "官方+辅助",
             TIER_AUX_FILL: "辅助补充", TIER_AUX: "辅助"}
TIER_COLOR = {TIER_OFFICIAL: "#1F7A4D",
              TIER_OFFICIAL_AUX: "#2F6FD0",
              TIER_AUX_FILL: "#B9770E", TIER_AUX: "#B9770E"}
TIER_LEGEND = ("官方：国家部委官方发布；官方+辅助：以官方标准为准，公示明细由辅助源补齐；"
               "辅助补充 / 辅助：官方未公开发布该类明细，暂由辅助源提供。")

# 数据窗口展示用的简洁来源名称（完整来源见「来源地址」与关于窗口）
SOURCE_SHORT = {"pca-code.json": "民政部官网",
                "banks.json": "conf2t/bcbc",
                "phonearea.json": "phone2region",
                "nations.json": "GB/T 3304-1991"}
# 来源地址（可点击打开）：每项为 (说明, URL) 列表，官方在前、辅助在后
OPENSTD_GB3304 = ("https://openstd.samr.gov.cn/bzgk/gb/newGbInfo"
                  "?hcno=E5C3271B62636C5DA6853A0DA23EBBA9")
SOURCE_LINKS = {
    "pca-code.json": [("民政部", MCA_URL)],
    "banks.json": [("bcbc", "https://github.com/conf2t/bcbc")],
    "phonearea.json": [("phone2region", "https://github.com/ALI1416/phone2region")],
    "nations.json": [("GB/T 3304-1991", OPENSTD_GB3304),
                     ("转载", "https://github.com/Lingtin/json-in-common-use")],
}
# 数据窗口「来源链接」列：每类数据的首要来源地址（官方优先，官方缺项时取辅助源）
SOURCE_LINK_MAIN = {k: v[0][1] for k, v in SOURCE_LINKS.items() if v}
# 「来源链接」列表格下方说明行
SOURCE_LINK_TIP = ("点击「来源链接」列地址可打开对应来源页面；官方数据不全的类别按上表性质由辅助源补充，"
                   "辅助明细链接与免责声明见「关于」窗口。")


def link_display(url, max_px, font, max_lines=2):
    """来源链接的表格展示文本：去掉协议前缀；超宽时按列宽折行，最多 max_lines 行

    行数仍超出时按像素宽度截断并加省略号，完整地址仍可由点击事件打开。
    """
    txt = url or "-"
    for _p in ("https://", "http://"):
        if txt.startswith(_p):
            txt = txt[len(_p):]
            break

    def _lines(t):
        if not t:
            return 1
        n, cur = 1, 0.0
        for ch in t:
            w = font.measure(ch)
            if cur + w > max_px:
                n += 1
                cur = w
            else:
                cur += w
        return n

    if _lines(txt) <= max_lines:
        return txt
    while txt and _lines(txt + "…") > max_lines:
        txt = txt[:-1]
    return txt + "…"


# ---- 1.10 界面配色与字体 ----
# 统一配色
BG        = "#EEF2F8"    # 窗口底色
CARD      = "#FFFFFF"    # 卡片底色
CARD_BD   = "#D8E0EC"    # 卡片描边
BOX_BG    = "#F7FAFD"    # 输入框 / 输出框统一底色（与手机号区域同款）
BOX_BD    = CARD_BD      # 输入框 / 输出框统一描边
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

# ---- 问题反馈（V3.2.4 新增） ------------------------------------------------
# 主界面底部左侧与关于窗口均提供「问题反馈」入口：点击打开 GitHub Issue 新建页，
# 标题与正文自动预填软件版本与运行环境，用户只需补充问题描述即可提交。
FEEDBACK_URL = REPO_URL + "/issues/new"

# ---- 软件自身版本更新（V3.2.3 新增） ----------------------------------------
# 只查 GitHub Releases 的正式版（latest），发现更高版本时给出更新提示；
# 下载的 exe 与官方 Release 资产同名同源，可在程序内一键替换并重启。
RELEASE_PAGE = REPO_URL + "/releases/latest"
RELEASE_API = ("https://api.github.com/repos/w5456448820/"
               "id-number-generator/releases/latest")
# GitHub API 直连失败时依次尝试的公共镜像（前置代理，拼接完整 API 地址）
API_MIRRORS = ("%s",
               "https://ghfast.top/%s",
               "https://gh-proxy.com/%s",
               "https://ghproxy.net/%s")
# Release 资产（exe）下载镜像
ASSET_MIRRORS = ("%s",
                 "https://ghfast.top/%s",
                 "https://gh-proxy.com/%s",
                 "https://ghproxy.net/%s")
APP_UPDATE_ENABLED = True       # 软件更新总开关（=False 则完全不检查）
AUTO_CHECK_DELAY_MS = 2500      # 启动后延迟多久发起首轮检查（不阻塞界面）
AUTO_CHECK_GAP_HOURS = 12       # 自动检查最小间隔（小时内不重复请求）
# 环境变量 ZJH_NO_APP_UPDATE=1 可关闭软件更新检查（与 ZJH_OFFLINE 同款语义）
APP_UPDATE_SKIP_KEY = "app_update_skip"      # 用户选择「跳过此版本」时记下的版本
APP_UPDATE_AUTO_KEY = "app_update_auto"      # 自动检查开关（0/1）

# ---- 联网更新 / 离线数据双模总开关 ------------------------------------------
# 两种模式同时存在，互不排斥：
#   1) 离线数据：四份 JSON 随程序内置，任何情况下都能生成全部六类号码，断网可用；
#   2) 联网更新：开启时可在「数据更新」窗口点「立即更新」刷新四类数据，
#      更新结果持久保存到用户目录，下次启动优先使用；
# 网络不可达或更新失败时自动回落内置数据，不影响正常使用。
# 环境变量 ZJH_OFFLINE=1 可强制离线（完全不发起网络请求），=0 强制允许联网。
NET_UPDATE_ENABLED = True


def offline_mode() -> bool:
    """是否强制离线（默认 False：联网更新可用，断网自动回落内置数据）"""
    v = os.environ.get("ZJH_OFFLINE", "").strip().lower()
    if v in ("1", "true", "yes", "on"):
        return True
    if v in ("0", "false", "no", "off"):
        return False
    return not NET_UPDATE_ENABLED


RANDOM_TEXT = "随机"

BANK_HINT_DEFAULT = "下拉选择银行，「随机」为不限"

ID_HINT_DEFAULT = "年 / 月 / 日可手输，留空随机"

# V3.1.12：地址码属于「地区」字段，其提示从出生日期行迁回地区行，两处提示各归其位
AREA_HINT_DEFAULT = "省 / 市 / 区可下拉可手输"

TIP_TEXT = ("【声明】本工具生成的证件号、手机号、银行卡号均为随机虚构，仅供软件测试与系统联调使用；"
            "严禁用于伪造证件、冒用他人身份、绕过实名认证、骗取账号等任何非法用途，"
            "由此产生的一切法律责任由使用者自行承担。四类数据以中国官方数据为主，"
            "其他数据源为辅；官方数据不全时，由辅助数据补充。")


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


# ---- 2.2 目录可写性探测 ----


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


# ---- 2.2b 用户指定的保存文件夹（更新数据 + 生成的证件照） ----
# V3.2.0：联网更新的数据文件与生成的证件照不再固定写到 %LOCALAPPDATA% 或程序目录，
# 统一落到用户主动选择的保存文件夹下：
#   <保存文件夹>\data    四类更新数据（pca-code / banks / phonearea / nations）
#   <保存文件夹>\photos  证件照输出（彩色 + 黑白）
# 选择结果持久化在 %LOCALAPPDATA%\ZhengJianHaoGenerator\config.json，下次启动沿用；
# 未指定保存文件夹时不做任何隐式写入，执行更新 / 生成照片前提示用户选择文件夹。
CONFIG_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
                          APP_NAME)
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
SAVE_ROOT = ""                     # 用户指定的保存文件夹（空串 = 未指定）
SAVE_SUBDATA = "data"              # 更新数据子目录名
SAVE_SUBPHOTO = "photos"           # 证件照子目录名


def load_config():
    """读取本机配置（保存文件夹等），失败返回空字典"""
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def save_config(updates):
    """合并写入本机配置；成功返回 True"""
    cfg = load_config()
    cfg.update(updates or {})
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def save_root():
    """用户指定的保存文件夹：未指定或已被删除时返回空串"""
    if SAVE_ROOT and os.path.isdir(SAVE_ROOT):
        return SAVE_ROOT
    return ""


def init_save_root():
    """启动时读取上次选择的保存文件夹（路径已不存在则视为未指定）"""
    global SAVE_ROOT
    p = str(load_config().get("save_root") or "").strip()
    SAVE_ROOT = p if (p and os.path.isdir(p)) else ""
    return SAVE_ROOT


def set_save_root(path):
    """设置并持久化保存文件夹，同时切换更新数据目录。返回 (是否成功, 路径或原因)"""
    global SAVE_ROOT
    p = (path or "").strip().strip('"').rstrip("\\/")
    if not p:
        return False, "未选择文件夹"
    if not os.path.isdir(p):
        try:
            os.makedirs(p, exist_ok=True)
        except Exception as e:
            return False, "目录不可创建：%s" % e
    if not _dir_writable(p):
        return False, "目录不可写：%s" % p
    SAVE_ROOT = p
    save_config({"save_root": p})
    try:
        init_update_dir()               # 更新数据目录随保存文件夹切换
    except Exception:
        pass
    return True, p


def data_save_dir():
    """更新数据目录 <保存文件夹>\\data；未指定保存文件夹时返回空串（不创建任何目录）"""
    root = save_root()
    if not root:
        return ""
    d = os.path.join(root, SAVE_SUBDATA)
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        return ""
    return d


def photo_save_dir():
    """证件照目录 <保存文件夹>\\photos；未指定保存文件夹时返回空串（不创建任何目录）"""
    root = save_root()
    if not root:
        return ""
    d = os.path.join(root, SAVE_SUBPHOTO)
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        return ""
    return d


def init_update_dir():
    r"""
    初始化联网更新数据的持久目录（只创建，不清理）：
      <用户保存文件夹>\data
    未指定保存文件夹时不创建目录，UPD_DIR 留空串，程序只使用随程序内置数据。
    """
    global UPD_DIR
    cand = data_save_dir()
    UPD_DIR = cand or ""
    return UPD_DIR


def update_data_dir():
    """联网更新数据目录（持久，退出不清理）"""
    if not UPD_DIR:
        init_update_dir()
    return UPD_DIR


# ---- 2.3 数据文件定位 ----


def data_path(name):
    """数据文件查找顺序：用户保存文件夹的更新数据 -> 打包内置资源 -> 源码目录"""
    try:
        d = update_data_dir()
        if d:
            up = os.path.join(d, name)
            if os.path.exists(up):
                return up
    except Exception:
        pass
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


# ---- 3.2 四类数据加载入口 ----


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


def reload_nations():
    """加载民族数据（nations.json），失败或数据不完整时回落到内置默认列表"""
    global NATIONS, NATION_ITEMS
    raw = load_json("nations.json", {})
    items = raw.get("nations") if isinstance(raw, dict) else None
    out, seen = [], set()
    for it in items or []:
        if not isinstance(it, dict):
            continue
        short = str(it.get("short") or nation_short(it.get("name")) or "").strip()
        if not short or short in seen:
            continue
        seen.add(short)
        out.append({"code": str(it.get("code") or ""),
                    "name": str(it.get("name") or (short + "族")),
                    "short": short})
    if len(out) >= 50:
        NATION_ITEMS = out
        NATIONS = [x["short"] for x in out]
    else:
        NATION_ITEMS = [{"code": "%02d" % (i + 1), "name": s + "族", "short": s}
                        for i, s in enumerate(NATIONS_DEFAULT)]
        NATIONS = list(NATIONS_DEFAULT)


# ---- 3.3 启动即加载（必须在界面构建之前执行） ----
# V3.2.0：先恢复上次选择的保存文件夹，再初始化更新数据目录
# 启动不再创建程序目录 temp 等任何临时目录，只在已指定保存文件夹时沿用其 data 目录
init_save_root()
init_update_dir()

reload_regions()
reload_banks()
reload_phone()
reload_nations()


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


# ---- 5.1 网络探测 ----


def net_available(timeout=2.0):
    """快速探测数据源是否可达（拿不到网络时立即回落内置数据，避免长时间等待）"""
    if offline_mode():
        return False
    for host in ("raw.githubusercontent.com", "www.mca.gov.cn"):
        try:
            with socket.create_connection((host, 443), timeout=timeout):
                return True
        except Exception:
            continue
    return False


# ---- 5.2 HTTP 下载与落地 ----


def _http_get(url, timeout=180):
    """带 UA 的 HTTP GET（部分站点会拒绝默认 Python UA）"""
    if offline_mode():
        raise RuntimeError("离线模式：本程序被设为不联网，使用程序内置数据")
    req = urllib.request.Request(url, headers={
        "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "ZhengJianHaoGenerator/3.1"),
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


# ---- 5.2.1 软件自身版本检查（V3.2.3 新增） ----------------------------------
# 只读 GitHub Releases 的 latest（正式版），不读取任何用户信息、不上传任何数据；
# 发现比 APP_VERSION 更高的版本时给出提示，由用户决定是否更新。


def app_update_allowed():
    """软件版本检查是否启用：总开关 + ZJH_NO_APP_UPDATE 环境变量"""
    if not APP_UPDATE_ENABLED:
        return False
    v = os.environ.get("ZJH_NO_APP_UPDATE", "").strip().lower()
    return v not in ("1", "true", "yes", "on")


def ver_tuple(text):
    """把 'v3.2.3' / '3.2.3' 解析为可比较三元组，无法解析返回 ()"""
    s = str(text or "").strip().lstrip("vV")
    if not s:
        return ()
    nums = re.findall(r"\d+", s)[:3]
    if not nums:
        return ()
    vals = [int(n) for n in nums]
    while len(vals) < 3:
        vals.append(0)
    return tuple(vals)


def app_update_auto():
    """启动时是否自动检查（配置缺省为开启）"""
    try:
        return int(load_config().get(APP_UPDATE_AUTO_KEY, 1)) != 0
    except Exception:
        return True


def _api_get_json(url, timeout=8):
    """请求 GitHub API：直连失败时依次尝试镜像；返回解析后的对象"""
    last = None
    for tpl in API_MIRRORS:
        try:
            raw = _http_get(tpl % url, timeout=timeout)
            return json.loads(raw.decode("utf-8", "replace"))
        except Exception as e:
            last = e
    raise RuntimeError("%s" % last)


def fetch_latest_release(timeout=8):
    """查询最新正式版信息，返回字典；查询失败抛异常（由调用方转换为提示）"""
    data = _api_get_json(RELEASE_API, timeout=timeout)
    if not isinstance(data, dict):
        raise RuntimeError("版本信息格式异常")
    tag = str(data.get("tag_name") or data.get("name") or "").strip()
    if not tag:
        raise RuntimeError("版本信息缺少版本号")
    asset = {}
    for a in (data.get("assets") or []):
        nm = str(a.get("name") or "")
        if nm.lower().endswith(".exe"):
            asset = a
            break
    digest = str(asset.get("digest") or "")
    return {
        "tag": tag,
        "version": tag.lstrip("vV"),
        "ver": ver_tuple(tag),
        "page": str(data.get("html_url") or RELEASE_PAGE),
        "notes": str(data.get("body") or "").strip(),
        "published": str(data.get("published_at") or "")[:10],
        "prerelease": bool(data.get("prerelease")),
        "asset_name": str(asset.get("name") or ""),
        "asset_url": str(asset.get("browser_download_url") or ""),
        "asset_size": int(asset.get("size") or 0),
        "asset_sha256": (digest.split(":", 1)[1].lower()
                         if digest.lower().startswith("sha256:") else ""),
    }


def app_update_state(info=None):
    """评估更新状态，返回 (state, info)

    state 取值：disabled 已关闭 / offline 离线 / error 查询失败 /
                prerelease 只有预发布 / latest 已是最新 / new 有新版本
    """
    if not app_update_allowed():
        return "disabled", info or {}
    if offline_mode():
        return "offline", info or {}
    if not info:
        try:
            info = fetch_latest_release()
        except Exception as e:
            return "error", {"error": str(e)}
    if info.get("prerelease"):
        return "prerelease", info
    cur, new = ver_tuple(APP_VERSION), ver_tuple(info.get("version"))
    if new and cur and new > cur:
        return "new", info
    return "latest", info


# ---- 5.2.2 Release 资产下载与自替换 ----------------------------------------


def update_pkg_dir():
    """更新包目录：已指定保存文件夹时用之下的 update 子目录，否则用系统临时目录。

    与四类数据、证件照同源规则一致——只要用户指定了保存文件夹，就不在别处落盘。
    """
    base = save_root()
    if base:
        d = os.path.join(base, "update")
    else:
        d = os.path.join(os.environ.get("TEMP") or os.path.expanduser("~"),
                         APP_NAME + "_update")
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        return ""
    return d if os.path.isdir(d) else ""


def _http_download(url, target, progress=None, timeout=60):
    """分块下载到 target（带 UA）；progress(已下载, 总字节) 供界面显示进度"""
    if offline_mode():
        raise RuntimeError("离线模式：不发起网络请求")
    req = urllib.request.Request(url, headers={
        "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "ZhengJianHaoGenerator/" + APP_VERSION),
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        got = 0
        with open(target, "wb") as f:
            while True:
                chunk = resp.read(262144)
                if not chunk:
                    break
                f.write(chunk)
                got += len(chunk)
                if progress:
                    try:
                        progress(got, total)
                    except Exception:
                        pass
    return target


def file_sha256(path):
    """计算文件 SHA256（用于校验 Release 资产一致性）"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def download_app_update(info, progress=None, timeout=60):
    """下载新版 exe 到更新包目录，返回本地路径；失败抛异常"""
    url = str(info.get("asset_url") or "")
    if not url:
        raise RuntimeError("该版本未提供 exe 资产，请到发布页下载")
    d = update_pkg_dir()
    if not d:
        raise RuntimeError("无法创建更新包目录")
    name = os.path.basename(str(info.get("asset_name") or "")) or \
        ("IDNumberGenerator-v%s.exe" % info.get("version"))
    target = os.path.join(d, name)
    part = target + ".part"
    last = None
    ok = False
    for tpl in ASSET_MIRRORS:
        try:
            _http_download(tpl % url, part, progress, timeout)
            os.replace(part, target)
            ok = True
            break
        except Exception as e:
            last = e
            try:
                if os.path.exists(part):
                    os.remove(part)
            except Exception:
                pass
    if not ok:
        raise RuntimeError("下载失败（%s）" % last)
    # 校验：哈希（Release 提供 digest 时）+ 字节数
    want_sha = str(info.get("asset_sha256") or "").lower()
    if want_sha:
        got_sha = file_sha256(target)
        if got_sha != want_sha:
            try:
                os.remove(target)
            except Exception:
                pass
            raise RuntimeError("下载文件校验失败（SHA256 不匹配），已删除")
    want_size = int(info.get("asset_size") or 0)
    if want_size and os.path.getsize(target) != want_size:
        raise RuntimeError("下载文件大小不符（%d / %d 字节）"
                           % (os.path.getsize(target), want_size))
    return target


def can_self_update():
    """只有打包后的 exe 支持自替换；源码运行只能提示到发布页手动更新"""
    return bool(getattr(sys, "frozen", False)) and \
        str(sys.executable).lower().endswith(".exe")


def _bat_var(path):
    """写入 `set "X=路径"` 的值：只需把 `%` 转义为 `%%`

    引号内的 `& ^ | < >` 不参与命令解析，无需再加 `^` 转义；若在这里加 `^`，
    反倒会让含这些字符的路径（如文件夹名 `A&B`）在批处理里变成本文含 `^` 的错误
    路径。故只处理 `%`（批处理变量展开不受双引号保护）。
    """
    return str(path).replace("%", "%%")


def apply_app_update(pkg_path):
    """退出本进程后替换 exe 并重启新版，返回 (是否已接管, 说明)

    做法：写一个独立批处理，等本进程释放 exe 文件锁后 copy 覆盖再启动，批处理
    执行完自删。不安装服务、不写注册表、不建计划任务，程序目录不留任何残留。
    """
    if not can_self_update():
        return False, "当前为源码运行，无法自动替换，请到发布页下载新版 exe。"
    pkg = os.path.abspath(pkg_path)
    cur = os.path.abspath(sys.executable)
    if not os.path.isfile(pkg):
        return False, "更新包不存在，请重新下载。"
    if pkg.lower() == cur.lower():
        return False, "更新包与当前程序是同一个文件。"
    bat = os.path.join(os.environ.get("TEMP") or os.path.expanduser("~"),
                       APP_NAME + "_apply_update.bat")
    lines = [
        "@echo off",
        "setlocal",
        "set \"NEW=%s\"" % _bat_var(pkg),
        "set \"OLD=%s\"" % _bat_var(cur),
        "set \"N=0\"",
        ":wait",
        "set /a N=%N%+1",
        "if %N% GTR 60 goto failed",
        "copy /y \"%NEW%\" \"%OLD%\" >nul 2>&1",
        "if errorlevel 1 (",
        "  ping -n 2 127.0.0.1>nul",
        "  goto wait",
        ")",
        "start \"\" \"%OLD%\"",
        "(goto) 2>nul & del /f /q \"%~f0\"",
        "exit /b 0",
        ":failed",
        "echo.",
        "echo 自动替换失败：请手动把新版复制到",
        "echo   %OLD%",
        "echo.",
        "pause",
        "(goto) 2>nul & del /f /q \"%~f0\"",
        "exit /b 1",
    ]
    try:
        with open(bat, "w", encoding="mbcs", errors="replace",
                  newline="\r\n") as f:
            f.write("\r\n".join(lines) + "\r\n")
    except Exception as e:
        return False, "无法写入更新脚本（%s）" % e
    try:
        # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP：与本进程完全解耦
        subprocess.Popen(["cmd", "/c", bat], close_fds=True,
                         creationflags=0x00000008 | 0x00000200,
                         cwd=os.path.dirname(bat))
        return True, bat
    except Exception as e:
        return False, "无法启动更新程序（%s）" % e


def open_release_page(_event=None):
    """代开最新发布页（打不开时给出可复制的地址）"""
    try:
        if webbrowser.open(RELEASE_PAGE):
            return
    except Exception:
        pass
    try:
        os.startfile(RELEASE_PAGE)      # Windows 兜底
    except Exception:
        try:
            messagebox.showinfo("发布页", "请手动打开：\n" + RELEASE_PAGE)
        except Exception:
            pass


# ---- 5.3 民政部行政区划页面解析 ----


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


# ---- 5.4 银行卡 BIN 加工 ----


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
                     "source_label": "GitHub 开源库 conf2t/bcbc（辅助源）",
                     "official": False, "tier": TIER_AUX},
            "banks": [{"code": k, "name": v["name"], "bins": v["bins"]} for k, v in table.items()]}


# ---- 5.4.1 民族代码表加工 ----


def build_nations(raw):
    """
    把第三方转载的民族代码表加工成本程序使用的结构：
    兼容 [{code, nation}] 与 {"data": [{id, name}]} 两种写法，
    丢弃「其他 / 外国血统」等占位项，旧标准用字归一为现行名称，
    只保留 56 个民族，并校验完整性（不足 56 项视为数据不完整，放弃写入）。
    """
    txt = raw.decode("utf-8", "ignore") if isinstance(raw, (bytes, bytearray)) else str(raw)
    data = json.loads(txt)
    if isinstance(data, dict):
        items = data.get("data") or data.get("nations") or data.get("list") or []
    else:
        items = data
    out, seen = [], set()
    for it in items or []:
        if not isinstance(it, dict):
            continue
        code = str(it.get("code") or it.get("id") or "").strip()
        full = str(it.get("name") or it.get("nation") or "").strip()
        short = nation_short(full)
        if not short or short in seen:
            continue
        seen.add(short)
        out.append({"code": code, "name": full or (short + "族"), "short": short})
    if len(out) != 56:
        raise RuntimeError("民族数据不完整：解析到 %d 项" % len(out))
    if not {"汉", "蒙古", "回", "藏", "维吾尔", "壮"} <= seen:
        raise RuntimeError("民族数据缺少关键条目")
    out.sort(key=lambda x: x["code"] or "99")
    return {"meta": {"updated": date.today().isoformat(),
                     "source": NATION_VERSION,
                     "source_label": "国家标准 %s（官方标准）+ 第三方转载明细" % NATION_VERSION,
                     "official": False, "tier": TIER_OFFICIAL_AUX, "nations": len(out)},
            "nations": out}


# ---- 5.5 手机号段加工 ----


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
                     "source_label": "GitHub 开源库 ALI1416/phone2region（辅助源）",
                     "official": False, "tier": TIER_AUX_FILL, "segments": total},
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
                     "source_label": "GitHub 开源库 ALI1416/phone2region（辅助源）",
                     "official": False, "tier": TIER_AUX_FILL, "segments": total},
            "data": per}


# ---- 5.6 联网更新主流程 ----


def do_update(notify=None):
    """
    联网更新四类数据（内置离线数据始终保留，更新失败自动回落）：
      1) 行政区划：国家民政部官网（官方来源），下载 HTML 后解析为三级结构；
      2) 民族：国家标准 GB/T 3304-1991 为准（官方标准），公示明细由辅助源转载补充；
      3) 银行卡 BIN、手机号段：官方未公开发布全量明细，由 GitHub 开源库（辅助源）提供。
    口径：数据以中国官方数据为主，其他数据源为辅；官方数据不全时，由辅助数据补充。
    更新结果写入持久目录（退出程序不删除，下次启动优先加载）。
    返回 (已更新列表, 失败列表)
    """
    def say(msg):
        if notify:
            try:
                notify(msg)
            except Exception:
                pass

    done, failed = [], []

    # 强制离线或网络不可达时立即返回，继续使用程序内置数据
    if offline_mode():
        say("已启用离线模式：不联网，当前使用程序内置数据")
        return [], ["离线模式已开启（使用内置数据）"]
    if not net_available():
        say("当前无网络或数据源不可达：继续使用程序内置数据")
        return [], ["网络不可达（已回落内置数据）"]

    target = update_data_dir()
    if not target:
        return [], ["未指定保存文件夹（更新数据需先选择保存位置）"]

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
        done.append("地区（官方）")
    except Exception as e:
        failed.append("地区：%s" % e)

    # 2) 银行卡 BIN：第三方开源库
    say("正在下载银行卡 BIN 数据（辅助源）…")
    try:
        bin_csv = _gh_get(BANKS_BIN_PATH).decode("utf-8", "ignore")
        name_csv = _gh_get(BANKS_NAME_PATH).decode("utf-8", "ignore")
        banks = build_banks(bin_csv, name_csv)
        if not banks.get("banks"):
            raise RuntimeError("银行数据为空")
        _write_json(target, "banks.json", banks)
        done.append("银行（辅助）")
    except Exception as e:
        failed.append("银行：%s" % e)

    # 3) 手机号段：第三方开源库（优先二进制库，失败退回文本库）
    say("正在下载手机号段数据（辅助源）…")
    try:
        try:
            phone = build_phone_zdb(_gh_get(PHONE_ZDB_PATH))
        except Exception:
            phone = build_phone(_gh_get(PHONE_TXT_PATH).decode("utf-8", "ignore"))
        if not phone.get("data"):
            raise RuntimeError("号段数据为空")
        _write_json(target, "phonearea.json", phone)
        done.append("手机号段（辅助补充）")
    except Exception as e:
        failed.append("手机号段：%s" % e)

    # 4) 民族：国标代码表（第三方转载，多源依次尝试）
    say("正在下载民族代码表（官方标准 + 辅助转载）…")
    try:
        nations, last = None, None
        for _path in NATION_GH_PATHS:
            try:
                nations = build_nations(_gh_get(_path))
                break
            except Exception as e:
                last = e
        if not nations:
            raise last or RuntimeError("数据源不可用")
        _write_json(target, "nations.json", nations)
        done.append("民族（官方+辅助）")
    except Exception as e:
        failed.append("民族：%s" % e)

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
# V3.1.4：基准窗口由 560x896 加高——身份证照片的全部输入项已从独立弹出窗口
# 合并进主界面。
# V3.1.5：这些输入项进一步并入「身份证」卡下半区（见 9.3），不再单独成卡，
# 基准窗口由 1180 回落到 1160。
# 收缩分母同步换成新的基准高，整窗仍按屏幕高度等比收缩，常见屏幕可完整显示。
# V3.1.7：按区域分双栏——左栏「身份证」，右栏「企业类 / 手机号 / 银行卡」。
# 基准宽 660 -> 1308（左栏 + 16 栏间距 + 右栏），基准高 1124 -> 706
# （两栏并排后纵向大幅收短，身份证卡与右栏三卡各自包裹内容）。
# 单栏卡宽仍取 632（= 660 - 28），卡内控件坐标零改动，左右两栏共用同一套列网格。
BASE_W_REF = 1308
BASE_H_REF = 706
CARD_W = 632
COL_L_X = 14
COL_R_X = 662                                     # 14 + 632 + 16
# S 同时受屏幕高、屏幕宽两头约束：加宽后窗口更宽，窄屏上按宽度收缩
S = min(DPI_SCALE,
        max(0.80, (_WORK_H - _FRAME_H) / float(BASE_H_REF)),
        max(0.80, (_scr_w - 96) / float(BASE_W_REF)))
S = max(0.80, S)


def sp(v):
    """缩放布局坐标与尺寸（基准像素 -> 实际像素）"""
    return int(round(v * S))


def FS(size):
    """缩放字号：返回负值像素字号，保证不同 DPI 下字形与布局同步变化"""
    return -max(7, int(round(size * S * 96.0 / 72.0)))


# V3.1.6：基准宽度 560 -> 660（界面加宽）。卡片与各满宽控件统一向右延伸 100
# 基准像素；三列地区网格同步加宽（列宽 108 -> 148、列距 136 -> 176）。
# V3.1.7：双栏布局，基准宽再 660 -> 1308（见上），S 追加屏幕宽度约束。
WW, WH = sp(BASE_W_REF), sp(BASE_H_REF)
# 初始落位：垂直方向不越出工作区底边（V2.9.5）
_win_x = max(0, (_scr_w - WW) // 2)
_win_y = max(0, (_WORK_H - WH) // 3)
_win_y = min(_win_y, max(0, _WORK_H - WH - _FRAME_H))
window.title("证件号生成器 " + APP_VERSION_TAG)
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


def make_card(col, y, h, accent=PRIMARY):
    """创建白色卡片：投影层 + 卡片本体 + 左侧强调条。

    V3.1.7：col 指定所在栏——"L" 左栏（身份证）、"R" 右栏（企业类 / 手机号 /
    银行卡）。两栏卡片同宽 CARD_W，卡内控件坐标沿用单栏版，无需逐控件重排。"""
    cx = COL_L_X if col == "L" else COL_R_X
    Frame(window, bg=SHADOW).place(x=sp(cx), y=sp(y) + sp(2),
                                   width=sp(CARD_W), height=sp(h))
    card = Frame(window, bg=CARD, highlightbackground=CARD_BD, highlightthickness=1)
    card.place(x=sp(cx), y=sp(y), width=sp(CARD_W), height=sp(h))
    Frame(card, bg=accent).place(x=0, y=0, width=sp(4), height=sp(h))
    return card


def card_title(parent, title, note):
    """卡片标题行：标题 + 紧贴其后的区域说明（靠左相邻）。

    V3.1.9：说明由「右对齐到 sp(618)」改为紧跟标题排布 —— 标题左内边 sp(16)，
    说明起点 = 标题左缘 + 标题实测宽度 + sp(10)，anchor="w"、y 取标题中线，
    两者基线与视觉中线严格一致；说明不再占用卡片右侧空间。"""
    tf = tkfont.Font(family=F_UI, size=FS(10), weight="bold")
    tw = tf.measure(title)
    th = tf.metrics("linespace")
    Label(parent, text=title, font=(F_UI, FS(10), "bold"), bg=CARD, fg=TXT
          ).place(x=sp(16), y=sp(7))
    note_lbl = Label(parent, text=note, font=(F_UI, FS(8)), bg=CARD, fg=SUB)
    note_lbl.place(x=sp(16) + tw + sp(10), y=sp(7) + int(th / 2), anchor="w")
    return note_lbl


# ---- V3.1.9 字段说明浮动展示 ----
# 原来的字段说明是卡片内的常驻小字（占一行高度，会挤压输入输出行）；
# 改为「悬停浮出」的浮层：鼠标移入字段名或对应输入 / 输出框时，在控件下方浮出说明，
# 移出即收起。浮层是独立 Toplevel，不参与 place 布局，也不进 LAYOUT_SNAP，
# 因此对输入输出框的位置、尺寸、底色与对齐零影响。
TIP_POP = {"top": None, "lbl": None, "owner": None}


def _tip_popup():
    """懒创建全局唯一的浮层说明窗口（只创建一个，反复复用）"""
    top = TIP_POP.get("top")
    try:
        if top is not None and top.winfo_exists():
            return top, TIP_POP["lbl"]
    except Exception:
        pass
    top = Toplevel(window)
    top.withdraw()
    top.overrideredirect(True)
    try:
        top.attributes("-topmost", True)
    except Exception:
        pass
    lbl = Label(top, text="", font=(F_UI, FS(8)), bg="#FFFFFF", fg=SUB,
                bd=0, padx=sp(8), pady=sp(4), justify="left", anchor="w",
                highlightthickness=1, highlightbackground=CARD_BD,
                wraplength=sp(360))
    lbl.pack()
    TIP_POP["top"], TIP_POP["lbl"] = top, lbl
    return top, lbl


def bind_tip(widget, text, fg=None, wrap=None, press_show=False, prefer_up=False,
             follow=False):
    """给字段名 / 表单控件 / 长文本条绑定浮动说明。

    text 可为字符串或 StringVar（随内容实时刷新，如银行匹配提示、地址码提示）；
    fg 可为颜色字符串或返回颜色的函数（如成功 / 失败变色）；
    wrap 为浮层换行宽度（逻辑像素），长文本（如底部声明）传入较大值时按该宽度折行；
    press_show=True 时鼠标按下 / 拖选也浮出（底部声明用），默认按下即收起（输入框点选时让位）；
    prefer_up=True 时优先浮在控件上方（贴在窗口底部的声明条用，避免浮层掉出窗口外）；
    follow=True 时浮层位置跟随鼠标指针（默认落在指针右上方，随指针移动实时刷新）。
    """
    def _pointer_inside():
        """指针当前是否仍在该控件（含 ttk 内部子控件）上。"""
        try:
            px, py = window.winfo_pointerxy()
            w = window.winfo_containing(px, py)
            return w is not None and str(w).startswith(str(widget))
        except Exception:
            return False

    def _show(_e=None):
        try:
            val = text.get() if hasattr(text, "get") else str(text)
        except Exception:
            val = ""
        if not val:
            return
        top, lbl = _tip_popup()
        try:
            col = fg() if callable(fg) else fg
        except Exception:
            col = None
        lbl.configure(text=val, fg=(col or SUB),
                      wraplength=sp(wrap) if wrap else sp(360))
        top.update_idletasks()
        w, h = top.winfo_reqwidth(), top.winfo_reqheight()
        # 长文本浮层宽度不超过窗口客户区，避免贴边被裁
        maxw = max(sp(200), window.winfo_width() - sp(24))
        if w > maxw:
            w = maxw
        x = widget.winfo_rootx()
        y = widget.winfo_rooty() + widget.winfo_height() + sp(4)
        sw, sh = window.winfo_screenwidth(), window.winfo_screenheight()
        if follow:
            # 跟随鼠标：浮层水平中心对齐指针（指针不被遮挡，浮层随指针平移），
            # 垂直方向浮在指针上方 sp(14)，贴边只做收敛不做翻转，避免跳位。
            px, py = window.winfo_pointerxy()
            x = px - w // 2
            y = py - h - sp(14)
            if x + w > sw - sp(8):
                x = max(sp(8), sw - sp(8) - w)
            if x < sp(8):
                x = sp(8)
            if y < sp(8):
                y = py + sp(20)
        elif prefer_up:
            # 贴底的声明条：默认浮在控件上方，保证浮层完整落在窗口内
            y = max(sp(8), widget.winfo_rooty() - h - sp(6))
        if x + w > sw - sp(8):
            x = max(sp(8), sw - sp(8) - w)
        if y + h > sh - sp(8):
            if follow:
                y = max(sp(8), sh - sp(8) - h)
            else:
                y = max(sp(8), widget.winfo_rooty() - h - sp(4))
        top.geometry("+%d+%d" % (x, y))
        top.deiconify()
        TIP_POP["owner"] = widget

    def _hide(_e=None):
        # 指针从一个控件直接跳到另一控件时，Leave 可能晚于新控件的 Enter 到达；
        # 只有“当前浮层归属的就是本控件”才允许隐藏，避免把新控件的浮层误关。
        if TIP_POP.get("owner") is not widget:
            return
        if _pointer_inside():
            return
        top = TIP_POP.get("top")
        try:
            if top is not None and top.winfo_exists():
                top.withdraw()
        except Exception:
            pass

    try:
        widget.bind("<Enter>", _show, add="+")
    except Exception:
        pass
    if follow:
        # 跟随指针：指针在控件内移动时同步重新定位浮层
        try:
            widget.bind("<Motion>", _show, add="+")
        except Exception:
            pass
    if press_show:
        # 按下 / 按住拖动（等于“鼠标选中”这段长文本）都保持浮层可见，
        # 松开不主动收起，指针移出控件时再隐藏，避免读到一半闪烁。
        for seq in ("<ButtonPress-1>", "<B1-Motion>", "<ButtonRelease-1>"):
            try:
                widget.bind(seq, _show, add="+")
            except Exception:
                pass
    else:
        try:
            widget.bind("<ButtonPress>", _hide, add="+")
        except Exception:
            pass
    try:
        widget.bind("<Leave>", _hide, add="+")
    except Exception:
        pass

    return widget


# ---- 7.x 有效期限文本规范化（V3.1.11） ----
# 输入口径统一：无论用户敲 2010.02.03-2025.04.30 / 2010-2-3 至 2025-4-30 /
# 20100203-20250430 / 2010年2月3日-2025年4月30日，落库与出图一律用
# 「YYYY.MM.DD-YYYY.MM.DD」；结尾「长期 / 永久」保留中文表述。
_LIFE_TRANS = str.maketrans({
    "０": "0", "１": "1", "２": "2", "３": "3", "４": "4",
    "５": "5", "６": "6", "７": "7", "８": "8", "９": "9",
    "．": ".", "。": ".", "／": "/", "－": "-", "—": "-", "–": "-",
    "−": "-", "～": "-", "~": "-", "至": "-", "到": "-",
    "年": ".", "月": ".", "日": "", "号": "",
})
_LIFE_LONG = ("长期", "永久", "长期有效")


def _life_date_triples(text):
    """从文本中提取年 / 月 / 日三元组（最多两段），过滤明显非法值。"""
    out = []
    for y, m, d in re.findall(r"(\d{4})[^0-9]{0,2}(\d{1,2})[^0-9]{0,2}(\d{1,2})", text):
        yi, mi, di = int(y), int(m), int(d)
        if 1900 <= yi <= 2100 and 1 <= mi <= 12 and 1 <= di <= 31:
            out.append((yi, mi, di))
    return out


def normalize_life(text):
    """把「有效期限」的各种写法统一成 2010.02.03-2025.04.30。

    解析不出完整起止日期时原样返回，不猜测、不臆造。
    """
    s = (text or "").strip()
    if not s:
        return s
    t = s.translate(_LIFE_TRANS)
    t = re.sub(r"\s+", "", t)
    # 8 位连写（20100203）先拆成 2010.02.03
    t = re.sub(r"(?<!\d)(\d{4})(\d{2})(\d{2})(?!\d)", r"\1.\2.\3", t)
    trips = _life_date_triples(t)
    if len(trips) >= 2:
        a, b = trips[0], trips[1]
        return "%04d.%02d.%02d-%04d.%02d.%02d" % (a + b)
    if len(trips) == 1:
        a = trips[0]
        if [w for w in _LIFE_LONG if w in s]:
            return "%04d.%02d.%02d-长期" % a
    return s


def bind_life_normalize(entry, var):
    """有效期限输入框：回车 / 失焦时把日期统一成 YYYY.MM.DD-YYYY.MM.DD。"""
    def _apply(_e=None):
        cur = var.get()
        new = normalize_life(cur)
        if new != cur:
            var.set(new)
        return None

    entry.bind("<Return>", _apply, add="+")
    entry.bind("<FocusOut>", _apply, add="+")
    entry.bind("<KP_Enter>", _apply, add="+")
    return entry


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
    box = Text(parent, font=(F_MONO, FS(9)), bg=BOX_BG, fg=TXT, bd=0,
               highlightthickness=1, highlightbackground=BOX_BD,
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


def _draw_check(cv, var, side, lw):
    """重绘勾选框：纯黑边框 + 选中时纯黑粗勾（全部复选框共用同一画法）"""
    cv.delete("all")
    cv.create_rectangle(1, 1, side - 1, side - 1,
                        outline="#000000", width=lw, fill=CARD)
    if var.get():
        cv.create_line(side * 0.24, side * 0.52,
                       side * 0.44, side * 0.72,
                       side * 0.78, side * 0.28,
                       fill="#000000", width=lw + 1,
                       capstyle="round", joinstyle="round")


def _toggle_var(var):
    """切换布尔 / 整数型复选框变量（0 与 1 互换，互不干扰）"""
    var.set(0 if var.get() else 1)


def make_check(parent, text, var, x, y, side=None, lw=None):
    """复选框工厂：与「机构代码带横线」完全同款 —— 自绘纯黑方框（加大加粗）+ 加粗纯黑文字。

    原生 Checkbutton 的指示器尺寸由字体高度决定、边框固定 1px，各档 DPI 下偏小偏细，
    因此全界面复选框统一改用 Canvas 自绘本体，保证风格完全一致。"""
    side = CHK_SIDE if side is None else side
    lw = CHK_LW if lw is None else lw
    grp = Frame(parent, bg=CARD)
    grp.place(x=sp(x), y=sp(y))
    cv = Canvas(grp, width=side, height=side, bg=CARD, bd=0,
                highlightthickness=0, cursor="hand2")
    cv.pack(side="left")
    lbl = Label(grp, text=text, font=(F_UI, FS(8), "bold"), bg=CARD, fg="#000000",
                bd=0, padx=0, pady=0, cursor="hand2", anchor="w")
    lbl.pack(side="left", padx=(sp(4), 0))
    cv.bind("<Button-1>", lambda e: _toggle_var(var))
    lbl.bind("<Button-1>", lambda e: _toggle_var(var))
    var.trace_add("write", lambda *_: _draw_check(cv, var, side, lw))
    _draw_check(cv, var, side, lw)
    return grp, cv, lbl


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


def feedback_body():
    """问题反馈正文模板：自动带入软件版本与运行环境，便于定位问题"""
    try:
        import platform
        sys_txt = "%s %s (%s)" % (platform.system(), platform.release(),
                                  platform.version())
        py_txt = platform.python_version()
    except Exception:
        sys_txt, py_txt = "", ""
    lines = [
        "<!-- 请按下方分节填写；涉及隐私的号码 / 照片请自行打码或删除 -->",
        "",
        "**问题描述**",
        "",
        "",
        "**复现步骤**",
        "1. ",
        "",
        "**期望结果**",
        "",
        "",
        "**运行环境**",
        "- 软件版本：" + APP_VERSION_TAG,
        "- 操作系统：" + sys_txt,
        "- Python：" + py_txt,
    ]
    return "\n".join(lines)


def open_feedback(_event=None):
    """用系统默认浏览器打开问题反馈页（GitHub Issue 新建页，预填版本与环境）"""
    url = FEEDBACK_URL
    try:
        from urllib.parse import quote
        url = (FEEDBACK_URL
               + "?title=" + quote("[问题反馈] ")
               + "&body=" + quote(feedback_body()))
    except Exception:
        url = FEEDBACK_URL
    try:
        if webbrowser.open(url):
            return "break"
    except Exception:
        pass
    try:
        os.startfile(FEEDBACK_URL)  # Windows 兜底（不带预填参数）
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


# ---- 7.3.1 身份证照片（合并自 airob0t/idcardgenerator，GPL-3.0） ----

# 用户在「身份证照片」卡里改过的静态字段，同一次运行内记住，重开程序前免重填。
# 只记这 5 个「与号码无关」的项；号码 / 性别 / 出生每次都从主界面结果同步。
_ID_PHOTO_CUSTOM = {}

# V3.1.4：照片输入项并入主界面后使用的固定文案
PHOTO_PATH_DEFAULT = "（内置默认头像 ico.ico）"


def _valid_idn(v):
    """18 位身份证号格式校验（不校验校验位是否算对，只保证可绘图）。"""
    v = (v or "").strip().replace(" ", "").replace("-", "")
    return len(v) == 18 and v[:17].isdigit() and v[17] in "0123456789Xx"


def _idn_derived(idn):
    """按号码反解 (出生日期 YYYY-MM-DD, 性别)，作为证件照字段的默认值。

    V3.1.6：出生日期 / 性别在界面上只保留一份控件（本卡上半区），证件照分区
    不再重复设框。上半区仍是「随机」或年月日未选全时，照片字段取本函数反解值；
    上半区被用户显式指定时以用户指定为准（见 _field_values 与
    generate_id_photo 的覆盖规则）。
    """
    v = (idn or "").strip().replace(" ", "").replace("-", "")
    if not _valid_idn(v):
        return "", ""
    return ("%s-%s-%s" % (v[6:10], v[10:12], v[12:14]),
            "男" if int(v[16]) % 2 == 1 else "女")


def _idphoto_guard():
    """身份证照片依赖自检：缺 Pillow / idphoto 时给出可操作提示，返回是否可用。"""
    if idphoto is not None:
        return True
    _err = IDPHOTO_IMPORT_ERROR
    _kind = type(_err).__name__ if _err is not None else "未知"
    _msg = str(_err) if _err is not None else ""
    _missing = getattr(_err, "name", "") or ""
    if _missing.startswith("PIL") or "PIL" in _msg:
        _tip = ("缺少 Pillow 运行库。\n\n"
                "· 源码运行：双击 启动.bat，会自动挂载随包附带的离线 pillow，\n"
                "  不联网、不安装、不改系统环境；\n"
                "· 或执行一次：%s -m pip install pillow\n"
                "· 不想装任何环境：用 Releases 里的单文件 exe。" % sys.executable)
    elif _missing.startswith("idphoto") or "idphoto" in _msg:
        _tip = ("未找到 idphoto 模块。\n\n"
                "· 源码运行：确认 idphoto/ 目录与主程序在同一层；\n"
                "· exe 运行：说明该 exe 打包时漏收了 idphoto，请重新下载\n"
                "  最新 Release，或反馈给维护者。")
    else:
        _tip = ("模块初始化失败，请按下述异常排查：\n"
                "· 源码运行：优先双击 启动.bat（自动准备离线依赖）；\n"
                "· exe 运行：请反馈此截图给维护者。")
    messagebox.showerror(
        "身份证照片功能不可用",
        "原因：%s: %s\n\n%s\n\n原始异常：%s" % (_kind, _msg, _tip, repr(_err)))
    return False


def _ui_birth_str():
    """复用本卡上半区「出生日期」的年 / 月 / 日三框，拼成 YYYY-MM-DD。

    与号码同源，不另设输入框：三段都是数字才算用户显式指定，任一段仍是
    「随机」或为空时返回空串，交由 _idn_derived 按号码反解。
    """
    segs = [(year_var.get() or "").strip(),
            (month_var.get() or "").strip(),
            (day_var.get() or "").strip()]
    if all(s.isdigit() for s in segs):
        return "%s-%s-%s" % (segs[0], segs[1].zfill(2), segs[2].zfill(2))
    return ""


def _field_values():
    """读取主界面「身份证」卡的输入项（V3.1.6：相同字段复用，不再重复设框）。

    证件照分区只贡献它独有的字段：姓名 / 民族 / 住址 / 签发机关 / 有效期限。
    性别与出生日期直接取本卡上半区的「性别」下拉与「出生日期」年月日三框；
    身份号码取上半区「身份证号码」结果框。上半区选「随机」/ 未选全时留空，
    由号码反解补齐（见 _idn_derived）。
    """
    _sex = (sex_var.get() or "").strip()
    return {
        "name": photo_name_var.get().strip(),
        "sex": _sex if _sex in ("男", "女") else "",
        "nation": photo_nation_var.get().strip(),
        "birth": _ui_birth_str(),
        "addr": photo_addr_var.get().strip(),
        # V3.1.5：证件照不再单独设身份号码输入框，直接取本卡上方的「身份证号码」
        # 结果框；photo_idn_var 仅作可编程覆盖入口（界面不显示），非空时优先。
        "idn": ((photo_idn_var.get().strip()
                 or (EditText2.get("1.0", END) or "").strip())
                .replace(" ", "").replace("-", "").replace("\n", "").replace("\r", "")),
        "org": photo_org_var.get().strip(),
        # V3.1.11：出图取值同样先规范化，避免「输入后未失焦直接点生成」原样落库
        "life": normalize_life(photo_life_var.get().strip()),
    }


def _make_id_photo(default_avatar=False):
    """按主界面「身份证照片」卡当前填写的输入项直接生成证件照（彩色 + 黑白）。

    V3.1.4：原「身份证照片生成设置」弹出窗口取消，头像文件 / 自动抠图 /
    抠图容差 / 姓名 / 性别 / 民族 / 出生日期 / 住址 / 签发机关 / 有效期限 /
    身份号码 全部并入主界面卡片，此处只负责取值、校验与调用。
    V3.1.6：其中性别 / 出生日期 / 身份号码改为复用「身份证」卡上半区控件，
    证件照分区不再保留同名字段，避免同一份信息两处可改、两处不一致。
    """
    if not _idphoto_guard():
        return
    fields = _field_values()
    # 号码留空则取主界面「身份证号码」结果框；两边都还没有时按当前选项补生成，
    # 保证点「生成图片」一定有号可用（与旧设置窗口的默认关联行为一致）。
    if not fields["idn"] and not _valid_idn(EditText2.get("1.0", END) or ""):
        try:
            _gen(EditText2, printtext3)
        except Exception:
            pass

    path = (photo_path_var.get() or "").strip()
    ap = None if (default_avatar or not path or path.startswith("（")) else path
    generate_id_photo(avatar_path=ap,
                      auto_cut=bool(photo_cut_var.get()),
                      tolerance=int(photo_tol_var.get()),
                      card_fields=fields)


def _pick_avatar():
    """选择头像图片：直接回填「身份证照片」卡的头像文件框。"""
    from tkinter import filedialog
    p = filedialog.askopenfilename(
        parent=window, title="选择头像照片",
        filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff"),
                   ("所有文件", "*.*")])
    if p:
        photo_path_var.set(p)


def _clear_avatar():
    """恢复使用内置默认头像 ico.ico。"""
    photo_path_var.set(PHOTO_PATH_DEFAULT)


def _parse_birth(text):
    """把 1990-01-01 / 19900101 / 1990年1月1日 解析为 (y, m, d)。"""
    s = (text or "").strip()
    if not s:
        return None
    digits = "".join(c for c in s if c.isdigit())
    if len(digits) == 8:
        return digits[:4], digits[4:6], digits[6:8]
    segs, cur = [], ""
    for c in s:
        if c.isdigit():
            cur += c
        elif cur:
            segs.append(cur)
            cur = ""
    if cur:
        segs.append(cur)
    if len(segs) >= 3:
        try:
            return "%04d" % int(segs[0]), "%02d" % int(segs[1]), "%02d" % int(segs[2])
        except ValueError:
            return None
    return None


def generate_id_photo(avatar_path=None, auto_cut=True, tolerance=60,
                      card_fields=None):
    """用身份证号码卡当前内容生成身份证照片（彩色 + 黑白）。

    V3.1.4：card_fields 由主界面「身份证照片」卡（9.5.1）传入，包含 name / sex / nation / birth /
    addr / idn / org / life 八个字段，全部可指定；留空项回落到默认值。
    不传（例如旧调用路径）时行为与 V3.1.1 完全一致。

    V3.1.3：号码是证件信息的唯一真相源——出生日期与性别默认一律由号码反解，
    不再读主界面年月日 / 性别下拉框的当前值（避免「生成号码后又改下拉框但没
    重新生成」导致照片与号码自相矛盾）。仅当用户在「身份证照片」卡里手动把这两项
    改成与号码派生值不同的内容时，才尊重手动覆盖。

    取值优先级：
      号码     —— 卡片填写 > 主界面结果框（留空即自动取用）
      出生日期 —— 手动覆盖(≠号码派生值) > 号码内嵌日期
      性别     —— 手动覆盖(≠号码派生值) > 号码第 17 位奇偶
      其它     —— 卡片填写 > 内置虚构占位值
    """
    f = card_fields or {}
    raw = (f.get("idn") or (EditText2.get("1.0", END) or "").strip()).strip()
    idn = raw.replace(" ", "").replace("-", "")
    if not idn:
        messagebox.showwarning("生成失败", "请先生成身份证号码，或在「身份证照片」卡填写「身份号码」")
        return
    if not _valid_idn(idn):
        messagebox.showwarning("生成失败",
                               "身份号码应为 18 位：前 17 位数字，末位为数字或 X")
        return
    idn = idn[:17] + idn[17].upper()

    # 先看号码派生出的「默认值」，再比较卡片里是否被用户手动改过。
    _b_default, _s_default = _idn_derived(idn)
    y, m, d = _b_default.split("-")
    sex = _s_default

    pb = _parse_birth(f.get("birth", ""))
    if pb and "-".join(pb) != _b_default:
        y, m, d = pb            # 用户在「身份证照片」卡手动改了出生日期
    fs = f.get("sex", "")
    if fs in ("男", "女") and fs != _s_default:
        sex = fs                # 用户在「身份证照片」卡手动改了性别

    card = idphoto.Card()
    card.name = f.get("name") or "张　三"
    card.sex = sex
    card.nation = f.get("nation") or "汉"
    card.year, card.mon, card.day = y, m, d
    card.addr = f.get("addr") or "花果山水帘洞示范区测试路 1 号"
    card.idn = idn
    card.org = f.get("org") or "大同市公安局"
    card.life = f.get("life") or "2010.02.03-2025.04.30"

    # 记住用户改过的静态字段，同一次运行内再次生成时免重填
    for _k in ("name", "nation", "addr", "org", "life"):
        if f.get(_k):
            _ID_PHOTO_CUSTOM[_k] = f[_k]

    # V3.2.0：证件照改为输出到用户指定保存文件夹下的 photos；
    # 未指定保存文件夹时先提示用户选择，取消则本次不生成。
    out_dir = photo_save_dir()
    if not out_dir:
        ensure_save_dir(window, "生成的证件照")
        out_dir = photo_save_dir()
    if not out_dir:
        messagebox.showinfo("已取消", "未选择保存文件夹，本次未生成证件照。")
        return
    try:
        saved, info = idphoto.save_card_images(
            card, out_dir, avatar_path=avatar_path, auto_cut=auto_cut,
            tolerance=tolerance, return_info=True)
    except Exception as e:
        messagebox.showerror("生成失败", "身份证照片生成失败：%s" % e)
        return
    _open_path(out_dir)
    extra = ""
    if info.get("transparent_ratio") is not None:
        extra = "\n抠图：背景去除 %.1f%%，容差 %s" % (
            info["transparent_ratio"] * 100, info.get("tolerance_used", tolerance))
    if info.get("note"):
        extra += "\n%s" % info["note"]
    summary = ("\n\n本次证件信息：\n"
               "姓名 %s · 性别 %s · 民族 %s · 出生 %s-%s-%s\n"
               "住址 %s\n号码 %s\n签发机关 %s · 有效期限 %s"
               % (card.name, card.sex, card.nation, card.year, card.mon, card.day,
                  card.addr, card.idn, card.org, card.life))
    messagebox.showinfo(
        "生成成功",
        "已生成身份证照片（彩色 + 黑白）：\n\n%s\n%s%s\n仅为测试脱敏演示，非真实证件。"
        % ("\n".join(saved), extra, summary))


def _open_path(path):
    """在文件管理器中打开目录（失败时静默忽略）"""
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # noqa: W4901
        elif sys.platform.startswith("darwin"):
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception:
        pass


# ---- D. 保存文件夹选择与提示（更新数据 / 证件照共用入口） ----


def _short_path(path, limit=34):
    """路径过长时只保留末段并加省略号，用于卡片说明行"""
    p = path or ""
    if len(p) <= limit:
        return p
    tail = os.path.basename(p.rstrip("\\/")) or p
    return "…\\" + tail


def _photo_note_text():
    """身份证卡说明行：显示证件照实际输出目录"""
    d = save_root()
    if not d:
        return "18 位 · GB 11643-1999 · 证件照彩色 + 黑白 → 未指定保存位置"
    return "18 位 · GB 11643-1999 · 证件照彩色 + 黑白 → %s" % _short_path(
        os.path.join(d, SAVE_SUBPHOTO), limit=18)


def ask_save_dir(parent=None):
    """弹出文件夹选择框；选中并持久化成功返回路径，取消返回空串"""
    from tkinter import filedialog
    init = save_root() or os.path.join(os.path.expanduser("~"), "Documents")
    if not os.path.isdir(init):
        init = os.path.expanduser("~")
    kw = {"title": "选择保存文件夹（更新数据与证件照）", "initialdir": init}
    if parent is not None:
        kw["parent"] = parent
    try:
        p = filedialog.askdirectory(**kw)
    except Exception as e:
        messagebox.showwarning("打开文件夹选择框失败", "%s" % e, parent=parent)
        return ""
    if not p:
        return ""
    ok, msg = set_save_root(p)
    if not ok:
        messagebox.showwarning("保存位置不可用", "已取消：%s" % msg, parent=parent)
        return ""
    refresh_save_note()
    return save_root()


def ensure_save_dir(parent=None, purpose="更新数据"):
    """确保已有保存文件夹；未指定时提示用户选择，用户取消则返回空串"""
    if save_root():
        return save_root()
    messagebox.showinfo(
        "请先选择保存文件夹",
        "%s会保存到你指定的文件夹：\n"
        "  更新数据 → <文件夹>\\data\n"
        "  证件照   → <文件夹>\\photos\n\n"
        "请在接下来的对话框中选择文件夹（取消则不执行）。" % purpose,
        parent=parent)
    return ask_save_dir(parent)


def choose_save_dir():
    """主界面「保存位置」按钮：主动选择 / 更换保存文件夹"""
    p = ask_save_dir(window)
    if not p:
        return ""
    messagebox.showinfo(
        "保存位置已设置",
        "保存文件夹：%s\n\n更新数据：%s\n证件照：%s"
        % (p, os.path.join(p, SAVE_SUBDATA), os.path.join(p, SAVE_SUBPHOTO)),
        parent=window)
    return p


def refresh_save_note():
    """刷新身份证卡说明行（保存文件夹变化后调用）"""
    lbl = globals().get("photo_note_lbl")
    try:
        if lbl is not None:
            lbl.configure(text=_photo_note_text())
    except Exception:
        pass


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
    """地区选择变化后更新身份证卡片「地区」行的地址码提示（出生日期行改为固定文案，不再随地区变）"""
    if "area_hint_var" not in globals():
        return
    try:
        _pc, _cc, _dc = _area_of(prov_var.get(), city_var.get(), dist_var.get())
        code = _dc or _cc or _pc
        area_hint_var.set(("地址码 %s · %s" % (code, AREA_HINT_DEFAULT)) if code else AREA_HINT_DEFAULT)
    except Exception:
        area_hint_var.set(AREA_HINT_DEFAULT)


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
    # V3.1.4：照片卡的「身份号码」跟随主界面结果框清空；头像 / 姓名 / 住址等
    # 静态项保留（与旧设置窗口的「同次运行内记住」行为一致）
    photo_idn_var.set("")
    refresh_area()


# ---- 7.10 底部合规声明（能整段展示就整段展示，否则首尾相接循环滚动） ----


def _tip_text_width():
    """声明文案在当前字号下的像素宽度（用于自动判读是否放得下）"""
    try:
        f = tkfont.Font(font=TIP_FONT)
        return f.measure(TIP_TEXT)
    except Exception:
        return 0


def tip_layout(cw=None):
    """按画布当前宽度重建声明文字（窗口缩放后同样重新判读）。

    - 放得下：单份文案水平居中静态展示，不起滚动定时器，也不会有任何空白；
    - 放不下：预置 ceil(画布宽 / 单份周期)+2 份文案首尾相接排布并循环滚动，
      任意时刻画面都被文字铺满，不会出现「滚完一段后空一大片」的情况。
    """
    for it in TIP_ITEMS:
        try:
            tip_canvas.delete(it)
        except Exception:
            pass
    del TIP_ITEMS[:]
    if cw is None or cw <= 1:
        cw = tip_canvas.winfo_width()
    if cw <= 1:
        cw = WW
    tw = _tip_text_width()
    if tw and tw <= cw - sp(24):
        TIP_MODE[0] = "static"
        TIP_ITEMS.append(tip_canvas.create_text(
            cw // 2, TIP_CY[0], text=TIP_TEXT, anchor="center",
            font=TIP_FONT, fill=DANGER))
        return
    TIP_MODE[0] = "scroll"
    gap = sp(18)                            # 相邻两份文案之间的空隙（够区分句界即可）
    TIP_GAP[0] = gap
    period = tw + gap
    n = int(cw // period) + 2
    for i in range(n):
        TIP_ITEMS.append(tip_canvas.create_text(
            i * period, TIP_CY[0], text=TIP_TEXT, anchor="w",
            font=TIP_FONT, fill=DANGER))
    _tip_ensure_job()


def _tip_ensure_job():
    """仅在滚动模式下维持定时器，静态展示时不再占用 after 队列"""
    if TIP_JOB[0] is None:
        TIP_JOB[0] = window.after(30, tip_scroll)


def tip_scroll():
    """声明滚动动画（首尾相接循环），鼠标悬停时暂停"""
    TIP_JOB[0] = None
    if TIP_MODE[0] != "scroll" or not TIP_ITEMS:
        return
    try:
        if not tip_paused[0]:
            period = _tip_text_width() + TIP_GAP[0]
            for it in TIP_ITEMS:
                tip_canvas.move(it, -1, 0)
            # 整份文案完全越出左边界后，接到整串最右端重新入场 → 永久无缝
            for it in list(TIP_ITEMS):
                bb = tip_canvas.bbox(it)
                if bb and bb[2] < 0:
                    tip_canvas.move(it, period * len(TIP_ITEMS), 0)
    except Exception:
        pass
    _tip_ensure_job()


# =============================================================================
# 八、数据状态与功能窗口
# =============================================================================


# ---- 8.1 内置数据与本地更新文件状态 ----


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
        d = update_data_dir()
        if d:
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p
    except Exception:
        pass
    return ""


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
    key = "data"
    if isinstance(a, dict):
        for _k in ("banks", "nations", "data"):
            if _k in a:
                key = _k
                break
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


def offline_baseline_note(one_line=False):
    """数据生效说明（数据窗口与关于窗口共用）

    V3.1.11：one_line=True 时只输出「当前生效：…（区划/银行/号段/民族）」单行口径，
    数据窗口用这个短版；民族已并入数据更新体系，四类数据一并列出。
    """
    dates = tuple(current_date(n) for n in DATA_FILES)
    if [n for n in DATA_FILES if runtime_file(n)]:
        if "已更新" in [data_status(n) for n in DATA_FILES]:
            tail = "与内置版本存在差异，按本机更新数据生效"
            short_tail = "与内置版本存在差异"
        else:
            tail = "与内置版本逐项一致"
            short_tail = "与内置版本一致"
        if one_line:
            return ("当前生效：本机联网更新数据（区划 %s、银行 %s、号段 %s、民族 %s，%s）"
                    % (dates + (short_tail,)))
        return ("当前生效：本机联网更新的数据（区划 %s、银行 %s、号段 %s、民族 %s），%s。"
                % (dates + (tail,)))
    if one_line:
        return "当前生效：程序内置数据（区划 %s、银行 %s、号段 %s、民族 %s）" % dates
    return ("当前生效：程序内置数据（区划 %s、银行 %s、号段 %s、民族 %s）；"
            "联网更新为可选增强，断网直接使用内置版本。" % dates)


# ---- 8.2 数据来源窗口 ----


def data_manager():
    """数据来源窗口：展示来源性质、记录数、内置数据版本日期与离线可用性"""
    win = Toplevel(window)
    win.title("数据来源与联网更新")
    win.configure(bg=BG)
    win.resizable(False, False)
    win.transient(window)
    apply_icon(win)
    # V3.1.11：表格新增「来源链接」列并紧随「来源名称」，窗口由 620 加宽到 842，
    # 顶部说明 / 图例 / 记录数等文字按新宽度重新换行，链接不再单独占卡片。
    W_L = 842                                  # 窗口逻辑宽度（新增来源链接列后加宽）
    W, H = sp(W_L), sp(640)
    PAD = 16
    CW = W_L - 2 * PAD                          # 卡片 / 表格逻辑宽度
    _win_x = max(0, min(window.winfo_rootx() + sp(24), _scr_w - W))
    _win_y = window.winfo_rooty() + sp(70)
    win.geometry("%dx%d+%d+%d" % (W, H, _win_x, _win_y))

    Label(win, text="数据来源与联网更新", font=(F_UI, FS(12), "bold"),
          bg=BG, fg=TXT).place(x=sp(PAD), y=sp(12))
    # V3.1.11：来源口径统一为「官方为主、辅助为辅」，并补层级图例
    Label(win, text=SOURCE_POLICY, font=(F_UI, FS(8)), bg=BG, fg=TXT,
          justify="left", anchor="w", wraplength=sp(CW)
          ).place(x=sp(PAD), y=sp(38), width=sp(CW))
    legend = Label(win, text=TIER_LEGEND, font=(F_UI, FS(8)), bg=BG, fg=SUB,
                   justify="left", anchor="w", wraplength=sp(CW))
    legend.place(x=sp(PAD), y=sp(58), width=sp(CW))
    win.update_idletasks()
    TABLE_Y = 58 + int(round(legend.winfo_reqheight() / float(S))) + 8

    # 表格列坐标（逻辑像素）：类别 / 来源名称 / 来源链接 / 来源性质 / 记录数 / 生效版本日期
    COL_CAT, COL_SRC, COL_LINK = 14, 88, 194
    COL_TIER, COL_CNT, COL_DATE = 494, 570, 710
    LINK_W = 300
    ROW_H = 40                                  # 行高：来源链接允许折两行
    TB_H = 34 + 4 * ROW_H + 10
    frame = Frame(win, bg=CARD, highlightbackground=CARD_BD, highlightthickness=1)
    frame.place(x=sp(PAD), y=sp(TABLE_Y), width=sp(CW), height=sp(TB_H))

    _lf = tkfont.Font(family=F_UI, size=FS(8))
    _link_px = sp(LINK_W) - sp(12)              # 链接列文本可用像素宽度

    cols = ((COL_CAT, "数据类别"), (COL_SRC, "来源名称"), (COL_LINK, "来源链接"),
            (COL_TIER, "来源性质"), (COL_CNT, "记录数"), (COL_DATE, "生效版本日期"))
    for cx, ct in cols:
        Label(frame, text=ct, font=(F_UI, FS(8), "bold"), bg=CARD, fg=SUB
              ).place(x=sp(cx), y=sp(8))
    Frame(frame, bg=CARD_BD).place(x=sp(8), y=sp(27), width=sp(CW - 16), height=1)

    row_labels = []

    def add_row(idx, cat, src, link, tier, cnt, bdate):
        y = 34 + idx * ROW_H
        _cy = sp(y + 2)                          # 单元格纵向基准
        _ch = sp(ROW_H - 6)                      # 单元格高度（文字垂直居中）
        cells = []
        cells.append(Label(frame, text=cat, font=(F_UI, FS(9), "bold"),
                           bg=CARD, fg=TXT, anchor="w"))
        cells[-1].place(x=sp(COL_CAT), y=_cy, width=sp(74), height=_ch)
        cells.append(Label(frame, text=src, font=(F_UI, FS(8)),
                           bg=CARD, fg=TXT, anchor="w"))
        cells[-1].place(x=sp(COL_SRC), y=_cy, width=sp(104), height=_ch)
        # 来源链接：展示去协议前缀的地址（最多折两行），点击打开完整链接
        _lk = Label(frame, text=link_display(link, _link_px, _lf),
                    font=(F_UI, FS(8)), bg=CARD, fg=PRIMARY,
                    anchor="w", justify="left", cursor="hand2",
                    wraplength=sp(LINK_W - 12))
        _lk.place(x=sp(COL_LINK), y=_cy, width=sp(LINK_W), height=_ch)
        _lk.bind("<Button-1>", lambda e, u=link: webbrowser.open(u))
        cells.append(_lk)
        cells.append(Label(frame, text=TIER_TEXT.get(tier, TIER_TEXT[TIER_AUX]),
                           font=(F_UI, FS(8), "bold"), bg=CARD,
                           fg=TIER_COLOR.get(tier, TIER_COLOR[TIER_AUX]), anchor="w"))
        cells[-1].place(x=sp(COL_TIER), y=_cy, width=sp(74), height=_ch)
        cells.append(Label(frame, text=cnt, font=(F_UI, FS(8)),
                           bg=CARD, fg=SUB, anchor="w"))
        cells[-1].place(x=sp(COL_CNT), y=_cy, width=sp(138), height=_ch)
        cells.append(Label(frame, text=bdate, font=(F_UI, FS(8)),
                           bg=CARD, fg=SUB, anchor="w"))
        cells[-1].place(x=sp(COL_DATE), y=_cy, width=sp(96), height=_ch)
        row_labels.append(cells)

    def rebuild_rows():
        for cells in row_labels:
            for c in cells:
                c.destroy()
        del row_labels[:]
        add_row(0, "行政区划", SOURCE_SHORT["pca-code.json"],
                SOURCE_LINK_MAIN["pca-code.json"], TIER_OFFICIAL,
                "%d 省 / %d 市 / %d 区县" % (len(PROVINCES),
                                             sum(len(cs) for _c, _n, cs in PROVINCES),
                                             len(ALL_DISTRICT_CODES)),
                current_date("pca-code.json"))
        add_row(1, "民族代码表", SOURCE_SHORT["nations.json"],
                SOURCE_LINK_MAIN["nations.json"], TIER_OFFICIAL_AUX,
                "%d 个民族" % len(NATIONS), current_date("nations.json"))
        add_row(2, "手机号段", SOURCE_SHORT["phonearea.json"],
                SOURCE_LINK_MAIN["phonearea.json"], TIER_AUX_FILL,
                "%d 个号段" % seg_total_all(), current_date("phonearea.json"))
        add_row(3, "银行卡 BIN", SOURCE_SHORT["banks.json"],
                SOURCE_LINK_MAIN["banks.json"], TIER_AUX,
                "%d 家 / %d 个 BIN" % (len(BANKS), bins_total_all()),
                current_date("banks.json"))

    rebuild_rows()

    # ---- 链接说明（V3.1.11）：链接已进入表格列，此处只说明交互与辅助来源去向 ----
    tip = Label(win, text=SOURCE_LINK_TIP, font=(F_UI, FS(8)), bg=BG, fg=SUB,
                justify="left", anchor="w", wraplength=sp(CW))
    TIP_Y = TABLE_Y + TB_H + 8
    tip.place(x=sp(PAD), y=sp(TIP_Y), width=sp(CW))
    win.update_idletasks()
    TIP_H = max(14, int(round(tip.winfo_reqheight() / float(S))))
    INFO_Y = TIP_Y + TIP_H + 8
    TXT_W = CW - 24                    # 卡片内文字逻辑宽度
    info = Frame(win, bg=CARD, highlightbackground=CARD_BD, highlightthickness=1)
    info.place(x=sp(PAD), y=sp(INFO_Y), width=sp(CW), height=sp(84))
    Label(info, text="内置离线数据", font=(F_UI, FS(9), "bold"),
          bg=CARD, fg=TXT).place(x=sp(12), y=sp(6))
    # V3.1.11：说明文字不再写死高度 —— 原先固定 sp(18) / sp(32)，在 200% 缩放下
    # 两段文案各需两行，第二行被卡片裁掉并与相邻文字互相压盖；改为先按实际换行
    # 行数取控件请求高度，再顺次把状态说明、底部按钮下移、窗口按内容收口。
    note_lbl = Label(info, text=OFFLINE_NOTE, font=(F_UI, FS(8)), bg=CARD, fg=SUB,
                     justify="left", anchor="w", wraplength=sp(TXT_W))
    note_lbl.place(x=sp(12), y=sp(28), width=sp(TXT_W))
    base_lbl = Label(info, text=offline_baseline_note(True), font=(F_UI, FS(8)),
                     bg=CARD, fg=SUCCESS, justify="left", anchor="w",
                     wraplength=sp(TXT_W))
    _layout = {"st": None, "btns": []}

    def relayout_offline():
        """按「内置离线数据」卡片实际文字高度重排状态说明 / 按钮 / 窗口高度。"""
        win.update_idletasks()
        _note_h = max(note_lbl.winfo_reqheight(), sp(14))
        _base_y = sp(28) + _note_h + sp(6)
        base_lbl.place(x=sp(12), y=_base_y, width=sp(TXT_W))
        win.update_idletasks()
        _base_h = max(base_lbl.winfo_reqheight(), sp(14))
        info.place_configure(height=_base_y + _base_h + sp(10))
        _st_y = sp(INFO_Y) + (_base_y + _base_h + sp(10)) + sp(8)
        if _layout["st"] is not None:
            _st = _layout["st"]
            _st.place_configure(y=_st_y)
            win.update_idletasks()
            # 状态行为空（默认态）时不计高度，按钮与窗口整体上收
            if st_var.get().strip():
                _st_h = max(_st.winfo_reqheight(), sp(14))
            else:
                _st_h = 0
        else:
            _st_h = sp(15)
        _btn_y = int(round((_st_y + _st_h + sp(8)) / float(S)))
        for _b in _layout["btns"]:
            _b.place_configure(y=sp(_btn_y))
        _win_h = sp(_btn_y) + sp(34) + sp(14)
        win.geometry("%dx%d+%d+%d" % (W, _win_h, _win_x, _win_y))

    # V3.1.11：默认不再展示常驻状态说明句，状态行只承担更新进度/结果提示
    st_var = StringVar(value="")
    st = Label(win, textvariable=st_var, font=(F_UI, FS(8)), bg=BG, fg=SUB,
               justify="left", anchor="w", wraplength=sp(CW - 4))
    st.place(x=sp(PAD + 2), y=sp(INFO_Y + 84 + 8), width=sp(CW - 4))
    _layout["st"] = st

    def set_status(text, fg=None):
        """写入状态行提示，并按实际文本高度重排按钮与窗口高度。"""
        st_var.set(text)
        if fg is not None:
            try:
                st.configure(fg=fg)
            except Exception:
                pass
        try:
            relayout_offline()
        except Exception:
            pass

    # 底部按钮组按新窗口宽度水平居中（总宽 460 逻辑像素，间距 8）
    _bx = (W_L - 460) // 2
    upd_btn = flat_btn(win, "离线状态" if offline_mode() else "立即更新",
                       None, _bx, 356, 100, 34)
    rst_btn = flat_btn(win, "恢复内置数据", None, _bx + 108, 356, 120, 34,
                       bg=HDR_BTN, hover=HDR_BTN_H)
    def _open_data_dir():
        """打开更新数据目录；未指定保存文件夹时先提示用户选择"""
        d = update_data_dir()
        if not d:
            if not ensure_save_dir(win, "联网更新的数据"):
                set_status("未选择保存文件夹，暂无更新数据目录。", "#B9770E")
                return
            d = update_data_dir()
        if d and os.path.isdir(d):
            os.startfile(d)

    dir_btn = flat_btn(win, "打开数据目录", _open_data_dir,
                       _bx + 236, 356, 120, 34, bg=HDR_BTN, hover=HDR_BTN_H)
    close_btn = flat_btn(win, "关 闭", win.destroy, _bx + 364, 356, 96, 34,
                         bg="#8A9AAB", hover="#768697")
    _layout["btns"] = [upd_btn, rst_btn, dir_btn, close_btn]
    # 文字与按钮全部就位后按实际内容高度重排一次（窗口高度随之收口）
    relayout_offline()

    def do_update_click():
        # V3.2.0：更新数据写入用户指定保存文件夹，未指定时先提示选择
        if not save_root() and not ensure_save_dir(win, "联网更新的数据"):
            set_status("未选择保存文件夹：本次未更新，继续使用程序内置数据。", "#B9770E")
            return
        try:
            upd_btn.unbind("<Button-1>")
            upd_btn.configure(bg="#B9C6D6")
        except Exception:
            pass
        set_status("正在连接数据源，请稍候…", PRIMARY)

        def notify(msg):
            def apply_msg():
                set_status(msg)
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
                        base_lbl.configure(text=offline_baseline_note(True),
                                           fg=("#B9770E" if "存在差异" in offline_baseline_note(True)
                                               else SUCCESS))
                    except Exception:
                        pass
                    try:
                        relayout_offline()
                    except Exception:
                        pass
                parts = []
                if done:
                    parts.append("已更新：" + "、".join(done))
                if failed:
                    parts.append("失败：" + "；".join(failed))
                set_status("  ".join(parts) if parts else "没有可更新的数据",
                           DANGER if (failed and not done) else
                           ("#B9770E" if failed else SUCCESS))
                try:
                    upd_btn.configure(bg=PRIMARY)
                    upd_btn.bind("<Button-1>", lambda e: do_update_click())
                except Exception:
                    pass

            try:
                win.after(0, finish)
            except Exception:
                pass

        if offline_mode():
            set_status("离线模式：不联网，四类数据均用程序内置版本，"
                       "断网即可完整生成六类号码。", "#B9770E")
            try:
                upd_btn.configure(bg=PRIMARY)
                upd_btn.bind("<Button-1>", lambda e: do_update_click())
            except Exception:
                pass
            return
        if not net_available():
            set_status("当前无网络或数据源不可达：已自动使用程序内置数据，"
                       "联网后可再点「立即更新」。", "#B9770E")
            try:
                upd_btn.configure(bg=PRIMARY)
                upd_btn.bind("<Button-1>", lambda e: do_update_click())
            except Exception:
                pass
            return
        threading.Thread(target=worker, daemon=True).start()

    def do_restore():
        """恢复内置数据：删除本机联网更新文件并重新加载内置版本"""
        if not messagebox.askyesno(
                "恢复内置数据",
                "将删除本机联网更新的四类数据文件，回到随程序内置版本。\n"
                "内置数据不受影响，之后仍可重新联网更新。是否继续？",
                parent=win):
            return
        removed = restore_bundled_data()
        apply_data_reload()
        rebuild_rows()
        try:
            base_lbl.configure(text=offline_baseline_note(True), fg=SUCCESS)
        except Exception:
            pass
        try:
            relayout_offline()
        except Exception:
            pass
        if removed:
            set_status("已恢复内置数据（清理 %d 个更新文件）；当前生效：程序内置版本。"
                       % len(removed), SUCCESS)
        else:
            set_status("当前已是程序内置数据，无需恢复。", SUB)

    upd_btn.bind("<Button-1>", lambda e: do_update_click())
    rst_btn.bind("<Button-1>", lambda e: do_restore())
    return win


def restore_bundled_data():
    """清理本机联网更新的数据文件，回到随程序内置版本；返回被清理的文件名列表"""
    removed = []
    for base in (update_data_dir(),):
        if not base:
            continue
        for n in DATA_FILES:
            p = os.path.join(base, n)
            if os.path.exists(p):
                try:
                    os.remove(p)
                    removed.append(n)
                except Exception:
                    pass
    return removed


def apply_data_reload():
    """数据更新完成后刷新内存数据与全部下拉候选"""
    try:
        reload_regions()
        reload_banks()
        reload_phone()
        reload_nations()
    except Exception:
        return
    prov_values = [RANDOM_TEXT] + [name for _, name, _ in PROVINCES]
    prov_box["values"] = prov_values
    bprov_box["values"] = prov_values
    phone_prov_box["values"] = [RANDOM_TEXT] + list(PHONE_DATA.keys())
    try:
        cur_nation = photo_nation_var.get().strip()
        nation_box["values"] = list(NATIONS)
        photo_nation_var.set(cur_nation if cur_nation in NATIONS else "汉")
    except Exception:
        pass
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
    nation_n, nd = len(NATIONS), bundled_date("nations.json")
    return f"""证件号生成器 {APP_VERSION_TAG}

【用途】
生成统一社会信用代码、营业执照注册号、组织机构代码、居民身份证号、手机号、
银行卡号这六类“格式合法”的随机号码，用于软件测试、系统联调、数据脱敏演示。
所有号码均为随机虚构，不代表任何真实主体或真实账户。

【V3.2.5 更新】
本版为一致性修正版，功能、界面与内置数据均无变化：
1. 修正版本号与产物名口径：README、start.bat / 启动.bat 中残留的旧版本号与旧产物
   名一并同步，打包脚本改为直接从 APP_VERSION 读取版本号，换版本不再手改脚本；
2. 补齐 nations.json 打包项：本地 build_exe.bat 与 GitHub Actions 工作流统一携带
   民族代码数据，云端与本地产物数据完全一致；
3. 更新主界面截图：screenshots/main.png 换为本版真实界面。

【V3.2.4 更新】
1. 新增「问题反馈」入口：主界面底部左侧与关于窗口底部均可一键打开 GitHub Issue
   新建页，自动预填问题模板（问题描述 / 复现步骤 / 期望结果 / 运行环境），软件
   版本、操作系统与 Python 版本由程序自动写入，用户只需补充问题描述即可提交；
2. 修复关于窗口控件遮挡：V3.2.3 新增「检查更新」按钮后，「项目仓库」链接与按钮
   行重叠，本版将链接移到按钮行下方独占一行，按钮行扩为「关闭 / 检查更新 / 问题
   反馈」三键等宽排列，窗口高度 530 → 552，三键与链接互不重叠、链接完整可点。

【V3.2.3 更新】
1. 自动联网更新软件：启动约 2.5 秒后在后台查询 GitHub Releases 最新正式版（直连
   失败自动切换 ghfast.top / gh-proxy.com / ghproxy.net 三个镜像），发现版本
   号更高即提示，可在程序内下载更新包并做 SHA256 + 字节数双重校验，校验通过后由
   批处理接管替换当前 exe 并自动重启（单文件 exe 运行中无法自覆盖，故走延迟替换）；
2. 软件更新提示：主界面底部与关于窗口底部各新增「检查更新」入口；启动自动检查
   发现新版本时弹三选提示（是 = 打开更新窗口 / 否 = 本次不再提示 / 取消 = 跳过
   此版本），跳过记录写入 %LOCALAPPDATA%\ZhengJianHaoGenerator\config.json；
3. 可关闭与隐私：ZJH_NO_APP_UPDATE=1 整体关闭软件自动更新检查，ZJH_OFFLINE=1 仍
   可强制全程离线；检查过程仅读取公开版本信息，不上传任何本地或用户数据。

【V3.2.2 更新】
1. 仓库许可文件去重：上游 idcardgenerator 与本项目同为 GPL-3.0，删除内容完全
   重复的 LICENSE.upstream-idcardgenerator 副本，许可全文统一以 LICENSE 为准；
2. 功能、界面与内置数据均无变化。

【V3.2.1 更新】
1. 启动不再创建 temp：取消程序目录下的 temp 运行时目录与可写性探测文件
   （.write_test）。程序目录始终保持只读，正常退出、异常退出都不留任何残留文件夹；
2. 代码清理：删除全项目死代码、失效常量与未用导入，界面与功能不变。

【V3.2.0 更新】
1. 保存位置由用户指定：联网更新的四类数据与生成的证件照统一写入右上「保存位置」
   所选文件夹——数据 → <所选文件夹>\data，证件照 → <所选文件夹>\photos；未指定
   保存文件夹时，点「立即更新」或「生成图片」会先提示选择位置，取消则不执行，且
   不再向 %LOCALAPPDATA% 或程序目录隐式写入；选择结果记在
   %LOCALAPPDATA%\ZhengJianHaoGenerator\config.json，下次启动沿用，可随时点
   「保存位置」更换；
2. 版本号规则改为满 9 进 1：主版本.次版本.修订号任一位超过 9 即向高位进位
   （3.1.9 → 3.2.0，3.9.9 → 4.0.0），本版由 3.1.12 进位为 3.2.0。

【联网更新 + 内置离线双模】
四类数据（行政区划 / 银行卡 BIN / 手机号段 / 民族代码表）随程序内置，断网即可
生成全部六类号码；联网更新为可选增强。本版内置基线：
   · 行政区划：民政部官网（官方），{prov_n} 省 / {city_n} 市 / {dist_n} 个区县，
     内置版本 {DISTRICT_VERSION}；
   · 银行卡 BIN：辅助源（官方未公开全量表），{bank_n} 家银行 / {bin_n} 个 BIN，
     内置版本 {bd}，来源 https://github.com/conf2t/bcbc ；
   · 手机号段：辅助补充（工信部公示号段资源 + 辅助源明细），{seg_n} 个号段，
     内置版本 {pd}，来源 https://github.com/ALI1416/phone2region ；
   · 民族代码表：官方 + 辅助（GB/T 3304-1991 官方标准，明细由辅助源转载），
     {nation_n} 个民族，内置版本 {nd}，标准页 {OPENSTD_GB3304} 。
加载优先级：本机联网更新数据 > 程序内置数据。联网更新的文件写入主界面右上
「保存位置」所选文件夹下的 data 子目录，退出程序不清除，下次启动优先使用；
无网络、数据源不可达或更新失败时自动回落内置版本，不影响正常生成。数据更新窗口
可点「恢复内置数据」一键回到内置版本；环境变量 ZJH_OFFLINE=0 强制允许联网、
=1 强制离线，缺省为允许联网。

【界面调整：照片输入项并入身份证卡】
原「身份证照片设置」弹出窗口的全部输入项——头像文件、自动抠图、抠图容差、
姓名、性别、民族、出生日期、住址、签发机关、有效期限——已统一并入主界面
「身份证」卡片的下半区（同卡两区，中间一条分区线），不再弹出独立窗口，也不再
单独占一张卡，主界面共四张卡（左栏身份证，右栏企业类号码 / 手机号 / 银行卡）。
要点：① 卡内上半区是地区 / 出生日期 / 性别与身份证号码结果，下半区是证件照
字段，共用同一标签列与右缘；② 头像框点击即可
选图，「默认」还原内置头像；③ 证件照身份号码不再单独设框，直接取本卡上方
「身份证号码」结果，无号时自动补生成；④ 原来橙色「身份证图片」按钮取消，出图
入口改为分区内「默认头像直接生成 / 生成图片」两个按钮；⑤ 该版窗口基准高度按 1124
收口（V3.1.7 起已改为左右双栏 1308 × 706，详见下一节），底部链接与合规声明位置
同步调整（V3.1.6 已把性别 / 出生日期也改为复用上半区控件）。

【V3.1.7 更新】
1. 联网更新与离线数据并存：取消旧版硬编码的“完全离线”，改为默认允许联网更新、
   断网自动回落内置数据；四类数据仍随程序内置，任何情况下都能生成全部六类号码；
2. 联网更新结果持久化：更新文件改写入 %LOCALAPPDATA%\ZhengJianHaoGenerator\data
   （旧版写临时目录并在退出时清理，导致每次启动都要重下），退出不清除，下次启动
   优先加载；临时目录仍只放运行时中间文件；
3. 网络可达预探测：点「立即更新」前先探测数据源端口连通性，无网络或数据源不可达
   时直接提示并继续使用内置数据，不再长时间卡在等待；
4. 数据窗口新增「恢复内置数据」按钮，一键清理本机更新文件并重新加载内置版本；
5. 数据窗口的生效日期与状态说明按当前实际生效数据展示（内置 / 已联网更新 / 已强
   制离线三种口径），不再固定显示内置基线；
6. 环境变量口径调整：ZJH_OFFLINE=1 强制离线、=0 强制允许联网，缺省为允许联网；
7. 界面改为左右双栏：左栏身份证卡（号码 + 证件照两区），右栏自上而下为企业类、
   手机号、银行卡三卡，窗口基准宽度 660 → 1308，底部链接与合规声明同步下移。

【V3.1.6 更新】
1. 版本号统一：窗口标题栏、顶部标题栏版本标签、关于窗口与本说明全部引用同一处
   常量 APP_VERSION（当时为 3.1.6，现由同一常量统一到当前版本），exe / spec / README 同名同号，不再出现「界面
   显示 V3.1、构建产物 3.1.1、源码注释 V3.1.5」三轨并存的情况；
2. 版本递增规则：此后每次调整（界面 / 功能 / 文案 / 数据）都递增一次补丁号，
   只改 APP_VERSION 一处即可全程序同步，exe 文件名随之变化，便于区分历史构建；
3. 相同字段复用：证件照分区的「性别」「出生日期」不再重复设框，直接复用本卡上
   半区的性别下拉与出生日期年月日三框。上半区仍是「随机」或年月日未选全时，照
   片字段按号码反解；上半区被明确指定时以指定值覆盖，两处不会再各说各话；
4. 界面加宽：基准宽度 560 → 660，卡片宽与各满宽控件同步右扩，三列地区网格列宽
   108 → 148、列距 136 → 176，姓名 / 民族、签发机关 / 有效期限等并排字段不再
   挤在一列，长文案与多选框（自动抠图）也不再压边；
5. 证件照分区行数由 7 行收到 6 行（删去重复的性别 / 出生日期行），行距由 sp(30)
   放宽到 sp(36)，卡片高度不变。

【V3.1 更新】
1. 版本号同步为 3.1，界面标题、标题栏、窗口标题栏与本说明一并更新；
2. 身份证照片新增设置窗口：可选头像、自动抠图开关、抠图容差滑块与实时预览；
3. 自动抠图改为纯 Pillow 实现，不再依赖 opencv-python / numpy；修正头像贴入
   位置为 (1500, 690)，左侧姓名、住址与公民身份号码不再被遮挡；
4. 默认开启离线模式：不发起任何联网请求，全部数据使用程序内置版本
   （V3.1.7 起改为默认允许联网更新、断网自动回落内置数据）；
   另附离线启动器 启动.bat 与随包离线 pillow 库（不下载、不自动装包）；
5. 照片设置窗口新增「证件信息」区：姓名 / 性别 / 民族 / 出生日期 / 住址 /
   身份号码 / 签发机关 / 有效期限 全部可直接填写，不再需要改代码；
6. 证件信息默认关联主界面生成的证件号码：出生日期与性别一律由号码反解，
   主界面未生成号码时自动补生成并写回结果框，改号码会同步刷新，
   成功提示回显本次实际使用的字段。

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
数据以中国官方数据为主，其他数据源为辅；官方数据不全时，由辅助数据补充。
四类数据在「数据来源」窗口与更新结果中按 官方 / 官方+辅助 / 辅助补充 / 辅助
标注来源性质，并在「来源名称」后以「来源链接」列给出可点击的来源地址（地址过长
自动折行，点击即打开完整链接）。

一、行政区划（官方）
   中华人民共和国民政部官网
   https://www.mca.gov.cn/mzsj/xzqh/2023/202301xzqh.html
   页面为两列表格（6 位区划代码 + 单位名称），程序按码长 2 / 4 / 6 构建
   省 - 市 - 县三级结构，仅保留可作为身份证地址码的合法 6 位区县码；
   东莞、中山等不设区的地级市沿用“市本级”规则。

二、银行卡 BIN（辅助：官方未公开发布全量 BIN-银行对应表，由辅助源提供）
   官方依据：ISO/IEC 7812 发卡行标识码规则（无公开全量对照表）
   辅助源：GitHub 开源库 conf2t/bcbc
   https://github.com/conf2t/bcbc

三、手机号段（辅助补充：工信部公示号段资源，明细由辅助源提供）
   官方依据：工业和信息化部电信网码号资源使用证书公示
   https://www.miit.gov.cn/
   辅助源：GitHub 开源库 ALI1416/phone2region
   https://github.com/ALI1416/phone2region

四、民族代码表（官方标准 + 辅助明细）
   官方标准：国家标准 GB/T 3304-1991《中国各民族名称的罗马字母拼写法和代码》（56 项）
   https://openstd.samr.gov.cn/bzgk/gb/newGbInfo?hcno=E5C3271B62636C5DA6853A0DA23EBBA9
   辅助明细：GitHub 转载 Lingtin/json-in-common-use、percy507/useful_DB，按代码顺序
   解析，旧标准用字（毛难 / 崩龙）归一为现行用字（毛南 / 德昂），并转成证件面简称；
   国标未列出的“其他 / 外国血统”等占位项不纳入。

【使用说明】
1. 四类数据已随程序内置，断网即可用；顶部“数据更新”为可选联网增强，用于刷新
   数据新鲜度，更新结果显示各类数据来源性质、名称、来源链接与版本日期；更新结果写入
   右上「保存位置」所选文件夹下的 data 子目录并持久保存（下次启动优先使用），
   下载完成后立即生效；无网络或更新失败自动回落内置数据，也可一键“恢复内置数据”；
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
V3.2.3  新增自动联网更新软件与软件更新提示：启动后台比对 GitHub Releases 最新正式
        版，发现更高版本弹窗提示，可在程序内下载校验并替换重启；主界面底部与关于
        窗口均提供「检查更新」入口，更新检查可用 ZJH_NO_APP_UPDATE=1 整体关闭
V3.2.4  新增「问题反馈」入口：主界面底部左侧与关于窗口均可一键打开 GitHub Issue
        新建页，自动预填软件版本、操作系统与 Python 版本，用户只需补充问题描述；
        修复关于窗口「项目仓库」链接被底部按钮遮挡的问题（链接改为独占一行）
V3.2.5  一致性修正版：README、start.bat / 启动.bat 的旧版本号与旧产物名同步为
        跟随 APP_VERSION，打包脚本动态读取版本号；本地与云端打包统一补齐
        nations.json，主界面截图换为本版真实界面；功能、界面与数据均无变化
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

    H = sp(44) + sp(430) + sp(78)
    win.geometry("%dx%d+%d+%d" % (W, H,
                                  window.winfo_rootx() + sp(24),
                                  window.winfo_rooty() + sp(40)))
    # 底部按钮行：关闭 / 检查更新 / 问题反馈，三键等宽同高、间距 8，右缘 sp(320)
    flat_btn(win, "关 闭", win.destroy, 16, 44 + 430 + 12, 96, 32)
    # V3.2.3：关于窗口新增「检查更新」入口（与关闭按钮同一行）
    flat_btn(win, "检查更新", check_app_update_click, 120, 44 + 430 + 12, 96, 32,
             bg=HDR_BTN, hover=HDR_BTN_H)
    # V3.2.4：关于窗口新增「问题反馈」入口
    flat_btn(win, "问题反馈", open_feedback, 224, 44 + 430 + 12, 96, 32,
             bg=HDR_BTN, hover=HDR_BTN_H)

    # 项目仓库链接：完整地址 + 下划线 + 手型光标，点击用系统默认浏览器打开
    # V3.2.4 修复遮挡：链接移到按钮行下方独占一行（y=524），不再与按钮重叠
    repo_win_lbl = Label(win, text="项目仓库：" + REPO_URL,
                         font=(F_UI, FS(8), "underline"), bg=BG, fg=LINK,
                         anchor="w", bd=0, cursor="hand2")
    repo_win_lbl.place(x=sp(16), y=sp(524))
    repo_win_lbl.bind("<Button-1>", open_repo)
    repo_win_lbl.bind("<Enter>", lambda e: repo_win_lbl.configure(fg=LINK_H))
    repo_win_lbl.bind("<Leave>", lambda e: repo_win_lbl.configure(fg=LINK))


# =============================================================================
# ---- 8.4 软件更新窗口与启动自动检查（V3.2.3 新增） ----
# =============================================================================


def _mb_size(n):
    """字节数转 MB 文本"""
    try:
        n = int(n)
    except Exception:
        return ""
    if n <= 0:
        return ""
    return "%.1f MB" % (n / 1048576.0)


def app_update_win(prefetched=None):
    """软件更新窗口：展示当前 / 最新版本与更新说明，支持下载及自替换重启"""
    win = Toplevel(window)
    win.title("软件更新")
    win.configure(bg=BG)
    win.resizable(False, False)
    win.transient(window)
    apply_icon(win)
    W = sp(560)
    H = sp(468)
    win.geometry("%dx%d+%d+%d" % (W, H,
                                  window.winfo_rootx() + sp(24),
                                  window.winfo_rooty() + sp(40)))

    Label(win, text="软件更新", font=(F_UI, FS(12), "bold"),
          bg=BG, fg=TXT).place(x=sp(16), y=sp(12))

    card = Frame(win, bg=CARD, highlightbackground=CARD_BD,
                 highlightthickness=1)
    card.place(x=sp(16), y=sp(42), width=W - sp(32), height=sp(86))
    Label(card, text="当前版本：%s" % APP_VERSION_TAG,
          font=(F_UI, FS(9)), bg=CARD, fg=TXT,
          anchor="w").place(x=sp(12), y=sp(8))
    latest_var = StringVar(value="最新版本：正在查询…")
    Label(card, textvariable=latest_var, font=(F_UI, FS(9)), bg=CARD, fg=TXT,
          anchor="w").place(x=sp(12), y=sp(32))
    pkg_var = StringVar(value="更新包：--")
    Label(card, textvariable=pkg_var, font=(F_UI, FS(8)), bg=CARD, fg=SUB,
          anchor="w").place(x=sp(12), y=sp(58))

    holder = Frame(win, bg=CARD, highlightbackground=CARD_BD,
                   highlightthickness=1)
    holder.place(x=sp(16), y=sp(136), width=W - sp(32), height=sp(242))
    box = Text(holder, font=(F_UI, FS(8)), bg=CARD, fg=TXT, bd=0,
               highlightthickness=0, wrap="word", padx=sp(10), pady=sp(8))
    bar = ttk.Scrollbar(holder, orient="vertical", command=box.yview)
    box.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    box.pack(side="left", fill="both", expand=True)
    box.insert("1.0", "正在查询 GitHub Releases 最新正式版…")
    box.configure(state="disabled")

    st_var = StringVar(value="只查询版本号，不收集任何数据、不上传任何信息。")
    st_lbl = Label(win, textvariable=st_var, font=(F_UI, FS(8)), bg=BG, fg=SUB,
                   anchor="w", justify="left")
    st_lbl.place(x=sp(16), y=sp(386), width=W - sp(32))

    state = {"info": prefetched or {}, "state": "", "busy": False, "pkg": ""}

    def set_status(text, fg=SUB):
        try:
            st_var.set(text)
            st_lbl.configure(fg=fg)
        except Exception:
            pass

    def set_notes(text):
        try:
            box.configure(state="normal")
            box.delete("1.0", "end")
            box.insert("1.0", text)
            box.configure(state="disabled")
        except Exception:
            pass

    act_btn = flat_btn(win, "重新检查", None, 16, 414, 150, 34)
    flat_btn(win, "打开发布页", open_release_page, 174, 414, 116, 34,
             bg=HDR_BTN, hover=HDR_BTN_H)
    flat_btn(win, "稍后再说", win.destroy, 298, 414, 90, 34,
             bg="#8A9AAB", hover="#768697")

    def render(st_name, info):
        state["state"] = st_name
        state["info"] = info or {}
        ver = str((info or {}).get("version") or "")
        pub = str((info or {}).get("published") or "")
        latest_var.set("最新版本：%s" % (("V" + ver) if ver else "—"))
        name = str((info or {}).get("asset_name") or "")
        size = _mb_size((info or {}).get("asset_size") or 0)
        pkg_var.set("更新包：%s" % (" · ".join([x for x in (name, size) if x])
                                   or "该版本未提供 exe 资产"))
        notes = str((info or {}).get("notes") or "").strip()
        try:
            act_btn.configure(bg=PRIMARY)
            act_btn.bind("<Button-1>", lambda e: action())
        except Exception:
            pass
        if st_name == "new":
            act_btn.configure(text="下载并安装" if can_self_update() else "下载到本地")
            set_notes(("【%s】%s\n%s\n\n%s"
                       % ("V" + ver, pub or "", "=" * 40, notes))
                      if notes else ("【V%s】%s\n\n该版本未填写更新说明。" % (ver, pub or "")))
            set_status("发现新版本 V%s，可下载更新。" % ver, SUCCESS)
        elif st_name == "latest":
            act_btn.configure(text="重新检查")
            set_notes("当前已是最新正式版本（%s），无需更新。\n\n"
                      "自动检查在每次启动后进行；如需手动确认，可随时点「重新检查」。"
                      % APP_VERSION_TAG)
            set_status("当前已是最新版本。", SUCCESS)
        elif st_name == "prerelease":
            act_btn.configure(text="重新检查")
            set_notes("最新发布为预发布版本（V%s），本程序只跟进正式版，"
                      "未自动提示。如需体验可点「打开发布页」。" % ver)
            set_status("仅存在预发布版本，不提示更新。", "#B9770E")
        elif st_name == "offline":
            act_btn.configure(text="重新检查")
            set_notes("当前为离线模式（ZJH_OFFLINE=1 或已关闭联网），"
                      "不发起任何网络请求，无法查询新版本。\n\n"
                      "四类内置数据仍可正常生成全部六类号码。")
            set_status("离线模式：不联网检查更新。", "#B9770E")
        elif st_name == "disabled":
            act_btn.configure(text="重新检查")
            set_notes("软件更新检查已被关闭（ZJH_NO_APP_UPDATE=1 或总开关关闭）。\n\n"
                      "可到发布页手动下载新版：\n" + RELEASE_PAGE)
            set_status("更新检查已关闭。", "#B9770E")
        else:
            act_btn.configure(text="重试")
            set_notes("查询失败：%s\n\n可能是网络不可达或 GitHub API 被拦截，"
                      "可稍后重试，或点「打开发布页」手动查看。\n%s"
                      % (str((info or {}).get("error") or "未知原因"), RELEASE_PAGE))
            set_status("查询失败，请稍后重试。", DANGER)

    def check():
        if state["busy"]:
            return
        state["busy"] = True
        try:
            act_btn.unbind("<Button-1>")
            act_btn.configure(text="检查中…", bg="#B9C6D6")
        except Exception:
            pass
        set_status("正在查询最新版本，请稍候…", PRIMARY)

        def worker():
            st_name, info = app_update_state(state["info"] or None)

            def apply():
                state["busy"] = False
                render(st_name, info)
            try:
                win.after(0, apply)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def do_download(info):
        if state["busy"]:
            return
        if not str(info.get("asset_url") or ""):
            messagebox.showinfo("暂无下载地址",
                                "该版本未提供 exe 资产，请到发布页下载。", parent=win)
            open_release_page()
            return
        state["busy"] = True
        try:
            act_btn.unbind("<Button-1>")
            act_btn.configure(text="下载中…", bg="#B9C6D6")
        except Exception:
            pass
        set_status("正在下载更新包，请勿关闭窗口…", PRIMARY)

        def prog(got, total):
            def apply():
                if total:
                    set_status("正在下载：%.1f / %.1f MB（%d%%）"
                               % (got / 1048576.0, total / 1048576.0,
                                  min(100, got * 100 // total)), PRIMARY)
                else:
                    set_status("正在下载：%.1f MB" % (got / 1048576.0), PRIMARY)
            try:
                win.after(0, apply)
            except Exception:
                pass

        def worker():
            try:
                pkg = download_app_update(info, prog)
            except Exception as e:
                def fail():
                    state["busy"] = False
                    render(state["state"], state["info"])
                    set_status("下载失败：%s" % e, DANGER)
                try:
                    win.after(0, fail)
                except Exception:
                    pass
                return

            def done():
                state["busy"] = False
                state["pkg"] = pkg
                render(state["state"], state["info"])
                set_status("更新包已下载：%s" % pkg, SUCCESS)
                if can_self_update():
                    if messagebox.askyesno(
                            "更新已就绪",
                            "更新包已下载完成：\n%s\n\n"
                            "是否立即关闭程序并完成更新？\n"
                            "（自动替换为新版并重新启动，耗时约数秒）" % pkg,
                            parent=win):
                        ok, msg = apply_app_update(pkg)
                        if ok:
                            set_status("正在重启并完成更新…", SUCCESS)
                            try:
                                win.destroy()
                                window.destroy()
                            except Exception:
                                pass
                            return
                        messagebox.showwarning("更新失败", msg, parent=win)
                else:
                    messagebox.showinfo(
                        "更新包已下载",
                        "更新包已保存到：\n%s\n\n"
                        "当前为源码运行，无法自动替换；"
                        "请用该 exe 替换或在发布页下载新版。" % pkg, parent=win)
            try:
                win.after(0, done)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def action():
        if state["state"] == "new":
            do_download(state["info"])
        else:
            check()

    try:
        act_btn.configure(bg=PRIMARY)
        act_btn.bind("<Button-1>", lambda e: action())
    except Exception:
        pass
    # 自动提示带进来的版本信息直接渲染，不重复请求一次 API
    if prefetched:
        render(*app_update_state(prefetched))
    else:
        check()
    return win


def auto_check_app_update():
    """启动后自动检查一次新版本：仅有新版本且未被跳过时提示，全程后台完成"""
    if not app_update_allowed() or not app_update_auto() or offline_mode():
        return

    def worker():
        st_name, info = app_update_state()
        if st_name != "new":
            return
        ver = str(info.get("version") or "")
        if str(load_config().get(APP_UPDATE_SKIP_KEY) or "") == ver:
            return

        def show():
            ans = messagebox.askyesnocancel(
                "发现新版本",
                "已发布新版本 V%s（%s）\n当前版本 %s\n\n"
                "· 选「是」：打开软件更新窗口\n"
                "· 选「否」：本次不再提示\n"
                "· 选「取消」：跳过此版本"
                % (ver, info.get("published") or "日期未知", APP_VERSION_TAG))
            if ans:
                app_update_win(info)
            elif ans is None:
                save_config({APP_UPDATE_SKIP_KEY: ver})
        try:
            window.after(0, show)
        except Exception:
            pass

    threading.Thread(target=worker, daemon=True).start()


def check_app_update_click(_event=None):
    """主界面与关于窗口的「检查更新」入口"""
    app_update_win()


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
# V3.1.7 排版精修：版本号与标题「基线对齐」（标题基线 = 12*S + ascent42 = 66px，
# 版本 ascent25 → y = 41-25/…取 sp(20)=40px，基线 65px，差 1px）；左缘右移至 sp(156)，
# 与标题右缘（约 sp(140)）留出 sp(16) 呼吸位，不再贴着标题下沉。
Label(hdr, text=APP_VERSION_TAG, font=(F_UI, FS(9), "bold"),
      bg=PRIMARY, fg="#9FC3F0").place(x=sp(156), y=sp(20))
# 副标题：左缘与标题同一条竖线 sp(20)（原 sp(22) 差 4px 物理像素，看似未对齐），
# y 由 sp(49) 下移到 sp(52)，使蓝条上下留白 24px / 28px 基本均衡。
Label(hdr, text="信用代码 · 营业执照 · 身份证 · 手机号 · 银行卡",
      font=(F_UI, FS(8)), bg=PRIMARY, fg="#C9DDF7").place(x=sp(20), y=sp(52))

# ---- 9.2 企业类号码卡片（地区 + 三类号码） ----
cardBiz = make_card("R", 84, 200)
card_title(cardBiz, "企业类号码", "三类号码共用下方地区")

# ---- V3.1.9 全界面表单栅格（卡片内统一，跨卡片一致） ----
# 所有输入框 / 下拉框 / 输出框一律左缘 sp(116)、右缘 sp(488)：
#   · 左侧 sp(16)~sp(104) 为字段名列（长字段名首尾分散到 sp(104) 后仍留 12px 呼吸位）；
#   · 右侧 sp(498)~sp(618) 为动作带（「生 成」等按钮与「省/市/区、年/月/日」单位字都在此带内）。
# 这样每张卡的框体左右边缘逐像素对齐，跨卡片的按钮右缘也统一收口在 sp(618)。
GRID_L, GRID_R = 116, 488                 # 框体左右边缘
GRID_ACT = 498                            # 动作带左缘（按钮 / 单位字），宽 sp(120) 至 sp(618)
GRID_G3 = ((116, 110), (247, 110), (378, 110))   # 三列：末列右缘正好 sp(488)
GRID_G2 = ((116, 132), (320, 168))               # 两列：首列 sp(116)~sp(248)、次列 sp(320)~sp(488)
# V3.1.12：首列原为 sp(116)~sp(294)，右缘 sp(294) 压进右列标签槽 sp(256)~sp(312)，
# 导致「性别」框盖住「民族」、「签发机关」框盖住「有效期限」的标签首字；
# 首列收窄到 sp(248)，与右列标签槽留出 sp(8) 间隙，标签与框不再互相遮盖。
GRID_W1 = 372                             # 单列整行：sp(116)~sp(488)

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
hyphen_box.bind("<Button-1>", lambda e: _toggle_var(hyphen_var))
hyphen_chk.bind("<Button-1>", lambda e: _toggle_var(hyphen_var))
hyphen_var.trace_add("write",
                     lambda *_: _draw_check(hyphen_box, hyphen_var, CHK_SIDE, CHK_LW))
_draw_check(hyphen_box, hyphen_var, CHK_SIDE, CHK_LW)

bprov_var = StringVar(value=RANDOM_TEXT)
bcity_var = StringVar(value=RANDOM_TEXT)
bdist_var = StringVar(value=RANDOM_TEXT)

# V2.9.2：企业卡地区行与身份证卡地区行采用同一列网格——标签列 x=sp(16)、
# 控件列 x=sp(80)/sp(256)/sp(432)、列宽统一 sp(148)，单位字紧跟各自框右侧（V3.1.6 加宽）
# V3.1.9：企业卡地区行改用全界面栅格 GRID_G3（sp(116) / sp(247) / sp(378)，列宽 sp(110)），
# 单位字紧跟各自框右侧并全部落在动作带之前，框体左右边缘与下方输出框、右侧其它卡片完全一致。
spread_label(cardBiz, "地区", 16, 46, 52, size=9)
bprov_box = make_combo(cardBiz, bprov_var,
                       [RANDOM_TEXT] + [name for _, name, _ in PROVINCES],
                       GRID_G3[0][0], 32, GRID_G3[0][1])
Label(cardBiz, text="省", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(GRID_G3[0][0] + GRID_G3[0][1] + 4), y=sp(47), anchor="w")
bcity_box = make_combo(cardBiz, bcity_var, [RANDOM_TEXT],
                       GRID_G3[1][0], 32, GRID_G3[1][1])
Label(cardBiz, text="市", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(GRID_G3[1][0] + GRID_G3[1][1] + 4), y=sp(47), anchor="w")
bdist_box = make_combo(cardBiz, bdist_var, [RANDOM_TEXT],
                       GRID_G3[2][0], 32, GRID_G3[2][1])
Label(cardBiz, text="区", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(GRID_G3[2][0] + GRID_G3[2][1] + 4), y=sp(47), anchor="w")

Frame(cardBiz, bg=CARD_BD).place(x=sp(16), y=sp(70), width=sp(CARD_W - 60), height=1)

# 三个长字段名进标签列并「首尾分散对齐」：首字左缘 sp(16)、末字右缘 sp(104)，
# 缺口均分到字间距；输入框列 / 按钮列沿用三列网格（左缘 sp(116)、右缘 sp(488)、按钮 sp(498)）
spread_label(cardBiz, "统一社会信用代码", 16, 96, 88, size=8)
EditText = out_box(cardBiz, 116, 80, 272, 32, right=488)

spread_label(cardBiz, "营业执照注册号", 16, 136, 88, size=8)
EditText3 = out_box(cardBiz, 116, 120, 272, 32, right=488)

spread_label(cardBiz, "组织机构代码", 16, 176, 88, size=8)
EditText1 = out_box(cardBiz, 116, 160, 272, 32, right=488)


# ---- 9.3 身份证号码卡片（姓名 / 地区 / 出生日期 / 性别 + 民族 / 住址 / 签发机关 → 号码输出） ----
# V3.1.5：原独立的「身份证照片」卡取消，其输入项全部并入本卡下半区。
# V3.1.8：字段顺序重排 —— 姓名 / 住址 / 民族 / 签发机关 / 有效期限全部上移到
# 「身份证号码」结果行之前，证件照分区只保留头像、自动抠图与容差；
# 姓名单行独占一行置于「地区」之上，性别与民族同行，民族改为下拉
# （取值 GB/T 3304-1991 全部 56 个民族的证件面简称）。
card3 = make_card("L", 84, 552)
# 全卡统一栅格：标签列 x=16（槽宽 LB）、控件列 x=80 / 256 / 432（宽 148，末列可加宽到 618）。
LB = 56
photo_note_lbl = card_title(card3, "身份证", _photo_note_text())

# V3.1.8：本卡输入框统一为手机号区域同款外观 —— 浅蓝底 BOX_BG + 1px 细边 BOX_BD，
# 不再使用白底 + groove 立体边框；各区域输入 / 输出框底色至此完全一致。
BOX_H = 30          # 本卡输入控件统一高度
# V3.1.8：全界面卡片内按钮统一规格（宽 120 / 高 32 / 字号 FS(8)），
# 「生 成」「选择图片…」「默认」「默认头像直接生成」「生成图片」全部同尺寸。
BTN_W = 120
BTN_H = 32
BTN_FONT = (F_UI, FS(8))


def _card_entry(parent, var, x, y, w, h=None, mono=False):
    """本卡输入框：与手机号区域输出框同底色、同描边（浅蓝底 + 1px 细边）。"""
    e = Entry(parent, textvariable=var,
              font=((F_MONO if mono else F_UI), FS(9)),
              bg=BOX_BG, fg=TXT, relief="flat", bd=0,
              highlightthickness=1, highlightbackground=BOX_BD,
              highlightcolor=PRIMARY, insertbackground=TXT)
    e.place(x=sp(x), y=sp(y), width=sp(w), height=sp(h or BOX_H))
    return e


# 行 1：姓名（单行、整行占满，位于「地区」之上）—— V3.1.9 起采用全界面栅格 GRID_W1（sp(116)~sp(488)）
photo_name_var = StringVar(value=_ID_PHOTO_CUSTOM.get("name", "张　三"))
spread_label(card3, "姓名", 16, 47, LB, size=9)
_card_entry(card3, photo_name_var, GRID_L, 32, GRID_W1)

# 行 2：地区（省 / 市 / 区 三列网格）—— 列坐标统一取 GRID_G3，末列右缘 sp(488)
# V3.1.12：地址码提示归位到本行（原先错挂在出生日期行，浮出的是「地址码 …」，与出生日期无关）
prov_var = StringVar(value=RANDOM_TEXT)
city_var = StringVar(value=RANDOM_TEXT)
dist_var = StringVar(value=RANDOM_TEXT)
area_hint_var = StringVar(value=AREA_HINT_DEFAULT)
spread_label(card3, "地区", 16, 85, LB, size=9)
prov_box = make_combo(card3, prov_var,
                      [RANDOM_TEXT] + [name for _, name, _ in PROVINCES],
                      GRID_G3[0][0], 70, GRID_G3[0][1], h=BOX_H)
Label(card3, text="省", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(GRID_G3[0][0] + GRID_G3[0][1] + 4), y=sp(85), anchor="w")
city_box = make_combo(card3, city_var, [RANDOM_TEXT],
                      GRID_G3[1][0], 70, GRID_G3[1][1], h=BOX_H)
Label(card3, text="市", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(GRID_G3[1][0] + GRID_G3[1][1] + 4), y=sp(85), anchor="w")
dist_box = make_combo(card3, dist_var, [RANDOM_TEXT],
                      GRID_G3[2][0], 70, GRID_G3[2][1], h=BOX_H)
Label(card3, text="区", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(GRID_G3[2][0] + GRID_G3[2][1] + 4), y=sp(85), anchor="w")
# V3.1.12：地址码提示挂在地区三框上并跟随指针浮出，随所选区县实时刷新
for _w in (prov_box, city_box, dist_box):
    bind_tip(_w, area_hint_var, follow=True)

# 行 3：出生日期（年 / 月 / 日，列坐标与地区行逐列对齐，可手输可下拉）
spread_label(card3, "出生日期", 16, 123, LB, size=9)
year_var = StringVar(value=RANDOM_TEXT)
month_var = StringVar(value=RANDOM_TEXT)
day_var = StringVar(value=RANDOM_TEXT)
year_box = make_combo(card3, year_var,
                      [RANDOM_TEXT] + [str(y) for y in range(YEAR_MAX, YEAR_MIN - 1, -1)],
                      GRID_G3[0][0], 108, GRID_G3[0][1], h=BOX_H, readonly=False)
Label(card3, text="年", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(GRID_G3[0][0] + GRID_G3[0][1] + 4), y=sp(123), anchor="w")
month_box = make_combo(card3, month_var,
                       [RANDOM_TEXT] + ["%02d" % m for m in range(1, 13)],
                       GRID_G3[1][0], 108, GRID_G3[1][1], h=BOX_H, readonly=False)
Label(card3, text="月", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(GRID_G3[1][0] + GRID_G3[1][1] + 4), y=sp(123), anchor="w")
day_box = make_combo(card3, day_var,
                     [RANDOM_TEXT] + ["%02d" % d for d in range(1, 32)],
                     GRID_G3[2][0], 108, GRID_G3[2][1], h=BOX_H, readonly=False)
Label(card3, text="日", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(GRID_G3[2][0] + GRID_G3[2][1] + 4), y=sp(123), anchor="w")

# 行 4：性别 + 民族（同行）——性别沿用下拉；民族改为下拉，候选为官方 56 个民族简称，
# 默认「汉」与内置证件照数据保持一致，出图直接取该值书写。
# V3.1.12：两列均取 GRID_G2（sp(116)~sp(248) / sp(320)~sp(488)），首列右缘与右列标签槽
# sp(256)~sp(312) 之间留出 sp(8) 间隙，性别框不再压住「民族」、签发机关框不再压住「有效期限」。
spread_label(card3, "性别", 16, 161, LB, size=9)
sex_var = StringVar(value=RANDOM_TEXT)
make_combo(card3, sex_var, [RANDOM_TEXT, "男", "女"],
          GRID_G2[0][0], 146, GRID_G2[0][1], h=BOX_H)
photo_nation_var = StringVar(value=_ID_PHOTO_CUSTOM.get("nation", "汉"))
spread_label(card3, "民族", 256, 161, LB, size=9)
nation_box = make_combo(card3, photo_nation_var, NATIONS,
                        GRID_G2[1][0], 146, GRID_G2[1][1], h=BOX_H)
photo_nation_var.set(photo_nation_var.get() or "汉")

# 行 5：签发机关 + 有效期限（同行，两列均取 GRID_G2）
# V3.1.12：本行与「住址」互换位置 —— 住址下移到签发机关之后，紧邻号码结果行。
photo_org_var = StringVar(value=_ID_PHOTO_CUSTOM.get("org", "大同市公安局"))
spread_label(card3, "签发机关", 16, 199, LB, size=9)
_card_entry(card3, photo_org_var, GRID_G2[0][0], 184, GRID_G2[0][1])
photo_life_var = StringVar(
    value=_ID_PHOTO_CUSTOM.get("life", "2010.02.03-2025.04.30"))
spread_label(card3, "有效期限", 256, 199, LB, size=9)
# V3.1.11：日期自动规范化 —— 回车 / 失焦时把任意写法统一成 2010.02.03-2025.04.30
photo_life_entry = _card_entry(card3, photo_life_var, GRID_G2[1][0], 184, GRID_G2[1][1])
bind_life_normalize(photo_life_entry, photo_life_var)

# 行 6：住址（整行占满）
photo_addr_var = StringVar(
    value=_ID_PHOTO_CUSTOM.get("addr", "花果山水帘洞示范区测试路 1 号"))
spread_label(card3, "住址", 16, 237, LB, size=9)
_card_entry(card3, photo_addr_var, GRID_L, 222, GRID_W1)

# 行 7：身份证号码结果行（全卡唯一输出行，右侧同列挂「生 成」按钮）
Frame(card3, bg=CARD_BD).place(x=sp(16), y=sp(268), width=sp(BASE_W_REF - 60), height=1)
spread_label(card3, "身份证号码", 16, 296, LB, size=8)
EditText2 = out_box(card3, 116, 280, 272, 32, right=488)

# V3.1.12：出生日期行的提示固定为「年 / 月 / 日可手输，留空随机」，
# 不再混入地址码文案；浮层跟随指针，避免固定落在框下方压住性别 / 民族行。
for _w in (year_box, month_box, day_box):
    bind_tip(_w, ID_HINT_DEFAULT, follow=True)

# ---- 证件照分区（分区线以下：头像 + 自动抠图 + 容差 + 出图入口） ----
# V3.1.9：说明行改为悬停浮层后，分区线与其下各行整体上移，卡片高度保持不变（仍与右栏底边对齐）
Frame(card3, bg=CARD_BD).place(x=sp(16), y=sp(320), width=sp(BASE_W_REF - 60), height=1)

# 行 1：头像文件（点路径框或「选择图片…」均可选图）+「默认」还原内置头像
# V3.1.9：路径框同样收进栅格（sp(116)~sp(488)），「选择图片…」落在本行动作带（sp(498)~sp(618)），
# 「默认」顺延到下一行动作带，避免路径框右缘为给按钮让位而缩进、破坏框体对齐。
photo_path_var = StringVar(value=PHOTO_PATH_DEFAULT)
spread_label(card3, "头像", 16, 356, LB, size=9)
photo_path_lbl = Label(card3, textvariable=photo_path_var, font=(F_UI, FS(8)),
                       bg=BOX_BG, fg=SUB, anchor="w", relief="flat", bd=0,
                       highlightthickness=1, highlightbackground=BOX_BD,
                       padx=sp(6), cursor="hand2")
photo_path_lbl.place(x=sp(GRID_L), y=sp(340), width=sp(GRID_W1), height=sp(BOX_H + 2))
photo_path_lbl.bind("<Button-1>", lambda e: _pick_avatar())
flat_btn(card3, "选择图片…", _pick_avatar, GRID_ACT, 340, BTN_W, BTN_H,
         bg=HDR_BTN, hover=HDR_BTN_H, font=BTN_FONT)
flat_btn(card3, "默认", _clear_avatar, GRID_ACT, 380, BTN_W, BTN_H,
         bg="#8A9AAB", hover="#768697", font=BTN_FONT)

# 行 2：自动抠图（与「机构代码带横线」完全同款：自绘加大加粗纯黑勾选框 + 加粗纯黑文字）
photo_cut_var = IntVar(value=1)
photo_cut_grp, photo_cut_cv, photo_cut_lbl = make_check(
    card3, "自动抠图", photo_cut_var, GRID_L, 394)

# 行 3：抠图容差（纯色背景证件照才需要，越大抠得越狠）
photo_tol_var = IntVar(value=60)
# V3.1.8：容差行垂直居中修正 —— 原生 Scale 的滑槽固定贴在控件自身高度内绘制，
# 强设 place 高度会留下空白使滑槽上浮，因此改为「只定宽、高度自适应 + anchor=w 竖居中」，
# 滑槽中线严格落在 y=432；字段名与右侧数值说明的文本中线同样取 432。
TOL_CY = 432
spread_label(card3, "容差", 16, TOL_CY, LB, size=9)
# showvalue 关闭：Tk 的 Scale 数值默认压在滑槽上，与滑块手柄打架，改由右侧标签显示
photo_tol_scale = Scale(card3, from_=10, to=150, orient=HORIZONTAL,
                        variable=photo_tol_var, showvalue=False, bd=0,
                        font=(F_UI, FS(7)), bg=CARD, highlightthickness=0,
                        width=sp(10), sliderlength=sp(16), troughcolor="#E3E9F2")
photo_tol_scale.place(x=sp(GRID_L), y=sp(TOL_CY), width=sp(GRID_W1), anchor="w")
photo_tol_lbl = Label(card3, font=(F_UI, FS(7)), bg=CARD, fg=SUB, anchor="w")
# 数值说明移入动作带（sp(498)~sp(618)），滑槽右缘因此可以统一收到 sp(488)
photo_tol_lbl.place(x=sp(GRID_ACT), y=sp(TOL_CY - 10), width=sp(BTN_W), height=sp(20))
# 容差的完整说明改为悬停浮层（滑槽 / 字段名 / 数值提示均可浮出）
for _w in (photo_tol_scale, photo_tol_lbl):
    bind_tip(_w, "抠图容差 10–150：纯色背景证件照才会用到，数值越大抠得越狠；"
                 "背景干净取 40–90，背景复杂再往上调")


def _photo_tol_tip(*_a):
    """容差行的动态说明：显示当前值 + 提示，随滑块移动刷新。"""
    v = photo_tol_var.get()
    if v < 40:
        word = "抠图较保守"
    elif v < 100:
        word = "常用区间"
    else:
        word = "抠得较狠"
    photo_tol_lbl.configure(text="当前 %d · %s" % (v, word))


photo_tol_var.trace_add("write", _photo_tol_tip)
_photo_tol_tip()

# 行 4：说明 + 两个出图入口（与全界面按钮同规格）
# V3.1.5：证件照的身份号码不再单独设输入框，直接取上方「身份证号码」结果框，
# photo_idn_var 仅作为可编程覆盖入口保留（界面不显示，默认空）。
photo_idn_var = StringVar(value="")
photo_hint_var = StringVar(
    value="号码取上方结果；性别 / 民族 / 出生日期复用上方，选「随机」或留空时由号码反解")
# V3.1.9：该说明改为浮层，移出常驻行；鼠标移至证件照区的按钮 / 头像框 / 勾选框即浮出
PHOTO_HINT_TIP = photo_hint_var
for _w in (photo_path_lbl, photo_cut_cv, photo_cut_lbl):
    bind_tip(_w, PHOTO_HINT_TIP)
btn_photo_def = flat_btn(card3, "默认头像直接生成", lambda: _make_id_photo(True),
                         370, 478, BTN_W, BTN_H, bg=HDR_BTN, hover=HDR_BTN_H, font=BTN_FONT)
btn_photo_gen = flat_btn(card3, "生成图片", lambda: _make_id_photo(False), 498, 478, BTN_W, BTN_H,
                         font=BTN_FONT)
for _w in (btn_photo_def, btn_photo_gen):
    bind_tip(_w, PHOTO_HINT_TIP)


# ---- 9.4 手机号码卡片 ----
# V2.9.2：地区名与身份证卡同网格（标签列 sp(16)、三列控件 sp(80) / sp(256) / sp(432)），
# 运营商独立成行；「地区 / 运营商 / 手机号码」字段名首尾分散对齐（有效宽 sp(52)，
# 首字左缘 sp(16)、末字右缘 sp(68)，字符间距按字数自动均分）。
cardPhone = make_card("R", 296, 160)
card_title(cardPhone, "手机号", "11 位 · 归属地随地区 / 运营商")
spread_label(cardPhone, "地区", 16, 46, 52, size=9)
phone_prov_var = StringVar(value=RANDOM_TEXT)
phone_prov_box = make_combo(cardPhone, phone_prov_var,
                            [RANDOM_TEXT] + list(PHONE_DATA.keys()),
                            GRID_G3[0][0], 32, GRID_G3[0][1])
Label(cardPhone, text="省", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(GRID_G3[0][0] + GRID_G3[0][1] + 4), y=sp(46), anchor="w")
phone_city_var = StringVar(value=RANDOM_TEXT)
phone_city_box = make_combo(cardPhone, phone_city_var, [RANDOM_TEXT],
                            GRID_G3[1][0], 32, GRID_G3[1][1])
Label(cardPhone, text="市", font=(F_UI, FS(8)), bg=CARD, fg=SUB
      ).place(x=sp(GRID_G3[1][0] + GRID_G3[1][1] + 4), y=sp(46), anchor="w")
# 运营商行：V3.1.9 起改为整行占满（sp(116)~sp(488)），不再只占首列，
# 使该行框体右缘与地区行末列、下方手机号输出框严格对齐，右侧不再留大段空白。
spread_label(cardPhone, "运营商", 16, 82, 52, size=9)
phone_isp_var = StringVar(value=RANDOM_TEXT)
isp_box = make_combo(cardPhone, phone_isp_var,
                     [RANDOM_TEXT] + PHONE_ISPS, GRID_L, 68, GRID_W1)
spread_label(cardPhone, "手机号码", 16, 120, 52, size=9)
EditText4 = out_box(cardPhone, 116, 104, 272, 32, right=488)


# ---- 9.5 银行卡号卡片 ----
# V2.9.2：行名 / 卡类型 / 银行卡号 各占一行，字段名首尾分散对齐（有效宽 sp(52)）；
# 行名框与卡类型框同起止（sp(80) ~ sp(424)、宽 sp(344)），两行输入框左右边缘逐像素对齐。
cardBank = make_card("R", 468, 168)
card_title(cardBank, "银行卡", "BIN 前缀 + Luhn 校验，随机虚构")
spread_label(cardBank, "行名", 16, 46, 52, size=9)
bank_var = StringVar(value=RANDOM_TEXT)
bank_hint_var = StringVar(value=BANK_HINT_DEFAULT)
# 行名与卡类型使用同一款下拉框（同 make_combo、同高 sp(28)、同起止 sp(80) ~ sp(424)），
# 下拉候选为「随机」+ 全部银行名；选中后即时刷新下方匹配提示
# V3.1.9：行名 / 卡类型两行下拉框改为栅格整行（sp(116)~sp(488)），
# 右缘与下方银行卡号输出框一致，卡内三行框体左右边缘逐像素对齐。
bank_box = make_combo(cardBank, bank_var, bank_names(), GRID_L, 32, GRID_W1)
bank_box.bind("<<ComboboxSelected>>", lambda e: bank_hint_update())
spread_label(cardBank, "卡类型", 16, 82, 52, size=9)
card_type_var = StringVar(value=RANDOM_TEXT)
make_combo(cardBank, card_type_var,
           [RANDOM_TEXT, "借记卡", "信用卡", "准贷记卡", "预付费卡"],
           GRID_L, 68, GRID_W1)
spread_label(cardBank, "银行卡号", 16, 120, 52, size=9)
EditText5 = out_box(cardBank, 116, 104, 272, 32, right=488)
bank_hint = Label(cardBank, textvariable=bank_hint_var, font=(F_UI, FS(7)),
                  bg=CARD, fg=SUB, anchor="w", justify="left")
# V3.1.9：匹配提示不再常驻占行，改由「行名下拉框 / 银行卡号输出框」悬停浮出；
# Label 本身不上布局，仅作为文案与颜色状态的载体供浮层读取。
for _w in (bank_box, EditText5):
    bind_tip(_w, bank_hint_var, fg=lambda: bank_hint.cget("fg"))


# ---- 9.6 各卡片生成按钮 ----
# 六个「生 成」按钮统一规格：x=sp(498)、宽 sp(120)、高 sp(32)，右边缘固定在 sp(618)，
# 距卡片右内边缘 sp(14)（卡片宽 sp(632)）；y 与同行输出框完全一致，天然垂直居中。
flat_btn(cardBiz, "生 成", lambda: _gen(EditText, printtext1), 498, 80, BTN_W, BTN_H, font=BTN_FONT)
flat_btn(cardBiz, "生 成", lambda: _gen(EditText3, printtext4), 498, 120, BTN_W, BTN_H, font=BTN_FONT)
flat_btn(cardBiz, "生 成", lambda: _gen(EditText1, printtext2), 498, 160, BTN_W, BTN_H, font=BTN_FONT)
flat_btn(card3, "生 成", lambda: _gen(EditText2, printtext3), 498, 280, BTN_W, BTN_H, font=BTN_FONT)
flat_btn(cardPhone, "生 成", lambda: _gen(EditText4, printtext5), 498, 104, BTN_W, BTN_H, font=BTN_FONT)
flat_btn(cardBank, "生 成", lambda: _gen(EditText5, printtext6), 498, 104, BTN_W, BTN_H, font=BTN_FONT)


# ---- 9.7 标题栏按钮 ----
# 蓝框高度 sp(80)，蓝框垂直中线 y = sp(40)；按钮高 sp(28)，故按钮 y = sp(40 - 14) = sp(26)，
# 各按钮因此在蓝框内上下垂直居中（靠右排布，与左侧标题 / 副标题互不重叠）
# V3.2.0：新增「保存位置」，用于主动选择更新数据与证件照的保存文件夹；
# 右端仍收在 sp(1292) 以内，与副标题（右缘约 sp(250)）互不重叠。
flat_btn(hdr, "保存位置", choose_save_dir, 990, 26, 88, 28,
         bg=HDR_BTN, hover=HDR_BTN_H, font=(F_UI, FS(8)))
flat_btn(hdr, "数据更新", data_manager, 1086, 26, 78, 28,
         bg=HDR_BTN, hover=HDR_BTN_H, font=(F_UI, FS(8)))
flat_btn(hdr, "关 于", about1, 1172, 26, 56, 28,
         bg=HDR_BTN, hover=HDR_BTN_H, font=(F_UI, FS(8)))
flat_btn(hdr, "重 置", reset_all, 1236, 26, 56, 28,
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
# 卡片区底边 sp(1078)（照片输入项并入身份证卡后）-> 链接 y=sp(1080)（标签高约 sp(16)）
# -> 分隔线 sp(1098) -> 滚动区 y=sp(1102) 高 sp(20)，窗口高按 sp(1124) 收口，
# 最紧凑且互不重叠。
# 完整地址 + 下划线 + 手型光标，relx=0.5 + anchor="n" 保证窗口内水平居中。
repo_lbl = Label(window, text="项目仓库：" + REPO_URL,
                 font=(F_UI, FS(8), "underline"), bg=BG, fg=LINK,
                 bd=0, cursor="hand2", anchor="n")
repo_lbl.place(relx=0.5, y=sp(652), anchor="n")
repo_lbl.bind("<Button-1>", open_repo)
repo_lbl.bind("<Enter>", lambda e: repo_lbl.configure(fg=LINK_H))
repo_lbl.bind("<Leave>", lambda e: repo_lbl.configure(fg=LINK))

# ---- 9.10.1 「检查更新」入口（V3.2.3） ----
# 与仓库链接同一行、贴窗口右缘：仓库链接仍按 relx=0.5 居中，两者互不遮挡；
# 下划线与手型光标沿用链接样式，点击打开软件更新窗口。
upd_lnk = Label(window, text="检查更新", font=(F_UI, FS(8), "underline"),
                bg=BG, fg=LINK, bd=0, cursor="hand2", anchor="e")
upd_lnk.place(relx=1.0, x=-sp(16), y=sp(652), anchor="ne")
upd_lnk.bind("<Button-1>", check_app_update_click)
upd_lnk.bind("<Enter>", lambda e: upd_lnk.configure(fg=LINK_H))
upd_lnk.bind("<Leave>", lambda e: upd_lnk.configure(fg=LINK))

# ---- 9.10.2 「问题反馈」入口（V3.2.4） ----
# 与仓库链接同一行、贴窗口左缘（x=sp(16)）：仓库链接居中、检查更新在右，
# 三者互不重叠；窄窗口（最小客户区 = 基准 ×72%=942）下仍有余量。
# 点击打开 GitHub Issue 新建页，标题与正文预填软件版本与运行环境。
fb_lnk = Label(window, text="问题反馈", font=(F_UI, FS(8), "underline"),
               bg=BG, fg=LINK, bd=0, cursor="hand2", anchor="w")
fb_lnk.place(x=sp(16), y=sp(652), anchor="nw")
fb_lnk.bind("<Button-1>", open_feedback)
fb_lnk.bind("<Enter>", lambda e: fb_lnk.configure(fg=LINK_H))
fb_lnk.bind("<Leave>", lambda e: fb_lnk.configure(fg=LINK))


# ---- 9.11 底部合规声明区（自适应：放得下静态展示，放不下首尾相接滚动） ----
Frame(window, bg=CARD_BD).place(x=sp(16), y=sp(670), width=sp(BASE_W_REF - 32), height=1)
tip_canvas = Canvas(window, bg=BG, highlightthickness=0, bd=0)
tip_canvas.place(x=0, y=sp(674), width=WW, height=sp(20))
# 文字的垂直中线（随窗口高度缩放，见 9.12）
TIP_CY = [sp(12)]
TIP_FONT = (F_UI, FS(8))
TIP_ITEMS = []          # 当前画布上的文案条目（滚动模式下为多份首尾相接的副本）
TIP_GAP = [sp(36)]      # 滚动模式下相邻两份文案之间的空隙
TIP_MODE = ["scroll"]   # "static"=整段展示；"scroll"=首尾相接循环滚动
TIP_JOB = [None]        # 滚动定时器句柄
# V2.9：滚动声明文字改为红色（DANGER #C0392B）
tip_paused = [False]


tip_canvas.bind("<Enter>", lambda e: tip_paused.__setitem__(0, True))
tip_canvas.bind("<Leave>", lambda e: tip_paused.__setitem__(0, False))
# V3.1.9：声明在鼠标选中时浮出完整全文 —— 悬停 / 按下 / 拖选均弹出浮层展示 TIP_TEXT 全部内容，
# 浮层按 sp(760) 折行（约 3 行），不受底部滚动区 sp(20) 的高度限制；指针移出后自动收起。
# 浮层为独立 Toplevel，不改变滚动区本体尺寸与滚动节奏，不影响其它任何输入输出控件。
# V3.1.9.x：浮层位置改为跟随鼠标指针（follow=True），随指针在声明条上移动实时浮动，
# 不再固定贴在控件上方 / 下方，避免指针位置与浮层位置脱节。
bind_tip(tip_canvas, TIP_TEXT, fg=DANGER, wrap=760, press_show=True, prefer_up=True,
         follow=True)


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
    # 底部声明：更新文字中线后按新画布宽度重新判读展示方式
    # （放得下→整段静态居中；放不下→重新按首尾相接布局并继续滚动）
    TIP_CY[0] = int(round(sp(12) * ky))
    try:
        tip_layout(int(round(WW * kx)))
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
# 退出时无需清理临时目录（启动已不再创建）
window.protocol("WM_DELETE_WINDOW", window.destroy)

refresh_area()
on_prov_change()
on_bprov_change()
on_phone_prov_change()
tip_layout()      # V3.1.9：先判读能否整段展示，放不下才启动首尾相接滚动
# V3.2.3：启动后延迟检查新版（在 after 队列里做，不阻塞首屏、不联网就不请求）
window.after(AUTO_CHECK_DELAY_MS, auto_check_app_update)
window.mainloop()
