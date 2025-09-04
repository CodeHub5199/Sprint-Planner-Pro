import streamlit as st
from datetime import datetime
import pandas as pd
import sqlite3

# Database connection with caching
@st.cache_resource
def get_connection():
    conn = sqlite3.connect('sprint_management.db', check_same_thread=False)
    conn.execute("SELECT 1")  # Verify connection
    return conn

# CSS styles for consistent design (adapted from team.py)
custom_css = """
<style>
    /* Hide sidebar nav */
    [data-testid="stSidebarNav"] { display: none; }
    
    /* Container styling */
    .main-container {
        padding: 20px;
        background-color: #f8f9fa;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    /* Table styling */
    .stDataFrame {
        border-radius: 8px;
        border: 1px solid #e0e0e0;
    }
    
    .stDataFrame [data-testid="stTable"] {
        background-color: white;
    }
    
    /* Table header styling */
    .stDataFrame th {
        background-color: #f5f3ff !important;
        color: #7e22ce !important;
        font-weight: 600;
        border-bottom: 2px solid #e0e0e0;
    }
    
    /* Table cell styling */
    .stDataFrame td {
        padding: 12px !important;
        border-bottom: 1px solid #f0f0f0;
    }
    
    /* Hover effect for rows */
    .stDataFrame tr:hover {
        background-color: #f5f3ff !important;
    }
    
    /* Header styling */
    .header-container {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 20px;
    }
    
    /* Button styling */
    .stButton>button {
        border: 1px solid #7e22ce;
        color: #7e22ce;
        background-color: white;
        border-radius: 8px;
        padding: 8px 16px;
        transition: all 0.3s ease;
        width: 100%;
    }
    
    .stButton>button:hover {
        background-color: #7e22ce !important;
        color: white !important;
        border-color: #7e22ce !important;
        transform: translateY(-2px);
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
</style>
"""

# Apply custom CSS
st.markdown(custom_css, unsafe_allow_html=True)

# Main container for layout
with st.container():
    # Header with icon
    st.markdown("""
    <div class="header-container">
        <h2 style='margin: 0;'>Team Members</h2>
        <span style='font-size: 24px;'>👥</span>
    </div>
    """, unsafe_allow_html=True)
    
    st.caption("View and manage team members and their roles")
    
    try:
        with st.spinner("Loading team members..."):
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM member")
            members = cursor.fetchall()
            members = [row[1:] for row in members]
            columns = ['Name', 'Team', 'Role']
            df = pd.DataFrame(members, columns=columns)
            
            # Display styled DataFrame
            with st.container(border=True):
                st.markdown("### Member List")
                st.dataframe(
                    df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Name": st.column_config.TextColumn(
                            "Name",
                            help="Team member name",
                            width="medium"
                        ),
                        "Team": st.column_config.TextColumn(
                            "Team",
                            help="Team name",
                            width="medium"
                        ),
                        "Role": st.column_config.TextColumn(
                            "Role",
                            help="Team member role",
                            width="medium"
                        )
                    }
                )
                
            # Display metrics
            with st.expander("📊 Team Overview", expanded=True):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Total Members", len(df))
                
                with col2:
                    unique_teams = df['Team'].nunique()
                    st.metric("Unique Teams", unique_teams)
                
                with col3:
                    unique_roles = df['Role'].nunique()
                    st.metric("Unique Roles", unique_roles)
                
                # Team distribution visualization
                st.markdown("### Team Distribution")
                team_counts = df['Team'].value_counts()
                st.bar_chart(team_counts, color='#7e22ce', height=300)
                st.caption("Number of members per team")
            
            st.toast(f"Loaded {len(df)} team members", icon="✅")
            
    except sqlite3.Error as e:
        st.error(f"⚠️ Failed to load team members: {e}")