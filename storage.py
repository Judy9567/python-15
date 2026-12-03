import json
import os

from verify import normalize_text


def load_json(path, default):
    """讀取 UTF-8 JSON；檔案不存在時回傳呼叫端提供的預設值。"""
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    return default


def save_json(path, data):
    """以 UTF-8 儲存 JSON，保留中文並使用兩格縮排。"""
    # 明確指定編碼與輸出格式，讓儲存的檔案可直接閱讀。
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def make_source_key(notice, source_text):
    """用原文或圖片證據的開頭加截止日，建立公告判重用的字串。"""
    deadline = notice["deadline"]
    if deadline is None:
        deadline = "none"

    if source_text is None:
        # 圖片輸入沒有原文；證據句為 None 時才改用標題。
        evidence = notice["deadline_evidence"]
        if evidence is None:
            evidence = notice["title"]
        prefix = normalize_text(evidence)[:30]
    else:
        # 文字輸入取正規化後的前 50 個字。
        prefix = normalize_text(source_text)[:50]

    return prefix + "|" + deadline


def add_notice(notices, notice, today):
    """判斷來源是否重複，否則依現有最大編號新增公告。"""
    max_id = 0
    for existing in notices:
        # 來源鍵相同代表公告已存在，直接保留原清單。
        if existing["source_key"] == notice["source_key"]:
            return notices

        # ID 格式為 n 加三位數，取 n 後面的數字比較大小。
        current_id = int(existing["id"][1:])
        if current_id > max_id:
            max_id = current_id

    # 新編號至少補成三位數，再加上 n 前綴。
    new_id = str(max_id + 1)
    while len(new_id) < 3:
        new_id = "0" + new_id
    notice["id"] = "n" + new_id
    notice["added_on"] = today
    notices.append(notice)
    return notices


def remove_notice(notices, notice_id):
    """回傳不含指定編號的新清單，不修改原清單。"""
    result = []
    for notice in notices:
        # 只保留編號不同的公告，原本的 notices 不會被改動。
        if notice.get("id") != notice_id:
            result.append(notice)
    return result
