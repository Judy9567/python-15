import json
import os
from ai_extract import extract_notice
from ai_extract import extract_notice_from_image
from verify import verify_notice
from verify import check_evidence
from relevance import clean_tags
from relevance import check_relevance


def load_json_file(path):
    # 讀取 UTF-8 編碼的 JSON 檔案，若檔案不存在則回傳 None
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def same_list_items(list_a, list_b):
    # 不使用 set，透過複製清單並排序來檢查兩個清單元素是否完全相同
    if list_a is None:
        list_a = []
    if list_b is None:
        list_b = []
    if len(list_a) != len(list_b):
        return False
    copy_a = []
    for item in list_a:
        copy_a.append(item)
    copy_b = []
    for item in list_b:
        copy_b.append(item)
    copy_a.sort()
    copy_b.sort()
    return copy_a == copy_b


def get_file_stem(filename):
    # 取得不含副檔名的檔名（例如 "t01.txt" -> "t01"）
    dot_pos = filename.rfind(".")
    if dot_pos == -1:
        return filename
    return filename[:dot_pos]


def get_mime_type(filename):
    # 根據副檔名回傳對應的圖片 MIME 格式
    lower_name = filename.lower()
    if lower_name.endswith(".png"):
        return "image/png"
    if lower_name.endswith(".jpg") or lower_name.endswith(".jpeg"):
        return "image/jpeg"
    return ""


def clean_notice_audience(notice, tags):
    # 使用 tags.json 清理 AI 擷取出的對象標籤，避免不在清單內的標籤影響比對
    if "audience" not in notice or notice["audience"] is None:
        notice["audience"] = {
            "all_students": False,
            "degree": [],
            "grade": [],
            "college": [],
            "special": [],
            "departments": [],
            "note": None
        }
    aud = notice["audience"]
    aud["degree"] = clean_tags(aud.get("degree"), tags["degree"])
    aud["grade"] = clean_tags(aud.get("grade"), tags["grade"])
    aud["college"] = clean_tags(aud.get("college"), tags["college"])
    aud["special"] = clean_tags(aud.get("special"), tags["special"])
    return notice


def evaluate_dataset(mode, folder_path, answers, personas, tags, today):
    # 針對文字（text）或圖片（image）測試集逐則執行擷取、查證與相關性評估並印出統計報告
    title_label = "文字測試集（tests/notices/）"
    if mode == "image":
        title_label = "圖片測試集（tests/images/）"

    print("========================================")
    print("評估項目：" + title_label)
    print("========================================")

    if not os.path.exists(folder_path):
        print("找不到資料夾：" + folder_path)
        return

    all_files = os.listdir(folder_path)
    all_files.sort()

    target_files = []
    for fname in all_files:
        stem = get_file_stem(fname)
        if stem not in answers:
            continue
        if mode == "text" and fname.lower().endswith(".txt"):
            target_files.append(fname)
        elif mode == "image" and get_mime_type(fname) != "":
            target_files.append(fname)

    if len(target_files) == 0:
        print("目前沒有對應 answers.json 的測試檔案。")
        return

    total_items = len(target_files)
    extract_success = 0
    deadline_ok = 0
    other_dates_ok = 0
    tags_ok = 0

    hallucinated_dates = 0
    evidence_not_found = 0
    wrong_dates = 0

    dl_bad_count = 0
    dl_intercepted = 0
    dl_true_pos = 0
    dl_false_alarm = 0

    rel_total = 0
    rel_ok = 0
    severe_errors = 0

    error_records = []
    persona_ids = ["P1", "P2", "P3"]

    for fname in target_files:
        stem = get_file_stem(fname)
        ans = answers[stem]
        full_path = folder_path + "/" + fname
        item_reasons = []

        # 1. 讀取測試檔並呼叫對應的 AI 擷取函式
        source_text = None
        notice = None
        if mode == "text":
            with open(full_path, "r", encoding="utf-8") as f:
                source_text = f.read()
            notice = extract_notice(source_text, tags, today)
        else:
            mime_type = get_mime_type(fname)
            with open(full_path, "rb") as f:
                image_bytes = f.read()
            notice = extract_notice_from_image(image_bytes, mime_type, tags, today)

        if notice is None:
            error_records.append(fname + "：AI 擷取失敗（回傳 None）")
            continue

        extract_success = extract_success + 1
        notice = clean_notice_audience(notice, tags)
        notice = verify_notice(notice, source_text, today)

        checks = notice["checks"]
        dl_check_status = checks["deadline"]["status"]

        # 2. 比對截止日（deadline）、捏造、抓錯、攔截率與誤報率
        ans_dl = ans["deadline"]
        pred_dl = notice.get("deadline")

        if pred_dl == ans_dl:
            deadline_ok = deadline_ok + 1
            if ans_dl is not None:
                dl_true_pos = dl_true_pos + 1
                if dl_check_status == "warn":
                    dl_false_alarm = dl_false_alarm + 1
                    item_reasons.append("截止日正確卻被誤標需核對")
        else:
            item_reasons.append("截止日不符（答案：" + str(ans_dl) + "，AI：" + str(pred_dl) + "）")
            if ans_dl is None and pred_dl is not None:
                hallucinated_dates = hallucinated_dates + 1
                dl_bad_count = dl_bad_count + 1
                if dl_check_status == "warn":
                    dl_intercepted = dl_intercepted + 1
            elif ans_dl is not None and pred_dl is not None:
                wrong_dates = wrong_dates + 1
                dl_bad_count = dl_bad_count + 1
                if dl_check_status == "warn":
                    dl_intercepted = dl_intercepted + 1

        # 3. 比對其他日期（other_dates）與檢查是否捏造不在答案裡的日期
        ans_other = ans["other_dates"]
        all_valid_dates = []
        if ans_dl is not None:
            all_valid_dates.append(ans_dl)
        for d in ans_other:
            all_valid_dates.append(d)

        pred_other_list = notice.get("other_dates")
        if pred_other_list is None:
            pred_other_list = []

        pred_other_dates = []
        for entry in pred_other_list:
            d_val = entry.get("date")
            if d_val is not None and d_val != "":
                pred_other_dates.append(d_val)
                if d_val not in all_valid_dates:
                    hallucinated_dates = hallucinated_dates + 1

        if same_list_items(pred_other_dates, ans_other):
            other_dates_ok = other_dates_ok + 1
        else:
            item_reasons.append("其他日期不符（答案：" + str(ans_other) + "，AI：" + str(pred_other_dates) + "）")

        # 4. 另計證據句在原文找不到的次數（僅文字輸入有原文可比對）
        if mode == "text":
            ev_list = []
            if notice.get("deadline_evidence") is not None and notice.get("deadline_evidence") != "":
                ev_list.append(notice.get("deadline_evidence"))
            for entry in pred_other_list:
                if entry.get("evidence") is not None and entry.get("evidence") != "":
                    ev_list.append(entry.get("evidence"))
            aud_note = notice["audience"].get("note")
            if aud_note is not None and aud_note != "":
                ev_list.append(aud_note)

            for ev in ev_list:
                ev_res = check_evidence(ev, source_text)
                if ev_res["status"] == "warn":
                    evidence_not_found = evidence_not_found + 1
                    item_reasons.append("證據句在原文找不到：" + ev)

        # 5. 比對對象標籤（degree, grade, college, special）
        aud = notice["audience"]
        deg_match = same_list_items(aud["degree"], ans["degree"])
        grd_match = same_list_items(aud["grade"], ans["grade"])
        col_match = same_list_items(aud["college"], ans["college"])
        spc_match = same_list_items(aud["special"], ans["special"])

        if deg_match and grd_match and col_match and spc_match:
            tags_ok = tags_ok + 1
        else:
            item_reasons.append("對象標籤不符")

        # 6. 測試 3 種虛擬身分的相關性判斷與嚴重誤判
        for p_id in persona_ids:
            if p_id in personas and p_id in ans["relevance"]:
                rel_res = check_relevance(notice, personas[p_id])
                pred_level = rel_res["level"]
                ans_level = ans["relevance"][p_id]
                rel_total = rel_total + 1
                if pred_level == ans_level:
                    rel_ok = rel_ok + 1
                else:
                    item_reasons.append(p_id + " 相關性錯誤（答案：" + ans_level + "，系統：" + pred_level + "）")
                    if ans_level == "有關" and pred_level == "無關":
                        severe_errors = severe_errors + 1

        if len(item_reasons) > 0:
            error_records.append(fname + " -> " + "；".join(item_reasons))

    # 印出各項評估指標
    print("測試總則數：" + str(total_items) + "（成功解析：" + str(extract_success) + "）")
    print("1. 擷取正確率：")
    print("   - 截止日抓對：" + str(deadline_ok) + " / " + str(total_items))
    print("   - 其他日期全對：" + str(other_dates_ok) + " / " + str(total_items))
    print("   - 對象標籤全對：" + str(tags_ok) + " / " + str(total_items))
    print("2. 捏造次數（無中生有日期）：" + str(hallucinated_dates) + " 次")
    if mode == "text":
        print("   - 證據句在原文找不到：" + str(evidence_not_found) + " 句")
    print("3. 抓錯次數（截止日日期抓錯）：" + str(wrong_dates) + " 次")
    print("4. 攔截率（截止日捏造或抓錯被標需核對）：" + str(dl_intercepted) + " / " + str(dl_bad_count))
    print("5. 誤報率（截止日抓對卻被誤標需核對）：" + str(dl_false_alarm) + " / " + str(dl_true_pos))
    print("6. 相關性正確率：" + str(rel_ok) + " / " + str(rel_total))
    print("7. 嚴重誤判（答案「有關」卻判「無關」）：" + str(severe_errors) + " 次")
    print("")
    print("出錯明細：")
    if len(error_records) == 0:
        print("  （無出錯項目）")
    else:
        for rec in error_records:
            print("  - " + rec)
    print("")


def main():
    # 測試基準日期（可依測試集公告實際日期調整）
    today = "2026-12-01"

    tags = load_json_file("data/tags.json")
    personas = load_json_file("tests/personas.json")
    answers = load_json_file("tests/answers.json")

    if tags is None or personas is None or answers is None:
        print("請確認 data/tags.json、tests/personas.json 與 tests/answers.json 都已建立。")
        return

    evaluate_dataset("text", "tests/notices", answers, personas, tags, today)
    evaluate_dataset("image", "tests/images", answers, personas, tags, today)


if __name__ == "__main__":
    main()
