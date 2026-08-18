"""一键清理项目缓存(保留登录态)。

清理内容:
  - profiles 里的纯浏览器缓存(Cache / Code Cache / GPU / Shader / 指标等,约占几百 MB)
保留内容:
  - 登录态(Cookies / Local Storage 等)—— 清理后**无需重新扫码登录**
  - data/ 处理记录、.venv 虚拟环境

用法:
  python tools/clean_cache.py
"""

import shutil
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PROFILE = BASE / "profiles"

# 纯缓存目录(可安全删除;都是浏览器自动重建的)
CACHE_DIRS = [
    "Default/Cache",
    "Default/Code Cache",
    "Default/GPUCache",
    "Default/Service Worker/CacheStorage",
    "Default/Shared Dictionary",
    "GrShaderCache",
    "ShaderCache",
    "GPUPersistentCache",
    "BrowserMetrics",
]

# 保留项(重要,不要删):登录态目录
KEEP_HINTS = ["Cookies", "Local Storage", "Network", "Session Storage", "IndexedDB", "Login Data"]


def size_mb(path: Path) -> float:
    if not path.exists():
        return 0.0
    total = sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
    return round(total / 1024 / 1024, 1)


def main():
    total_freed = 0.0
    removed = []
    for rel in CACHE_DIRS:
        target = PROFILE / rel
        if target.exists():
            sz = size_mb(target)
            try:
                shutil.rmtree(target)
                total_freed += sz
                removed.append(f"  已删 {sz:>7.1f} MB  {rel}")
            except Exception as e:
                print(f"  ❌ 删除失败 {rel}: {e}")
    if removed:
        print("清理完成:")
        for line in removed:
            print(line)
        print(f"\n共释放约 {total_freed:.1f} MB(登录态已保留,无需重新扫码)")
    else:
        print("没有需要清理的缓存(可能之前已清理过)。")

    remain = size_mb(PROFILE)
    print(f"profiles 剩余大小: {remain:.1f} MB")


if __name__ == "__main__":
    main()
