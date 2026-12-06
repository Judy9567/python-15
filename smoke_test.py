# smoke_test.py：一次檢查整個系統跑不跑得動
# 放在專案根目錄（有 app.py 的那一層），執行：python smoke_test.py
# 不需要 AI 金鑰；.env 有填金鑰時，會多測一次真的 AI 呼叫。
# 測試用的「今天」固定是 2026-12-01，結果才不會隨日期改變。

import copy
import json
import os
import sys
import tempfile

TODAY = "2026-12-01"
results = {"pass": 0, "fail": 0, "skip": 0}


def check(name, ok, detail=""):
    if ok:
        results["pass"] += 1
        print("  ✅ " + name)
    else:
        results["fail"] += 1
        print("  ❌ " + name + ("　→ " + detail if detail else ""))


def skip(name, why):
    results["skip"] += 1
    print("  ⏭️  " + name + "（略過：" + why + "）")


def section(title):
    print("\n【" + title + "】")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------- 0. 載入模組
section("0. 載入模組")
modules = {}
for name in ["storage", "verify", "relevance", "calendar_tools", "ai_extract"]:
    try:
        modules[name] = __import__(name)
        check("import " + name, True)
    except Exception as e:
        hint = str(e)
        if name == "ai_extract" and os.path.exists("ai_exteact.py"):
            hint = "找不到 ai_extract.py：檔名拼成 ai_exteact.py 了，要改名"
        check("import " + name, False, hint)

for path in ["data/tags.json", "data/samples/notice_01.json", "data/samples/notice_01.txt", "requirements.txt"]:
    check("檔案存在：" + path, os.path.exists(path))
if os.path.exists("requirements.txt"):
    req = read("requirements.txt")
    check("requirements.txt 有 openai（AI 呼叫要用）", "openai" in req, "在 requirements.txt 加一行 openai")

if "storage" not in modules or "verify" not in modules:
    print("\n基本模組載入失敗，先修好上面的 ❌ 再執行。")
    sys.exit(1)

storage = modules["storage"]
verify = modules["verify"]
tags = storage.load_json("data/tags.json", {})
sample = storage.load_json("data/samples/notice_01.json", {})
source_text = read("data/samples/notice_01.txt")


def fresh():
    return copy.deepcopy(sample)


# ---------------------------------------------------------------- 1. 查證
section("1. 查證（verify.py）")
n = verify.verify_notice(fresh(), source_text, TODAY)
c = n.get("checks", {})
check("正確的截止日 → ok", c.get("deadline", {}).get("status") == "ok", str(c.get("deadline")))
others = c.get("other_dates", [])
check("兩個其他日期都 → ok", len(others) == 2 and others[0]["status"] == "ok" and others[1]["status"] == "ok", str(others))
check("對象描述 → ok", c.get("audience", {}).get("status") == "ok", str(c.get("audience")))
check("needs_review 為 False", c.get("needs_review") is False, str(c.get("needs_review")))

t = fresh()
t["deadline_evidence"] = "報名截止日為 12 月 4 日晚上 11 點 59 分"
r = verify.verify_notice(t, source_text, TODAY)["checks"]
check("證據句被改寫 → warn", r["deadline"]["status"] == "warn", str(r["deadline"]))
check("證據句被改寫 → needs_review 為 True", r["needs_review"] is True)

t = fresh()
t["deadline"] = "2026-12-14"
r = verify.verify_notice(t, source_text, TODAY)["checks"]
check("日期抓錯成 12/14 → warn", r["deadline"]["status"] == "warn", str(r["deadline"]))

t = fresh()
t["deadline"] = "2025-12-04"
r = verify.verify_notice(t, source_text, TODAY)["checks"]
check("年份推成 2025 → warn", r["deadline"]["status"] == "warn", str(r["deadline"]))

t = fresh()
t["deadline"] = None
t["deadline_evidence"] = None
r = verify.verify_notice(t, source_text, TODAY)["checks"]
check("沒寫截止日 → missing", r["deadline"]["status"] == "missing", str(r["deadline"]))

r = verify.verify_notice(fresh(), None, TODAY)["checks"]
check("圖片輸入（沒有原文）→ warn", r["deadline"]["status"] == "warn" and r["needs_review"] is True, str(r["deadline"]))

# ---------------------------------------------------------------- 2. 相關性
section("2. 跟我有關嗎（relevance.py）")
if "relevance" in modules:
    rel = modules["relevance"]
    base = {"degree": "大學部", "grade": "二年級", "college": "理學院", "department": "物理學系", "special": [], "special_none": False}

    def notice_with(audience, audience_status):
        t = fresh()
        aud = {"all_students": False, "degree": [], "grade": [], "college": [], "special": [], "departments": [], "note": "測試"}
        for k in audience:
            aud[k] = audience[k]
        t["audience"] = aud
        t["checks"] = {"deadline": {"status": "ok", "note": ""}, "other_dates": [], "audience": {"status": audience_status, "note": ""}, "needs_review": False}
        return t

    def level(notice, profile):
        return rel.check_relevance(notice, profile)

    p = copy.deepcopy(base); p["degree"] = ""
    r = level(notice_with({"all_students": True}, "ok"), p)
    check("沒設定身分 → 未設定", r["level"] == "未設定", str(r))

    r = level(notice_with({"all_students": True}, "ok"), base)
    check("全校在學生 → 有關", r["level"] == "有關", str(r))

    r = level(notice_with({"degree": ["碩士班"]}, "ok"), base)
    check("限碩士班、我是大學部 → 無關", r["level"] == "無關", str(r))

    r = level(notice_with({"degree": ["大學部"], "grade": ["三年級", "四年級", "延修生"]}, "ok"), base)
    check("限大三以上、我是大二 → 無關", r["level"] == "無關", str(r))

    r = level(notice_with({"special": ["住宿生"]}, "ok"), base)
    check("限住宿生、我沒填特殊身分 → 可能有關", r["level"] == "可能有關", str(r))

    p = copy.deepcopy(base); p["special_none"] = True
    r = level(notice_with({"special": ["住宿生"]}, "ok"), p)
    check("限住宿生、我勾「沒有特殊身分」→ 無關", r["level"] == "無關", str(r))

    p = copy.deepcopy(base); p["special"] = ["住宿生"]
    r = level(notice_with({"special": ["住宿生"]}, "ok"), p)
    check("限住宿生、我是住宿生 → 有關", r["level"] == "有關", str(r))

    r = level(notice_with({"degree": ["碩士班"]}, "warn"), base)
    check("對象查證沒過（例如圖片）→ 不判無關，改判可能有關", r["level"] == "可能有關", str(r))

    r = level(notice_with({}, "ok"), base)
    check("公告沒寫對象 → 可能有關", r["level"] == "可能有關", str(r))

    cleaned = rel.clean_tags(["大學部", "火星學院"], tags.get("degree", []))
    check("clean_tags 刪掉清單外的標籤", cleaned == ["大學部"], str(cleaned))
else:
    skip("相關性測試", "relevance.py 載入失敗")

# ---------------------------------------------------------------- 3. 行事曆
section("3. 排序、提醒與行事曆（calendar_tools.py）")
ics_path = None
if "calendar_tools" in modules:
    cal = modules["calendar_tools"]
    a = fresh(); a["title"] = "A"; a["deadline"] = "2026-12-20"
    b = fresh(); b["title"] = "B"; b["deadline"] = "2026-12-04"
    none = fresh(); none["title"] = "沒截止日"; none["deadline"] = None
    order = [x["title"] for x in cal.sort_by_deadline([a, none, b])]
    check("依截止日排序，沒截止日的在最後", order == ["B", "A", "沒截止日"], str(order))
    check("days_left 12/01 → 12/04 是 3 天", cal.days_left("2026-12-04", TODAY) == 3, str(cal.days_left("2026-12-04", TODAY)))
    check("days_left 遇到 None 回傳 None", cal.days_left(None, TODAY) is None)
    soon = [x["title"] for x in cal.due_soon([a, none, b], TODAY, 3)]
    check("3 天內截止只有 B", soon == ["B"], str(soon))
    ics = cal.make_ics([b, none], TODAY)
    check("ics 有 BEGIN:VCALENDAR", "BEGIN:VCALENDAR" in ics)
    check("ics 截止日 20261204", "DTSTART;VALUE=DATE:20261204" in ics)
    check("ics 有前一天 9 點提醒（TRIGGER:-PT15H）", "TRIGGER:-PT15H" in ics)
    check("ics 每行用 \\r\\n 結尾", "\r\n" in ics and "\n" not in ics.replace("\r\n", ""))
    check("沒截止日的公告不放進行事曆", ics.count("BEGIN:VEVENT") == 1, "VEVENT 數量：" + str(ics.count("BEGIN:VEVENT")))
    check("其他日期寫進說明（12/11）", "12/11" in ics)
    ics_path = os.path.join(tempfile.gettempdir(), "ncu-notices-test.ics")
    with open(ics_path, "w", encoding="utf-8", newline="") as f:
        f.write(ics)
else:
    skip("行事曆測試", "calendar_tools.py 載入失敗")

# ---------------------------------------------------------------- 4. AI 擷取（不需金鑰的部分）
section("4. AI 擷取（ai_extract.py，不連網的部分）")
if "ai_extract" in modules:
    ai = modules["ai_extract"]
    fenced = "```json\n" + json.dumps({"title": "測試", "summary": "s", "actions": [], "deadline": None,
                                       "deadline_time": None, "deadline_evidence": None, "location": None,
                                       "source_office": None, "audience": {"all_students": True, "degree": [], "grade": [],
                                                                           "special": [], "departments": [], "note": None}},
                                      ensure_ascii=False) + "\n```"
    parsed = ai.parse_ai_result(fenced)
    check("parse_ai_result 能去掉 ``` 並讀成 dict", isinstance(parsed, dict) and parsed.get("title") == "測試", str(parsed)[:80])
    if isinstance(parsed, dict):
        check("缺的 other_dates 補成 []", parsed.get("other_dates") == [], str(parsed.get("other_dates")))
        check("缺的 audience.college 補成 []", parsed.get("audience", {}).get("college") == [], str(parsed.get("audience")))
    check("parse_ai_result 遇到亂碼回傳 None", ai.parse_ai_result("這不是 JSON") is None)
    check("check_image：png 1KB 通過", ai.check_image("a.png", 1000)["ok"] is True)
    check("check_image：pdf 不通過", ai.check_image("a.pdf", 1000)["ok"] is False)
    check("check_image：超過 5MB 不通過", ai.check_image("a.jpg", 6 * 1024 * 1024)["ok"] is False)
    prompt = ai.build_prompt("這是一則測試公告", tags, TODAY)
    check("build_prompt 有放進公告與今天日期", "這是一則測試公告" in prompt and TODAY in prompt)
    s = ai.load_sample("notice_01")
    check("load_sample 讀得到原文與預存結果", isinstance(s, dict) and isinstance(s.get("result"), dict) and "截止日期" in str(s.get("content")))
else:
    skip("AI 擷取測試", "ai_extract.py 載入失敗")

# ---------------------------------------------------------------- 5. 串起來
section("5. 整條流程：示範公告 → 查證 → 相關性 → 待辦 → 行事曆")
if "relevance" in modules and "calendar_tools" in modules:
    profile = {"degree": "大學部", "grade": "二年級", "college": "理學院", "department": "物理學系", "special": ["住宿生"], "special_none": False}
    n = verify.verify_notice(fresh(), source_text, TODAY)
    r = modules["relevance"].check_relevance(n, profile)
    n["relevance"] = r["level"]
    n["input_type"] = "text"
    n["source_key"] = storage.make_source_key(n, source_text)
    n["source_text"] = source_text
    n["confirmed"] = True
    todo = storage.add_notice([], n, TODAY)
    todo = storage.add_notice(todo, copy.deepcopy(n), TODAY)
    ics = modules["calendar_tools"].make_ics(todo, TODAY)
    check("示範公告判成「有關」", r["level"] == "有關", str(r))
    check("同一則加兩次，待辦只有一筆", len(todo) == 1, str(len(todo)))
    check("待辦能匯出行事曆", "DTSTART;VALUE=DATE:20261204" in ics)
else:
    skip("整條流程", "有模組載入失敗")

# ---------------------------------------------------------------- 6. 真的 AI（選擇性）
section("6. 真的呼叫 AI（.env 有金鑰才測）")
env_ok = os.path.exists(".env") and "AI_API_KEY=" in read(".env") and read(".env").split("AI_API_KEY=")[1].split("\n")[0].strip() != ""
if "ai_extract" not in modules:
    skip("AI 呼叫", "ai_extract.py 載入失敗")
elif not env_ok:
    skip("AI 呼叫", "還沒有 .env 或 AI_API_KEY 是空的")
else:
    ai = modules["ai_extract"]
    out = ai.extract_notice(source_text, tags, TODAY)
    check("AI 有回傳結果（不是 None）", isinstance(out, dict), "可能是金鑰、端點、模型名稱錯誤，或少裝 openai")
    if isinstance(out, dict):
        v = verify.verify_notice(out, source_text, TODAY)["checks"]
        print("     AI 抓到的截止日：" + str(out.get("deadline")) + "　查證：" + v["deadline"]["status"] + "　" + v["deadline"]["note"])
        check("AI 抓到的截止日是 2026-12-04", out.get("deadline") == "2026-12-04", str(out.get("deadline")))

# ---------------------------------------------------------------- 總結
print("\n========================================")
print("通過 " + str(results["pass"]) + "　失敗 " + str(results["fail"]) + "　略過 " + str(results["skip"]))
if ics_path:
    print("測試用的行事曆檔：" + ics_path + "（雙擊可匯入行事曆，看提醒有沒有出現）")
if results["fail"] == 0:
    print("全部通過，後端模組都跑得動。接下來就是把它們接進 app.py（第 6 步）。")
else:
    print("有 ❌ 的項目要修。把那幾行貼給負責的組員或 Copilot。")
