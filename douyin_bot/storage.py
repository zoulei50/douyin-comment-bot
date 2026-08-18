"""已处理视频记录:防止重复评论/弹幕,支持按天统计。"""

import json
import time
from pathlib import Path


class Storage:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = self._load()

    def _load(self) -> dict:
        if self.path.exists():
            try:
                return json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp.replace(self.path)

    # ---------- 查询 ----------
    def already_done(self, video_id: str, action: str) -> bool:
        """action: "comment" 或 "danmaku" """
        rec = self.data.get(video_id)
        return bool(rec and rec.get(action))

    def today_count(self, action: str) -> int:
        today = time.strftime("%Y-%m-%d")
        return sum(
            1
            for rec in self.data.values()
            if rec.get(action) and rec[action].get("date", "").startswith(today)
        )

    def total_count(self, action: str) -> int:
        return sum(1 for rec in self.data.values() if rec.get(action))

    # ---------- 写入 ----------
    def mark_done(self, video_id: str, action: str, keyword: str, url: str):
        rec = self.data.setdefault(video_id, {})
        rec[action] = {
            "date": time.strftime("%Y-%m-%d %H:%M:%S"),
            "keyword": keyword,
            "url": url,
        }
        self._save()

    def summary(self) -> str:
        return (
            f"已评论 {self.total_count('comment')} 条视频"
            f"(今日 {self.today_count('comment')}),"
            f"已发弹幕 {self.total_count('danmaku')} 条"
            f"(今日 {self.today_count('danmaku')})"
        )
