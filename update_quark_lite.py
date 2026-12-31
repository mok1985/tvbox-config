#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自动更新夸克盘搜接口。

每次运行：
1. 打开饭太硬的导航页，找出它当前公布的「饭太硬 / 备用」入口；
2. 逐个试，拉配置并解出图片里夹带的 JSON；
3. 只保留 KEEP 里的站点，生成 fty-quark-lite.json / .txt。

地址失效时不用改脚本——它会自己从导航页拿到新地址。
"""

import base64
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

try:  # Windows 控制台默认 GBK，打不出站点名里的 emoji
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
SPIDER_FILE = "spider.jar"  # 存进仓库的爬虫包文件名

# 饭太硬导航页（从这些页面里找它当前公布的入口）
NAV_PAGES = [
    "http://www.xn--sss604efuw.net/",
    "https://www.xn--sss604efuw.net/",
    "http://www.xn--sss604efuw.art/",
    "http://www.xn--sss604efuw.cc/",
    "http://fty.888484.xyz/",
    "http://fty.333232.xyz/",
]

# 兜底：已知能用的接口地址（导航页也打不开时才用）
FALLBACK_URLS = [
    "http://www.xn--sss604efuw.net/tv",
    "http://www.xn--sss604efuw.art/tv",
    "http://www.xn--sss604efuw.cc/tv",
]

# 第三方聚合页（导航页全挂时的备用线索：从里面找饭太硬的地址）
MIRROR_PAGES = [
    "https://raw.githubusercontent.com/azhansy/ds-tvbox/main/README.md",
]

# 最后的备胎：别人镜像的饭太硬配置（相对路径会按来源地址补全）
MIRROR_CONFIGS = [
    "https://raw.githubusercontent.com/qist/tvbox/master/fty.json",
    "https://cdn.jsdelivr.net/gh/qist/tvbox@master/fty.json",
]

# 额外盘搜：从王二小的接口里再搬 5 个「综合」盘搜站（用它们自己的 spider 包）
EXTRA_SOURCES = {
    "name": "王二小",
    "config_urls": [
        "https://9280.kstore.space/newwex.json",
        "https://d.kstore.dev/download/9280/wex.json",
        "https://9280.kstore.vip/aiwex.json",
    ],
    "keys": ["SoAiHaiYin", "SoAiPanSoo", "SoAiAiPanSo", "SoKaKa", "SoAiQuanPanGuard"],
    "jar_file": "spider-wangerxiao.jar",
}

# 要保留的站点 key：删哪个就去掉哪个，加哪个就补上（key 必须在上游配置里存在）
KEEP = ["点我切源", "MDrive", "玩偶", "seed", "ZPan", "JPan", "YpanSo", "BpanSo", "抠搜", "UC"]

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)


class NavParser(HTMLParser):
    """扒导航页里的 data-clipboard-text 和它后面 <span> 的名字。"""

    def __init__(self):
        super().__init__()
        self._pending = None
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("data-clipboard-text"):
            self._pending = attrs["data-clipboard-text"]

    def handle_data(self, data):
        if self._pending and data.strip():
            self.links.append((data.strip(), self._pending))
            self._pending = None

    def handle_endtag(self, tag):
        if tag in ("div", "a"):
            self._pending = None


def ascii_url(url: str) -> str:
    """把中文域名（如 www.饭太硬.cc）转成 punycode。"""
    parts = urllib.parse.urlsplit(url.strip())
    host = (parts.hostname or "").encode("idna").decode("ascii")
    netloc = host
    if parts.port:
        netloc += f":{parts.port}"
    return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path or "/", parts.query, ""))


def fetch(url: str) -> bytes:
    req = urllib.request.Request(ascii_url(url), headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def decode_config(data: bytes) -> str:
    """上游 /tv 返回一张图，图后面是 ** + base64(JSON)；也兼容直接返回 JSON。"""
    text = data.decode("utf-8-sig", "replace")
    stripped = text.lstrip()
    if stripped.startswith("{"):
        return stripped
    marker = text.rfind("**")
    if marker < 0:
        raise ValueError("响应里没有 ** 标记，格式可能变了")
    b64 = re.sub(r"\s+", "", text[marker + 2 :])
    return base64.b64decode(b64).decode("utf-8-sig")


def discover_candidates():
    """先读导航页，找出当前的主入口 / 备用入口；读不到就用兜底地址。"""
    good, other = [], []

    for page in NAV_PAGES:
        try:
            page_html = fetch(page).decode("utf-8", "replace")
        except Exception as exc:  # noqa: BLE001
            print("导航页失败:", page, "-", exc)
            continue

        parser = NavParser()
        try:
            parser.feed(page_html)
        except Exception as exc:  # noqa: BLE001
            print("导航页解析失败:", page, "-", exc)
            continue

        print(f"导航页 OK: {page}（{len(parser.links)} 个入口）")
        for label, url in parser.links:
            print("   ", label, "->", url)
            if any(word in label for word in ("饭太硬", "备用", "江苏", "福建")):
                good.append(url)
            else:
                other.append(url)

    for mirror in MIRROR_PAGES:
        try:
            text = fetch(mirror).decode("utf-8", "replace")
        except Exception as exc:  # noqa: BLE001
            print("聚合页失败:", mirror, "-", exc)
            continue
        found = re.findall(r"https?://[^\s`\"'<>)\]]+", text)
        for link in found:
            if "xn--sss604efuw" in link or "饭太硬" in link:
                print("聚合页线索:", link)
                good.append(link)

    return list(dict.fromkeys(good + FALLBACK_URLS + other + MIRROR_CONFIGS))


def build_config(raw: str, source_url: str):
    # 去掉整行 // 注释（上游配置里有注释，标准 JSON 解析器不吃）
    clean = re.sub(r"(?m)^\s*//.*(?:\r?\n|$)", "", raw)
    obj = json.loads(clean)

    spider = obj.get("spider")
    if not isinstance(spider, str) or not spider:
        raise ValueError("配置里没有 spider 爬虫包")
    if not spider.startswith("http"):
        # 镜像配置用的是相对路径，按配置地址补全成绝对地址
        obj["spider"] = urllib.parse.urljoin(source_url, spider)

    kept = [s for s in obj.get("sites", []) if s.get("key") in KEEP]
    if len(kept) < 5:
        raise ValueError(f"只匹配到 {len(kept)} 个站点，可能不是饭太硬的配置或者结构变了")

    for site in kept:
        if site.get("key") in ("ZPan", "JPan"):
            site["quickSearch"] = 1

    obj["sites"] = kept
    obj.pop("lives", None)  # 不要直播
    return obj, kept


def freeze_spider(spider: str) -> str:
    """把远程爬虫包下载存到仓库里，并把 spider 改成指向仓库里的相对路径。"""
    url, sep, expected = spider.partition(";md5;")
    data = fetch(url)
    actual = hashlib.md5(data).hexdigest()
    if sep and expected.strip().lower() != actual:
        raise ValueError(f"爬虫包 md5 不对: 期望 {expected.strip()} 实际 {actual}")
    (HERE / SPIDER_FILE).write_bytes(data)
    print(f"爬虫包已存到仓库: {SPIDER_FILE} ({len(data)} 字节, md5 {actual})")
    return f"./{SPIDER_FILE};md5;{actual}"


def load_previous_extras():
    """上一次成功写进配置里的额外站点（源拉不到时用来保持原样）。"""
    path = HERE / "fty-quark-lite.json"
    if not path.exists():
        return []
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
        return [s for s in old.get("sites", []) if s.get("key") in EXTRA_SOURCES["keys"]]
    except Exception:
        return []


def add_extra_sources(obj):
    """从王二小的配置里拿 5 个综合盘搜站，各自挂上王二小的 jar（站点级 jar 覆盖）。"""
    keys = EXTRA_SOURCES["keys"]
    for url in EXTRA_SOURCES["config_urls"]:
        try:
            cfg = json.loads(fetch(url).decode("utf-8-sig", "replace"))
            found = [s for s in cfg.get("sites", []) if s.get("key") in keys]
            if len(found) < 3:
                raise ValueError(f"只找到 {len(found)} 个盘搜站")

            jar_url, sep, expected = str(cfg.get("spider", "")).partition(";md5;")
            if not jar_url.startswith("http"):
                jar_url = urllib.parse.urljoin(url, jar_url)
            data = fetch(jar_url)
            actual = hashlib.md5(data).hexdigest()
            if sep and expected.strip().lower() != actual:
                raise ValueError("王二小爬虫包 md5 不对")
            (HERE / EXTRA_SOURCES["jar_file"]).write_bytes(data)

            for site in found:
                site["jar"] = f"./{EXTRA_SOURCES['jar_file']};md5;{actual}"
            obj["sites"].extend(found)
            print(f"额外来源 {EXTRA_SOURCES['name']}: 加了 {len(found)} 个盘搜站")
            return
        except Exception as exc:  # noqa: BLE001
            print("额外来源失败:", url, "-", exc)

    old = load_previous_extras()
    if old:
        obj["sites"].extend(old)
        print(f"额外来源这次没拉成，保留上一次的 {len(old)} 个盘搜站")


def main() -> int:
    candidates = discover_candidates()
    if not candidates:
        print("没有可尝试的地址")
        return 1

    for url in candidates:
        try:
            raw = decode_config(fetch(url))
            obj, kept = build_config(raw, url)
            obj["spider"] = freeze_spider(obj["spider"])
            add_extra_sources(obj)
        except Exception as exc:  # noqa: BLE001
            print("候选不可用:", url, "-", exc)
            continue

        out = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
        (HERE / "fty-quark-lite.json").write_text(out, encoding="utf-8")
        (HERE / "fty-quark-lite.txt").write_text(out, encoding="utf-8")

        print("更新成功，用的是:", url)
        print(f"已生成: {len(kept)} 个站点")
        for site in kept:
            print("   ", site.get("name"), f"[{site.get('key')}]")
        return 0

    print("所有候选地址都失败；旧文件保留不动")
    return 1


if __name__ == "__main__":
    sys.exit(main())
