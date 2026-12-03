# verify.py
# 組員 A：純 Python 字串查證，不呼叫 AI。
# 查證狀態：ok=原文可查證、warn=需核對、missing=未提及。


def normalize_text(text):
    # 去掉空白與換行，把全形數字、標點換成半形，方便比對
    if text is None:
        return ""
    table = {" ": "", "　": "", "\n": "", "\r": "", "\t": "",
             "（": "(", "）": ")", "：": ":", "，": ",", "／": "/",
             "０": "0", "１": "1", "２": "2", "３": "3", "４": "4",
             "５": "5", "６": "6", "７": "7", "８": "8", "９": "9"}
    result = ""
    for ch in text:
        if ch in table:
            result = result + table[ch]
        else:
            result = result + ch
    return result


def has_number_text(text, piece):
    # piece 出現在 text 裡，而且前後不是數字，避免 1/2 誤配 11/2
    if text is None or piece is None or piece == "":
        return False
    start = text.find(piece)
    while start != -1:
        end = start + len(piece)
        before_ok = start == 0 or not text[start - 1].isdigit()
        after_ok = end >= len(text) or not text[end].isdigit()
        if before_ok and after_ok:
            return True
        start = text.find(piece, start + 1)
    return False


def check_evidence(evidence, source_text):
    if evidence is None or evidence == "":
        return {"status": "missing", "note": "AI 沒有提供原文證據"}
    if source_text is None:
        return {"status": "warn", "note": "圖片輸入，請對照原圖"}
    if normalize_text(evidence) in normalize_text(source_text):
        return {"status": "ok", "note": "證據句在原文中找得到"}
    return {"status": "warn", "note": "證據句在原文中找不到，可能被 AI 改寫或捏造"}


def check_date(date_text, evidence, today):
    # 日期格式與存在性檢查
    if date_text is None or date_text == "":
        return {"status": "missing", "note": "公告中沒有找到日期"}

    if not isinstance(date_text, str) or len(date_text) != 10:
        return {"status": "warn", "note": "日期格式不對"}
    if date_text[4] != "-" or date_text[7] != "-":
        return {"status": "warn", "note": "日期格式不對"}

    year_text = date_text[0:4]
    month_text = date_text[5:7]
    day_text = date_text[8:10]
    if not year_text.isdigit() or not month_text.isdigit() or not day_text.isdigit():
        return {"status": "warn", "note": "日期格式不對"}

    year = int(year_text)
    month = int(month_text)
    day = int(day_text)

    month_days = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if year % 400 == 0 or (year % 4 == 0 and year % 100 != 0):
        month_days[1] = 29

    if month < 1 or month > 12:
        return {"status": "warn", "note": "日期不存在"}
    if day < 1 or day > month_days[month - 1]:
        return {"status": "warn", "note": "日期不存在"}

    reasons = []
    normalized_evidence = normalize_text(evidence)
    month_day = str(month) + "月" + str(day) + "日"
    month_day_zero = str(month).zfill(2) + "/" + str(day).zfill(2)
    month_day_short = str(month) + "/" + str(day)
    month_day_dot = str(month) + "." + str(day)
    full_dash = year_text + "-" + month_text + "-" + day_text
    full_slash = year_text + "/" + month_text + "/" + day_text

    found_date = False
    date_pieces = [
        month_day, month_day_short, month_day_zero,
        full_dash, full_slash
    ]
    for piece in date_pieces:
        if has_number_text(normalized_evidence, piece):
            found_date = True
    if not found_date and has_number_text(normalized_evidence, month_day_dot):
        found_date = True
    if not found_date:
        reasons.append("證據句裡找不到這個日期")

    roc_year = str(year - 1911)
    year_found = False
    if has_number_text(normalized_evidence, year_text):
        year_found = True
    if has_number_text(normalized_evidence, roc_year):
        year_found = True
    if not year_found:
        reasons.append("證據句裡找不到這個年份，可能是推算的")

    # 用 YYYY-MM-DD 字串比較，避免在查證模組額外呼叫 AI 或套件
    if today is not None and len(str(today)) == 10:
        today_text = str(today)
        if date_text < today_text:
            reasons.append("這個日期已經過了")
        else:
            future_year = int(today_text[0:4]) + 1
            future_limit = str(future_year) + today_text[4:10]
            if date_text > future_limit:
                reasons.append("日期在一年以後")

    if len(reasons) == 0:
        return {"status": "ok", "note": "日期與證據句吻合"}
    note = "；".join(reasons)
    return {"status": "warn", "note": note}


def combine_checks(first, second):
    # missing 優先；其次 warn；兩者都通過才是 ok
    if first["status"] == "missing" or second["status"] == "missing":
        notes = []
        if first["note"] != "":
            notes.append(first["note"])
        if second["note"] != "":
            notes.append(second["note"])
        return {"status": "missing", "note": "；".join(notes)}

    if first["status"] == "warn" or second["status"] == "warn":
        notes = []
        if first["status"] == "warn":
            notes.append(first["note"])
        if second["status"] == "warn":
            notes.append(second["note"])
        return {"status": "warn", "note": "；".join(notes)}

    return {"status": "ok", "note": first["note"] + "；" + second["note"]}


def verify_notice(notice, source_text, today):
    """查 deadline、other_dates、audience.note，並寫入 notice['checks']。"""
    checks = {}

    deadline_evidence = notice.get("deadline_evidence")
    first = check_evidence(deadline_evidence, source_text)
    second = check_date(notice.get("deadline"), deadline_evidence, today)
    checks["deadline"] = combine_checks(first, second)

    checks["other_dates"] = []
    other_dates = notice.get("other_dates", [])
    for item in other_dates:
        evidence = item.get("evidence")
        evidence_check = check_evidence(evidence, source_text)
        date_check = check_date(item.get("date"), evidence, today)
        checks["other_dates"].append(combine_checks(evidence_check, date_check))

    audience = notice.get("audience", {})
    audience_check = check_evidence(audience.get("note"), source_text)
    checks["audience"] = audience_check

    needs_review = False
    if checks["deadline"]["status"] == "warn":
        needs_review = True
    for item_check in checks["other_dates"]:
        if item_check["status"] == "warn":
            needs_review = True
    if checks["audience"]["status"] == "warn":
        needs_review = True

    # 圖片輸入即使有 evidence 文字，也沒有可比對原文，因此必須需核對
    if source_text is None:
        needs_review = True

    checks["needs_review"] = needs_review
    notice["checks"] = checks
    return notice
