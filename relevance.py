def clean_tags(tag_list, allowed):
    # 過濾 AI 輸出的標籤，只保留存在於 tags.json 允許清單中的項目
    if tag_list is None:
        return []
    result = []
    for tag in tag_list:
        if tag in allowed and tag not in result:
            result.append(tag)
    return result


def has_common(list_a, list_b):
    # 使用雙層 for 迴圈檢查兩個清單是否有至少一個共同元素（不使用 set）
    if list_a is None or list_b is None:
        return False
    for item_a in list_a:
        for item_b in list_b:
            if item_a == item_b:
                return True
    return False


def check_relevance(notice, profile):
    # 根據規則判斷公告與使用者的相關程度，原則為「寧可多看一則，也不漏看一則」
    user_degree = ""
    if "degree" in profile and profile["degree"] is not None:
        user_degree = profile["degree"].strip()

    # 規則 0：尚未設定學制時，直接提示先設定身分
    if user_degree == "":
        return {"level": "未設定", "reasons": ["請先在側邊欄設定身分"]}

    # 讀取使用者的其餘身分資料
    user_grade = ""
    if "grade" in profile and profile["grade"] is not None:
        user_grade = profile["grade"].strip()

    user_college = ""
    if "college" in profile and profile["college"] is not None:
        user_college = profile["college"].strip()

    user_department = ""
    if "department" in profile and profile["department"] is not None:
        user_department = profile["department"].strip()

    user_special = []
    if "special" in profile and profile["special"] is not None:
        user_special = profile["special"]

    special_none = False
    if "special_none" in profile and profile["special_none"] is True:
        special_none = True

    # 讀取公告的對象限制欄位
    audience = {}
    if "audience" in notice and notice["audience"] is not None:
        audience = notice["audience"]

    all_students = False
    if "all_students" in audience and audience["all_students"] is True:
        all_students = True

    aud_degree = []
    if "degree" in audience and audience["degree"] is not None:
        aud_degree = audience["degree"]

    aud_grade = []
    if "grade" in audience and audience["grade"] is not None:
        aud_grade = audience["grade"]

    aud_college = []
    if "college" in audience and audience["college"] is not None:
        aud_college = audience["college"]

    aud_special = []
    if "special" in audience and audience["special"] is not None:
        aud_special = audience["special"]

    aud_departments = []
    if "departments" in audience and audience["departments"] is not None:
        aud_departments = audience["departments"]

    # 規則 1：準備硬性不符清單（hard）、不確定清單（soft）與命中標記（matched）
    hard = []
    soft = []
    matched = False

    # 規則 2：判斷學制
    if len(aud_degree) > 0:
        if user_degree in aud_degree:
            matched = True
        else:
            hard.append("限" + "、".join(aud_degree) + "，你是" + user_degree)

    # 規則 3：判斷年級（與學制分開獨立判斷）
    if len(aud_grade) > 0:
        if user_grade != "" and user_grade in aud_grade:
            matched = True
        else:
            if user_grade != "":
                hard.append("限" + "、".join(aud_grade) + "，你是" + user_grade)
            else:
                hard.append("限" + "、".join(aud_grade) + "，你未設定年級")

    # 規則 4：判斷特殊身分
    if len(aud_special) > 0:
        if has_common(aud_special, user_special):
            matched = True
        elif special_none:
            hard.append("限" + "、".join(aud_special) + "，你勾選沒有特殊身分")
        else:
            soft.append("公告限定" + "、".join(aud_special) + "，你沒有填特殊身分，請確認")

    # 規則 5：判斷學院
    if len(aud_college) > 0:
        if user_college != "" and user_college in aud_college:
            matched = True
        else:
            soft.append("公告限定" + "、".join(aud_college) + "，請確認是否符合")

    # 規則 6：判斷系所（系所寫法常不一致，不符時一律列為 soft）
    if len(aud_departments) > 0:
        if user_department != "" and user_department in aud_departments:
            matched = True
        else:
            soft.append("公告限定特定系所，請確認原文")

    # 取得對象描述的查證狀態
    audience_status = ""
    if "checks" in notice and notice["checks"] is not None:
        if "audience" in notice["checks"] and notice["checks"]["audience"] is not None:
            if "status" in notice["checks"]["audience"]:
                audience_status = notice["checks"]["audience"]["status"]

    # 規則 7：綜合決定最終相關性等級與理由
    if len(hard) > 0:
        # 若對象原文查證未通過（包含所有圖片輸入），降級為「可能有關」避免誤殺
        if audience_status == "warn":
            reasons = []
            for r in hard:
                reasons.append(r)
            for r in soft:
                reasons.append(r)
            reasons.append("對象描述無法對照原文，不直接判無關")
            return {"level": "可能有關", "reasons": reasons}
        return {"level": "無關", "reasons": hard}

    if len(soft) > 0:
        return {"level": "可能有關", "reasons": soft}

    if all_students or matched:
        reasons = []
        if all_students:
            reasons.append("適用於全體學生")
        if matched:
            reasons.append("符合你的身分條件")
        return {"level": "有關", "reasons": reasons}

    return {"level": "可能有關", "reasons": ["公告沒寫清楚對象，建議看原文"]}
