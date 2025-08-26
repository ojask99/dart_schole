# import streamlit as st
# import json
# import os
# from datetime import datetime

# st.title("Post-Quiz: Decision Trees")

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
#     st.header("Post-Quiz: Decision Trees")

#     questions = [
#     {
#         "question": "In the context of decision trees, “features” are:",
#         "options": ["Labels to be predicted", "Binary questions about input data", "Model weights", "Tree branches"],
#         "answer": "B"
#     },
#     {
#         "question": "Which feature is selected at each split?",
#         "options": ["The one that results in the highest classification accuracy", "The one used first in data", "The one with the most yes/no answers", "Random feature"],
#         "answer": "A"
#     },
#     {
#         "question": "Why might branches have different depths in pruned trees?",
#         "options": ["Uniform data", "Different amounts of data in each branch", "Poor feature selection", "Constant loss values"],
#         "answer": "B"
#     },
#     {
#         "question": "What is the job of a loss function?",
#         "options": ["Count number of predictions", "Track memory usage", "Quantify the error between prediction and true label", "Store training data"],
#         "answer": "C"
#     },
#     {
#         "question": "What does a “loss function” represent in supervised learning?",
#         "options": ["Number of examples", "Error between true and predicted labels", "Model complexity", "Training time"],
#         "answer": "B"
#     },
#     {
#         "question": "What is the primary goal of a machine learning model?",
#         "options": ["Memorizing training data", "Minimizing code length", "Generalizing from training data to unseen data", "Maximizing training loss"],
#         "answer": "C"
#     },
#     {
#         "question": "What does “divide and conquer” mean in decision trees?",
#         "options": ["Assigning weights to examples", "Splitting data recursively based on features", "Using deep neural nets", "Labeling training examples"],
#         "answer": "B"
#     },
#     {
#         "question": "What is the structure of a decision tree classifier?",
#         "options": ["Directed graph", "Hierarchical binary tree of feature-based splits", "Sorted array", "Unordered list"],
#         "answer": "B"
#     },
#     {
#         "question": "Why can’t we just memorize the training data?",
#         "options": ["It may not generalize to new data", "It’s faster to generalize", "Memory is limited", "Labels are hidden"],
#         "answer": "A"
#     },
#     {
#         "question": "Which of the following is a way to control overfitting in decision trees?",
#         "options": ["Limiting the depth of the tree", "Using larger datasets", "Repeating examples", "Ignoring pruning"],
#         "answer": "A"
#     },
#     {
#         "question": "Why might zero-one loss be inappropriate for regression tasks?",
#         "options": ["It’s too simple", "It doesn’t capture magnitude of error", "It requires more computation", "It needs labels in percentages"],
#         "answer": "B"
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
#             if os.path.exists("student_post.json"):
#                 with open("student_pre.json", "r") as f:
#                     data = json.load(f)
#             else:
#                 data = {}
                
#             data[student_id] = result_data

#             with open("student_post.json", "w") as f:
#                 json.dump(data, f, indent=4)

#             st.info("Your responses have been saved to `student_post.json`.")
# else:
#     st.warning("Please enter your name and student ID to begin the quiz.")


import streamlit as st
import json
import os
from datetime import datetime
from s3 import read_json_from_s3, write_json_to_s3, append_to_json_in_s3

st.title("Post-Quiz: Decision Trees")

# ===== Initialize session state =====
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
if "quiz_started" not in st.session_state:
    st.session_state.quiz_started = False

# Name & ID come from previous page
name = st.session_state.get("student_name", "")
student_id = st.session_state.get("student_id", "")

# ===== Questions =====
questions = [
    {"question": "In the context of decision trees, “features” are:",
     "options": ["Labels to be predicted", "Binary questions about input data", "Model weights", "Tree branches"], "answer": "B"},
    {"question": "Which feature is selected at each split?",
     "options": ["The one that results in the highest classification accuracy", "The one used first in data", "The one with the most yes/no answers", "Random feature"], "answer": "A"},
    {"question": "Why might branches have different depths in pruned trees?",
     "options": ["Uniform data", "Different amounts of data in each branch", "Poor feature selection", "Constant loss values"], "answer": "B"},
    {"question": "What is the job of a loss function?",
     "options": ["Count number of predictions", "Track memory usage", "Quantify the error between prediction and true label", "Store training data"], "answer": "C"},
    {"question": "What does a “loss function” represent in supervised learning?",
     "options": ["Number of examples", "Error between true and predicted labels", "Model complexity", "Training time"], "answer": "B"},
    {"question": "What is the primary goal of a machine learning model?",
     "options": ["Memorizing training data", "Minimizing code length", "Generalizing from training data to unseen data", "Maximizing training loss"], "answer": "C"},
    {"question": "What does “divide and conquer” mean in decision trees?",
     "options": ["Assigning weights to examples", "Splitting data recursively based on features", "Using deep neural nets", "Labeling training examples"], "answer": "B"},
    {"question": "What is the structure of a decision tree classifier?",
     "options": ["Directed graph", "Hierarchical binary tree of feature-based splits", "Sorted array", "Unordered list"], "answer": "B"},
    {"question": "Why can’t we just memorize the training data?",
     "options": ["It may not generalize to new data", "It’s faster to generalize", "Memory is limited", "Labels are hidden"], "answer": "A"},
    {"question": "Which of the following is a way to control overfitting in decision trees?",
     "options": ["Limiting the depth of the tree", "Using larger datasets", "Repeating examples", "Ignoring pruning"], "answer": "A"},
    {"question": "Why might zero-one loss be inappropriate for regression tasks?",
     "options": ["It’s too simple", "It doesn’t capture magnitude of error", "It requires more computation", "It needs labels in percentages"], "answer": "B"}
]

# ===== Start screen =====
if not st.session_state.quiz_started:
    if name and student_id:
        st.write(f"Welcome, {name} ({student_id})")
        st.write("Click the button below to start the quiz.")
        if st.button("Start Quiz"):
            st.session_state.quiz_start_time = datetime.now()
            st.session_state.q_start_time = datetime.now()
            st.session_state.current_q = 0
            st.session_state.quiz_started = True
            st.rerun()
    else:
        st.warning("Please enter your name and student ID on the pre-quiz page before starting.")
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
        key=f"post_q_{q_index}"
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
                        "name": name,
                        "student_id": student_id,
                        "timestamp": str(datetime.now()),
                        "score": score,
                        "total": len(questions),
                        "total_time_seconds": total_time,
                        "time_per_question": st.session_state.question_times,
                        "responses": st.session_state.responses
                    }

                    data = read_json_from_s3("student_post.json")
                    if not isinstance(data, dict):
                        data = {}

                    data[student_id] = result_data
                    
                    write_json_to_s3("student_post.json", data)
                    st.success(f"Quiz submitted! You scored {score}/{len(questions)}.")
                    st.info("Your responses have been saved to `student_post.json`.")
