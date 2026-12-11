# -*- coding: utf-8 -*-
"""离线依赖自举：把随包附带的 Pillow wheel 解包到本地 runtime/ 目录。

设计约束（与「不依赖本机环境、不联网」一致）：
  * 不下载、不调用 pip、不写系统 site-packages；
  * 只用 Python 标准库 zipfile，从项目内 wheels/ 目录就地解压；
  * 产物落在项目内 runtime/pydeps/<cptag>/，被 .gitignore 忽略，可随时删除重建。

stdout 只输出一行，供 启动.bat 捕获：
  SYSTEM_PIL        —— 本机已装 pillow，直接用，无需挂载
  <绝对路径>        —— 离线 PIL 目录，调用方把它设为 PYTHONPATH
  NONE              —— 本机没装且没有匹配当前 Python 版本的离线 wheel
诊断信息一律写 stderr，不污染 stdout。
"""
import os
import sys
import glob
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    # 1) 系统已装 pillow 优先（不改变用户环境，只是不再重复解包）
    try:
        import PIL  # noqa: F401
        print('SYSTEM_PIL')
        return
    except Exception:
        pass

    tag = 'cp%d%d' % (sys.version_info[0], sys.version_info[1])
    pattern = os.path.join(HERE, 'wheels', 'pillow-*-%s-%s-win_amd64.whl' % (tag, tag))
    hits = sorted(glob.glob(pattern))
    if not hits:
        sys.stderr.write('未找到匹配 %s 的离线 wheel（%s）\n' % (tag, pattern))
        print('NONE')
        return

    dst = os.path.join(HERE, 'runtime', 'pydeps', tag)
    marker = os.path.join(dst, 'PIL', '__init__.py')
    if not os.path.isfile(marker):
        os.makedirs(dst, exist_ok=True)
        with zipfile.ZipFile(hits[0]) as z:
            members = [n for n in z.namelist()
                       if n.startswith('PIL/') and not n.endswith('/')]
            z.extractall(dst, members)
        sys.stderr.write('已从 %s 解包 %d 个文件到 %s\n'
                         % (os.path.basename(hits[0]), len(members), dst))
    else:
        sys.stderr.write('复用已有离线库 %s\n' % dst)

    print(dst)


if __name__ == '__main__':
    main()
