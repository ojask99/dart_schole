import streamlit as st
import os
import json
import re
import sys
from langchain_community.chat_models import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI  
from text_extraction import text_extract
from dotenv import load_dotenv
from s3 import read_json_from_s3, write_json_to_s3, append_to_json_in_s3
# Ensure these paths are correct relative to where app.py will be run
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'reflexion_agent')))
from reflexion import run_reflexion
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'reinvoke')))

from reinvoke import run_reinvoke
from pathlib import Path
# env dir
parent_dir = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=parent_dir / '.env')
openai_api_key = st.secrets["OPENAI_API_KEY"]

llm = ChatOpenAI(model="gpt-4o", temperature=0)

# Initialize session state variables
if "student_id" not in st.session_state:
    st.session_state.student_id = ""
if "student_name" not in st.session_state:
    st.session_state.student_name = ""
if 'topics_learnt' not in st.session_state:
    st.session_state.topics_learnt = []
if 'issue_topics' not in st.session_state:
    st.session_state.issue_topics = []
if 'topics_cant_learnt' not in st.session_state:
    st.session_state.topics_cant_learnt = []
if 'total_questions' not in st.session_state:
    st.session_state.total_questions = 0
if 'total_correct_questions' not in st.session_state:
    st.session_state.total_correct_questions = 0
if 'trajectory' not in st.session_state:
    st.session_state.trajectory = {}
if 'plans' not in st.session_state:
    st.session_state.plans = []
if 'current_stage' not in st.session_state:
    # Set initial stage to get student profile for every new session
    st.session_state.current_stage = 'get_student_profile' 
if 'student_query' not in st.session_state:
    st.session_state.student_query = ""
if 'notes_path' not in st.session_state:
    st.session_state.notes_path = ""
if 'material' not in st.session_state:
    st.session_state.material = ""
if 'current_qa_list' not in st.session_state:
    st.session_state.current_qa_list = []
if 'question_index' not in st.session_state:
    st.session_state.question_index = 0
if 'global_insights' not in st.session_state:
    st.session_state.global_insights = ""
if 'current_section_title' not in st.session_state:
    st.session_state.current_section_title = ""
if 'current_section_plan' not in st.session_state:
    st.session_state.current_section_plan = ""
if 'current_section_explanation_parts' not in st.session_state:
    st.session_state.current_section_explanation_parts = []
if 'correction_mode' not in st.session_state:
    st.session_state.correction_mode = False
if 'current_revision_qa_list' not in st.session_state:
    st.session_state.current_revision_qa_list = []
if 'revision_question_index' not in st.session_state:
    st.session_state.revision_question_index = 0
if 'current_revision_explanations' not in st.session_state:
    st.session_state.current_revision_explanations = []
if 'student' not in st.session_state:
    st.session_state.student = None

# Removed the automatic loading of student.json here.
# The student profile will now always be gathered via the form first,
# unless it's already in the session state from a prior submission.

def get_global_insights(file_path):
    g_insights = read_json_from_s3(file_path)
    global_insights = []
    for key, insights in g_insights.items():
        for _, insight in insights.items():
            global_insights.append(insight)
    return "\n".join(global_insights)

def summarise_local_insights(l_insights):
    prompt = f"""Please summarize the following insights. 
- Do not skip any important detail.
- Eliminate redundancy and overlap in the points.
- Present the summary in a clear and in a point-wise manner.

Insights:
{l_insights}
"""
    messages = [
        SystemMessage(content="You are a helpful and concise summarizer."),
        HumanMessage(content=prompt)
    ]
    response = llm.invoke(messages).content.strip()
    return response

# def get_local_insights(file_path):
#     # Get student ID from Streamlit session state
#     if "student_id" not in st.session_state or not st.session_state.student_id.strip():
#         raise ValueError("Student ID not found in session state.")

#     student_id_str = str(st.session_state.student_id).strip()

#     # Read data from S3
#     l_insights = read_json_from_s3(file_path)
#     if not isinstance(l_insights, dict):
#         l_insights = {}

#     if student_id_str not in l_insights:
#         print(f"Student ID '{student_id_str}' not found in {file_path}")
#         return {}
#     if "reflections" not in l_insights[student_id_str]:
#         print(f"'reflections' key not found for Student ID '{student_id_str}'")
#         return {}
#     reflections = l_insights[student_id_str]["reflections"]

#     return summarise_local_insights(reflections)
# def get_local_insights(file_path):
#     l_insights = read_json_from_s3(file_path)

#     l_insights=l_insights["reflections"]

#     return summarise_local_insights(l_insights)

def get_local_insights(file_path, student_id):
    try:
        all_insights = read_json_from_s3(file_path)

        # check if student exists in file
        if student_id not in all_insights:
            print(f"Student ID '{student_id}' not found in {file_path}")
            return {}

        student_data = all_insights[student_id]

        # check if reflections exist
        reflections = student_data.get("reflections", [])
        return summarise_local_insights(reflections)

    except Exception as e:
        print(f"Error in get_local_insights: {e}")
        return {}


def PassageThought(student_query,global_insights,material,previous_topics,plans):
    prompt = f"""
You are a thoughtful and experienced teacher helping a student understand a complex topic. Your goal is to design the next section of a lecture that builds on the student's prior learning, aligns with student's background ,is guided by effective teaching principles, and is grounded in relevant material.

Remember, you are not creating the full lesson—just the next logically coherent section. It should connect smoothly with prior content, maintain narrative continuity, and fit within the existing lecture structure. Tailor your explanation to the student’s background and level of understanding.

##Student Background:
{st.session_state.student}

##Student Query:
{student_query}

##Teaching Philosophy (Guiding Principles):
Over the years, you’ve developed general strategies and principles for effective teaching. These are captured as **global insights**, which you should follow carefully while planning your lecture.
### Global Insights
{global_insights}

##Avoid Repetition:
**Do not repeat** the following topics, which have already been covered:
{previous_topics}

## Previous Lecture Plans:
Use the following lecture history to ensure continuity in teaching. Carefully review what has already been covered to:
- Understand which topics have been taught and which have not,
- Avoid repeating previously explained concepts,
- Maintain a coherent progression of learning.
- Customize the learning based on student background and use that to decide topics and complexity level

Build on prior content and focus only on new or unresolved topics for the student.
{plans}

You will now plan the **next section** of the lecture — just as a teacher would prepare a lesson in blocks. This means:
- Think carefully and decide **what the next section should cover**.
- Ensure the new section is **not a repetition** of anything listed in **Topics Already Covered**.
- Design the **flow, order, and structure** of this section.
- Use the **provided material** to support the design of this section — it will eventually be used to generate the lecture content itself.

##Reference Material:
Use this content to inform your explanation and support any claims or reasoning:
{material}

---
Output Format (respond only in JSON):

{{
  "title": "TITLE OF THE NEXT SECTION",
  "plan": "[Detailed plan for this segment: structure, flow, key points, transitions, examples etc.]"
}}
"""

    messages = [
        SystemMessage(content="You are a skilled teacher planning the next section of a lecture block-by-block."),
        HumanMessage(content=f"{prompt}")
    ]
    response = llm.invoke(messages).content.strip()
    try:
        parsed = json.loads(response)
        return parsed
    except json.JSONDecodeError:
        json_match = re.search(r"\{.*\}", response, re.DOTALL)
        if json_match:
            try:    
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        raise ValueError("Failed to parse response as JSON:\n" + response)

def CorrectionPassageThought(student_query,global_insights,local_insights,material):
    prompt = f"""
You are a thoughtful and experienced teacher helping a student understand a complex topic they have previously struggled with. Your task is to design a lecture section that directly addresses the student's challenges, applies effective teaching strategies, and leverages the provided learning material.

## Student Query
{student_query}

## Topics of Difficulty
{st.session_state.issue_topics}

Over the years, you’ve developed a set of general teaching strategies based on experience and best practices. These are captured as **Global Insights** and should be followed closely while planning the lecture.

## Global Insights
{global_insights}

In addition, you have access to **Local Insights** — personalized observations and reflections about this student’s learning behavior. These insights highlight areas where the student is likely to struggle or succeed while learning the issue topics. Use them to anticipate potential misunderstandings and guide your teaching accordingly, addressing both weaknesses and strengths.

## Local Insights
{local_insights}

Now, plan the **next section** of the lecture as you would when preparing a structured, student-centered lesson. Make sure to:
- Decide **what the next section should cover**, ensuring all of the **issue topics** are included and only those topics are addressed.
- Carefully design the **structure and flow** of this section, including concept progression, explanations, and transitions.
- Incorporate the **reference material** to support the sequencing and depth of explanation.

### Reference Material
{material}

### IMPORTANT
Respond **only** in JSON format using the following structure:

{{
  "title": "TITLE OF THE NEXT SECTION",
  "plan": "[ DETAILED PLAN FOR THIS SECTION — flow, structure, key points, transitions, and teaching approach ]"
}}
"""
    messages = [
        SystemMessage(content="You are a skilled teacher planning the lecture."),
        HumanMessage(content=f"{prompt}")
    ]
    response = llm.invoke(messages).content.strip()
    try:
        parsed = json.loads(response)
        return parsed
    except json.JSONDecodeError:
        json_match = re.search(r"\{.*\}", response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        raise ValueError("Failed to parse response as JSON:\n" + response)

def PassageCreation(material,plan,title):
    prompt=f"""
You are an expert teacher creating a comprehensive educational section on the following **topic**. Your goal is to explain the topic clearly, engagingly, and in a structured manner, using the **plan** as the guide for flow and organization. Make sure the tone is friendly, informative, and accessible to students who may be new to the subject.

Use the provided **material** as the factual and conceptual foundation for your explanation. Follow the **plan** closely.

### Inputs:
**Topic:**
{title}

**Reference Material:**
{material}

**Structured Plan:**
{plan}

Respond in the following JSON format:
{{
  "title": "{title}",
  "explanation": [
    {{
      "title": "Title of subsection",
      "explanation": "Detailed explanation of the corresponding subsection (one paragraph explaining the following topic in detail)"
    }},
    ...
  ]
}}
"""
    messages = [
        SystemMessage(content="You are a skilled teacher trying to create next section of a lecture"),
        HumanMessage(content=f"{prompt}")
    ]
    response = llm.invoke(messages).content.strip()
    try:
        parsed = json.loads(response)
        return parsed
    except json.JSONDecodeError:
        json_match = re.search(r"\{.*\}", response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        raise ValueError("Failed to parse response as JSON:\n" + response)

def CorrectionPassageCreation(material,plan):
    revision_explanations = []
    for topic in st.session_state.issue_topics:
        prompt="""
You are an expert teacher creating a comprehensive educational section on the following **topic**. Your goal is to explain the topic clearly, engagingly, and in a structured manner, using the **plan** as the guide for flow and organization. Make sure the tone is friendly, informative, and accessible to students who may be new to the subject.

Use the provided **material** as the factual and conceptual foundation for your explanation. Follow the **plan** closely.

### Inputs:

**Topic:**
{title}

**Reference Material:**
{material}

**Structured Plan:**
{plan}


Respond in the following JSON format:
{{
  "title": "{title}",
  "explanation": "Detailed explanation of the corresponding topic (one paragraph explaining the following topic in detail)"
}}
""" 
        messages = [
        SystemMessage(content="You are a skilled teacher trying to create the lecture for the asked topic"),
        HumanMessage(content=prompt.format(title=topic,material=material,plan=plan))]
        response = llm.invoke(messages).content.strip()
        try:
            parsed = json.loads(response)
            revision_explanations.append(parsed)
        except json.JSONDecodeError:
            json_match = re.search(r"\{.*\}", response, re.DOTALL)
            if json_match:
                try:
                    temp = json.loads(json_match.group())
                    revision_explanations.append(temp)
                    continue
                except json.JSONDecodeError:
                    pass
            raise ValueError("Failed to parse response as JSON:\n" + response)
    return revision_explanations

def QuestionAgent(explanations):
    prompt = """
You are a teacher evaluating a student's understanding of recently taught **material**.

Your task is to generate **one multiple-choice question (MCQ)** at a time based on the content provided.

### Guidelines:
- The question should be meaningfully derived from the material, requiring actual understanding — not simple keyword matching or copy-pasting.
- Ensure the question tests **conceptual clarity**, not memorization.
- Provide exactly **4 answer options**.
- Include **only one correct answer**.
- Avoid overly complex language or ambiguity.

### Material:
{material}

### Output Format:
{{
    "question": "Your generated question goes here",
    "options": ["Option A", "Option B", "Option C", "Option D"]
}}
"""
    q_list = []
    for a in explanations:
        material = a["explanation"]
        title = a["title"]
        messages = [
            SystemMessage(content="You are a skilled teacher trying to test the student capability by asking questions based on the taught material."),
            HumanMessage(content=prompt.format(material=material))
        ]
        response = llm.invoke(messages).content.strip()

        try:
            parsed = json.loads(response)
            parsed["material"] = material
            parsed["title"] = title
            q_list.append(parsed)
        except json.JSONDecodeError:
            json_match = re.search(r"\{.*\}", response, re.DOTALL)
            if json_match:
                try:
                    parsed = json.loads(json_match.group())
                    q_list.append(parsed)
                except json.JSONDecodeError:
                    raise ValueError("Extracted JSON is still malformed:\n" + json_match.group())
            else:
                raise ValueError("Failed to parse response as JSON:\n" + response)
    return q_list

def EvalAgent(qa_list, section_trajectory):
    score = 0
    prompt = """
You will be given a multiple-choice question along with the available options and a student's selected answer.

Your task is to evaluate whether the student's response is correct based on the context and explanation provided.

**Material**
{material}

**Question**
{question}

**Options**
{options}

**Student's Answer**
{answer}

Respond with **1** if the answer is correct, or **0** if the answer is incorrect. Respond with only the number — no explanation or extra text.
"""
    for qa in qa_list:
        sub_section = {}
        messages = [
            SystemMessage(content="You are an evaluator. You must score the student's response using only 1 or 0."),
            HumanMessage(content=prompt.format(
                material=qa['material'],
                question=qa['question'],
                options=qa['options'],
                answer=qa['answer']
            ))
        ]
        sub_section['material'] = qa['material']
        sub_section['question'] = qa['question']
        sub_section['options'] = qa['options']
        sub_section['student_answer'] = qa['answer']

        response = llm.invoke(messages).content.strip()

        try:
            if(int(response) == 0):
                st.session_state.issue_topics.append(qa['title'])
            if(int(response) == 0):
                sub_section["result"] = "incorrect"
            elif(int(response) == 1):
                sub_section["result"] = "correct"
                st.session_state.total_correct_questions += 1
            score += int(response)
            st.session_state.total_questions += 1
        except ValueError:
            st.warning(f"Invalid response from LLM: {response}")
        
        section_trajectory[qa["title"]] = sub_section

    final = score / len(qa_list)
    if final >= 0.7:
        st.session_state.issue_topics = []
    else:
        st.session_state.topics_learnt = [x for x in st.session_state.topics_learnt if x not in st.session_state.issue_topics]
    return final

def CorrectionEvalAgent(qa_list, revision_trajectory):
    score = 0
    prompt = """
You will be given a multiple-choice question along with the available options and a student's selected answer.

Your task is to evaluate whether the student's response is correct based on the context and explanation provided.

**Material**
{material}

**Question**
{question}

**Options**
{options}

**Student's Answer**
{answer}

Respond with **1** if the answer is correct, or **0** if the answer is incorrect. Respond with only the number — no explanation or extra text.
"""
    for qa in qa_list:
        sub_section = {}
        messages = [
            SystemMessage(content="You are an evaluator. You must score the student's response using only 1 or 0."),
            HumanMessage(content=prompt.format(
                material=qa['material'],
                question=qa['question'],
                options=qa['options'],
                answer=qa['answer']
            ))
        ]
        sub_section['material'] = qa['material']
        sub_section['question'] = qa['question']
        sub_section['options'] = qa['options']
        sub_section['student_answer'] = qa['answer']

        response = llm.invoke(messages).content.strip()

        try:
            if int(response) == 1:
                st.session_state.topics_learnt.append(qa['title'])
            elif int(response) == 0:
                st.session_state.topics_cant_learnt.append(qa['title'])

            if int(response) == 0:
                sub_section["result"] = "incorrect"
            elif int(response) == 1:
                sub_section["result"] = "correct"
            
            revision_trajectory[qa["title"]] = sub_section

            score += int(response)
        except ValueError:
            st.warning(f"Invalid response from LLM: {response}")

    final = score / len(qa_list)
    st.session_state.issue_topics = []
    return final

def Endagent(material, topics_done):
    prompt = f"""You are given a **learning material** and a list of **topics already covered in class**.

Your task is to determine whether the covered topics fully account for the content in the material.

**Material:**
{material}

**Topics Covered:**
{topics_done}

If you believe the topics covered are sufficient to fully understand the material, respond with only:
**END**

If any relevant topic appears to be missing or only partially covered, respond with:
**NOT**
"""
    messages = [
            SystemMessage(content="You are a coverage checker. Decide if the given topics fully cover the material."),
            HumanMessage(content=prompt)
        ]
    response = llm.invoke(messages).content.strip()
    return response

# Streamlit App Logic
st.set_page_config(layout="wide", page_title="DART")

st.title("DART:By Schole")
st.write("Ask me anything")

# Status message placeholder
status_message = st.empty()

if st.session_state.current_stage == 'get_student_profile':
    st.subheader("Please tell us about yourself to tailor your learning experience.")
    
    # Input fields for student profile
    # student_id = st.text_input("Enter your unique student id:", value="")

    if st.session_state.get("student_id", "") and st.session_state.get("student_name", ""):
        st.write(f"Welcome, Student {st.session_state.student_name} ({st.session_state.student_id})!")
    student_id = st.session_state.student_id
    name = st.session_state.student_name
    age_input = st.text_input("Age:", value="", key="student_age")
    age = int(age_input) if age_input.strip().isdigit() else None
    learning_challenges = st.text_area("Learning Challenges (e.g., 'Not Good with Maths', 'Never Had Formal Education beyond 5th Grade', separated by commas):", 
                                      value="", key="student_challenges")
    education_level = st.text_input("Education Level (e.g., 'Uneducated', 'High School', 'Bachelors'):", 
                                    value="", key="student_edu_level")
    education_subject = st.text_input("Education Subject (e.g., 'None', 'Science', 'Arts'):", 
                                      value="", key="student_edu_subject")
    occupation = st.text_input("Occupation (e.g., 'Housewife', 'Engineer', 'Student'):", 
                                value="", key="student_occupation")

    if st.button("Save Profile and Continue"):
        if age and education_level and occupation:
            # Collect profile info
            student_profile = {
                "age": age,
                "LearningChallenges": [lc.strip() for lc in learning_challenges.split(',')] if learning_challenges else [],
                "education_level": education_level,
                "education_subject": education_subject,
                "occupation": occupation,
                "topics_learnt": [],
                "issue_topic": []
            }

            # Step 3: Load existing data or start fresh
            # student_json_path = Path(__file__).resolve().parent.parent.parent / "student_detail.json"
            student_json_path ="student_detail.json"
            all_profiles = read_json_from_s3(student_json_path)
            if not isinstance(all_profiles, dict):
                all_profiles = {}
            else:
                all_profiles = {}

            all_profiles[student_id] = student_profile 

            # Step 5: Save back to file
            try:
                with st.spinner("Saving student profile..."):
                    write_json_to_s3(student_json_path, all_profiles)
                status_message.success("Student profile saved successfully! Moving to the next step.")
                st.session_state.student = student_profile
                st.session_state.current_stage = 'initial_query'
                st.rerun()
            except Exception as e:
                status_message.error(f"Error saving student profile: {e}")
        else:
            status_message.warning("Please fill in all required profile fields.")
# if st.session_state.current_stage == 'get_student_profile':
#     st.subheader("Please tell us about yourself to tailor your learning experience.")
    
#     # Input fields for student profile
#     student_id = st.text_input("Enter your unique student id:", value="", key="student_id").strip()

#     if st.session_state.get("student_id", ""):
#         st.write(f"Welcome, Student {st.session_state.student_id}!")

#     age_input = st.text_input("Age:", value="", key="student_age")
#     age = int(age_input) if age_input.strip().isdigit() else None
#     learning_challenges = st.text_area("Learning Challenges (e.g., 'Not Good with Maths', 'Never Had Formal Education beyond 5th Grade', separated by commas):", 
#                                       value="", key="student_challenges")
#     education_level = st.text_input("Education Level (e.g., 'Uneducated', 'High School', 'Bachelors'):", 
#                                     value="", key="student_edu_level")
#     education_subject = st.text_input("Education Subject (e.g., 'None', 'Science', 'Arts'):", 
#                                       value="", key="student_edu_subject")
#     occupation = st.text_input("Occupation (e.g., 'Housewife', 'Engineer', 'Student'):", 
#                                 value="", key="student_occupation")

#     if st.button("Save Profile and Continue"):
#         if age and education_level and occupation:
#             # Collect profile info
#             student_profile = {
#                 "age": age,
#                 "LearningChallenges": [lc.strip() for lc in learning_challenges.split(',')] if learning_challenges else [],
#                 "education_level": education_level,
#                 "education_subject": education_subject,
#                 "occupation": occupation,
#                 "topics_learnt": [],
#                 "issue_topic": []
#             }

#             # Step 3: Load existing data or start fresh
#             student_json_path = Path(__file__).resolve().parent.parent / "student_detail.json"
#             if student_json_path.exists():
#                 with open(student_json_path, "r") as f:
#                     all_profiles = json.load(f)
#             else:
#                 all_profiles = {}

#             # Step 4: Add or update this student
#             all_profiles[st.session_state.student_id] = student_profile

#             # Step 5: Save back to file
#             try:
#                 with st.spinner("Saving student profile..."):
#                     with open(student_json_path, "w") as f:
#                         json.dump(all_profiles, f, indent=4)
#                 status_message.success("Student profile saved successfully! Moving to the next step.")
#                 st.session_state.student = student_profile
#                 st.session_state.current_stage = 'initial_query'
#                 st.rerun()
#             except Exception as e:
#                 status_message.error(f"Error saving student profile: {e}")
#         else:
#             status_message.warning("Please fill in all required profile fields.")

    # if st.button("Save Profile and Continue"):
    #     if age and education_level and occupation:
    #         st.session_state.student = {
    #             "age": age,
    #             "LearningChallenges": [lc.strip() for lc in learning_challenges.split(',')] if learning_challenges else [],
    #             "education_level": education_level,
    #             "education_subject": education_subject,
    #             "occupation": occupation,
    #             "topics_learnt": [],
    #             "issue_topic": []
    #         }
            
    #         # Save to student.json
    #         student_json_path = os.path.join(os.path.dirname(__file__), "..", "student_detail.json")
    #         try:
    #             with st.spinner("Saving student profile..."):
    #                 with open(student_json_path, "w") as f:
    #                     json.dump({"student": st.session_state.student}, f, indent=4)
    #             status_message.success("Student profile saved successfully! Moving to the next step.")
    #             st.session_state.current_stage = 'initial_query'
    #             st.rerun()
    #         except Exception as e:
    #             status_message.error(f"Error saving student profile: {e}")
    #     else:
    #         status_message.warning("Please fill in all required profile fields.")

elif st.session_state.current_stage == 'initial_query':
    st.session_state.student_query = st.text_input("Enter your query:", value=st.session_state.student_query)
    if st.button("Start Learning"):
        if st.session_state.student_query:
            with st.spinner("Finding relevant notes..."):
                try:
                    notes_path = run_reinvoke(st.session_state.student_query)
                    st.session_state.notes_path = notes_path[0]
                    st.success(f"Notes found: {st.session_state.notes_path}")
                except Exception as e:
                    st.error(f"Error finding notes: {e}")
                    st.stop()
            
            with st.spinner("Extracting text from notes..."):
                try:
                    st.session_state.material = text_extract(st.session_state.notes_path)
                    #st.success("Text extracted successfully.")
                except Exception as e:
                    st.error(f"Error extracting text: {e}")
                    st.stop()

            # Load global insights once
            # file_path = os.path.join(os.path.dirname(__file__), "..", "..", "expel_agent", "final_global_insights.json")
            file_path = "final_global_insights.json"
            st.session_state.global_insights = get_global_insights(file_path)
            st.session_state.current_stage = 'plan_lecture'
            st.rerun()
        else:
            st.warning("Please enter a query to start.")

elif st.session_state.current_stage == 'plan_lecture':
    #st.subheader("Planning the Lecture Section")
    with st.spinner("Thinking about the next section..."):
        try:
            if not st.session_state.correction_mode:
                plan_output = PassageThought(
                    st.session_state.student_query,
                    st.session_state.global_insights,
                    st.session_state.material,
                    st.session_state.topics_learnt,
                    st.session_state.plans
                )
            else:
                #st.write("Correcting based on previous attempts...")
                # file_path = os.path.join(
                #     os.path.dirname(os.path.dirname(os.path.dirname(__file__))),  # go up twice
                #     "reflexion_agent",
                #     "local_insights.json"
                # )
                file_path = "local_insights.json"
                # file_path = "/Users/rohitjindal/Desktop/narratives-epfl/narratives-epfl_main/reflexion_agent/local_insights.json"
                local_insights = get_local_insights(file_path, st.session_state.student_id)
                print(local_insights)
                print(f"Local insights at {file_path}")
                
                plan_output = CorrectionPassageThought(
                    st.session_state.student_query,
                    st.session_state.global_insights,
                    local_insights,
                    st.session_state.material
                )

            st.session_state.current_section_title = plan_output["title"]
            st.session_state.current_section_plan = plan_output["plan"]
            st.session_state.plans.append(plan_output["plan"])
            
            #st.success("Lecture section planned!")
            #st.write(f"**Section Title:** {st.session_state.current_section_title}")
            #st.write(f"**Plan:** {st.session_state.current_section_plan}")
            
            st.session_state.current_stage = 'create_passage'
            st.rerun()

        except ValueError as e:
            st.error(f"Error parsing PassageThought response: {e}. Please try again.")
            if st.button("Retry Planning"):
                st.rerun()
        except Exception as e:
            st.error(f"An unexpected error occurred during planning: {e}")
            if st.button("Retry Planning"):
                st.rerun()

elif st.session_state.current_stage == 'create_passage':
    #st.subheader("Creating the Lecture Content")
    with st.spinner("Generating lecture explanation..."):
        try:
            if not st.session_state.correction_mode:
                passage_output = PassageCreation(
                    st.session_state.material,
                    st.session_state.current_section_plan,
                    st.session_state.current_section_title
                )
                st.session_state.current_section_explanation_parts = passage_output["explanation"]
            else:
                passage_output = CorrectionPassageCreation(
                    st.session_state.material,
                    st.session_state.current_section_plan
                )
                st.session_state.current_section_explanation_parts = passage_output # CorrectionPassageCreation returns a list directly

            #st.success("Lecture content generated!")
            #st.write("---")
            #st.markdown(f"## {st.session_state.current_section_title}")
            # for part in st.session_state.current_section_explanation_parts:
            #     st.markdown(f"### {part['title']}")
            #     st.write(part['explanation'])
            # st.write("---")

            st.session_state.current_stage = 'generate_questions'
            st.rerun()

        except ValueError as e:
            st.error(f"Error parsing PassageCreation response: {e}. Please try again.")
            if st.button("Retry Passage Creation"):
                st.rerun()
        except Exception as e:
            st.error(f"An unexpected error occurred during passage creation: {e}")
            if st.button("Retry Passage Creation"):
                st.rerun()

elif st.session_state.current_stage == 'generate_questions':
    #st.subheader("Generating Questions")
    with st.spinner("Creating questions for the section..."):
        try:
            if not st.session_state.correction_mode:
                st.session_state.current_qa_list = QuestionAgent(st.session_state.current_section_explanation_parts)
                st.session_state.topics_learnt.append(st.session_state.current_section_title) # Add main section title
            else:
                st.session_state.current_revision_qa_list = QuestionAgent(st.session_state.current_section_explanation_parts)
            
            #st.success("Questions generated!")
            st.session_state.question_index = 0
            st.session_state.revision_question_index = 0
            if not st.session_state.correction_mode:
                st.session_state.current_stage = 'answer_questions'
            else:
                st.session_state.current_stage = 'answer_revision_questions'
            st.rerun()

        except ValueError as e:
            st.error(f"Error parsing QuestionAgent response: {e}. Please try again.")
            if st.button("Retry Question Generation"):
                st.rerun()
        except Exception as e:
            st.error(f"An unexpected error occurred during question generation: {e}")
            if st.button("Retry Question Generation"):
                st.rerun()

elif st.session_state.current_stage == 'answer_questions':
    st.subheader("Answer the Questions")
    qa_list = st.session_state.current_qa_list
    q_idx = st.session_state.question_index
    
    if q_idx < len(qa_list):
        current_question = qa_list[q_idx]
        st.write(f"**Topic:** {st.session_state.current_section_title}")
        st.write(f"**Sub-Topic:** {current_question['title']}")
        st.markdown(
            f"""
            <div style="border: 1px solid #ccc;border-radius: 5px; color:black;padding: 10px;
                        background-color: #f9f9f9; width: 100%;
                        font-family: monospace;text-align: justify;">
                {current_question['material']}
            </div>
            """,
            unsafe_allow_html=True
        )
        st.write(f"**Q{q_idx + 1}:** {current_question['question']}")
        
        selected_option = st.radio("Options:", current_question['options'], key=f"q_{q_idx}")
        
        if st.button("Submit Answer", key=f"submit_{q_idx}"):
            qa_list[q_idx]['answer'] = selected_option
            current_question = qa_list[q_idx]
            st.session_state.topics_learnt.append(current_question['title'])
            st.session_state.question_index += 1
            st.rerun()
    else:
        st.session_state.current_stage = 'evaluate_questions'
        st.rerun()

elif st.session_state.current_stage == 'answer_revision_questions':
    st.subheader("Answer the Revision Questions")
    qa_list = st.session_state.current_revision_qa_list
    q_idx = st.session_state.revision_question_index

    if q_idx < len(qa_list):
        current_question = qa_list[q_idx]
        st.write(f"**Revision Topic:** {st.session_state.issue_topics}")
        st.write(f"**Topic:** {current_question['title']}")
        st.markdown("**Material:**", unsafe_allow_html=True)
        st.markdown(
            f"""
            <div style="border: 1px solid #ccc;border-radius: 5px; color:black;padding: 10px;
                        background-color: #f9f9f9; width: 100%;
                        font-family: monospace;text-align: justify;">
                {current_question['material']}
            </div>
            """,
            unsafe_allow_html=True
        )

        st.write(f"**Q{q_idx + 1}:** {current_question['question']}")
        
        selected_option = st.radio("Options:", current_question['options'], key=f"rev_q_{q_idx}")
        
        if st.button("Submit Answer", key=f"submit_rev_{q_idx}"):
            qa_list[q_idx]['answer'] = selected_option
            st.session_state.revision_question_index += 1
            st.rerun()
    else:
        st.session_state.current_stage = 'evaluate_revision_questions'
        st.rerun()

elif st.session_state.current_stage == 'evaluate_questions':
    #st.subheader("Evaluating Answers")
    section_trajectory = {}
    if st.session_state.current_section_title not in st.session_state.trajectory:
        st.session_state.trajectory[st.session_state.current_section_title] = {}
    st.session_state.trajectory[st.session_state.current_section_title]["plan"] = st.session_state.current_section_plan

    with st.spinner("Evaluating your answers..."):
        score = EvalAgent(st.session_state.current_qa_list, st.session_state.trajectory[st.session_state.current_section_title])
        st.write(f"Your score for this section: **{score:.2f}**")

    if score < 0.7:
        st.warning("You scored below 70%. Let's try to reinforce your understanding with a revision section.")
        st.session_state.correction_mode = True
        st.session_state.current_stage = 'plan_lecture' # Go back to planning, but in correction mode
        # Trigger reflexion for local insights
        with st.spinner("Analyzing your performance for deeper insights..."):
            try:
                run_reflexion(st.session_state.material, st.session_state.topics_learnt, st.session_state.issue_topics,st.session_state.student_id)
                st.success("Reflexion completed.")
            except Exception as e:
                st.error(f"Error during reflexion: {e}")
        st.rerun()
    else:
        st.success("Great job! Moving to the next step.")
        st.session_state.correction_mode = False # Reset correction mode
        st.session_state.current_stage = 'check_end'
        st.rerun()

elif st.session_state.current_stage == 'evaluate_revision_questions':
    #st.subheader("Evaluating Revision Answers")
    revision_trajectory = {}
    # Ensure the main section entry exists in trajectory before adding revision
    if st.session_state.current_section_title not in st.session_state.trajectory:
        st.session_state.trajectory[st.session_state.current_section_title] = {}
    
    with st.spinner("Evaluating your revision answers..."):
        score = CorrectionEvalAgent(st.session_state.current_revision_qa_list, revision_trajectory)
        st.write(f"Your revision score for this section: **{score:.2f}**")
        st.session_state.trajectory[st.session_state.current_section_title]["Revision"] = revision_trajectory

    st.success("Revision evaluation complete!")
    st.session_state.correction_mode = False # Exit correction mode
    st.session_state.current_stage = 'check_end'
    st.rerun()

# elif st.session_state.current_stage == 'check_end':
#     #st.subheader("Checking Overall Progress")
#     with st.spinner("Determining if more topics are needed..."):
#         topics_done = st.session_state.topics_learnt + st.session_state.topics_cant_learnt
#         # check = Endagent(st.session_state.student_query, st.session_state.material, topics_done)
#         check = "END"
#         if "END" in check:
#             st.success("Congratulations! You've covered all necessary topics for your query. 🎉")
#             final_overall_score = st.session_state.total_correct_questions / st.session_state.total_questions if st.session_state.total_questions > 0 else 0
#             st.write(f"Your overall learning score: **{final_overall_score:.2f}**")

#             # Save trajectory
#             output_file_path = os.path.join(os.path.dirname(__file__), "..", "expel_agent")
#             if final_overall_score >= 0.7:
#                 save_file = os.path.join(output_file_path, "success1.json")
#             else:
#                 save_file = os.path.join(output_file_path, "fail1.json")

#             try:
#                 if os.path.exists(save_file):
#                     try:
#                         with open(save_file, "r") as f:
#                             data = json.load(f)
#                     except json.JSONDecodeError:
#                         data = {}
#                 else:
#                     data = {}

#                 notes_path = st.session_state.notes_path
#                 # student_id = st.session_state.student_id
#                 trajectory = st.session_state.trajectory

#                 # Ensure correct structure
#                 if notes_path not in data:
#                     data[notes_path] = {}

#                 if st.session_state.student_id not in data[notes_path]:
#                     data[notes_path][st.session_state.student_id] = []

#                 data[notes_path][st.session_state.student_id].append(trajectory)

#                 # Save back
#                 with open(save_file, "w") as f:
#                     json.dump(data, f, indent=4)

#                 st.success(f"Learning trajectory saved to {save_file} and {st.session_state.student_id}")
#             except Exception as e:
#                 st.error(f"Error saving trajectory: {e}")

#             # output_file_path = os.path.join(os.path.dirname(__file__), "..", "expel_agent")
#             # if final_overall_score >= 0.7:
#             #     save_file = os.path.join(output_file_path, "success.json")
#             # else:
#             #     save_file = os.path.join(output_file_path, "fail.json")
#             # try:
#             #     if os.path.exists(save_file):
#             #         with open(save_file, "r") as f:
#             #             data = json.load(f)
#             #     else:
#             #         data = {}
#             #     data[st.session_state.notes_path][st.session_state.student_id] = st.session_state.trajectory
#             #     with open(save_file, "w") as f:
#             #         json.dump(data, f, indent=4)
#             #     st.success(f"Learning trajectory saved to {save_file}")
#             # except Exception as e:
#             #     st.error(f"Error saving trajectory: {e}")

#             # Update student.json
#             try:
#                 student_json_path = os.path.join(os.path.dirname(__file__), "..", "student_detail.json")
#                 with open(student_json_path, "r") as f:
#                     student_data = json.load(f)
#                 student_data[st.session_state.student_id]["topics_learnt"] = list(set(st.session_state.topics_learnt)) # Remove duplicates
#                 student_data[st.session_state.student_id]["issue_topic"] = list(set(st.session_state.issue_topics)) # Remove duplicates
#                 with open(student_json_path, "w") as f:
#                     json.dump(student_data, f, indent=4)
#                 #st.success("Student profile updated.")
#             except Exception as e:
#                 st.error(f"Error updating student_detail.json: {e}")
            
#             st.info("The learning session has concluded.")
#             st.session_state.current_stage = 'finished'
#             st.balloons()
#             # st.stop() # Stop further execution - removed to allow sidebar to display

#         else:
#             st.info("More topics are needed to fully address your query. Continuing with the next section.")
#             st.session_state.current_stage = 'plan_lecture'
#             st.rerun()

elif st.session_state.current_stage == 'check_end':
    #st.subheader("Checking Overall Progress")
    with st.spinner("Determining if more topics are needed..."):
        topics_done = st.session_state.topics_learnt + st.session_state.topics_cant_learnt
        check = Endagent(st.session_state.material, topics_done)
        if "END" in check:
            st.success("Congratulations! You've covered all necessary topics for your query. 🎉")
            final_overall_score = st.session_state.total_correct_questions / st.session_state.total_questions if st.session_state.total_questions > 0 else 0
            st.write(f"Your overall learning score: **{final_overall_score:.2f}**")

            # Save trajectory
            # output_file_path = os.path.join(os.path.dirname(__file__), "..", "..", "expel_agent")
            if final_overall_score >= 0.7:
                # save_file = os.path.join(output_file_path, "success.json")
                save_file = "success.json"
            else:
                save_file = "fail.json"

            try:
                data = read_json_from_s3(save_file)
                if not isinstance(data, dict):
                    data = {}

                notes_path = st.session_state.notes_path
                student_id = st.session_state.student_id.strip()
                st.write(student_id)
                trajectory = st.session_state.trajectory

                # Ensure correct structure
                if notes_path not in data:
                    data[notes_path] = {}

                if student_id not in data[notes_path]:
                    data[notes_path][student_id] = []

                data[notes_path][student_id].append(trajectory)

                # Save back
                write_json_to_s3(save_file, data)

                st.success(f"Learning trajectory saved to {save_file}")
            except Exception as e:
                st.error(f"Error saving trajectory: {e}")

            # Update student.json
            try:
                # student_json_path = os.path.join(os.path.dirname(__file__), "..", "..", "student_detail.json")
                student_json_path = "student_detail.json"
                student_data = read_json_from_s3(student_json_path)
                if not isinstance(student_data, dict):
                    student_data = {}
                student_id = st.session_state.student_id.strip()
                student_data[student_id]["topics_learnt"] = list(set(st.session_state.topics_learnt)) # Remove duplicates
                student_data[student_id]["issue_topic"] = list(set(st.session_state.topics_cant_learnt)) # Remove duplicates
                write_json_to_s3(student_json_path, student_data)
                #st.success("Student profile updated.")
            except Exception as e:
                st.error(f"Error updating student_detail.json: {e}")
            
            st.info("The learning session has concluded.")
            st.session_state.current_stage = 'finished'
            st.balloons()
        else:
            st.info("More topics are needed to fully address your query. Continuing with the next section.")
            st.session_state.current_stage = 'plan_lecture'
            st.rerun()

elif st.session_state.current_stage == 'finished':
    st.subheader("Session Concluded")
    st.write("Thank you for using the Intelligent Tutoring System. You can refresh the page to start a new session.")

st.sidebar.header("Session Status")
st.sidebar.write(f"**Student ID:** {st.session_state.get('student_id', 'Not Provided')}")
st.sidebar.write(f"**Student Name:** {st.session_state.get('student_name', 'Not Provided')}")
st.sidebar.write(f"**Topics Learnt:** {st.session_state.topics_learnt}")
st.sidebar.write(f"**Topics Not Learnt** {st.session_state.topics_cant_learnt}")
st.sidebar.write(f"**Current Stage:** {st.session_state.current_stage.replace('_', ' ').title()}")
st.sidebar.write(f"**Total Questions Asked:** {st.session_state.total_questions}")
st.sidebar.write(f"**Total Correct Answers:** {st.session_state.total_correct_questions}")

if st.sidebar.button("Reset Session"):
    for key in st.session_state.keys():
        del st.session_state[key]
    st.rerun()