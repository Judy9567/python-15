
import os
import datetime

import streamlit as st

from storage import load_json, save_json, make_source_key, add_notice, remove_notice
from verify import verify_notice
from relevance import check_relevance, clean_tags
from calendar_tools import days_left, due_soon, sort_by_deadline, make_ics
from ai_extract import extract_notice, extract_notice_from_image, check_image, load_sample


# 資料路徑以程式所在位置為基準，方便從不同工作目錄啟動。
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
PROFILE_PATH = os.path.join(DATA_DIR, "profile.json")
TAGS_PATH = os.path.join(DATA_DIR, "tags.json")
SAMPLE_NOTICE_PATH = os.path.join(DATA_DIR, "samples", "notice_01.json")
NOTICES_PATH = os.path.join(DATA_DIR, "notices.json")

# 尚未儲存身分時使用空白欄位，不預設任何個人資料。
EMPTY_PROFILE = {
    "degree": "",
    "grade": "",
    "college": "",
    "department": "",
    "special": [],
    "special_none": False
}


def show_input_area():
    """依輸入方式收集示範公告、文字或圖片。"""
    input_options = ["示範公告", "貼上文字", "上傳圖片"]
    selected_input = st.radio("輸入方式", input_options, horizontal=True)
    input_data = {
        "input_type": "sample",
        "sample_name": None,
        "text": None,
        "image_bytes": None,
        "mime_type": None
    }

    if selected_input == "示範公告":
        input_data["input_type"] = "sample"
        input_data["sample_name"] = st.selectbox("選一則示範公告", ["notice_01"])
    elif selected_input == "貼上文字":
        input_data["input_type"] = "text"
        text = st.text_area("把公告全文貼在這裡", height=200)
        text = text.strip()
        if text != "":
            input_data["text"] = text
    else:
        input_data["input_type"] = "image"
        st.caption("截圖若含姓名、學號、信箱，請先裁掉。圖片會送到外部 AI 服務解析，但不會存檔。")
        uploaded_file = st.file_uploader("上傳公告圖片", type=["png", "jpg", "jpeg"])
        if uploaded_file is not None:
            image_check = check_image(uploaded_file.name, uploaded_file.size)
            if image_check["ok"]:
                input_data["image_bytes"] = uploaded_file.getvalue()
                input_data["mime_type"] = uploaded_file.type
            else:
                st.error(image_check["reason"])

    return input_data


def analyze(data, tags, today):
    """依輸入資料取得公告、清理對象標籤並查證。"""
    if data is None or "input_type" not in data:
        return None

    input_type = data["input_type"]
    source_text = None
    image_bytes = None
    notice = None

    if input_type == "sample":
        if "sample_name" not in data or data["sample_name"] is None:
            return None
        sample = load_sample(data["sample_name"])
        if sample is None or "result" not in sample or "content" not in sample:
            return None
        notice = sample["result"]
        source_text = sample["content"]
        if source_text is None:
            return None
    elif input_type == "text":
        if "text" not in data or data["text"] is None:
            return None
        source_text = data["text"]
        if source_text.strip() == "":
            return None
        notice = extract_notice(source_text, tags, today)
    elif input_type == "image":
        if ("image_bytes" not in data or data["image_bytes"] is None
                or "mime_type" not in data or data["mime_type"] is None):
            return None
        image_bytes = data["image_bytes"]
        notice = extract_notice_from_image(image_bytes, data["mime_type"], tags, today)
    else:
        return None

    if notice is None:
        return None

    # 只保留 tags.json 允許的對象標籤。
    audience_keys = ["degree", "grade", "college", "special"]
    for key in audience_keys:
        if key not in tags or key not in notice["audience"]:
            return None
        notice["audience"][key] = clean_tags(notice["audience"][key], tags[key])

    notice = verify_notice(notice, source_text, today)
    result_input_type = "image"
    if input_type != "image":
        result_input_type = "text"
    return {
        "notice": notice,
        "source_text": source_text,
        "image_bytes": image_bytes,
        "input_type": result_input_type
    }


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


def show_original(area, source_text, notice):
    """展開顯示原公告，並將查證證據句標示為粗體。"""
    box = area.expander("看原公告（證據句為粗體）")
    evidence_list = [
        notice["deadline_evidence"],
        notice["audience"]["note"]
    ]
    for other_date in notice["other_dates"]:
        evidence_list.append(other_date["evidence"])

    text = source_text
    for evidence in evidence_list:
        if evidence is not None and evidence != "" and evidence in text:
            text = text.replace(evidence, "**" + evidence + "**")

    # 將原文換行轉成 Markdown 硬換行，保留公告排版。
    box.markdown(text.replace("\n", "  \n"))


def show_confirm_and_add(area, current, relevance, today):
    """需要人工核對時要求確認，並將公告加入本機待辦清單。"""
    notice = current["notice"]
    confirmed = True
    if notice["checks"]["needs_review"] is True:
        confirmed = area.checkbox("我已對照原文確認日期與對象")

    if area.button("加入待辦", disabled=not confirmed):
        notices = load_json(NOTICES_PATH, [])
        original_length = len(notices)

        notice["relevance"] = relevance["level"]
        notice["input_type"] = current["input_type"]
        notice["source_key"] = make_source_key(notice, current["source_text"])
        notice["source_text"] = current["source_text"]
        notice["confirmed"] = confirmed

        notices = add_notice(notices, notice, today)
        if len(notices) == original_length:
            area.info("這則已經在待辦裡了")
        else:
            save_json(NOTICES_PATH, notices)
            area.success("已加入待辦")


def show_todo_list(notices, today):
    """顯示近期與全部待辦，並提供移除及行事曆匯出功能。"""
    st.divider()
    st.header("我的待辦")
    if len(notices) == 0:
        st.caption("還沒有待辦。")
        return

    soon = due_soon(notices, today, 3)
    if len(soon) > 0:
        st.subheader("3 天內截止")
        for notice in soon:
            left = days_left(notice["deadline"], today)
            st.warning(
                notice["title"] + "｜" + notice["deadline"]
                + "（剩 " + str(left) + " 天）"
            )

    st.subheader("全部")
    sorted_notices = sort_by_deadline(notices)
    for notice in sorted_notices:
        deadline = notice["deadline"]
        left = days_left(deadline, today)
        if left is None:
            text = notice["title"] + "｜截止日未提及"
        elif left < 0:
            text = ":red[" + notice["title"] + "｜" + deadline + "（已截止）]"
        else:
            text = (
                notice["title"] + "｜" + deadline
                + "（剩 " + str(left) + " 天）"
            )

        # 以兩欄排列待辦文字與移除按鈕。
        cols = st.columns([5, 1])
        cols[0].markdown(text)
        notice_id = notice["id"]
        if cols[1].button("移除", key="remove_" + notice_id):
            save_json(NOTICES_PATH, remove_notice(notices, notice_id))
            st.rerun()

    st.download_button(
        "匯出行事曆（.ics）",
        data=make_ics(notices, today),
        file_name="ncu-notices.ics",
        mime="text/calendar"
    )


def main():
    """組合公告輸入、查證、相關性判斷與待辦清單。"""
    st.set_page_config(page_title="公告翻譯機", layout="wide")
    st.title("公告翻譯機｜這封信跟我有關嗎？")

    tags = load_json(TAGS_PATH, {})

    profile = load_json(PROFILE_PATH, EMPTY_PROFILE)
    profile = show_profile_form(tags, profile)

    today = datetime.date.today().isoformat()
    data = show_input_area()
    if st.button("幫我看", type="primary"):
        result = analyze(data, tags, today)
        if result is None:
            st.error("沒有讀到公告內容，或 AI 暫時無法使用。請確認有貼上內容，或先改用示範公告。")
        else:
            st.session_state["current"] = result

    if "current" in st.session_state:
        current = st.session_state["current"]
        # 每次重新依目前身分計算，讓身分變更即時反映。
        relevance = check_relevance(current["notice"], profile)
        area = st
        if current["image_bytes"] is not None:
            cols = st.columns(2)
            cols[0].image(current["image_bytes"])
            area = cols[1]

        show_notice_card(area, current["notice"], relevance)
        if current["source_text"] is not None:
            show_original(area, current["source_text"], current["notice"])
        show_confirm_and_add(area, current, relevance, today)

    # 顯示並管理已儲存的待辦。
    show_todo_list(load_json(NOTICES_PATH, []), today)


if __name__ == "__main__":
    main()
