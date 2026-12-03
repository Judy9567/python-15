# 開發規格：公告翻譯機｜這封信跟我有關嗎？

> 給 GitHub Copilot：請依照本規格建立專案。先建立骨架（每個函式只寫中文說明與 `pass`），
> 之後每次只實作一個函式。不要加入本規格沒有寫的功能。

## 1. 專案目標與設計原則

讓中大學生貼上一則校園公告，就能看到白話重點、知道跟自己有沒有關、何時截止，確認後一鍵加進行事曆。

**設計原則：AI 是助手，不是消息來源。** 學生從本系統拿到的是 AI 轉述的二手資訊，所以：

- AI 負責「找」：整理公告，每個日期與對象都逐字附上原文證據句。
- 程式負責「查」：用字串比對檢查證據句是否真的出現在原文、日期是否和證據句吻合、年份是否合理。查證不再呼叫 AI，避免「用 AI 檢查 AI」。
- 使用者負責「決定」：查證沒過的項目標「需核對」，要對照原文勾選確認後才能加入待辦。原公告隨時可以展開。

### 1.1 為什麼不直接把公告貼給 ChatGPT／Copilot

本系統的 AI 擷取能力和直接問 ChatGPT 差不多（用的是同類模型），差別在 AI 之後的流程。

| 面向 | 直接問 ChatGPT／Copilot | 公告翻譯機 |
| --- | --- | --- |
| 每次使用 | 要自己寫提示詞、交代身分 | 身分設定一次，貼上就好 |
| 輸出 | 格式每次不同，難以累積 | 固定欄位，可排序、匯出行事曆 |
| 跟我有沒有關 | AI 自由判斷，同一則可能前後說法不同 | 固定規則，理由可解釋、可測試 |
| 幻覺 | 要自己回頭翻原文核對 | 程式自動比對證據句與日期，可疑處標出來 |
| 後續行動 | 自己抄進行事曆 | 一鍵匯出，含前一天提醒 |
| 彈性 | 可以自由追問（ChatGPT 較好） | 只處理公告，不能自由對話 |
| 輸入 | 手動貼上 | 一樣要手動貼上（見 1.2） |

### 1.2 已知限制（簡報與 README 都要誠實寫出）

- 公告仍需手動貼上或拍照，本期不接信箱、群組或公告網站。會量測「貼上一則公告到看到重點卡」要幾秒，作為第二版是否自動化的依據。
- 程式查證只能抓出「證據句對不上」和「日期對不上」；證據句和日期都對、但 AI 誤解語意（例如把「得申請」寫成「須申請」）時查不出來，所以最後一步一定是使用者確認。
- 圖片輸入沒有原文可以比對，結果一律標「需核對」，只能靠並排的原圖人工核對。
- 中文數字日期（例如「十二月四日」）不在比對範圍內，會被標「需核對」。

## 2. MVP 功能表

| 功能 | 使用者做什麼 | 程式做什麼 | 版本 |
| --- | --- | --- | --- |
| 公告重點卡（含自動查證） | 貼上公告文字或上傳公告圖片，按「幫我看」 | AI 整理摘要、要做的事、截止日、其他日期、對象；程式查證每個日期與對象，標「原文可查證／需核對／未提及」；原公告可展開，證據句加粗；圖片輸入時原圖並排 | MVP（圖片輸入在文字版穩定後加入） |
| 跟我有關嗎 | 在側邊欄設定學制、年級、學院、系所、特殊身分（或勾選「沒有特殊身分」） | 用規則比對對象標籤，顯示「有關／可能有關／無關」與理由；未設定身分時先提示設定 | MVP |
| 待辦、提醒與行事曆 | 核對後按「加入待辦」，再按「匯出行事曆」 | 存進 notices.json，依截止日排序，「3 天內截止」置頂；.ics 含截止前一天早上 9 點提醒，其他日期寫進事件說明 | MVP |
| 英文摘要 | 切換英文 | 同一次 AI 呼叫多產生 `summary_en` | 第二版（優先，幫助外籍生） |
| 二次核對 | 不用額外操作 | 同一則公告呼叫 AI 兩次，截止日不一致就標「需核對」 | 第二版 |
| 批次貼上 | 一次貼多則公告 | 逐則解析 | 第二版 |
| 自動取得公告 | 連結信箱或公告網站 | 自動讀取新公告 | 本期不做 |

## 3. 使用流程

1. 第一次使用：在側邊欄設定身分並儲存（存在 `data/profile.json`）。沒設定前，重點卡的相關性顯示「請先設定身分」。
2. 選擇輸入方式：貼上公告文字，或上傳公告圖片；按「幫我看」。也可以從「示範公告」下拉選單挑一則。
3. AI 擷取公告，回傳 JSON。
4. 程式查證：比對證據句與日期，每個日期與對象標上查證狀態。
5. 規則判斷相關性，重點卡顯示徽章與理由；「無關」的公告收合但仍可展開。
6. 使用者對照原文（或原圖）核對；有「需核對」項目時，要勾選「我已對照原文確認」才能按「加入待辦」。
7. 待辦清單依截止日排序，「3 天內截止」置頂；按「匯出行事曆」下載 .ics。

## 4. 技術與限制

- Python 3 ＋ Streamlit；資料存在 `data/` 的 JSON 檔，不用資料庫、不訓練模型。
- 語法範圍（組員各自負責的邏輯函式一律遵守）：
    - 可以用：變數、`if/elif/else`、`for`、`while`、`range`、list、dict、字串方法（`strip`、`replace`、`split`、`find`、`isdigit`、`join`、`in`、切片）、`def` 與 `return`、`with open(...)` 讀寫檔案。
    - 不用：lambda、list comprehension、class、set、預設參數、回傳 tuple 與拆包（例如 `a, b = f()`）、把函式當參數傳遞（例如 `sorted(key=...)`）。
    - 函式要回傳多個值時，一律放進 dict 回傳，例如 `{"status": "ok", "note": ""}`。
    - `with` 只用在 `with open(...)`；Streamlit 版面不用 `with` 區塊。
- 例外只集中在三處，由 Copilot 協助產生，但組員要能逐行解釋，並記在 `docs/ai-log.md`：
    1. `try / except`：只出現在 `call_ai()`、`call_ai_with_image()`、`parse_ai_result()`。AI 呼叫失敗或回傳的 JSON 格式錯誤時，沒有它程式會當掉。若課堂沒教過，先向助教確認可否使用。
    2. AI 服務套件與 `base64`：只出現在 `call_ai()`、`call_ai_with_image()`。
    3. Streamlit 元件：上傳檔案物件只用 `.name`、`.size`、`.type`、`.getvalue()`；`st.columns(2)` 的結果存成 list，用 `cols[0]`、`cols[1]` 取欄位；`st.expander()` 的結果存成變數再呼叫它的 `.markdown()`。
- 只呼叫、不涉及新語法的套件：`json`、`os`（`os.path.exists`、`os.listdir`）、`datetime`（只在 `days_left()`）、`python-dotenv`。
- 讀寫檔一律 `encoding="utf-8"`；`json.dump` 加 `ensure_ascii=False`。
- 程式加上中文註解。
- 日期一律存成 `"YYYY-MM-DD"` 字串、時間存成 `"HH:MM"`，可直接用 `<`、`>` 比較與排序。
- AI 服務以課程或助教提供的為準（例如 Azure OpenAI）。呼叫寫法依該服務文件產生，只能寫在 `call_ai()` 與 `call_ai_with_image()` 裡。
- 金鑰、端點、模型名稱放 `.env`，用 `python-dotenv` 讀取，不寫進程式；`.env` 列入 `.gitignore`，另提供 `.env.example`。
- AI 呼叫失敗時不可當掉：畫面提示「AI 暫時無法使用，請改用示範公告」，示範公告讀 `data/samples/` 的預存結果，並標示「示範模式」。
- 重點卡固定顯示「AI 整理，以原公告為準」；摘要與「要做的事」標「AI 摘要，僅供參考」。
- 隱私：
    - 身分資料（`profile.json`）只存在本機，**不會送給 AI**；送給 AI 的只有公告內容與 `tags.json` 的標籤清單。側邊欄固定顯示這句說明。
    - 圖片只在記憶體中處理、不存檔、不寫進 notices.json，但會送到外部 AI 服務解析；上傳區塊旁固定提醒「截圖若含姓名、學號、信箱，請先裁掉」。
- 圖片輸入：
    - 需要支援讀圖的模型，先向助教確認。不支援時隱藏「上傳圖片」選項，只保留文字輸入。
    - 只接受 png、jpg、jpeg，單檔上限 5 MB（`st.file_uploader` 的 `type` 參數加上程式檢查）。

## 5. 資料格式

### 5.1 `data/tags.json`：對象標籤清單（AI 只能從這裡選）

```json
{
  "degree": ["大學部", "碩士班", "博士班", "在職專班"],
  "grade": ["一年級", "二年級", "三年級", "四年級", "延修生"],
  "college": ["理學院", "工學院", "……依學校公布的學院名稱補齊"],
  "special": ["住宿生", "僑生", "外籍生", "陸生", "交換生", "雙主修或輔系", "師培生", "原住民族學生", "弱勢助學"]
}
```

組員 B 依實際收集到的中大公告調整清單，學院名稱以學校官網為準。

### 5.2 `data/profile.json`：使用者身分（不存姓名、學號，不送給 AI）

```json
{
  "degree": "大學部",
  "grade": "二年級",
  "college": "理學院",
  "department": "物理學系",
  "special": ["住宿生"],
  "special_none": false
}
```

- `special` 為選填。`special_none` 為 `true` 代表使用者勾選「我沒有上述特殊身分」；兩者都沒填時，視為「沒說」，不是「沒有」。
- `degree` 為空字串時視為尚未設定身分。

### 5.3 公告資料：AI 回傳並經 `parse_ai_result()` 整理後的 dict

範例為本競賽報名公告。證據句與 `note` 都是原文逐字複製：

```json
{
  "title": "AI 創新應用主題挑戰賽報名",
  "summary": "中大在學生可組隊報名，12/4 晚上 11:59 前填表並交提案簡報。",
  "actions": ["填寫報名表單", "繳交 PowerPoint 提案簡報"],
  "deadline": "2026-12-04",
  "deadline_time": "23:59",
  "deadline_evidence": "截止日期：115 年 12 月 4 日（五）晚上 23:59 前報名，同步繳交競賽資料。",
  "other_dates": [
    {"date": "2026-12-11", "label": "公告決賽名單", "evidence": "115 年 12 月 11 日（五）公告決賽名單"},
    {"date": "2026-12-30", "label": "決賽 14:00–16:30", "evidence": "決賽日期：115 年 12 月 30 日(三) 14:00-16:30"}
  ],
  "location": null,
  "source_office": "教務處課務組推廣教育",
  "audience": {
    "all_students": true,
    "degree": [],
    "grade": [],
    "college": [],
    "special": [],
    "departments": [],
    "note": "國立中央大學在學學生、國立中央大學附屬中壢高級中學在學學生"
  }
}
```

欄位規則：

- 找不到的欄位填 `null`（字串）或 `[]`（清單），不准猜。
- `deadline` 是學生必須完成動作（報名、繳交、申請）的最後期限；有多個時取最早的，其餘日期放 `other_dates`。
- `audience` 的空清單代表公告沒有限制這一項；`note` 是原文對象描述，逐字複製，用來查證。
- `all_students`：公告明寫全體學生或全校在學生時為 `true`。

### 5.4 程式加上的查證結果：`verify_notice()` 寫進 `notice["checks"]`

```json
{
  "deadline": {"status": "ok", "note": "證據句在原文中找得到；日期與證據句吻合"},
  "other_dates": [
    {"status": "ok", "note": "證據句在原文中找得到；日期與證據句吻合"},
    {"status": "ok", "note": "證據句在原文中找得到；日期與證據句吻合"}
  ],
  "audience": {"status": "ok", "note": "證據句在原文中找得到"},
  "needs_review": false
}
```

- `status`：`"ok"`（原文可查證）、`"warn"`（需核對）、`"missing"`（未提及）。
- `other_dates` 的順序與 5.3 的 `other_dates` 相同。
- `needs_review`：任一項為 `"warn"` 時為 `true`。

### 5.5 `data/notices.json`：已加入的待辦

一個 list，每筆是 5.3 的 dict 加上 `checks`，再加上：

```json
{
  "id": "n001",
  "added_on": "2026-12-01",
  "relevance": "有關",
  "input_type": "text",
  "source_key": "（原文正規化後的前 50 字）|2026-12-04",
  "source_text": "（文字輸入時的公告原文；圖片輸入為 null）",
  "confirmed": true
}
```

- `source_key` 用來判斷重複，不用 AI 產生的標題（每次可能不同）。
- `source_text` 讓使用者日後還能展開原文；圖片不存，所以圖片輸入為 `null`。
- `confirmed`：使用者是否勾選過「我已對照原文確認」。

### 5.6 `data/samples/`：示範公告（只給 Demo 和開發用，不拿來算準確率）

- `notice_01.txt`／`.json`：本競賽報名公告與預存結果（含 3 個日期）。
- `notice_02.txt`／`.json`：一則「限碩士班」的公告。
- `notice_03.txt`／`.json`：一則沒寫截止日的公告，示範系統顯示「未提及」而不會自己編。
- `poster_01.png`／`.json`：一張校園活動海報的照片；示範模式選到它時，畫面同時顯示原圖。

## 6. AI 提示詞（寫在 `build_prompt()`）

```text
你是校園公告整理助手。請只根據下方公告原文，整理成 JSON。

規則：
1. 只輸出 JSON，不要任何說明文字或 ``` 標記。
2. 欄位：title, summary, actions, deadline, deadline_time, deadline_evidence, other_dates,
   location, source_office, audience（含 all_students, degree, grade, college, special,
   departments, note）。
3. summary 用一句白話，30 字以內。actions 最多 5 項，每項以動詞開頭。
4. deadline 是「學生必須完成動作（報名、繳交、申請）的最後期限」，格式 YYYY-MM-DD；
   有多個期限時取最早的。民國年加 1911 換成西元。
   原文沒寫年份時，取今天（{today}）之後最近的那一天。
5. other_dates：原文中其他和學生有關的日期（例如說明會、公告名單、活動日），
   每筆含 date、label、evidence，最多 5 筆，不要重複放 deadline。
6. deadline_evidence、other_dates 的 evidence、audience.note 必須從原文「逐字複製」，
   不可改寫、不可增減字、不可合併兩句。
7. audience 的 degree、grade、college、special 只能從以下清單挑選，沒有對應就留空清單：
   {tags}
   年級範圍要展開，例如「大三以上」填 ["三年級", "四年級", "延修生"]。
8. departments 填原文出現的系所全名。
9. 原文沒有提到的欄位一律填 null 或 []。不要用常識補充原文沒有的資訊。
10. 若公告是圖片：先讀出圖中的文字再整理。看不清楚、被遮住或裁掉的字一律填 null，
    不要猜。證據句抄出圖中的原句。

公告原文：
{notice_text}
```

圖片輸入時，`{notice_text}` 填入「（公告內容見附圖）」，圖片本身由 `call_ai_with_image()` 一起送出。

## 7. 檔案結構與分工

本文件中的「組長」是張致誠、「組員 A」是張嘉筑、「組員 B」是計道揆。收集公告樣本（每人 5–7 則）、標註測試答案、簡報與 Demo 彩排全組分攤。

| 角色 | 成員 | 負責 | 對應檔案 |
| --- | --- | --- | --- |
| 組長 | 張致誠 | 骨架與整合、畫面、待辦讀寫與判重、原文展開與核對勾選、示範公告、Demo 影片 | app.py、storage.py、data/samples/ |
| 組員 A | 張嘉筑 | AI 擷取、查證機制、圖片輸入、英文摘要 | ai_extract.py、verify.py |
| 組員 B | 計道揆 | 相關性規則、身分清單、排序、提醒與行事曆、準確率與防幻覺測試 | relevance.py、calendar_tools.py、data/tags.json、tests/ |

協作規則：

- 三人之間的「接口」就是第 5 節的資料格式：公告 dict（5.3）、查證結果（5.4）、身分（5.2）。照格式寫，模組就接得起來。
- 每人只改自己負責的檔案；要改別人的函式名稱、參數或回傳格式，先在群組講好再改。
- 不用等別人：組長先把 5.3 的範例存成 `data/samples/notice_01.json`，大家都用這份預存結果開發與測試，不必等 AI 打通。
- 程式放在共用的 GitHub 儲存庫或 OneDrive 資料夾；`.env` 不上傳，金鑰私下傳給需要的人。
- 語法範圍互查（第 9 節最後一列）輪流進行：張致誠查張嘉筑的程式，張嘉筑查計道揆的程式，計道揆查張致誠的程式。

```text
ncu-notice-helper/
├── spec.md
├── README.md
├── requirements.txt        # streamlit、python-dotenv、AI 服務的套件
├── .env.example            # 只放欄位名稱，不放真的金鑰
├── .gitignore              # .env、__pycache__/
├── app.py                  # 畫面（組長）
├── ai_extract.py           # AI 擷取（組員 A）
├── verify.py               # 程式查證（組員 A）
├── relevance.py            # 相關性規則（組員 B）
├── storage.py              # 讀寫檔、待辦、判重（組長）
├── calendar_tools.py       # 排序、提醒與行事曆（組員 B）
├── data/
│   ├── tags.json
│   ├── profile.json
│   ├── notices.json
│   └── samples/            # 示範公告（見 5.6）
├── tests/
│   ├── tuning/             # 調提示詞用的公告，可以隨時看
│   ├── notices/            # 測試集：10–20 則真實公告（.txt），調提示詞時不准看
│   ├── images/             # 測試集：5–10 張公告圖片
│   ├── answers.json        # 測試集的人工標註答案
│   ├── personas.json       # 3 種虛擬身分
│   └── check_accuracy.py
└── docs/
    └── ai-log.md           # AI 協作紀錄
```

## 8. 函式清單

### ai_extract.py（組員 A）

| 函式 | 輸入 | 輸出 | 說明 |
| --- | --- | --- | --- |
| `build_prompt(notice_text, tags, today)` | 公告文字、tags dict、今天日期字串 | str | 把第 6 節提示詞填入內容 |
| `call_ai(prompt)` | 提示詞 | str 或 None | 文字輸入時呼叫外部 AI；用 `try / except` 包住，失敗回傳 None |
| `call_ai_with_image(prompt, image_bytes, mime_type)` | 提示詞、圖片 bytes、格式（例如 `"image/png"`） | str 或 None | 圖片輸入時呼叫外部 AI；圖片轉成 base64 一起送出；失敗回傳 None |
| `parse_ai_result(raw_text)` | AI 回傳文字 | dict 或 None | 去掉 ``` 標記後轉成 dict；`json.loads` 用 `try / except` 包住，格式錯誤回傳 None；缺的欄位補 null 或 []（含 `other_dates`、`audience.college`） |
| `extract_notice(notice_text, tags, today)` | 公告文字、tags、今天 | dict 或 None | 文字輸入：依序呼叫 `build_prompt()`、`call_ai()`、`parse_ai_result()` |
| `check_image(file_name, size_bytes)` | 檔名、檔案大小 | `{"ok": bool, "reason": str}` | 檢查副檔名是否為 png、jpg、jpeg，大小是否在 5 MB 內；不通過時 `reason` 寫原因 |
| `extract_notice_from_image(image_bytes, mime_type, tags, today)` | 圖片 bytes、格式、tags、今天 | dict 或 None | 圖片輸入：`build_prompt("（公告內容見附圖）", tags, today)` 後呼叫 `call_ai_with_image()` 與 `parse_ai_result()` |
| `load_sample(name)` | 例如 `"notice_01"`、`"poster_01"` | `{"content": 原文字串或圖片 bytes, "result": dict}` | 讀示範公告的原文或圖片，以及預存結果 |

### verify.py（組員 A）：程式查證，不呼叫 AI

| 函式 | 輸入 | 輸出 | 說明 |
| --- | --- | --- | --- |
| `normalize_text(text)` | 字串或 None | str | 去掉空白、換行，全形數字與標點換成半形；None 回傳 `""` |
| `has_number_text(text, piece)` | 兩個字串 | bool | `piece` 出現在 `text` 裡，且前後不是數字（避免「1月2日」誤配到「11月2日」） |
| `check_evidence(evidence, source_text)` | 證據句、原文（圖片輸入為 None） | `{"status", "note"}` | 證據句正規化後是否出現在原文裡 |
| `check_date(date_text, evidence, today)` | 日期、證據句、今天 | `{"status", "note"}` | 格式與日期是否存在；月日是否出現在證據句；年份（西元或民國）是否出現在證據句；日期是否已過或在一年以後 |
| `combine_checks(first, second)` | 兩個查證結果 | `{"status", "note"}` | 有 missing 回傳 missing；有 warn 就是 warn，理由用「；」接起來；否則 ok |
| `verify_notice(notice, source_text, today)` | 公告 dict、原文、今天 | 公告 dict | 查 `deadline`、每個 `other_dates`、`audience.note`，寫進 `notice["checks"]`（格式見 5.4） |

以下程式已用本競賽辦法原文實測，可以直接沿用：

```python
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
    # piece 出現在 text 裡，而且前後不是數字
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
```

`check_date()` 的步驟：

1. `date_text` 為 None → missing「公告中沒有找到」。
2. 長度不是 10、第 5、8 個字不是 `-`、年月日不是數字，或日期不存在（用每月天數表檢查，2 月 29 日要檢查閏年）→ warn「日期格式不對／日期不存在」。
3. 證據句正規化後，用 `has_number_text()` 找下列任一寫法：`12月4日`、`12/4`、`12/04`、`12.4`、`2026-12-04`、`2026/12/04`。都找不到 → 記「證據句裡找不到這個日期」。
4. 證據句裡西元年（2026）和民國年（115）都找不到 → 記「證據句裡找不到這個年份，可能是推算的」。
5. `days_left()` 小於 0 → 記「這個日期已經過了」；大於 366 → 記「日期在一年以後」。
6. 沒有記任何理由 → ok「日期與證據句吻合」；否則 warn，理由用「；」接起來。

實測結果（今天設為 2026-12-01，原文為競賽辦法）：

| 情況 | 證據句查證 | 日期查證 |
| --- | --- | --- |
| 正確的報名截止、公告名單（原文跨行）、決賽 | ok | ok |
| AI 把證據句改寫成白話 | warn | warn（找不到年份） |
| AI 捏造一句原文沒有的證據 | warn | ok |
| 證據句正確，但日期抓成 12/14 | ok | warn（證據句裡找不到這個日期） |
| 年份推成 2025 | ok | warn（找不到年份；日期已過） |
| 1/2 的日期配上寫著 11 月 2 日的證據句 | — | warn（沒有誤配） |

### relevance.py（組員 B）

| 函式 | 輸入 | 輸出 | 說明 |
| --- | --- | --- | --- |
| `clean_tags(tag_list, allowed)` | AI 給的標籤、tags.json 的清單 | list | 刪掉不在清單裡的標籤 |
| `has_common(list_a, list_b)` | 兩個 list | bool | 雙層 `for` 迴圈檢查是否有共同元素，不用 set |
| `check_relevance(notice, profile)` | 公告 dict（含 `checks`）、身分 dict | `{"level": str, "reasons": [str]}` | 依下方規則判斷 |

原則：**寧可多看一則，也不漏看一則。** 只有學制、年級，或使用者明確宣告的特殊身分不符，才可能判「無關」。

判斷規則：

0. `profile["degree"]` 為空 → `level` 為「未設定」，理由「請先在側邊欄設定身分」，不再往下判斷。
1. 準備兩個理由清單：`hard`（不符，會判無關）、`soft`（不確定，會判可能有關）；以及 `matched = False`。
2. 學制：`degree` 不為空時，身分在清單內 → `matched = True`；否則加進 `hard`，例如「限碩士班，你是大學部」。
3. 年級：`grade` 不為空時，與學制分開獨立判斷，規則同上。
4. 特殊身分：`special` 不為空時，
    - 和身分的 `special` 有共同元素 → `matched = True`；
    - 否則若 `special_none` 為 true → 加進 `hard`，例如「限住宿生，你勾選沒有特殊身分」；
    - 否則（使用者沒填）→ 加進 `soft`，例如「公告限定住宿生，你沒有填特殊身分，請確認」。
5. 學院：`college` 不為空且身分不在其中 → 加進 `soft`；在其中 → `matched = True`。
6. 系所：`departments` 不為空且身分的系所不在其中 → 加進 `soft`「公告限定特定系所，請確認原文」（系所寫法常不一致）；在其中 → `matched = True`。
7. 決定結果：
    - `hard` 不為空：若 `checks["audience"]["status"]` 為 `"warn"`（對象描述查證沒過，包含所有圖片輸入）→「可能有關」，理由加上「對象描述無法對照原文，不直接判無關」；否則 →「無關」。
    - 否則 `soft` 不為空 →「可能有關」。
    - 否則 `all_students` 為 true 或 `matched` 為 true →「有關」。
    - 否則 →「可能有關」，理由「公告沒寫清楚對象，建議看原文」。

### storage.py（組長）

| 函式 | 輸入 | 輸出 | 說明 |
| --- | --- | --- | --- |
| `load_json(path, default)` | 路徑、預設值 | 讀到的資料 | 先用 `os.path.exists(path)` 加 `if` 判斷，檔案不存在時回傳 default（不用 `try`） |
| `save_json(path, data)` | 路徑、資料 | None | utf-8、`ensure_ascii=False`、`indent=2` |
| `make_source_key(notice, source_text)` | 公告 dict、原文（圖片為 None） | str | 文字輸入：`normalize_text(原文)` 前 50 字＋`"\|"`＋截止日；圖片輸入：`normalize_text(證據句，沒有就用標題)` 前 30 字＋`"\|"`＋截止日 |
| `add_notice(notices, notice, today)` | 待辦 list、公告 dict（呼叫前已放好 relevance、input_type、source_key、source_text、confirmed）、今天 | list | 加上 id、added_on；已有相同 `source_key` 就不重複加入 |
| `remove_notice(notices, notice_id)` | 待辦 list、id | list | 移除該筆 |

### calendar_tools.py（組員 B）

| 函式 | 輸入 | 輸出 | 說明 |
| --- | --- | --- | --- |
| `get_deadline(notice)` | 公告 dict | str | 回傳 deadline；沒有則回傳 `"9999-12-31"`，排到最後 |
| `sort_by_deadline(notices)` | 待辦 list | list | 用迴圈組出 `[截止日, 編號]` 的 list，`.sort()` 後依編號取回（寫法見下） |
| `days_left(deadline, today)` | 兩個日期字串 | int 或 None | 用 `datetime.date.fromisoformat()` 轉成日期後相減，取 `.days`；負數代表已過期；deadline 為 None 時回傳 None |
| `due_soon(notices, today, within_days)` | 待辦 list、今天、天數 | list | 回傳剩 0 到 `within_days` 天截止的公告，依截止日排序；畫面用 3 天 |
| `make_ics(notices, today)` | 待辦 list、今天 | str | 產生 iCalendar 文字（格式見下） |

`sort_by_deadline()` 的寫法。list 裡放 list 時，`.sort()` 會先比第一個元素（截止日字串），所以不需要 `key`：

```python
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
```

`make_ics()` 產生全天事件，時間寫在標題裡，避免處理時區。每則公告一個事件，含截止前一天早上 9 點的提醒（全天事件從 0 點起算，`-PT15H` 就是前一天 9 點）；其他日期寫進說明。每行以 `\r\n` 結尾：

```text
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//NCU Notice Helper//ZH-TW
BEGIN:VEVENT
UID:n001@ncu-notice-helper
DTSTAMP:20261201T000000Z
DTSTART;VALUE=DATE:20261204
SUMMARY:【截止 23:59】AI 創新應用主題挑戰賽報名
DESCRIPTION:要做的事：填寫報名表單；繳交 PowerPoint 提案簡報。其他日期：12/11 公告決賽名單；12/30 決賽 14:00–16:30
BEGIN:VALARM
ACTION:DISPLAY
DESCRIPTION:明天截止：AI 創新應用主題挑戰賽報名
TRIGGER:-PT15H
END:VALARM
END:VEVENT
END:VCALENDAR
```

- 沒有截止日的公告不放進行事曆。
- SUMMARY 與 DESCRIPTION 裡的半形逗號、分號要加反斜線，或改用全形符號。
- 部分行事曆 App 匯入時可能忽略提醒設定，要用手機與 Outlook 實測；畫面上的「3 天內截止」區塊是保底。

### app.py（組長）

| 函式 | 說明 |
| --- | --- |
| `show_profile_form(tags, profile)` | 側邊欄：學制、年級、學院用下拉，系所用文字框，特殊身分用多選，加一個「我沒有上述特殊身分」勾選框；按「儲存」寫回 profile.json。下方固定顯示「身分資料只存在這台電腦，不會送給 AI」 |
| `show_input_area()` | 用 `st.radio` 切換「貼上文字／上傳圖片」；圖片用 `st.file_uploader(type=["png", "jpg", "jpeg"])`，旁邊顯示個資提醒；選用 `st.camera_input` 讓 Demo 時直接用鏡頭拍海報；回傳 dict：`{"input_type": "text" 或 "image", "text": 文字或 None, "image_bytes": bytes 或 None, "mime_type": 字串或 None}` |
| `status_label(check)` | 把查證結果轉成畫面文字：ok →「✅ 原文可查證」、warn →「⚠️ 需核對：」＋理由、missing →「— 未提及」 |
| `show_notice_card(area, notice, relevance)` | 顯示重點卡：標題、AI 摘要與要做的事（標「僅供參考」）、截止日與剩幾天、其他日期，每個日期後面接 `status_label()`；地點；相關性徽章與理由（「無關」時其餘內容收進 expander）。`area` 是要畫在哪裡：文字輸入傳 `st`；圖片輸入時 `cols = st.columns(2)`，`cols[0].image(...)` 放原圖，再傳 `cols[1]`。函式內一律寫 `area.markdown(...)`、`area.write(...)` |
| `show_original(area, source_text, notice)` | 文字輸入時，用 `area.expander("看原公告")` 顯示原文，把每個證據句用 `replace` 加上 `**` 變粗體 |
| `show_confirm_and_add(area, notice)` | `needs_review` 為 true 時先顯示勾選框「我已對照原文確認日期與對象」，沒勾選時「加入待辦」按鈕用 `disabled=` 停用；加入時記下 `confirmed` |
| `show_todo_list(notices, today)` | 最上方「3 天內截止」區塊（`due_soon()`）；下方依截止日排序顯示全部，已過期標紅，每筆有「移除」；底部用 `st.download_button` 匯出 `ncu-notices.ics` |
| `main()` | 組合整個畫面：擷取 → `verify_notice()` → `check_relevance()` → 顯示；目前的解析結果存在 `st.session_state` |

## 9. 測試清單

| 功能 | 怎麼操作 | 應該看到 | 負責 |
| --- | --- | --- | --- |
| 重點卡 | 選示範公告 notice_01 | 截止 2026-12-04 23:59「✅ 原文可查證」；其他日期 12/11、12/30 各自標示 | A |
| 證據句被改寫 | 手動把 notice_01.json 的證據句改成白話後重新查證 | 「⚠️ 需核對：證據句在原文中找不到」 | A |
| 日期抓錯 | 手動把 deadline 改成 2026-12-14 | 「⚠️ 需核對：證據句裡找不到這個日期」 | A |
| 沒寫年份 | 貼上只寫「12/4 前報名」的公告 | 「⚠️ 需核對：證據句裡找不到這個年份」 | A |
| 民國年換算 | 貼上寫「115年12月4日」的公告 | 截止日為 2026-12-04，查證 ok | A |
| 找不到截止日 | 選 notice_03 | 截止日「— 未提及」，不會亂填 | A |
| 多個日期 | 選 notice_01 | 重點卡與 .ics 說明都有 12/11、12/30 | A、B |
| 必須確認 | 任一「需核對」的公告 | 沒勾選確認時「加入待辦」按不下去 | 組長 |
| 原文展開 | 選 notice_01，展開「看原公告」 | 原文完整，三個證據句為粗體 | 組長 |
| 未設定身分 | 清空 profile.json 後貼公告 | 相關性顯示「請先設定身分」 | B |
| 判斷無關 | 身分設大學部，選 notice_02（限碩士班） | 「無關」＋「限碩士班，你是大學部」，內容收合但可展開 | B |
| 學制、年級分開判斷 | 公告「限大學部三年級以上」，身分設大學部二年級 | 「無關」，理由只提年級 | B |
| 年級範圍 | 貼上寫「大三以上」的公告 | 年級標籤為三年級、四年級、延修生 | A、B |
| 特殊身分沒填 | 公告「限住宿生」，身分沒填特殊身分、沒勾「沒有」 | 「可能有關」＋「你沒有填特殊身分，請確認」 | B |
| 特殊身分宣告沒有 | 同上，但勾選「我沒有上述特殊身分」 | 「無關」 | B |
| 圖片不判無關 | 上傳一張限碩士班的海報，身分設大學部 | 「可能有關」＋「對象描述無法對照原文」 | B |
| 對象不明 | 貼上沒寫對象的公告 | 「可能有關」＋理由 | B |
| 標籤清理 | 手動改 AI 結果，加入清單外的標籤 | 該標籤被移除 | B |
| 不重複加入 | 同一則公告解析兩次（標題可能不同）都按「加入待辦」 | 清單只有一筆 | 組長 |
| 排序與 3 天內截止 | 加入 3 則不同截止日＋1 則沒截止日 | 由近到遠，沒截止日的在最後；3 天內截止的出現在最上方 | B |
| 匯出行事曆 | 下載 .ics 匯入手機與 Outlook | 截止日出現事件，前一天 9 點有提醒（記錄哪些 App 忽略提醒） | B |
| 示範模式 | 刪除 .env 後執行 | 出現提示，仍可使用示範公告 | 組長 |
| 圖片：清楚海報 | 上傳 poster_01.png | 重點卡與原圖並排，日期標「需核對：圖片輸入，請對照原圖」 | A |
| 圖片：斜拍照片 | 上傳斜拍或反光的公布欄照片 | 看不清楚的欄位顯示「未提及」，不會亂填 | A |
| 圖片：格式錯誤 | 上傳 .pdf 或超過 5 MB 的檔案 | 顯示原因，不呼叫 AI | A |
| 圖片：不存檔 | 上傳圖片並加入待辦後，檢查 data/ | 沒有圖片檔，`source_text` 為 null | 組長 |
| 隱私 | 在 `call_ai()` 印出送出的內容 | 只有公告與標籤清單，沒有 profile 資料 | A |
| 中文編碼 | 在 Windows 執行 | 中文正常顯示，沒有 cp950 錯誤 | 全組 |
| 語法範圍 | 交換檢查彼此的程式，對照第 4 節 | 例外只出現在規定的三處；其餘沒有 lambda、tuple 拆包、預設參數、set、`sorted(key=...)` | 全組 |

## 10. 準確率與防幻覺測試（簡報的證據）

**測試集與調校集分開：** `tests/tuning/` 的公告用來調提示詞，可以隨時看；`tests/notices/`、`tests/images/` 是測試集，提示詞定稿後才跑，跑之前不准拿來改提示詞，否則結果會偏樂觀。定稿後若又改了提示詞，要換新的測試公告，或在簡報註明。示範公告（`data/samples/`）也不算進測試。

**測試集：** 文字 10–20 則（`t01.txt`……）、圖片 5–10 張（`i01.png`……），三人分頭人工標註，每人約三分之一。

`tests/personas.json`：3 種虛擬身分

```json
{
  "P1": {"degree": "大學部", "grade": "二年級", "college": "理學院", "department": "物理學系", "special": ["住宿生"], "special_none": false},
  "P2": {"degree": "碩士班", "grade": "一年級", "college": "工學院", "department": "機械工程學系", "special": [], "special_none": true},
  "P3": {"degree": "大學部", "grade": "四年級", "college": "理學院", "department": "數學系", "special": ["外籍生"], "special_none": false}
}
```

`tests/answers.json`：

```json
{
  "t01": {
    "deadline": "2026-12-04",
    "other_dates": ["2026-12-11", "2026-12-30"],
    "degree": [], "grade": [], "college": [], "special": [],
    "relevance": {"P1": "有關", "P2": "有關", "P3": "有關"}
  }
}
```

公告沒寫截止日時，`deadline` 標 `null`。

`check_accuracy.py`（組員 B）逐則呼叫 `extract_notice()` 或 `extract_notice_from_image()`，再呼叫 `verify_notice()` 與 `check_relevance()`，文字與圖片分開印出：

| 指標 | 怎麼算 |
| --- | --- |
| 擷取正確率 | 截止日、其他日期（全部日期都對才算）、對象標籤，各抓對幾則 |
| 捏造次數 | 答案是 null 卻輸出日期，或輸出的日期不在答案裡；另計證據句在原文找不到的次數 |
| 抓錯次數 | 答案有日期，但輸出不同的日期 |
| 攔截率 | 截止日捏造或抓錯的則數中，有幾則被 `verify_notice()` 標成「需核對」 |
| 誤報率 | 截止日抓對的則數中，有幾則被誤標「需核對」（太高的話使用者會不看警告） |
| 相關性正確率 | 3 種身分 × 每則公告，判斷與答案相同的比例 |
| 嚴重誤判 | 答案「有關」卻判成「無關」的次數，目標為 0 |

並列出每一則出錯的檔名與原因。簡報只放實際測出的數字，例如「AI 抓錯或捏造 x 次，系統標出其中 y 次」。

## 11. 實作順序

提案簡報 12/4 交件，不需要等程式完成。程式依下面四個階段進行；若 Python 課的期末繳交日比較早，整體往前壓。

| 階段 | 張致誠（組長） | 張嘉筑（組員 A） | 計道揆（組員 B） |
| --- | --- | --- | --- |
| 1. 各自完成模組（12/3–12/6） | 建共用資料夾與骨架、`notice_01.json`；完成 `storage.py`；`app.py` 先做側邊欄身分設定與輸入區 | 向助教拿 AI 服務與金鑰，打通 `call_ai()`（最優先）；完成 `build_prompt()`、`parse_ai_result()`、`extract_notice()`；`verify.py` 沿用範例程式並補完其餘函式 | 完成 `relevance.py`、`calendar_tools.py`（含 .ics 提醒與 `due_soon()`）、`tags.json` |
| 2. 串起文字版（12/7–12/13） | 把擷取 → 查證 → 相關性 → 顯示 → 待辦串起來；重點卡、原文展開、核對勾選、3 天內截止、示範模式；準備 notice_02、notice_03 | 用 `tests/tuning/` 的公告調提示詞；協助整合時的除錯 | 跑第 9 節的文字測試；寫 `personas.json`、`check_accuracy.py` |
| 3. 圖片與測試（12/14–12/20） | 圖片上傳畫面與原圖並排；準備 `poster_01` | `call_ai_with_image()`、`check_image()`、`extract_notice_from_image()`；英文摘要 | 提示詞定稿後跑測試集，整理擷取正確率、捏造次數、攔截率、嚴重誤判 |
| 4. 收尾（12/21–12/29） | 錄 Demo 影片、更新簡報畫面與數字 | 修 bug、整理 AI 協作紀錄 | 修 bug、把測試數字整理成簡報用的表 |

全組共同：第 1 階段每人收集 5–7 則中大公告（分成調校用與測試用）；第 2 階段三人分頭標註測試答案；第 4 階段做語法範圍互查與決賽彩排（12/30 上午）。

## 12. AI 協作紀錄（docs/ai-log.md）

每用 AI 完成一件事記一筆，欄位：我的提問、使用的技巧、AI 幫了什麼、我們的判斷（改了什麼、為什麼）、學到什麼。

收到助教與評審回饋後的修改也記一筆，寫清楚採納了哪些建議、沒採納哪些、為什麼（例如：沒有做訪談，改用公告樣本統計佐證問題）。
