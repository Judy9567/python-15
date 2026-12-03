
import json
import os

import streamlit as st

from storage import load_json, save_json


# 資料路徑以程式所在位置為基準，方便從不同工作目錄啟動。
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
PROFILE_PATH = os.path.join(DATA_DIR, "profile.json")
TAGS_PATH = os.path.join(DATA_DIR, "tags.json")
SAMPLE_NOTICE_PATH = os.path.join(DATA_DIR, "samples", "notice_01.json")

# 尚未儲存身分時使用空白欄位，不預設任何個人資料。
EMPTY_PROFILE = {
    "degree": "",
    "grade": "",
    "college": "",
    "department": "",
    "special": [],
    "special_none": False
}

# tags.json 尚未填入時，先使用 spec 已列出的選項；學院清單待補齊。
DEFAULT_TAGS = {
    "degree": ["大學部", "碩士班", "博士班", "在職專班"],
    "grade": ["一年級", "二年級", "三年級", "四年級", "延修生"],
    "college": [],
    "special": [
        "住宿生", "僑生", "外籍生", "陸生", "交換生", "雙主修或輔系",
        "師培生", "原住民族學生", "弱勢助學"
    ]
}


def load_tags():
    """讀取標籤清單；檔案不存在或是空白佔位檔時使用暫定選項。"""
    if os.path.exists(TAGS_PATH):
        with open(TAGS_PATH, "r", encoding="utf-8") as file:
            content = file.read()
        if content.strip() != "":
            return json.loads(content)
    # 其他格式錯誤不攔截，讓資料問題明確顯示。
    return DEFAULT_TAGS


def make_select_options(values, selected):
    """建立下拉選項，保留空白選項及 profile 中既有的值。"""
    # 空字串代表使用者尚未設定此欄位。
    options = [""]
    for value in values:
        if value not in options:
            options.append(value)
    # 標籤清單更新後，仍讓已儲存的舊值可被看見。
    if selected and selected not in options:
        options.append(selected)
    return options


def selected_option_index(options, selected):
    """回傳已儲存選項的位置；找不到時選擇空白項目。"""
    for index in range(len(options)):
        if options[index] == selected:
            return index
    return 0


def show_profile_form(tags, profile):
    """編輯並回傳身分資料；按下儲存時寫入本機 profile.json。"""
    st.sidebar.header("我的身分")

    placeholder = "（請選擇）"
    degree_options = [placeholder] + tags.get("degree", [])
    degree = st.sidebar.selectbox(
        "學制",
        degree_options,
        index=selected_option_index(degree_options, profile.get("degree", "")),
        key="profile_degree"
    )

    grade_options = [placeholder] + tags.get("grade", [])
    grade = st.sidebar.selectbox(
        "年級",
        grade_options,
        index=selected_option_index(grade_options, profile.get("grade", "")),
        key="profile_grade"
    )

    college_options = [placeholder] + tags.get("college", [])
    college = st.sidebar.selectbox(
        "學院",
        college_options,
        index=selected_option_index(college_options, profile.get("college", "")),
        key="profile_college"
    )

    department = st.sidebar.text_input(
        "系所",
        value=profile.get("department", ""),
        key="profile_department"
    )

    special_options = tags.get("special", [])
    special_default = []
    for item in profile.get("special", []):
        if item in special_options:
            special_default.append(item)
    special = st.sidebar.multiselect(
        "特殊身分",
        special_options,
        default=special_default,
        placeholder="可複選",
        key="profile_special"
    )
    special_none = st.sidebar.checkbox(
        "我沒有上述特殊身分",
        value=profile.get("special_none", False),
        key="profile_special_none"
    )

    # 將下拉選單的提示文字轉回 profile 規格要求的空字串。
    degree_value = degree
    if degree == placeholder:
        degree_value = ""
    grade_value = grade
    if grade == placeholder:
        grade_value = ""
    college_value = college
    if college == placeholder:
        college_value = ""

    new_profile = {
        "degree": degree_value,
        "grade": grade_value,
        "college": college_value,
        "department": department,
        "special": special,
        "special_none": special_none
    }

    if st.sidebar.button("儲存身分"):
        save_json(PROFILE_PATH, new_profile)
        st.sidebar.success("已儲存")

    # 身分資料僅保存在本機，不會傳給 AI 服務。
    st.sidebar.caption("身分資料只存在這台電腦，不會送給 AI。")
    return new_profile


def status_label(check):
    """依查證狀態回傳卡片要顯示的文字。"""
    if check is None:
        return "— 未提及"

    status = check["status"]
    if status == "ok":
        return "✅ 原文可查證"
    if status == "warn":
        return "⚠️ 需核對：" + check["note"]
    # 未知或缺少狀態時，依規格統一顯示為未提及。
    return "— 未提及"


def show_notice_card(area, notice, relevance):
    """顯示公告重點、相關性、查證狀態與原文證據。"""
    area.subheader(notice["title"])

    level = relevance["level"]
    if level == "有關":
        area.success("有關")
    elif level == "可能有關":
        area.warning("可能有關")
    elif level == "無關":
        area.info("無關")
    else:
        area.info("請先設定身分")

    for reason in relevance["reasons"]:
        area.caption("理由：" + reason)

    # 「無關」時將公告細節收合，保留相關性結果在卡片外層。
    if level == "無關":
        target = area.expander("內容（已收合，點開查看）")
    else:
        target = area

    target.markdown("**AI 摘要（僅供參考）**")
    target.write(notice["summary"])

    target.markdown("**要做的事**")
    for action in notice["actions"]:
        target.write("- " + action)

    target.markdown("**日期**")
    if notice["deadline"] is None:
        target.write("截止：— 未提及")
    else:
        deadline_text = "截止　" + notice["deadline"]
        if notice["deadline_time"] is not None:
            deadline_text = deadline_text + " " + notice["deadline_time"]
        target.markdown(
            "**" + deadline_text + "** "
            + status_label(notice["checks"]["deadline"])
        )
        target.caption("原文：「" + notice["deadline_evidence"] + "」")

    for index in range(len(notice["other_dates"])):
        other_date = notice["other_dates"][index]
        target.write(
            other_date["date"] + " " + other_date["label"] + " "
            + status_label(notice["checks"]["other_dates"][index])
        )

    if notice["location"] is not None:
        target.write("地點：" + notice["location"])

    target.caption("AI 整理，以原公告為準")


def main():
    """載入身分與示範公告，並暫時使用固定的查證及相關性結果。"""
    st.set_page_config(page_title="校園公告小幫手", layout="wide")
    st.title("校園公告小幫手")

    # 空白的 tags.json 暫以空字典處理，避免解析空檔；有效檔案則由 load_json 讀取。
    tags = {}
    if os.path.exists(TAGS_PATH):
        with open(TAGS_PATH, "r", encoding="utf-8") as file:
            tags_content = file.read()
        if tags_content.strip() != "":
            tags = load_json(TAGS_PATH, {})
    else:
        tags = load_json(TAGS_PATH, {})

    profile = load_json(PROFILE_PATH, EMPTY_PROFILE)
    profile = show_profile_form(tags, profile)

    # 先用預存 JSON 示範卡片；檔案缺失時在畫面上明確提示。
    st.header("示範公告")
    if not os.path.exists(SAMPLE_NOTICE_PATH):
        st.error("找不到示範公告 data/samples/notice_01.json。")
        return

    notice = load_json(SAMPLE_NOTICE_PATH, {})

    # 第二階段接上查證模組前，先以固定成功結果呈現示範卡片。
    notice_checks = {
        "deadline": {"status": "ok", "note": "（暫時假設）"},
        "audience": {"status": "ok", "note": "（暫時假設）"},
        "other_dates": [],
        "needs_review": False
    }
    index = 0
    while index < len(notice["other_dates"]):
        notice_checks["other_dates"].append(
            {"status": "ok", "note": "（暫時假設）"}
        )
        index = index + 1
    notice["checks"] = notice_checks

    relevance = {
        "level": "有關",
        "reasons": ["暫時寫死，等 relevance.py 完成再接上"]
    }
    st.caption("示範模式：notice_01（相關性與查證結果暫時寫死）")
    show_notice_card(st, notice, relevance)


if __name__ == "__main__":
    main()
