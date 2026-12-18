import json
from pathlib import Path

import streamlit as st


QUESTION_FILE = Path(__file__).with_name("questions.json")
OPTION_KEYS = ["A", "B", "C", "D"]


def load_questions(file_path):
    """从本地 JSON 文件读取并校验题库。"""
    with open(file_path, "r", encoding="utf-8-sig") as file:
        questions = json.load(file)

    if not isinstance(questions, list) or not questions:
        raise ValueError("题库必须是非空的 JSON 列表。")

    required_fields = {"question", "options", "answer", "explanation"}
    for index, item in enumerate(questions, start=1):
        if not isinstance(item, dict) or not required_fields.issubset(item):
            raise ValueError(f"第 {index} 题缺少必要字段。")
        if not isinstance(item["question"], str) or not item["question"].strip():
            raise ValueError(f"第 {index} 题的题目不能为空。")
        if not isinstance(item["options"], dict) or set(item["options"]) != set(OPTION_KEYS):
            raise ValueError(f"第 {index} 题必须且只能包含 A、B、C、D 四个选项。")
        if any(
            not isinstance(text, str) or not text.strip()
            for text in item["options"].values()
        ):
            raise ValueError(f"第 {index} 题存在空选项。")
        if item["answer"] not in OPTION_KEYS:
            raise ValueError(f"第 {index} 题的正确答案必须是 A、B、C 或 D。")
        if not isinstance(item["explanation"], str) or not item["explanation"].strip():
            raise ValueError(f"第 {index} 题的解析不能为空。")

    return questions


def initialize_state():
    defaults = {
        "current_index": 0,
        "score": 0,
        "records": [],
        "phase": "question",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_quiz():
    for key in list(st.session_state.keys()):
        if key.startswith("choice_"):
            del st.session_state[key]
    st.session_state.current_index = 0
    st.session_state.score = 0
    st.session_state.records = []
    st.session_state.phase = "question"


def show_final_result(questions):
    total = len(questions)
    score = st.session_state.score
    accuracy = round(score / total * 100)

    st.header("答题完成")
    st.metric("最终得分", f"{score} / {total}")
    st.write(f"答对 {score} 题，答错 {total - score} 题，正确率 {accuracy}%。")

    wrong_records = [record for record in st.session_state.records if not record["is_correct"]]
    st.subheader("错题回顾")
    if not wrong_records:
        st.success("全部回答正确，没有错题。")
    else:
        for number, record in enumerate(wrong_records, start=1):
            item = questions[record["question_index"]]
            selected = record["selected"]
            answer = item["answer"]
            with st.expander(f"错题 {number}：{item['question']}"):
                st.write(f"你的答案：{selected}. {item['options'][selected]}")
                st.write(f"正确答案：{answer}. {item['options'][answer]}")
                st.info(f"解析：{item['explanation']}")

    st.button("再答一次", type="primary", on_click=reset_quiz)


def main():
    st.set_page_config(page_title="海南非遗知识问答", layout="centered")
    initialize_state()

    try:
        questions = load_questions(QUESTION_FILE)
    except FileNotFoundError:
        st.error(f"未找到题库文件：{QUESTION_FILE.name}，请将它与本程序放在同一目录。")
        st.stop()
    except (OSError, json.JSONDecodeError, ValueError) as error:
        st.error(f"题库读取失败：{error}")
        st.stop()

    total = len(questions)
    answered_count = len(st.session_state.records)

    st.title("海南非遗知识问答")
    st.caption("了解海南非物质文化遗产，每答对一题得一分。")

    st.sidebar.header("答题进度")
    st.sidebar.metric("当前得分", f"{st.session_state.score} 分")
    st.sidebar.write(f"已完成 {answered_count} / {total} 题")
    st.sidebar.progress(answered_count / total)
    st.sidebar.button("重新开始", on_click=reset_quiz)

    if st.session_state.phase == "finished":
        show_final_result(questions)
        return

    current_index = st.session_state.current_index
    item = questions[current_index]
    is_feedback = st.session_state.phase == "feedback"

    st.subheader(f"第 {current_index + 1} / {total} 题")
    st.markdown(f"### {item['question']}")
    selected = st.radio(
        "请选择一个答案",
        OPTION_KEYS,
        format_func=lambda key: f"{key}. {item['options'][key]}",
        index=None,
        key=f"choice_{current_index}",
        disabled=is_feedback,
    )

    if not is_feedback:
        if st.button("提交答案", type="primary"):
            if selected is None:
                st.warning("请先选择一个答案。")
            else:
                is_correct = selected == item["answer"]
                st.session_state.records.append(
                    {
                        "question_index": current_index,
                        "selected": selected,
                        "is_correct": is_correct,
                    }
                )
                if is_correct:
                    st.session_state.score += 1
                st.session_state.phase = "feedback"
                st.rerun()
    else:
        answer = item["answer"]
        if selected == answer:
            st.success("回答正确，得分加一。")
        else:
            st.error(f"回答错误。正确答案：{answer}. {item['options'][answer]}")
        st.info(f"解析：{item['explanation']}")

        button_text = "下一题" if current_index < total - 1 else "查看最终结果"
        if st.button(button_text, type="primary"):
            if current_index < total - 1:
                st.session_state.current_index += 1
                st.session_state.phase = "question"
            else:
                st.session_state.phase = "finished"
            st.rerun()


if __name__ == "__main__":
    main()
