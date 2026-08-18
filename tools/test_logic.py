"""纯逻辑模块测试:storage 与 config 解析(不依赖 playwright/网络)。"""

import os
import shutil
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)

from douyin_bot.storage import Storage

TMP = os.path.join(BASE, "data", "_test_tmp")


def test_storage():
    if os.path.exists(TMP):
        shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP, exist_ok=True)
    try:
        s = Storage(os.path.join(TMP, "t.json"))
        assert s.already_done("123", "comment") is False
        s.mark_done("123", "comment", "美食", "https://www.douyin.com/video/123")
        s.mark_done("123", "danmaku", "美食", "https://www.douyin.com/video/123")
        s.mark_done("456", "comment", "旅行", "https://www.douyin.com/video/456")
        assert s.already_done("123", "comment") is True
        assert s.already_done("999", "comment") is False
        assert s.today_count("comment") == 2
        assert s.total_count("danmaku") == 1
        # 重新加载(模拟重启后)
        s2 = Storage(os.path.join(TMP, "t.json"))
        assert s2.already_done("456", "comment") is True
        print("✅ storage 模块测试通过")
        print("   示例:", s.summary())
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


def test_config():
    """pyyaml 可用时校验 config.yaml,否则跳过。"""
    try:
        import yaml
    except ImportError:
        print("⚠️ pyyaml 未安装,跳过 config 解析测试(装好依赖后会自动覆盖)")
        return
    base = BASE
    cfg = yaml.safe_load(open(os.path.join(base, "config.yaml"), encoding="utf-8"))
    assert cfg["keywords"], "关键词不能为空"
    assert cfg["comment_templates"], "评论模板不能为空"
    assert isinstance(cfg["delay_between_videos"], list) and len(cfg["delay_between_videos"]) == 2
    print("✅ config.yaml 解析通过,关键词:", cfg["keywords"])
    print("   模板示例:", cfg["comment_templates"][0])


if __name__ == "__main__":
    test_storage()
    test_config()
    print("\n🎉 全部逻辑测试通过")
