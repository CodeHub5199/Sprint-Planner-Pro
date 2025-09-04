import streamlit as st
from datetime import datetime
import sqlite3
from time import sleep

# Initialize connection per session
@st.cache_resource
def get_connection():
    conn = sqlite3.connect('sprint_management.db', check_same_thread=False)
    conn.execute("SELECT 1")
    return conn

# Custom CSS for improved UI
st.markdown("""
<style>
    /* Main container styling */
    .stApp {
        background-color: #f9fafb;
    }
    
    /* Expander headers */
    .st-expanderHeader {
        background-color: #f3f4f6 !important;
        border-radius: 8px !important;
        padding: 0.75rem 1rem !important;
        font-weight: 600 !important;
    }
    
    /* Form input styling */
    .stTextInput>div>div>input, 
    .stDateInput>div>div>input,
    .stSelectbox>div>div>select {
        background-color: white !important;
        border-radius: 8px !important;
        border: 1px solid #e5e7eb !important;
    }
    
    /* Primary buttons */
    .stButton>button {
        background-color: #7e22ce !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 0.5rem 1rem !important;
        font-weight: 500 !important;
        transition: all 0.2s ease !important;
    }
    
    .stButton>button:hover {
        background-color: #6b21a8 !important;
        transform: translateY(-1px);
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    /* Success messages */
    .stAlert .st-ae {
        background-color: #ecfdf5 !important;
        border-left: 4px solid #10b981 !important;
    }
    
    /* Error messages */
    .stAlert .st-df {
        background-color: #fef2f2 !important;
        border-left: 4px solid #ef4444 !important;
    }
    
    /* Warning messages */
    .stAlert .st-ag {
        background-color: #fffbeb !important;
        border-left: 4px solid #f59e0b !important;
    }
    
    /* Section headers */
    .section-header {
        font-size: 1.1rem;
        font-weight: 600;
        color: #374151;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid #e5e7eb;
    }
</style>
""", unsafe_allow_html=True)

# Page header
st.title("Admin Dashboard")
st.markdown("---")

# Create Sprint Section
with st.expander('📅 Create New Sprint', expanded=True):
    st.markdown('<p class="section-header">Sprint Details</p>', unsafe_allow_html=True)
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT sprint_name FROM sprint ORDER BY id DESC LIMIT 1")
        result = cursor.fetchone()
        last_sprint = result[0] if result else 1
    except sqlite3.Error as e:
        st.error(f"Failed to load sprint data: {e}")
        last_sprint = 1
    
    current_sprint = last_sprint + 1
    sprint_name = st.text_input("Sprint Name", f"Sprint {current_sprint}", disabled=True)
    
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start Date", datetime.now(), key="start_date")
    with col2:
        end_date = st.date_input("End Date", datetime.now(), key="end_date")
    
    if st.button("🚀 Create Sprint", type="primary"):
        if start_date >= end_date:
            st.error("End date must be after start date")
        else:
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute(
                    """INSERT INTO sprint 
                    (sprint_name, start_date, end_date) 
                    VALUES (?, ?, ?)""",
                    (current_sprint, start_date, end_date)
                )
                conn.commit()
                st.success(f"Sprint {sprint_name} created successfully!")
                sleep(1.5)
                st.rerun()
            except sqlite3.IntegrityError:
                st.error(f"Sprint {sprint_name} already exists!")
                conn.rollback()
            except Exception as e:
                st.error(f"Error creating sprint: {e}")
                if conn:
                    conn.rollback()

# Add Member Section
with st.expander('👥 Add Team Member', expanded=False):
    st.markdown('<p class="section-header">Member Details</p>', unsafe_allow_html=True)
    roles = ['Developer', 'Developer Lead', 'Tester']
    member_name = st.text_input('Member Name', placeholder="Enter member's full name")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT team_name FROM teams ORDER BY team_name")
        teams = [row[0] for row in cursor.fetchall()]
    except sqlite3.Error as e:
        st.error(f"Failed to load teams: {e}")
        teams = []
    
    col1, col2 = st.columns(2)
    with col1:
        team_name = st.selectbox('Assign to Team', teams, index=0 if teams else None)
    with col2:
        role = st.selectbox('Select Role', roles)
    
    if st.button("➕ Add Member", type="primary"):
        if not member_name:
            st.error("Please enter member name")
        elif not teams:
            st.error("No teams available - please create a team first")
        else:
            try:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT 1 FROM member WHERE member_name = ? AND team_name = ?",
                    (member_name, team_name)
                )
                
                if cursor.fetchone():
                    st.warning(f"Member '{member_name}' already exists in team '{team_name}'")
                else:
                    cursor.execute(
                        "INSERT INTO member (member_name, team_name, role) VALUES (?, ?, ?)",
                        (member_name, team_name, role)
                    )
                    conn.commit()
                    st.success(f"✅ {member_name} added to {team_name} successfully!")
                    sleep(1.5)
                    st.rerun()
            except Exception as e:
                st.error(f"Error adding member: {e}")
                if conn:
                    conn.rollback()

# Create Team Section
with st.expander('🏗️ Create New Team', expanded=False):
    st.markdown('<p class="section-header">Team Details</p>', unsafe_allow_html=True)
    
    team_name = st.text_input('Team Name', placeholder="Enter new team name")
    
    if st.button("🏁 Create Team", type="primary"):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM teams WHERE team_name = ?", (team_name,))
            
            if cursor.fetchone():
                st.error(f"Team '{team_name}' already exists! Team names must be unique.")
            else:
                cursor.execute("INSERT INTO teams (team_name) VALUES (?)", (team_name,))
                conn.commit()
                st.success(f"🏆 Team '{team_name}' created successfully!")
                sleep(1.5)
                st.rerun()
        except Exception as e:
            st.error(f"Error creating team: {e}")
            if conn:
                conn.rollback()
        finally:
            if conn:
                conn.close()