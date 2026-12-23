import os
import re
import sys
import requests
from PyQt5.QtCore import QThread, pyqtSignal
from . import config

# ---- 解密模块（decrypt_yq.py 位于项目根目录）----
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
try:
    import decrypt_yq
except ImportError:  # 解密模块缺失时降级为仅下载
    decrypt_yq = None

# ---- 新站接口 ----
DETAIL_API = "https://pcwallpaper.zhhainiao.com/wallpaper/live/detail"
LIST_API = "https://pcwallpaper.zhhainiao.com/wallpaper/static/list"


class spider(QThread):
    headers = config.config.headers
    finished = pyqtSignal(str)
    # 进度信号：必须用信号跨线程传，直接在工作线程里操作 QTextBrowser
    # 会触发 "Cannot queue arguments of type 'QTextCursor'"。
    progress = pyqtSignal(str)

    def __init__(self, path, func, widget=None, callback=None, url=None, keyword=None, page=1):
        super().__init__()
        self.url = url
        self.path = path
        self.keyword = keyword
        self.func = func
        self.page = page
        self.callback = callback
        self.widget = widget

    # ---------- 工具方法 ----------
    @staticmethod
    def _extract_wid(text):
        """支持三种输入：完整链接 / dwid=766338 / 纯数字 766338"""
        if text is None:
            return None
        s = str(text).strip()
        m = re.search(r'(?:dwid|wid)=(\d+)', s)
        if m:
            return int(m.group(1))
        if s.isdigit():
            return int(s)
        m = re.search(r'(\d{4,})', s)
        return int(m.group(1)) if m else None

    @staticmethod
    def _normalize_dir(path):
        """把界面传来的保存路径归一化。

        空串 / 单独的 '/' 在 Windows 上会被解析成当前盘根目录（D:\\），
        这是之前文件全落到 D 盘根目录的原因。空路径统一回退到默认目录。
        """
        p = (path or "").strip()
        if not p or p in ("/", "\\", "//"):
            p = os.path.join(os.path.expanduser("~"), "Downloads", "元气壁纸")
        # 去掉末尾多余的分隔符（保留盘符根，如 D:\\）
        p = os.path.normpath(p)
        return p

    @staticmethod
    def _safe_name(name, fallback):
        """清理文件名里的非法字符"""
        name = (name or fallback or "wallpaper").strip()
        for ch in '\\/:*?"<>|\r\n\t':
            name = name.replace(ch, "_")
        return name[:120] or "wallpaper"

    # ---------- 接口层 ----------
    def GetDetail(self, wid):
        """请求详情接口，返回 data 字典"""
        payload = {"wid": int(wid), "common": {"player_version": 0}}
        resp = requests.post(DETAIL_API, headers=self.headers, json=payload, timeout=20)
        resp.raise_for_status()
        data = resp.json()

        common = data.get("resp_common") or {}
        ret = common.get("ret", common.get("code", 0))
        if ret not in (0, "0", None):
            raise RuntimeError("接口返回异常: {}".format(common))

        d = data.get("data")
        if not isinstance(d, dict):
            raise RuntimeError("接口未返回 data 字段，可能 wid 无效")
        return d

    @staticmethod
    def _pick_media(d):
        """从详情字典里挑出可下载的直链，返回 (url, ext, is_preview)。

        scene 类型（wtype=1 / format=scene）的 video 字段是 .cwp 场景包，
        不是 mp4。这类壁纸照常下载，只是保留 .cwp 扩展名。
        """
        fmt = (d.get("format") or "").lower()
        wtype = d.get("wtype")
        is_scene = fmt == "scene" or wtype == 1

        if is_scene:
            raw = d.get("video_2k") or d.get("video_4k") or d.get("video") or ""
            if raw:
                ext = ".cwp" if raw.lower().split("?")[0].endswith(".cwp") else ".zip"
                return raw, ext, False
            return "", "", False

        url = (
            d.get("video_4k")
            or d.get("video_2k")
            or d.get("video_1920")
            or d.get("video")
        )
        if not url:
            return "", "", False
        low = url.lower().split("?")[0]
        ext = ".cwp" if low.endswith(".cwp") else (".zip" if low.endswith(".zip") else ".mp4")
        return url, ext, False

    def GetVideo(self, url):
        """返回 (视频直链, 标题)。url 可以是链接也可以是纯 wid"""
        wid = self._extract_wid(url)
        if wid is None:
            raise ValueError("无法从输入中解析出 wid: {}".format(url))

        d = self.GetDetail(wid)
        video_url, ext, is_preview = self._pick_media(d)
        if not video_url:
            raise RuntimeError("该壁纸没有可下载的视频: {}".format(d.get("wname") or wid))

        name = self._safe_name(d.get("wname"), "wallpaper_{}".format(wid))
        return video_url, name

    # ---------- 解密层 ----------
    @staticmethod
    def _decrypt_inplace(filename):
        """下载完成后就地解密 kdesk 加密的 mp4。XOR 自反，解密后覆盖原文件。

        解密失败不抛异常：文件保留密文原样，只打印警告，避免整次下载被判失败。
        """
        if decrypt_yq is None:
            print("[警告] 未找到 decrypt_yq.py，跳过解密: {}".format(filename))
            return filename
        try:
            with open(filename, "rb") as f:
                data = f.read()
            if not decrypt_yq.is_encrypted(data):
                return filename  # 已是明文 MP4，不动
            plain = decrypt_yq.xor_key(data)
            if plain[4:8] != b"ftyp":
                print("[警告] 解密结果缺少 ftyp，保留原文件: {}".format(filename))
                return filename
            with open(filename, "wb") as f:
                f.write(plain)
            print("[解密] {}".format(filename))
        except Exception as e:
            print("[警告] 解密失败，保留原文件: {}: {}".format(filename, e))
        return filename

    # ---------- 下载层 ----------
    def DownloadVideo(self, url, path, data, name):
        """把已下载的 bytes 写入磁盘（保留原方法，供外部调用）"""
        path = self._normalize_dir(path)
        if not os.path.isdir(path):
            os.makedirs(path, exist_ok=True)
        filename = os.path.join(path, self._safe_name(name, "wallpaper") + ".mp4")
        with open(filename, mode="wb") as f:
            f.write(data)
        return self._decrypt_inplace(filename)

    def _download_stream(self, video_url, path, name, ext=".mp4"):
        """流式分块下载，避免 4K 大文件撑爆内存"""
        path = self._normalize_dir(path)
        if not os.path.isdir(path):
            os.makedirs(path, exist_ok=True)
        filename = os.path.join(path, self._safe_name(name, "wallpaper") + ext)

        dl_headers = {
            "User-Agent": self.headers.get("user-agent", "Mozilla/5.0"),
            "Referer": "https://wp.cheetahfun.com/",
        }
        with requests.get(video_url, headers=dl_headers, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(filename, "wb") as f:
                for chunk in r.iter_content(chunk_size=512 * 1024):
                    if chunk:
                        f.write(chunk)
        return self._decrypt_inplace(filename)

    def DownloadLinkVideo(self, url, path):
        """下载单个壁纸，返回完成提示"""
        video_url, name = self.GetVideo(url)
        ext = ".cwp" if video_url.lower().split("?")[0].endswith(".cwp") else ".mp4"
        self._download_stream(video_url, path, name, ext)
        return "{}{} Done!".format(name, ext)

    # ---------- 搜索批量下载 ----------
    def GetSearchVideo(self, keyword, page=1):
        """按关键词搜索并逐个产出 (直链, 标题)"""
        payload = {
            "login_info": {},
            "keyword": keyword,
            "page": int(page),
            "page_size": 24,
            "common": {"platform": "pc", "client_version": "1.0.0"},
        }
        resp = requests.post(LIST_API, headers=self.headers, json=payload, timeout=20)
        resp.raise_for_status()
        data = resp.json()

        items = ((data.get("data") or {}).get("list")) or []
        if not items:
            print("搜索接口未返回列表，可能字段名不符，请抓包核对 LIST_API 的请求体")
            return

        for it in items:
            wid = it.get("wid") or it.get("id")
            if not wid:
                continue
            try:
                d = self.GetDetail(wid)
            except Exception as e:
                print("跳过 {}: {}".format(wid, e))
                continue
            video_url, ext, is_preview = self._pick_media(d)
            if not video_url:
                continue
            yield video_url, self._safe_name(d.get("wname"), "wallpaper_{}".format(wid)), ext

    def DownloadSearchVideo(self, keyword, path, callback=None, page=1):
        count = 0
        for video_url, name, ext in self.GetSearchVideo(keyword, page):
            try:
                self._download_stream(video_url, path, name, ext)
            except Exception as e:
                msg = "{}{} 失败: {}".format(name, ext, e)
                print(msg)
                self.progress.emit(msg)
                continue
            count += 1
            msg = "{}{} Done!".format(name, ext)
            self.progress.emit(msg)
        if count == 0:
            return "未搜索到壁纸，请更换关键词或减少页数"
        return "共下载 {} 个".format(count)

    # ---------- 线程入口 ----------
    def run(self):
        try:
            if self.func == 0:
                result = self.DownloadLinkVideo(self.url, self.path)
                self.finished.emit(result)
            elif self.func == 1:
                result = self.DownloadSearchVideo(self.keyword, self.path, self.callback, self.page)
                self.finished.emit(result)
            else:
                self.finished.emit("未知任务类型: {}".format(self.func))
        except Exception as e:
            msg = "下载失败: {}".format(e)
            print(msg)
            self.progress.emit(msg)
            self.finished.emit(msg)