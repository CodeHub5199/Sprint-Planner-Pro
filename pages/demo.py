import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime

# Database connection with caching
@st.cache_resource
def get_connection():
    conn = sqlite3.connect('sprint_management.db', check_same_thread=False)
    conn.execute("SELECT 1")  # Verify connection
    return conn

# Apply the same CSS styling from teams.py
custom_css = """
<style>
    /* Hide sidebar nav and improve styling */
    [data-testid="stSidebarNav"] { display: none; }
    /* Button styling */
    .stButton>button {
        border: 1px solid #7e22ce;
        color: #7e22ce;
        background-color: white;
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
    
    /* Main container styling - applied to all columns */
    .column-container {
        display: flex;
        align-items: center;
        height: 100%;
        min-height: 30px;
        padding: 0 8px;
    }
    
    /* Badge styling - base for all badges */
    .column-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-weight: 500;
        font-size: 0.95rem;
        padding: 6px 10px;
        border-radius: 16px;
        background-color: rgba(255, 255, 255, 0.9);
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
    }
    
    /* Status specific styles */
    .status-completed {
        color: #16a34a;
        border-left: 3px solid #16a34a;
        background-color: #f0fdf4;
    }
    
    .status-in-progress {
        color: #d97706;
        border-left: 3px solid #f59e0b;
        background-color: #fffbeb;
    }
    
    .status-upcoming {
        color: #1d4ed8;
        border-left: 3px solid #3b82f6;
        background-color: #eff6ff;
    }
    
    /* Days specific styles */
    .days-completed {
        color: #16a34a;
        border-left: 3px solid #16a34a;
        background-color: #f0fdf4;
    }
    
    .days-in-progress {
        color: #d97706;
        border-left: 3px solid #f59e0b;
        background-color: #fffbeb;
    }
    
    .days-upcoming {
        color: #1d4ed8;
        border-left: 3px solid #3b82f6;
        background-color: #eff6ff;
    }
    
    /* Team name style */
    .team-name {
        color: #7e22ce;
        border-left: 3px solid #7e22ce;
        background-color: #f5f3ff;
    }
    
    /* Icon styling */
    .column-icon {
        font-size: 1.1rem;
        display: flex;
    }
    
    /* Ensure columns align properly */
    div[data-testid="column"] {
        min-height: 60px;
        justify-content: center;
    }
    
    /* Data editor styling */
    .stDataEditor {
        border-radius: 8px;
        border: 1px solid #e0e0e0;
    }
    .stDataEditor th {
        background-color: #f5f3ff !important;
    }
    .stDataEditor [data-baseweb="select"] {
        min-width: 120px;
    }
    
    /* Metric cards */
    .metric-card {
        border-radius: 10px;
        padding: 15px;
        background-color: #f8f9fa;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border-left: 4px solid #7e22ce;
        margin-bottom: 10px;
    }
    .metric-title {
        font-size: 14px;
        color: #6b7280;
        font-weight: 500;
        margin-bottom: 5px;
    }
    .metric-value {
        font-size: 24px;
        font-weight: 700;
        color: #111827;
    }
    .metric-delta {
        font-size: 12px;
        color: #6b7280;
    }
</style>
"""
st.markdown(custom_css, unsafe_allow_html=True)

# Load sprint data
sprints_data = {}
try:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sprint")
    sprints = cursor.fetchall()
    for sprint in sprints:
        display_str = f'Sprint {sprint[1]} ({sprint[2]} TO {sprint[3]})'
        start_date = datetime.strptime(sprint[2], '%Y-%m-%d').date()
        end_date = datetime.strptime(sprint[3], '%Y-%m-%d').date()

        if start_date < datetime.now().date():
            sprints_data[display_str] = {
                'start_date': sprint[2],
                'end_date': sprint[3]
            }
except sqlite3.Error as e:
    st.error(f"Failed to load sprints: {e}")

sprints = list(sprints_data.keys())[::-1]

# Create columns for sprint info
col1, col2, col3, col4 = st.columns([4,2,2,2])

# Column 1: Sprint selection
with col1:
    selected_sprint = st.selectbox(
        'Select Sprint', 
        sprints,
        label_visibility="collapsed",
        key="sprint_selector"
    )

# Section header
st.markdown("""
<div style="display: flex; align-items: center; gap: 10px; margin-bottom: 20px;">
    <h2 style='margin: 0;'>Demo Tracking</h2>
    <span style='font-size: 24px;'>🎤</span>
</div>
""", unsafe_allow_html=True)

# Function to load demo items
# Function to load demo items
demo_data = pd.DataFrame({
    'Work ID': pd.Series(dtype=str),
    'Work Item': pd.Series(dtype=str),
    'Member': pd.Series(dtype=str),
    'Impact': pd.Series(dtype=str),
    'Team': pd.Series(dtype=str),
    'Approver': pd.Series(dtype=str),
    'Feedback': pd.Series(dtype=str),
})

try:
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # First load all work items marked for demo
        cursor.execute(f'''
            SELECT work_id, work_item, assign_to 
            FROM work_item 
            WHERE sprint_name = "{selected_sprint}" AND demo = "Yes"
        ''')
        demo_work_items = cursor.fetchall()
        
        # Then load any existing demo tracking data
        cursor.execute(f'''
            SELECT work_id, work_item, member_name, impact, 
                   team_name, approver, feedback
            FROM demo 
            WHERE sprint_name = "{selected_sprint}"
        ''')
        saved_demos = cursor.fetchall()
        
        # Create a dictionary of existing demo items for quick lookup
        demo_dict = {item[0]: item[1:] for item in saved_demos}
        
        # Prepare the DataFrame with demo items
        demo_items = []
        for item in demo_work_items:
            work_id = item[0]
            if work_id in demo_dict:
                # Use saved demo data if exists
                demo_items.append((work_id, *demo_dict[work_id]))
            else:
                # Create new entry with basic info
                demo_items.append((
                    work_id, 
                    item[1],  # work_item
                    item[2],  # assign_to (member_name)
                    "",      # impact
                    st.session_state.get("selected_team", ""),  # team_name
                    "",      # approver
                    ""      # feedback
                ))
        
        # Create DataFrame if we have items
        if demo_items:
            demo_data = pd.DataFrame(demo_items, columns=[
                'Work ID', 'Work Item', 'Member', 'Impact',
                'Team', 'Approver', 'Feedback'
            ])
            st.toast(f"Loaded {len(demo_data)} demo items", icon="✅")
        
except sqlite3.Error as e:
    st.error(f"⚠️ Database error: {e}")

# Enhanced data editor for demo tracking
with st.container(border=True):
    st.markdown("### Demo Items")
    st.caption("Track demo details for work items marked for demonstration")
    
    display_df = demo_data.copy()
    
    edited_df = st.data_editor(
        display_df,
        column_config={
            "Work ID": st.column_config.TextColumn(
                "Work ID",
                help="Azure DevOps work item ID",
                width="small",
                disabled=True
            ),
            "Work Item": st.column_config.TextColumn(
                "Description",
                help="Work item title/description",
                width="large",
                disabled=True
            ),
            "Member": st.column_config.TextColumn(
                "Member",
                help="Team member responsible",
                width="medium",
                disabled=True
            ),
            "Impact": st.column_config.TextColumn(
                "Impact",
                help="Business impact/benefits",
                width="medium"
            ),
            "Team": st.column_config.TextColumn(
                "Team",
                help="Team name",
                width="medium",
                disabled=True
            ),
            "Approver": st.column_config.TextColumn(
                "Approver",
                help="Who needs to approve the demo",
                width="medium"
            ),
            "Feedback": st.column_config.TextColumn(
                "Feedback",
                help="Feedback from stakeholders",
                width="large"
            )
        },
        num_rows="fixed",
        hide_index=True,
        use_container_width=True,
        key="demo_items_editor"
    )

# Save button to store the demo tracking data
if st.button("💾 Save Demo Data"):
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            changes_made = 0
            
            for index, row in edited_df.iterrows():
                work_id = row['Work ID']
                if not work_id or pd.isna(work_id):
                    continue
                    
                # Prepare data for insert/update
                data = (
                    selected_sprint,
                    row['Team'],
                    row['Member'],
                    work_id,
                    row['Work Item'],
                    row['Impact'],
                    row['Approver'],
                    row['Feedback']
                )
                
                # Check if this demo item already exists
                cursor.execute('''
                    SELECT 1 FROM demo 
                    WHERE sprint_name = ? 
                    AND work_id = ?
                ''', (selected_sprint, work_id))
                
                exists = cursor.fetchone()
                
                if exists:
                    # Update existing record - only need 8 parameters (7 values + 2 conditions)
                    cursor.execute('''
                        UPDATE demo SET
                        team_name = ?,
                        member_name = ?,
                        work_item = ?,
                        impact = ?,
                        approver = ?,
                        feedback = ?
                        WHERE sprint_name = ? AND work_id = ?
                    ''', (
                        row['Team'],
                        row['Member'],
                        row['Work Item'],
                        row['Impact'],
                        row['Approver'],
                        row['Feedback'],
                        selected_sprint,
                        work_id
                    ))
                else:
                    # Insert new record - needs all 8 parameters
                    cursor.execute('''
                        INSERT INTO demo 
                        (sprint_name, team_name, member_name,
                        work_id, work_item, impact,
                        approver, feedback)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', data)
                changes_made += 1
            
            conn.commit()
            st.success(f"✅ Successfully saved {changes_made} demo items!")
            
    except sqlite3.Error as e:
        st.error(f"⚠️ Database error: {str(e)}")
        if conn:
            conn.rollback()
    except Exception as e:
        st.error(f"⚠️ Unexpected error: {str(e)}")
        if conn:
            conn.rollback()