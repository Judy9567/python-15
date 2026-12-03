# ai_extract.py
# 組員 A：AI 公告擷取、圖片輸入、英文摘要與示範資料讀取
# API 金鑰、端點及模型名稱請放在專案根目錄 .env，不要寫進程式。

import os
import json
import base64
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = BASE_DIR / "data" / "samples"


def build_prompt(notice_text, tags, today):
    """依 spec.md 第 6 節建立公告擷取提示詞。"""
    prompt = """你是校園公告整理助手。請只根據下方公告原文，整理成 JSON。

規則：
1. 只輸出 JSON，不要任何說明文字或 ``` 標記。
2. 欄位：title, summary, summary_en, actions, deadline, deadline_time,
   deadline_evidence, other_dates, location, source_office, audience（含
   all_students, degree, grade, college, special, departments, note）。
3. summary 用一句白話，30 字以內。summary_en 用簡明英文摘要；若無法確定則填 null。
   actions 最多 5 項，每項以動詞開頭。
4. deadline 是「學生必須完成動作（報名、繳交、申請）的最後期限」，格式 YYYY-MM-DD；
   有多個期限時取最早的。民國年加 1911 換成西元。
   原文沒寫年份時，取今天（""" + str(today) + """）之後最近的那一天。
5. other_dates：原文中其他和學生有關的日期（例如說明會、公告名單、活動日），
   每筆含 date、label、evidence，最多 5 筆，不要重複放 deadline。
6. deadline_evidence、other_dates 的 evidence、audience.note 必須從原文「逐字複製」，
   不可改寫、不可增減字、不可合併兩句。
7. audience 的 degree、grade、college、special 只能從以下清單挑選，沒有對應就留空清單：
   """ + json.dumps(tags, ensure_ascii=False) + """
   年級範圍要展開，例如「大三以上」填 ["三年級", "四年級", "延修生"]。
8. departments 填原文出現的系所全名。
9. 原文沒有提到的欄位一律填 null 或 []。不要用常識補充原文沒有的資訊。
10. 若公告是圖片：先讀出圖中的文字再整理。看不清楚、被遮住或裁掉的字一律填 null，
    不要猜。證據句抄出圖中的原句。

公告原文：
""" + str(notice_text)
    return prompt


def call_ai(prompt):
    """文字輸入時呼叫 AI；未設定金鑰或服務失敗時回傳 None。"""
    try:
        provider = os.getenv("AI_PROVIDER", "openai").strip().lower()
        api_key = os.getenv("AI_API_KEY", "").strip()
        model = os.getenv("AI_MODEL", "").strip()
        endpoint = os.getenv("AI_ENDPOINT", "").strip()
        api_version = os.getenv("AZURE_API_VERSION", "2024-10-21").strip()

        if api_key == "" or model == "":
            return None

        if provider == "azure":
            from openai import AzureOpenAI
            if endpoint == "":
                return None
            client = AzureOpenAI(
                api_key=api_key,
                azure_endpoint=endpoint,
                api_version=api_version
            )
        else:
            from openai import OpenAI
            if endpoint != "":
                client = OpenAI(api_key=api_key, base_url=endpoint)
            else:
                client = OpenAI(api_key=api_key)

        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0
        )
        return response.choices[0].message.content
    except Exception:
        return None


def call_ai_with_image(prompt, image_bytes, mime_type):
    """圖片輸入時將圖片轉成 base64 data URL 一起送出。"""
    try:
        provider = os.getenv("AI_PROVIDER", "openai").strip().lower()
        api_key = os.getenv("AI_API_KEY", "").strip()
        model = os.getenv("AI_MODEL", "").strip()
        endpoint = os.getenv("AI_ENDPOINT", "").strip()
        api_version = os.getenv("AZURE_API_VERSION", "2024-10-21").strip()

        if api_key == "" or model == "" or image_bytes is None:
            return None

        image_base64 = base64.b64encode(image_bytes).decode("utf-8")
        image_url = "data:" + mime_type + ";base64," + image_base64

        if provider == "azure":
            from openai import AzureOpenAI
            if endpoint == "":
                return None
            client = AzureOpenAI(
                api_key=api_key,
                azure_endpoint=endpoint,
                api_version=api_version
            )
        else:
            from openai import OpenAI
            if endpoint != "":
                client = OpenAI(api_key=api_key, base_url=endpoint)
            else:
                client = OpenAI(api_key=api_key)

        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_url}}
                    ]
                }
            ],
            temperature=0
        )
        return response.choices[0].message.content
    except Exception:
        return None


def parse_ai_result(raw_text):
    """去除 Markdown code fence，解析 JSON，並補齊規格欄位。"""
    if raw_text is None or raw_text == "":
        return None

    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) > 0:
            lines = lines[1:]
        if len(lines) > 0 and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

    try:
        result = json.loads(cleaned)
    except Exception:
        return None

    if not isinstance(result, dict):
        return None

    fields = [
        "title", "summary", "summary_en", "deadline", "deadline_time",
        "deadline_evidence", "location", "source_office"
    ]
    for field in fields:
        if field not in result:
            result[field] = None

    if "actions" not in result or not isinstance(result["actions"], list):
        result["actions"] = []
    if "other_dates" not in result or not isinstance(result["other_dates"], list):
        result["other_dates"] = []

    for item in result["other_dates"]:
        if isinstance(item, dict):
            if "date" not in item:
                item["date"] = None
            if "label" not in item:
                item["label"] = None
            if "evidence" not in item:
                item["evidence"] = None

    if "audience" not in result or not isinstance(result["audience"], dict):
        result["audience"] = {}

    audience_fields = [
        "all_students", "degree", "grade", "college", "special",
        "departments", "note"
    ]
    for field in audience_fields:
        if field not in result["audience"]:
            if field in ["degree", "grade", "college", "special", "departments"]:
                result["audience"][field] = []
            elif field == "all_students":
                result["audience"][field] = False
            else:
                result["audience"][field] = None

    return result


def extract_notice(notice_text, tags, today):
    """文字輸入：建立提示詞、呼叫 AI、解析 JSON。"""
    prompt = build_prompt(notice_text, tags, today)
    raw_text = call_ai(prompt)
    if raw_text is None:
        return None
    return parse_ai_result(raw_text)


def check_image(file_name, size_bytes):
    """只接受 png、jpg、jpeg，且檔案不得超過 5 MB。"""
    extension = str(file_name).lower().split(".")[-1]
    if extension not in ["png", "jpg", "jpeg"]:
        return {"ok": False, "reason": "圖片格式只接受 PNG、JPG 或 JPEG"}
    if size_bytes > 5 * 1024 * 1024:
        return {"ok": False, "reason": "圖片大小不可超過 5 MB"}
    return {"ok": True, "reason": ""}


def extract_notice_from_image(image_bytes, mime_type, tags, today):
    """圖片輸入：圖片只留在記憶體，不寫入檔案。"""
    prompt = build_prompt("（公告內容見附圖）", tags, today)
    raw_text = call_ai_with_image(prompt, image_bytes, mime_type)
    if raw_text is None:
        return None
    return parse_ai_result(raw_text)


def load_sample(name):
    """讀取 data/samples/ 下的示範文字或圖片，以及對應預存 JSON。"""
    result_path = SAMPLE_DIR / (name + ".json")
    if not result_path.exists():
        return None

    with open(result_path, "r", encoding="utf-8") as file:
        result = json.load(file)

    text_path = SAMPLE_DIR / (name + ".txt")
    image_path_png = SAMPLE_DIR / (name + ".png")
    image_path_jpg = SAMPLE_DIR / (name + ".jpg")
    image_path_jpeg = SAMPLE_DIR / (name + ".jpeg")

    content = None
    if text_path.exists():
        with open(text_path, "r", encoding="utf-8") as file:
            content = file.read()
    elif image_path_png.exists():
        with open(image_path_png, "rb") as file:
            content = file.read()
    elif image_path_jpg.exists():
        with open(image_path_jpg, "rb") as file:
            content = file.read()
    elif image_path_jpeg.exists():
        with open(image_path_jpeg, "rb") as file:
            content = file.read()

    return {"content": content, "result": result}
