# -*- coding: utf-8 -*-
"""身份证照片（证件正反面图片）生成子包。

本子包来自 airob0t/idcardgenerator（Gitee，GPL-3.0），合并时做了如下解耦改动：
1. 上游 generator.py 依赖 MySQL（database.py / dbutils / pymysql）与
   utils 包（annotate_util / thread_util / common_util），本模块去掉全部数据库
   与线程池依赖，改为纯函数 generate_card_image(...)。
2. V3.1 自动抠图改为纯 Pillow 实现（matting.py），彻底移除 opencv / numpy
   依赖；贴入坐标统一为 Pillow 的 (x, y) 左上角语义。整个子包只依赖 pillow，
   因此打包成单文件 exe 后完全离线、不依赖本机环境。
3. 资源查找复用主程序 id_generator.resource_path，兼容打包后与源码运行。
4. 新增黑白版输出（上游只出彩色）。
"""

from .generator import (Card, generate_card_image, save_card_images,
                        load_avatar, prepare_avatar, resource_path)
from .matting import auto_matte

__all__ = ["Card", "generate_card_image", "save_card_images", "load_avatar",
           "prepare_avatar", "auto_matte", "resource_path"]
