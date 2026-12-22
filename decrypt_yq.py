#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
元气桌面 (kdesk) 动态壁纸 .mp4 解密器
------------------------------------
加密方式: 全文件按 16 字节密钥循环 XOR (无头部偏移, 从第 0 字节开始)
密钥:     djk8&$df`223jsjh   (16 字节, 取自 cfwpen.dll / kwpplayer.dll)
特征:     密文前 3 字节为 ASCII "djk" (即密钥前 3 字节 XOR 明文 00 00 00)
          解密后为完整 MP4: ftypisom ... mdat ... moov (Lavf61.1.100)

用法:
    python decrypt_yq.py <输入.mp4> [输出.mp4]
    python decrypt_yq.py <目录>            # 批量处理目录下所有 .mp4
"""
import os
import sys

KEY = b"djk8&$df`223jsjh"
MAGIC = b"djk"


def is_encrypted(data):
    """判断 bytes 是否为 kdesk 加密的 mp4。"""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return False
    data = bytes(data[:8])
    return data[:3] == MAGIC and data[4:8] != b"ftyp"


def xor_key(data, key=KEY):
    """16 字节循环 XOR。XOR 自反, 同一函数即可加密/解密。

    用大整数异或实现: 先把密钥重复到与数据等长, 再整体异或,
    避免逐字节索引 (也不会出现 int ^= bytes 的类型错误)。
    """
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("xor_key 需要 bytes, 收到 {}".format(type(data).__name__))
    data = bytes(data)
    if not data:
        return b""
    if not isinstance(key, (bytes, bytearray)):
        raise TypeError("key 需要 bytes, 收到 {}".format(type(key).__name__))
    key = bytes(key)
    if not key:
        raise ValueError("key 不能为空")
    n = len(key)
    rep = (key * (len(data) // n + 1))[:len(data)]
    x = int.from_bytes(data, "big") ^ int.from_bytes(rep, "big")
    return x.to_bytes(len(data), "big")


# 兼容旧调用名
decrypt_bytes = xor_key
decrypt_fast = xor_key


def decrypt_file(src, dst=None):
    with open(src, "rb") as f:
        data = f.read()
    if not is_encrypted(data):
        print("[跳过] 不是 kdesk 加密格式: {}".format(src))
        return src
    plain = xor_key(data)
    if plain[4:8] != b"ftyp":
        print("[警告] 解密后不是 MP4 (ftyp 缺失): {}".format(src))
    if dst is None:
        base, ext = os.path.splitext(src)
        dst = base + ".dec" + (ext or ".mp4")
    with open(dst, "wb") as f:
        f.write(plain)
    print("[OK] {} -> {}  ({} bytes)".format(src, dst, len(data)))
    return dst


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    target = sys.argv[1]
    if os.path.isdir(target):
        for name in sorted(os.listdir(target)):
            if name.lower().endswith(".mp4"):
                decrypt_file(os.path.join(target, name))
    else:
        decrypt_file(target, sys.argv[2] if len(sys.argv) > 2 else None)


if __name__ == "__main__":
    main()
