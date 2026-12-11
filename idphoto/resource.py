# -*- coding: utf-8 -*-
"""资源查找：与 id_generator.resource_path 同策略，但独立实现以避免循环导入。

查找顺序：PyInstaller 解压目录 -> exe 所在目录 -> 源码目录。
"""

import os
import sys


def resource_path(rel):
    cands = []
    mei = getattr(sys, "_MEIPASS", None)
    if mei:
        cands.append(mei)
    if getattr(sys, "frozen", False):
        cands.append(os.path.dirname(os.path.abspath(sys.executable)))
    cands.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for b in cands:
        p = os.path.join(b, rel)
        if os.path.exists(p):
            return p
    return os.path.join(cands[-1], rel)
