# import streamlit as st
# import json
# import os
# from datetime import datetime

# st.title("Pre-Quiz: Decision Trees")

# # Student Info
# if "student_name" not in st.session_state:
#         st.session_state.student_id = ""
# if "student_id" not in st.session_state:
#     st.session_state.student_id = ""

# name = st.session_state.student_name
# student_id = st.session_state.student_id
# if st.session_state.get("student_id", "") and st.session_state.get("student_name", ""):
#     st.write(f"Welcome, Student {st.session_state.student_name} ({st.session_state.student_id})!")
# # Show quiz only after name and ID are filled
# if name and student_id:
#     st.header("Pre-Quiz: Decision Trees")

#     questions = [
#     {
#         "question": "What does the training algorithm use when no features are left?",
#         "options": ["Predicts randomly", "Guesses the most frequent label", "Uses previous feature again", "Discards the data point"],
#         "answer": "B"
#     },
#     {
#         "question": "What is found at the leaf nodes of a decision tree?",
#         "options": ["Questions", "Features", "Final predicted labels", "Loss values"],
#         "answer": "C"
#     },
#     {
#         "question": "What happens if the training data is unambiguous?",
#         "options": ["Keep splitting", "Return a leaf node with majority label", "Discard the data", "Repeat the training"],
#         "answer": "B"
#     },
#     {
#         "question": "Which of the following is not a part of the decision tree structure?",
#         "options": ["Root", "Loop", "Node", "Leaf"],
#         "answer": "B"
#     },
#     {
#         "question": "What is the base case for DecisionTreeTrain?",
#         "options": ["Maximum depth reached", "All labels are the same or no features left", "Only two classes", "Test data is provided"],
#         "answer": "B"
#     },
#     {
#         "question": "Tree pruning is typically used to:",
#         "options": ["Increase test loss", "Remove overfitted branches", "Train deeper trees", "Avoid splits"],
#         "answer": "B"
#     },
#     {
#         "question": "What does it mean to “overfit” a decision tree?",
#         "options": ["Not learning the training data", "Using too few features", "Memorizing training data without generalizing", "Ignoring test data"],
#         "answer": "C"
#     },
#     {
#         "question": "What are feature values?",
#         "options": ["Labels", "Responses to questions (like yes/no)", "Tree heights", "Prediction probabilities"],
#         "answer": "B"
#     },
#     {
#         "question": "Which of the following is an example of binary classification?",
#         "options": ["Predicting temperature", "Predicting whether a user likes a course or not", "Ranking webpages", "Recommending top 10 movies"],
#         "answer": "B"
#     },
#     {
#         "question": "What type of machine learning problem involves predicting a real number?",
#         "options": ["Regression", "Classification", "Clustering", "Ranking"],
#         "answer": "A"
#     },
#     {
#         "question": "What does the function DecisionTreeTest do?",
#         "options": ["Traverses the tree using test example’s features to make a prediction", "Calculates training loss", "Repeats the training", "Sorts data by labels"],
#         "answer": "A"
#     }
# ]
#     st.subheader("Please answer all questions below:")
#     responses = {}
#     score = 0
#     unanswered = []

#     with st.form("quiz_form"):
#         for i, q in enumerate(questions, 1):
#             st.markdown(f"**{i}. {q['question']}**")
#             selected = st.radio(
#                 label="Select an answer:",
#                 options=q["options"],
#                 key=f"q{i}",
#                 index=None  # No default
#             )
#             responses[f"Q{i}"] = {
#                 "question": q["question"],
#                 "selected": selected,
#                 "correct": q["options"][ord(q["answer"]) - 65],
#                 "is_correct": selected == q["options"][ord(q["answer"]) - 65] if selected else False
#             }
#             if selected is None:
#                 unanswered.append(f"Q{i}")
#             elif responses[f"Q{i}"]["is_correct"]:
#                 score += 1

#         submitted = st.form_submit_button("Submit Quiz")

#     if submitted:
#         if any(r["selected"] is None for r in responses.values()):
#             st.warning("Please answer all questions before submitting.")
#         else:
#             st.success(f"Quiz submitted! You scored {score} out of {len(questions)}")

#             result_data = {
#                 "name": name,
#                 "student_id": student_id,
#                 "timestamp": str(datetime.now()),
#                 "score": score,
#                 "total": len(questions),
#                 "responses": responses
#             }

#             # Load or initialize storage
#             if os.path.exists("student_pre.json"):
#                 with open("student_pre.json", "r") as f:
#                     data = json.load(f)
#             else:
#                 data = {}
                
#             data[student_id] = result_data

#             with open("student_pre.json", "w") as f:
#                 json.dump(data, f, indent=4)

#             st.info("Your responses have been saved to `student_pre.json`.")
#             st.switch_page("pages/2_DART.py")
# else:
#     st.warning("Please enter your name and student ID to begin the quiz.")

import streamlit as st
import json
import os
from datetime import datetime
from s3 import read_json_from_s3, write_json_to_s3, append_to_json_in_s3

st.title("Pre-Quiz: Decision Trees")

# ===== Initialize session state =====
if "student_name" not in st.session_state:
    st.session_state.student_name = ""
if "student_id" not in st.session_state:
    st.session_state.student_id = ""
if "current_q" not in st.session_state:
    st.session_state.current_q = 0
if "responses" not in st.session_state:
    st.session_state.responses = {}
if "question_times" not in st.session_state:
    st.session_state.question_times = {}
if "q_start_time" not in st.session_state:
    st.session_state.q_start_time = None
if "quiz_start_time" not in st.session_state:
    st.session_state.quiz_start_time = None

# ===== Questions =====
questions = [
    {
        "question": "What does the training algorithm use when no features are left?",
        "options": ["Predicts randomly", "Guesses the most frequent label", "Uses previous feature again", "Discards the data point"],
        "answer": "B"
    },
    {
        "question": "What is found at the leaf nodes of a decision tree?",
        "options": ["Questions", "Features", "Final predicted labels", "Loss values"],
        "answer": "C"
    },
    {
        "question": "What happens if the training data is unambiguous?",
        "options": ["Keep splitting", "Return a leaf node with majority label", "Discard the data", "Repeat the training"],
        "answer": "B"
    },
    {
        "question": "Which of the following is not a part of the decision tree structure?",
        "options": ["Root", "Loop", "Node", "Leaf"],
        "answer": "B"
    },
    {
        "question": "What is the base case for DecisionTreeTrain?",
        "options": ["Maximum depth reached", "All labels are the same or no features left", "Only two classes", "Test data is provided"],
        "answer": "B"
    },
    {
        "question": "Tree pruning is typically used to:",
        "options": ["Increase test loss", "Remove overfitted branches", "Train deeper trees", "Avoid splits"],
        "answer": "B"
    },
    {
        "question": "What does it mean to “overfit” a decision tree?",
        "options": ["Not learning the training data", "Using too few features", "Memorizing training data without generalizing", "Ignoring test data"],
        "answer": "C"
    },
    {
        "question": "What are feature values?",
        "options": ["Labels", "Responses to questions (like yes/no)", "Tree heights", "Prediction probabilities"],
        "answer": "B"
    },
    {
        "question": "Which of the following is an example of binary classification?",
        "options": ["Predicting temperature", "Predicting whether a user likes a course or not", "Ranking webpages", "Recommending top 10 movies"],
        "answer": "B"
    },
    {
        "question": "What type of machine learning problem involves predicting a real number?",
        "options": ["Regression", "Classification", "Clustering", "Ranking"],
        "answer": "A"
    },
    {
        "question": "What does the function DecisionTreeTest do?",
        "options": ["Traverses the tree using test example’s features to make a prediction", "Calculates training loss", "Repeats the training", "Sorts data by labels"],
        "answer": "A"
    }
]

# ===== Student Info (before quiz) =====
if "quiz_started" not in st.session_state:
    st.session_state.quiz_started = False

if st.session_state.student_name == "" or st.session_state.student_id == "":
    st.session_state.student_name = st.text_input("Enter your name:")
    st.session_state.student_id = st.text_input("Enter your student ID:")

if not st.session_state.quiz_started:
    st.write("Click here to start quiz")
    if st.button("Start Quiz"):
        if st.session_state.student_name and st.session_state.student_id:
            st.session_state.quiz_start_time = datetime.now()
            st.session_state.q_start_time = datetime.now()
            st.session_state.current_q = 0  # Start from first question
            st.session_state.quiz_started = True
            st.rerun()
        else:
            st.warning("Please enter both name and ID before starting.")
else:
    # ===== Show Current Question =====
    q_index = st.session_state.current_q
    q = questions[q_index]

    st.header(f"Question {q_index + 1} of {len(questions)}")
    st.markdown(f"**{q['question']}**")

    selected = st.radio(
        "Select an answer:",
        options=q["options"],
        index=None,
        key=f"q_{q_index}"
    )

    # ===== Navigation Buttons =====
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Previous") and q_index > 0:
            time_spent = (datetime.now() - st.session_state.q_start_time).total_seconds()
            st.session_state.question_times[f"Q{q_index+1}"] = time_spent
            st.session_state.q_start_time = datetime.now()
            st.session_state.current_q -= 1
            st.rerun()

    with col2:
        if st.button("Next"):
            if selected is None:
                st.warning("Please select an answer before proceeding.")
            else:
                st.session_state.responses[f"Q{q_index+1}"] = {
                    "question": q["question"],
                    "selected": selected,
                    "correct": q["options"][ord(q["answer"]) - 65],
                    "is_correct": selected == q["options"][ord(q["answer"]) - 65]
                }
                time_spent = (datetime.now() - st.session_state.q_start_time).total_seconds()
                st.session_state.question_times[f"Q{q_index+1}"] = time_spent

                if q_index + 1 < len(questions):
                    st.session_state.current_q += 1
                    st.session_state.q_start_time = datetime.now()
                    st.rerun()
                else:
                    score = sum(1 for r in st.session_state.responses.values() if r["is_correct"])
                    total_time = (datetime.now() - st.session_state.quiz_start_time).total_seconds()

                    result_data = {
                        "name": st.session_state.student_name,
                        "student_id": st.session_state.student_id,
                        "timestamp": str(datetime.now()),
                        "score": score,
                        "total": len(questions),
                        "total_time_seconds": total_time,
                        "time_per_question": st.session_state.question_times,
                        "responses": st.session_state.responses
                    }

                    filename = "student_pre.json"

                    data = read_json_from_s3(filename)
                    if not isinstance(data, dict):
                        data = {}

                    data[st.session_state.student_id] = result_data

                    write_json_to_s3(filename, data)

                    st.success(f"Quiz submitted! You scored {score}/{len(questions)}.")
                    st.info("Your responses have been saved to `student_pre.json`.")
                    st.switch_page("pages/2_DART.py")
