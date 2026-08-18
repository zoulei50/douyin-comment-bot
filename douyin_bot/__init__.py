"""抖音网页版评论/弹幕助手"""

__version__ = "1.0.0"

import sys


def _ensure_utf8_stdout():
    """Windows 默认控制台是 cp936/cp1252,打不出 emoji 会崩溃。
    这里把 stdout/stderr 切到 UTF-8 并允许替换字符,保证日志永不报错。"""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


_ensure_utf8_stdout()
