import streamlit as st

st.set_page_config(
    page_title="DART",
    page_icon="👋",
)

st.title("DART:By Schole")

st.header("Student Information")

# Initialize session state if not already set
if "student_name" not in st.session_state:
    st.session_state.student_name = ""
if "student_id" not in st.session_state:
    st.session_state.student_id = ""

# Input fields
name = st.text_input("Enter your full name:")
student_id = st.text_input("Enter your student ID:")

# Submit button
if st.button("Submit"):
    if name.strip() and student_id.strip():
        # Save in session state
        st.session_state.student_name = name.strip()
        st.session_state.student_id = student_id.strip()
        
        # Redirect to the pre-quiz page
        st.switch_page("pages/1_Pre Quiz.py")
    else:
        st.warning("Please enter both name and student ID.")
