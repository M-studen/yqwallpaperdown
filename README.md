# 元气壁纸下载器

![](https://pic.imgdb.cn/item/64e1e6c8661c6c8e54245be8.png)

元气桌面动态壁纸下载工具，支持按链接 / `wid` 下载单个壁纸，也支持按关键词批量搜索下载。下载完成后自动解密，落盘即为可播放的 MP4。

本项目基于原仓库 [M-studen/yqwallpaperdown](https://github.com/M-studen/yqwallpaperdown) 修改，原仓库使用 Python 编写、PyQt5 构建界面。

## 功能

- 输入壁纸链接、`wid` 或 `dwid`，下载单个动态壁纸
- 输入关键词，按页批量搜索并下载
- 下载完成后自动解密，落盘即为可播放的 MP4
- 浅色 / 深色两套主题，字号放大，保存路径校验
- 底部运行日志，实时显示下载进度

## 运行

```bash
pip install requests PyQt5
python main.py
```

界面说明：

1. 顶部下拉框选择模式：`输入链接` 或 `输入搜索关键词`
2. 点击“浏览”选择保存文件夹（未选择时会弹窗提示，不会自动落到默认目录）
3. 点击“开始下载”，进度写入底部日志区

---

## 原理

### 一、接口

旧版站点 `bizhi.cheetahfun.com` 的 HTML 解析已失效，新版改为两个 JSON 接口：

**详情接口**

```
POST https://pcwallpaper.zhhainiao.com/wallpaper/live/detail
Content-Type: application/json;charset=UTF-8
Origin: https://wp.cheetahfun.com
Referer: https://wp.cheetahfun.com/
x-cf-platform: webview
x-cf-device-id: <设备ID>

{"wid": 766338, "common": {"player_version": 0}}
```

返回 `resp_common` 和 `data`，`data` 中与下载相关的字段：

| 字段 | 说明 |
| --- | --- |
| `wid` | 壁纸 ID |
| `wname` | 标题 |
| `resolution` | 分辨率，如 `3840*2160` |
| `video_4k` / `video_2k` / `video_1920` / `video` | 各清晰度直链，按 4K > 2K > 1080p > 默认 的顺序取 |
| `format` | `MP4` 或 `scene` |
| `wtype` | `0` 为视频壁纸，`1` 为场景壁纸 |

**列表接口**

```
POST https://pcwallpaper.zhhainiao.com/wallpaper/static/list

{"login_info": {}, "keyword": "原神", "page": 1, "page_size": 24,
 "common": {"platform": "pc", "client_version": "1.0.0"}}
```

返回 `data.list`，每项含 `id`（即 `wid`）和 `wname`，逐个拿 `id` 去调详情接口即可。

两个接口都无需鉴权，直链公开可访问。

### 二、壁纸类型

列表接口返回的条目里混着两种壁纸：

- `wtype=0` / `format=MP4`：真正的视频壁纸，直链是 `.mp4`
- `wtype=1` / `format=scene`：场景壁纸，直链是 `.zip` 场景包

早期版本一律按 `.mp4` 保存，导致场景壁纸下载后文件头是 `50 4b 03 04`（PK），播放器打不开。现在按 `format` 和直链后缀判断真实扩展名，scene 存成 `.zip`。

### 三、加密与解密

新版接口下发的 `.mp4` 并不是标准 MP4。前 32 字节：

```
hex:   64 6a 6b 18 40 50 1d 16 09 41 5d 5e 6a 73 68 68
       0d 19 04 55 4f 57 0b 54 01 44 51 02 07 03 5e 59
ascii: d  j  k  \x18 @  P ...
```

标准 MP4 应以 `00 00 00 xx 66 74 79 70`（`ftyp`）开头，这里没有。逆向客户端 `cfwpen.dll` / `kwpplayer.dll` 后确认：

- **算法**：全文件按 16 字节密钥循环 XOR，从第 0 字节开始，无头部偏移
- **密钥**：`` djk8&$df`223jsjh ``（16 字节 ASCII，取自客户端 DLL 中的字符串）
- **特征**：密文前 3 字节为 ASCII `djk`（即密钥前 3 字节 XOR 明文 `00 00 00`）
- **结果**：解密后为完整 MP4，`ftypisom` ... `mdat` ... `moov`

公式：

```
out[i] = in[i] ^ key[i % 16]
```

XOR 自反，同一个函数即可加密 / 解密。实现上不逐字节索引，而是把密钥重复到与数据等长后整体异或：

```python
rep = (key * (len(data) // len(key) + 1))[:len(data)]
x = int.from_bytes(data, "big") ^ int.from_bytes(rep, "big")
return x.to_bytes(len(data), "big")
```

`Spider._decrypt_inplace()` 在下载完成后自动判断并就地解密；解密失败只打印警告并保留原文件，不会让整次下载失败。

### 四、下载流程

```
输入链接 / 关键词
      ↓
详情接口 / 列表接口 → 取 video_4k 等直链
      ↓
流式分块下载（512 KB）到所选目录
      ↓
判断是否 kdesk 加密格式（前 3 字节 djk）
      ↓
是 → XOR 解密并覆盖；否 → 保留原样
      ↓
日志输出结果
```

### 五、界面

- 字号用 `QFont` 显式设置到每个控件，不依赖 QSS 的 `font-size`（部分 Windows 环境下会被系统字体覆盖）
- `theme.py` 提供浅色 / 深色两套配色，启动时读取 Windows `AppsUseLightTheme` 决定初始主题
- 下载进度通过 `pyqtSignal` 跨线程送到主线程，避免在工作线程里直接操作界面控件

---

## 说明

- 解密密钥来自客户端 DLL 中的字符串，属于对客户端行为的还原，仅用于下载自己有权获取的壁纸。
- 动态壁纸软件推荐 [lively wallpaper](https://github.com/rocksdanister/lively)，是一款开源的壁纸软件。
