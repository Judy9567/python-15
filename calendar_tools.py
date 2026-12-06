import datetime


def get_deadline(notice):
    # 取得公告的截止日；沒有截止日則回傳 "9999-12-31"，方便排序時排在最後
    if "deadline" in notice and notice["deadline"] is not None and notice["deadline"] != "":
        return notice["deadline"]
    return "9999-12-31"


def sort_by_deadline(notices):
    # 組出 [截止日, 編號] 的清單
    pairs = []
    for i in range(len(notices)):
        pairs.append([get_deadline(notices[i]), i])
    # 依截止日由近到遠排序
    pairs.sort()
    # 依排好的編號取回公告
    result = []
    for pair in pairs:
        result.append(notices[pair[1]])
    return result


def days_left(deadline, today):
    # 計算截止日距離今天還有幾天；負數代表已過期，沒有截止日回傳 None
    if deadline is None or deadline == "":
        return None
    d_end = datetime.date.fromisoformat(deadline)
    d_today = datetime.date.fromisoformat(today)
    diff = d_end - d_today
    return diff.days


def due_soon(notices, today, within_days):
    # 篩選出剩餘 0 到 within_days 天內截止的公告，並依截止日由近到遠排序
    filtered = []
    for notice in notices:
        deadline = None
        if "deadline" in notice:
            deadline = notice["deadline"]
        left = days_left(deadline, today)
        if left is not None and left >= 0 and left <= within_days:
            filtered.append(notice)
    return sort_by_deadline(filtered)


def escape_ics_text(text):
    # 將 iCalendar 文字中的反斜線、半形逗號、半形分號與換行進行跳脫處理
    if text is None:
        return ""
    escaped = text.replace("\\", "\\\\")
    escaped = escaped.replace(",", "\\,")
    escaped = escaped.replace(";", "\\;")
    escaped = escaped.replace("\r\n", " ")
    escaped = escaped.replace("\n", " ")
    return escaped


def format_short_date(date_text):
    # 將 "YYYY-MM-DD" 轉成簡短的 "M/D" 顯示（例如 "2026-12-11" -> "12/11"）
    if date_text is None or len(date_text) != 10:
        return ""
    parts = date_text.split("-")
    if len(parts) != 3:
        return date_text
    month_num = int(parts[1])
    day_num = int(parts[2])
    return str(month_num) + "/" + str(day_num)


def make_ics(notices, today):
    # 產生符合 iCalendar (.ics) 格式的行事曆文字，每行以 \r\n 結尾
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//NCU Notice Helper//ZH-TW"
    ]

    dtstamp = today.replace("-", "") + "T000000Z"

    for i in range(len(notices)):
        notice = notices[i]
        deadline = None
        if "deadline" in notice:
            deadline = notice["deadline"]

        # 沒有截止日的公告不放進行事曆
        if deadline is None or deadline == "":
            continue

        # 組合事件唯一識別碼 UID
        notice_id = "notice-" + str(i + 1)
        if "id" in notice and notice["id"] is not None and notice["id"] != "":
            notice_id = notice["id"]
        uid = notice_id + "@ncu-notice-helper"

        # 全天事件日期格式 YYYYMMDD
        dtstart = deadline.replace("-", "")

        # 組合標題（若有截止時間則寫進標題）
        title = "未命名公告"
        if "title" in notice and notice["title"] is not None and notice["title"] != "":
            title = notice["title"]

        deadline_time = ""
        if "deadline_time" in notice and notice["deadline_time"] is not None:
            deadline_time = notice["deadline_time"].strip()

        if deadline_time != "":
            summary_raw = "【截止 " + deadline_time + "】" + title
        else:
            summary_raw = "【截止】" + title

        # 組合事件說明（包含要做的事與其他日期）
        desc_parts = []
        if "actions" in notice and notice["actions"] is not None and len(notice["actions"]) > 0:
            desc_parts.append("要做的事：" + "；".join(notice["actions"]) + "。")

        if "other_dates" in notice and notice["other_dates"] is not None and len(notice["other_dates"]) > 0:
            other_list = []
            for item in notice["other_dates"]:
                item_date = ""
                if "date" in item and item["date"] is not None:
                    item_date = format_short_date(item["date"])
                item_label = ""
                if "label" in item and item["label"] is not None:
                    item_label = item["label"]
                if item_date != "" and item_label != "":
                    other_list.append(item_date + " " + item_label)
                elif item_label != "":
                    other_list.append(item_label)
            if len(other_list) > 0:
                desc_parts.append("其他日期：" + "；".join(other_list))

        description_raw = "".join(desc_parts)

        # 加入單一事件與前一天早上 9 點提醒（-PT15H）
        lines.append("BEGIN:VEVENT")
        lines.append("UID:" + uid)
        lines.append("DTSTAMP:" + dtstamp)
        lines.append("DTSTART;VALUE=DATE:" + dtstart)
        lines.append("SUMMARY:" + escape_ics_text(summary_raw))
        lines.append("DESCRIPTION:" + escape_ics_text(description_raw))
        lines.append("BEGIN:VALARM")
        lines.append("ACTION:DISPLAY")
        lines.append("DESCRIPTION:" + escape_ics_text("明天截止：" + title))
        lines.append("TRIGGER:-PT15H")
        lines.append("END:VALARM")
        lines.append("END:VEVENT")

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
