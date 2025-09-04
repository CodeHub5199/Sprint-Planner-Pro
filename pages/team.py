import streamlit as st
from datetime import datetime
import pandas as pd
import sqlite3
import base64
import requests

# Initialize connection per session
@st.cache_resource
def get_connection():
    conn = sqlite3.connect('sprint_management.db', check_same_thread=False)
    conn.execute("SELECT 1")
    return conn

# Function to load capacity planning data (moved up to be accessible earlier)
def load_capacity_data(sprint_name, team_name):
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f'SELECT member_name FROM member WHERE team_name = "{team_name}"')
            team_members = [name[0] for name in cursor.fetchall()]
            
            if not team_members:
                return pd.DataFrame(columns=[
                    'Member', 'Max Cap', 'Org. Holiday', 
                    'Un/Planned Leave', 'Actual Cap', 'Leave Dates'
                ]), []
            
            cursor.execute('''SELECT 
                            member_name, max_capacity, org_holiday, 
                            un_planned_leaves, actual_capacity, leave_dates
                            FROM capacity_planning 
                            WHERE sprint_name = ? AND team_name = ?''', 
                        (sprint_name, team_name))
            
            saved_data = cursor.fetchall()
            
            if saved_data:
                df = pd.DataFrame(saved_data, columns=[
                    'Member', 'Max Cap', 'Org. Holiday', 
                    'Un/Planned Leave', 'Actual Cap', 'Leave Dates'
                ])
                st.toast(f"Loaded capacity data for {len(df)} members", icon="✅")
                return df, team_members
            
            empty_df = pd.DataFrame({
                'Member': team_members,
                'Max Cap': [0] * len(team_members),
                'Org. Holiday': [''] * len(team_members),
                'Un/Planned Leave': [0.0] * len(team_members),
                'Actual Cap': [0] * len(team_members),
                'Leave Dates': [''] * len(team_members)
            })
            return empty_df, team_members
            
    except sqlite3.Error as e:
        st.error(f"⚠️ Database error: {e}")
        return pd.DataFrame(columns=[
            'Member', 'Max Cap', 'Org. Holiday', 
            'Un/Planned Leave', 'Actual Cap', 'Leave Dates'
        ]), []

custom_css = """
<style>
    [data-testid="stSidebarNav"] { display: none; }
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
</style>
"""

tabs_css = """
<style>
    [data-testid="stTabs"] {
        margin-top: 20px;
        border-bottom: 1px solid #e0e0e0;
    }
    button[data-baseweb="tab"] {
        padding: 12px 24px;
        background-color: white;
        color: #7e22ce !important;
        border: 1px solid #e0e0e0 !important;
        border-bottom: none !important;
        border-radius: 8px 8px 0 0 !important;
        margin-right: 4px !important;
        font-weight: 500;
        transition: all 0.3s ease;
    }
    button[data-baseweb="tab"]:hover {
        background-color: #f5f3ff !important;
        color: #7e22ce !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        background-color: #7e22ce !important;
        color: white !important;
        border-color: #7e22ce !important;
        font-weight: 600;
    }
    [data-testid="stVerticalBlock"] > [style*="flex-direction: column"] {
        padding: 20px 0;
    }
    [data-testid="stTabs"] > [role="tablist"] {
        border-bottom: none !important;
    }
</style>
"""

column_styles = """
<style>
div[role="listbox"] {
        border-radius: 8px !important;
        border: 1px solid #7e22ce !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1) !important;
    }
    div[role="option"] {
        padding: 8px 12px !important;
    }
    div[role="option"]:hover {
        background-color: #f5f3ff !important;
        color: #7e22ce !important;
    }
    div[aria-selected="true"] {
        background-color: #7e22ce !important;
        color: white !important;
    }
    .column-container {
        display: flex;
        align-items: center;
        height: 100%;
        min-height: 30px;
        padding: 0 8px;
    }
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
    .team-name {
        color: #7e22ce;
        border-left: 3px solid #7e22ce;
        background-color: #f5f3ff;
    }
    .column-icon {
        font-size: 1.1rem;
        display: flex;
    }
    div[data-testid="column"] {
        min-height: 60px;
        justify-content: center;
    }
</style>
"""

st.markdown(custom_css, unsafe_allow_html=True)
st.markdown(column_styles, unsafe_allow_html=True)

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
    st.error(f"Failed to load teams: {e}")

sprints = list(sprints_data.keys())[::-1]

col1, col2, col3, col4 = st.columns([4,2,2,2])

with col1:
    selected_sprint = st.selectbox(
        'Select Sprint', 
        sprints,
        label_visibility="collapsed",
        key="sprint_selector"
    )

start_date = datetime.strptime(sprints_data[selected_sprint]['start_date'], '%Y-%m-%d').date()
end_date = datetime.strptime(sprints_data[selected_sprint]['end_date'], '%Y-%m-%d').date()
today = datetime.now().date()

with col2:
    if end_date < today:
        st.markdown(f"""
        <div class="column-container" style="margin-left: 2rem;">
            <div class="column-badge status-completed">
                <span class="column-icon">✓</span>
                <span>Completed</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    elif start_date <= today <= end_date:
        st.markdown(f"""
        <div class="column-container" style="margin-left: 2rem;">
            <div class="column-badge status-in-progress">
                <span class="column-icon">↻</span>
                <span>In Progress</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="column-container" style="margin-left: 2rem;">
            <div class="column-badge status-upcoming">
                <span class="column-icon">⏱</span>
                <span>Upcoming</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

with col3:
    if end_date < today:
        days_ago = (today - end_date).days
        st.markdown(f"""
        <div class="column-container" style="margin-left: 1rem;">
            <div class="column-badge days-completed">
                <span class="column-icon">✓</span>
                <span>Ended {days_ago}d ago</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    elif start_date <= today <= end_date:
        days_left = (end_date - today).days
        st.markdown(f"""
        <div class="column-container" style="margin-left: 1rem;">
            <div class="column-badge days-in-progress">
                <span class="column-icon">⏳</span>
                <span>{days_left}d left</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        days_until = (start_date - today).days
        st.markdown(f"""
        <div class="column-container" style="margin-left: 1rem;">
            <div class="column-badge days-upcoming">
                <span class="column-icon">⌛</span>
                <span>Starts in {days_until}d</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="column-container">
        <div class="column-badge team-name">
            <span class="column-icon">👥</span>
            <span>{st.session_state.get("selected_team", "No team selected")}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

st.divider()

st.markdown(tabs_css, unsafe_allow_html=True)

tabs_list = ['Sprint Goal', 'Capacity Planning', 'Retrospective', 'Sprint Analytics']
tab1, tab2, tab3, tab4 = st.tabs(tabs_list)

with tab1:
    selected_team = st.session_state.get("selected_team", "No team selected")
    st.markdown("""
    <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 20px;">
        <h2 style='margin: 0;'>Sprint Backlog</h2>
        <span style='font-size: 24px;'>📋</span>
    </div>
    """, unsafe_allow_html=True)
    
    def load_work_items(sprint_name, team_name):
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                with st.spinner("Loading team members..."):
                    cursor.execute(f"SELECT * FROM member WHERE team_name = '{team_name}'")
                    assignees = [row[1] for row in cursor.fetchall()]
                with st.spinner(f"Loading work items for {sprint_name}..."):
                    cursor.execute('''SELECT 
                                    work_id, work_type, work_item, assign_to, 
                                    story_points, status, remark, demo 
                                    FROM work_item 
                                    WHERE sprint_name = ? AND team_name = ?''', 
                                (sprint_name, team_name))
                    saved_items = cursor.fetchall()
                if saved_items:
                    df = pd.DataFrame(saved_items, columns=[
                        'Work ID', 'Work Type', 'Work Item', 'Assign To',
                        'Story Points', 'Status', 'Remark', 'Demo'
                    ])
                    st.toast(f"Loaded {len(df)} work items", icon="✅")
                    return df, assignees
                return pd.DataFrame({
                    'Work ID': pd.Series(dtype='str'),
                    'Work Type': pd.Series(dtype='str'),
                    'Work Item': pd.Series(dtype='str'),
                    'Assign To': pd.Series(dtype='str'),
                    'Story Points': pd.Series(dtype='int'),
                    'Status': pd.Series(dtype='str'),
                    'Remark': pd.Series(dtype='str'),
                    'Demo': pd.Series(dtype='str')
                }), assignees
        except sqlite3.Error as e:
            st.error(f"⚠️ Database error: {e}")
            return pd.DataFrame({
                'Work ID': pd.Series(dtype='str'),
                'Work Type': pd.Series(dtype='str'),
                'Work Item': pd.Series(dtype='str'),
                'Assign To': pd.Series(dtype='str'),
                'Story Points': pd.Series(dtype='int'),
                'Status': pd.Series(dtype='str'),
                'Remark': pd.Series(dtype='str'),
                'Demo': pd.Series(dtype='str')
            }), []

    work_items_data, assignees = load_work_items(selected_sprint, selected_team)

    with st.container(border=True):
        st.markdown("### Work Items")
        st.caption("Add, edit, or remove work items for the current sprint")
        
        display_df = work_items_data.copy()
        st.markdown("""
        <style>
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
        </style>
        """, unsafe_allow_html=True)
        
        edited_df = st.data_editor(
            display_df,
            column_config={
                "Work ID": st.column_config.TextColumn(
                    "Work ID",
                    help="Azure DevOps work item ID",
                    width="small"
                ),
                "Work Type": st.column_config.SelectboxColumn(
                    "Type",
                    options=['User Story', 'Bug', 'Test Case'],
                    default='User Story',
                    width="small",
                    help="Type of work item"
                ),
                "Work Item": st.column_config.TextColumn(
                    "Description",
                    help="Work item title/description",
                    width="large"
                ),
                "Assign To": st.column_config.SelectboxColumn(
                    "Owner",
                    options=assignees,
                    required=True,
                    width="medium",
                    help="Assigned team member"
                ),
                "Story Points": st.column_config.NumberColumn(
                    "Points",
                    min_value=0,
                    max_value=20,
                    step=1,
                    format="%d",
                    width="small",
                    help="Story point estimate"
                ),
                "Status": st.column_config.SelectboxColumn(
                    "Status",
                    options=['Active', 'In Progress', 'Resolved', 'DRFA', 'Descoped', 'Closed'],
                    default="Active",
                    width="medium",
                    help="Current status"
                ),
                "Remark": st.column_config.TextColumn(
                    "Notes",
                    help="Additional comments",
                    width="medium"
                ),
                "Demo": st.column_config.SelectboxColumn(
                    "Demo?",
                    options=['Yes', 'No'],
                    default="No",
                    width="small",
                    help="Requires demo?"
                )
            },
            num_rows="dynamic",
            hide_index=True,
            use_container_width=True,
            key="work_items_editor"
        )

    col1, col2 = st.columns([1, 6])
    with col1:
        save_btn = st.button("💾 Save Changes", help="Save all changes to the database")
        if save_btn:
            try:
                with st.spinner("Saving changes..."):
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        changes_made = 0
                        demo_items_added = 0
                        for index, row in edited_df.iterrows():
                            work_id = row['Work ID']
                            if not work_id or pd.isna(work_id):
                                continue
                            data = (
                                row['Work Type'],
                                row['Work Item'],
                                row['Assign To'],
                                row['Story Points'],
                                row['Status'],
                                row['Remark'] if 'Remark' in row and pd.notna(row['Remark']) else '',
                                row['Demo'],
                                'NA',
                                selected_sprint,
                                selected_team,
                                work_id
                            )
                            cursor.execute("SELECT 1 FROM work_item WHERE work_id = ?", (work_id,))
                            exists = cursor.fetchone()
                            if exists:
                                cursor.execute('''UPDATE work_item SET
                                                work_type=?, work_item=?, assign_to=?,
                                                story_points=?, status=?, remark=?,
                                                demo=?, link=?, sprint_name=?, team_name=?
                                                WHERE work_id=?''', data)
                                cursor.execute("SELECT demo FROM work_item WHERE work_id = ?", (work_id,))
                                old_demo_status = cursor.fetchone()[0]
                                if row['Demo'] == 'Yes' and old_demo_status != 'Yes':
                                    cursor.execute('''INSERT INTO demo 
                                                    (sprint_name, team_name, member_name, work_id, work_item, impact, approver, feedback)
                                                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                                                (selected_sprint, selected_team, row['Assign To'], work_id, row['Work Item'], " ", " ", " "))
                                    demo_items_added += 1
                            else:
                                cursor.execute('''INSERT INTO work_item 
                                                (work_id, work_type, work_item, assign_to,
                                                story_points, status, remark, demo,
                                                link, sprint_name, team_name)
                                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
                                            (work_id, *data[:-1]))
                                if row['Demo'] == 'Yes':
                                    cursor.execute('''INSERT INTO demo 
                                                    (sprint_name, team_name, member_name, work_id, work_item, impact, approver, feedback)
                                                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                                                (selected_sprint, selected_team, row['Assign To'], work_id, row['Work Item'], " ", " ", " "))
                                    demo_items_added += 1
                            changes_made += 1
                        conn.commit()
                        if changes_made > 0:
                            success_msg = f"✅ Successfully saved {changes_made} work items!"
                            if demo_items_added > 0:
                                success_msg += f" Added {demo_items_added} items to demo list."
                            st.success(success_msg)
                            st.rerun()
                        else:
                            st.info("No changes to save")
            except sqlite3.Error as e:
                st.error(f"⚠️ Database error: {str(e)}")
                if conn:
                    conn.rollback()
            except Exception as e:
                st.error(f"⚠️ Unexpected error: {str(e)}")
                if conn:
                    conn.rollback()

    with st.expander("📊 Sprint Metrics Dashboard", expanded=True):
        capacity_data, _ = load_capacity_data(selected_sprint, selected_team)  # Load capacity data once
        if not work_items_data.empty:
            st.markdown("""
            <style>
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
                .type-breakdown {
                    font-size: 12px;
                    margin-top: 8px;
                    border-top: 1px solid #e5e7eb;
                    padding-top: 8px;
                }
                .type-item {
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 4px;
                }
                .type-count {
                    font-weight: 600;
                }
                .user-story { color: #3b82f6; }
                .bug { color: #ef4444; }
                .test-case { color: #10b981; }
            </style>
            """, unsafe_allow_html=True)

            col1, col2, col3 = st.columns(3)
            
            with col1:
                total_points = work_items_data['Story Points'].sum()
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-title">Total Story Points</div>
                    <div class="metric-value">{total_points}</div>
                    <div class="metric-delta">Team capacity: {capacity_data['Actual Cap'].sum() if not capacity_data.empty else 0}</div>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                type_counts = work_items_data['Work Type'].value_counts()
                user_stories = type_counts.get('User Story', 0)
                bugs = type_counts.get('Bug', 0)
                test_cases = type_counts.get('Test Case', 0)
                item_count = len(work_items_data)
                completed_count = len(work_items_data[work_items_data['Status'] == 'Resolved'])
                completion_rate = (completed_count / item_count * 100) if item_count > 0 else 0
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-title">Work Items</div>
                    <div class="metric-value">{item_count}</div>
                    <div class="metric-delta">{completed_count} completed ({completion_rate:.0f}%)</div>
                    <div class="type-breakdown">
                        <div class="type-item">
                            <span class="user-story">User Stories</span>
                            <span class="type-count user-story">{user_stories}</span>
                        </div>
                        <div class="type-item">
                            <span class="bug">Bugs</span>
                            <span class="type-count bug">{bugs}</span>
                        </div>
                        <div class="type-item">
                            <span class="test-case">Test Cases</span>
                            <span class="type-count test-case">{test_cases}</span>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            with col3:
                demo_count = len(work_items_data[work_items_data['Demo'] == 'Yes'])
                demo_completed = len(work_items_data[(work_items_data['Demo'] == 'Yes') & (work_items_data['Status'] == 'Resolved')])
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-title">Demos Required</div>
                    <div class="metric-value">{demo_count}</div>
                    <div class="metric-delta">{demo_completed} ready to demo</div>
                </div>
                """, unsafe_allow_html=True)
            
            if start_date <= today <= end_date:
                sprint_duration = (end_date - start_date).days
                days_elapsed = (today - start_date).days
                progress = min(100, (days_elapsed / sprint_duration) * 100)
                st.progress(int(progress), text=f"Sprint Progress: Day {days_elapsed+1} of {sprint_duration} ({progress:.0f}%)")
        else:
            st.markdown("""
            <div style="text-align: center; padding: 30px; border-radius: 10px; background-color: #f8f9fa;">
                <p style="font-size: 16px; color: #6b7280; margin-bottom: 10px;">
                    <span style="font-size: 24px;">📭</span><br>
                    No work items tracked yet
                </p>
                <p style="font-size: 14px; color: #9ca3af;">
                    Add work items using the editor above to see sprint metrics
                </p>
            </div>
            """, unsafe_allow_html=True)

with tab2:
    st.markdown("""
    <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 20px;">
        <h2 style='margin: 0;'>Capacity Planning</h2>
        <span style='font-size: 24px;'>🧑‍💻</span>
    </div>
    """, unsafe_allow_html=True)
    
    def calculate_actual_capacity(row):
        try:
            max_cap = float(row['Max Cap']) if pd.notna(row['Max Cap']) else 0
            org_holiday = float(row['Org. Holiday']) if pd.notna(row['Org. Holiday']) and row['Org. Holiday'] != '' else 0
            leaves = float(row['Un/Planned Leave']) if pd.notna(row['Un/Planned Leave']) else 0
            return max_cap - (org_holiday + leaves)
        except:
            return 0

    capacity_data, team_members = load_capacity_data(selected_sprint, selected_team)
    display_cap_df = capacity_data.copy()
    if not display_cap_df.empty:
        display_cap_df['Actual Cap'] = display_cap_df.apply(calculate_actual_capacity, axis=1)
    
    with st.container(border=True):
        st.markdown("### Team Capacity")
        st.caption("Plan and track your team's availability for this sprint")
        edited_cap_df = st.data_editor(
            display_cap_df,
            column_config={
                "Member": st.column_config.TextColumn(
                    "Team Member",
                    help="Team member name",
                    width="medium",
                    disabled=True
                ),
                "Max Cap": st.column_config.NumberColumn(
                    "Max Capacity (hrs)",
                    min_value=0,
                    max_value=200,
                    step=1,
                    format="%d",
                    width="small",
                    help="Total available hours for the sprint"
                ),
                "Org. Holiday": st.column_config.NumberColumn(
                    "Org. Holidays (days)",
                    min_value=0,
                    max_value=20,
                    step=0.5,
                    format="%.1f",
                    width="small",
                    help="Company holidays during sprint"
                ),
                "Un/Planned Leave": st.column_config.NumberColumn(
                    "Leave Days",
                    min_value=0,
                    max_value=20,
                    step=0.5,
                    format="%.1f",
                    width="small",
                    help="Planned or unplanned leave days"
                ),
                "Actual Cap": st.column_config.NumberColumn(
                    "Actual Capacity (hrs)",
                    min_value=0,
                    max_value=200,
                    step=1,
                    format="%d",
                    width="small",
                    help="Calculated as: Max Cap - (Org Holidays + Leave Days)",
                    disabled=True
                ),
                "Leave Dates": st.column_config.TextColumn(
                    "Leave Dates",
                    help="Specific dates team member will be out (comma separated)",
                    width="medium"
                )
            },
            num_rows="fixed",
            hide_index=True,
            use_container_width=True,
            key="capacity_editor"
        )

    col1, col2 = st.columns([1, 6])
    with col1:
        save_cap_btn = st.button("💾 Save Capacity", help="Save capacity planning to database")
        if save_cap_btn:
            try:
                with st.spinner("Saving capacity data..."):
                    edited_cap_df['Actual Cap'] = edited_cap_df.apply(calculate_actual_capacity, axis=1)
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        changes_made = 0
                        for index, row in edited_cap_df.iterrows():
                            member = row['Member']
                            if not member or pd.isna(member):
                                continue
                            data = (
                                selected_sprint,
                                selected_team,
                                member,
                                row['Max Cap'],
                                row['Org. Holiday'],
                                row['Un/Planned Leave'],
                                row['Actual Cap'],
                                row['Leave Dates']
                            )
                            cursor.execute('''SELECT 1 FROM capacity_planning 
                                            WHERE sprint_name = ? AND team_name = ? AND member_name = ?''', 
                                        (selected_sprint, selected_team, member))
                            exists = cursor.fetchone()
                            if exists:
                                cursor.execute('''UPDATE capacity_planning SET
                                                max_capacity=?, org_holiday=?, un_planned_leaves=?,
                                                actual_capacity=?, leave_dates=?
                                                WHERE sprint_name=? AND team_name=? AND member_name=?''', 
                                            (*data[3:], *data[:3]))
                            else:
                                cursor.execute('''INSERT INTO capacity_planning 
                                                (sprint_name, team_name, member_name,
                                                max_capacity, org_holiday, un_planned_leaves,
                                                actual_capacity, leave_dates)
                                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)''', data)
                            changes_made += 1
                        conn.commit()
                        if changes_made > 0:
                            st.success(f"✅ Successfully saved capacity for {changes_made} team members!")
                            st.rerun()
                        else:
                            st.info("No capacity changes to save")
            except sqlite3.Error as e:
                st.error(f"⚠️ Database error: {str(e)}")
            except Exception as e:
                st.error(f"⚠️ Unexpected error: {str(e)}")

    with st.expander("📊 Capacity Overview", expanded=True):
        if not capacity_data.empty:
            total_max = capacity_data['Max Cap'].sum()
            total_actual = capacity_data['Actual Cap'].sum()
            utilization = (total_actual / total_max * 100) if total_max > 0 else 0
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Max Capacity", f"{total_max}")
            with col2:
                st.metric("Total Available", f"{total_actual}")
            with col3:
                st.metric("Utilization Rate", f"{utilization:.0f}%")
            st.progress(int(utilization), text=f"Team Capacity Utilization: {utilization:.0f}%")
        else:
            st.info("No capacity data available. Add team members and their capacity above.")

with tab3:
    st.markdown("""
    <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 20px;">
        <h2 style='margin: 0;'>Sprint Retrospective</h2>
        <span style='font-size: 24px;'>🔄</span>
    </div>
    """, unsafe_allow_html=True)
    
    def load_retrospective_data(sprint_name, team_name):
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f'SELECT member_name FROM member WHERE team_name = "{team_name}"')
                team_members = [name[0] for name in cursor.fetchall()]
                if not team_members:
                    return pd.DataFrame(columns=[
                        'Member', 'What Went Well', 'What Did Not Go Well',
                        'Action Plan', 'Ownership', 'ETA', 'Status'
                    ]), []
                cursor.execute('''SELECT 
                                member_name, what_went_well, what_did_not_went_well,
                                action_plan, ownership, ETA, status
                                FROM retrospective 
                                WHERE sprint_name = ? AND team_name = ?''', 
                            (sprint_name, team_name))
                saved_data = cursor.fetchall()
                if saved_data:
                    df = pd.DataFrame(saved_data, columns=[
                        'Member', 'What Went Well', 'What Did Not Go Well',
                        'Action Plan', 'Ownership', 'ETA', 'Status'
                    ])
                    st.toast(f"Loaded retrospective data for {len(df)} members", icon="✅")
                    return df, team_members
                empty_df = pd.DataFrame({
                    'Member': team_members,
                    'What Went Well': [''] * len(team_members),
                    'What Did Not Go Well': [''] * len(team_members),
                    'Action Plan': [''] * len(team_members),
                    'Ownership': [''] * len(team_members),
                    'ETA': [''] * len(team_members),
                    'Status': ['Open'] * len(team_members)
                })
                return empty_df, team_members
        except sqlite3.Error as e:
            st.error(f"⚠️ Database error: {e}")
            return pd.DataFrame(columns=[
                'Member', 'What Went Well', 'What Did Not Go Well',
                'Action Plan', 'Ownership', 'ETA', 'Status'
            ]), []

    retrospective_data, _ = load_retrospective_data(selected_sprint, selected_team)
    display_retro_df = retrospective_data.copy()
    
    with st.container(border=True):
        st.markdown("### Retrospective Items")
        st.caption("Capture what went well, what didn't, and action items for improvement")
        edited_retro_df = st.data_editor(
            display_retro_df,
            column_config={
                "Member": st.column_config.TextColumn(
                    "Team Member",
                    help="Team member name",
                    width="medium",
                    disabled=True
                ),
                "What Went Well": st.column_config.TextColumn(
                    "What Went Well",
                    help="Positive aspects of the sprint",
                    width="large"
                ),
                "What Did Not Go Well": st.column_config.TextColumn(
                    "What Didn't Go Well",
                    help="Challenges or issues faced",
                    width="large"
                ),
                "Action Plan": st.column_config.TextColumn(
                    "Action Plan",
                    help="Steps to address the challenges",
                    width="large"
                ),
                "Ownership": st.column_config.TextColumn(
                    "Owner",
                    help="Person responsible for the action",
                    width="medium"
                ),
                "ETA": st.column_config.TextColumn(
                    "ETA",
                    help="Target completion date",
                    width="small"
                ),
                "Status": st.column_config.TextColumn(
                    "Status",
                    default="Open",
                    width="medium",
                    help="Current status of the action item"
                )
            },
            num_rows="fixed",
            hide_index=True,
            use_container_width=True,
            key="retrospective_editor"
        )

    col1, col2 = st.columns([1, 6])
    with col1:
        save_retro_btn = st.button("💾 Save Retrospective", help="Save retrospective data to database")
        if save_retro_btn:
            try:
                with st.spinner("Saving retrospective data..."):
                    with get_connection() as conn:
                        cursor = conn.cursor()
                        changes_made = 0
                        for index, row in edited_retro_df.iterrows():
                            member = row['Member']
                            if not member or pd.isna(member):
                                continue
                            data = (
                                selected_sprint,
                                selected_team,
                                member,
                                row['What Went Well'],
                                row['What Did Not Go Well'],
                                row['Action Plan'],
                                row['Ownership'],
                                row['ETA'] if pd.notna(row['ETA']) else '',
                                row['Status']
                            )
                            cursor.execute('''SELECT 1 FROM retrospective 
                                            WHERE sprint_name = ? AND team_name = ? AND member_name = ?''', 
                                        (selected_sprint, selected_team, member))
                            exists = cursor.fetchone()
                            if exists:
                                cursor.execute('''UPDATE retrospective SET
                                                what_went_well=?, what_did_not_went_well=?, action_plan=?,
                                                ownership=?, ETA=?, status=?
                                                WHERE sprint_name=? AND team_name=? AND member_name=?''', 
                                            (*data[3:], *data[:3]))
                            else:
                                cursor.execute('''INSERT INTO retrospective 
                                                (sprint_name, team_name, member_name,
                                                what_went_well, what_did_not_went_well, action_plan,
                                                ownership, ETA, status)
                                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''', data)
                            changes_made += 1
                        conn.commit()
                        if changes_made > 0:
                            st.success(f"✅ Successfully saved retrospective for {changes_made} team members!")
                            st.rerun()
                        else:
                            st.info("No retrospective changes to save")
            except sqlite3.Error as e:
                st.error(f"⚠️ Database error: {str(e)}")
            except Exception as e:
                st.error(f"⚠️ Unexpected error: {str(e)}")

    with st.expander("📊 Retrospective Overview", expanded=True):
        if not retrospective_data.empty:
            total_items = len(retrospective_data)
            completed_items = len(retrospective_data[retrospective_data['Status'] == 'Completed'])
            completion_rate = (completed_items / total_items * 100) if total_items > 0 else 0
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Action Items", f"{total_items}")
            with col2:
                st.metric("Completed Items", f"{completed_items}")
            with col3:
                st.metric("Completion Rate", f"{completion_rate:.0f}%")
            status_counts = retrospective_data['Status'].value_counts()
            st.markdown("**Status Distribution**")
            for status, count in status_counts.items():
                st.progress(int((count / total_items) * 100), text=f"{status}: {count} items")
        else:
            st.info("No retrospective data available. Add team members and their feedback above.")

with tab4:
    st.markdown("""
    <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 20px;">
        <h2 style='margin: 0;'>Sprint Analytics</h2>
        <span style='font-size: 24px;'>📈</span>
    </div>
    """, unsafe_allow_html=True)
    
    def load_analytics_data(sprint_name, team_name):
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''SELECT story_points, status, demo 
                                FROM work_item 
                                WHERE sprint_name = ? AND team_name = ?''',
                            (sprint_name, team_name))
                work_items = cursor.fetchall()
                cursor.execute('''SELECT actual_capacity 
                                FROM capacity_planning 
                                WHERE sprint_name = ? AND team_name = ?''',
                            (sprint_name, team_name))
                capacity_data = cursor.fetchall()
                return work_items, capacity_data
        except sqlite3.Error as e:
            st.error(f"Database error: {e}")
            return [], []

    work_items, capacity_data = load_analytics_data(selected_sprint, selected_team)
    work_items_df = pd.DataFrame(work_items, columns=['Story Points', 'Status', 'Demo'])
    capacity_df = pd.DataFrame(capacity_data, columns=['Actual Capacity'])
    
    total_committed = work_items_df['Story Points'].sum()
    total_capacity = capacity_df['Actual Capacity'].sum()
    total_demo = work_items_df[work_items_df['Demo'] == 'Yes'].shape[0]
    completed_items = work_items_df[work_items_df['Status'].isin(['Resolved', 'Closed'])].shape[0]
    total_items = work_items_df.shape[0]
    completion_rate = (completed_items / total_items * 100) if total_items > 0 else 0
    
    st.markdown("""
    <style>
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
    """, unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Total Committed</div>
            <div class="metric-value">{total_committed}</div>
            <div class="metric-delta">Story Points</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Team Capacity</div>
            <div class="metric-value">{total_capacity}</div>
            <div class="metric-delta">Hours</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Demos Required</div>
            <div class="metric-value">{total_demo}</div>
            <div class="metric-delta">Items</div>
        </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Completion Rate</div>
            <div class="metric-value">{completion_rate:.0f}%</div>
            <div class="metric-delta">{completed_items} of {total_items}</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("### Performance Visualization")
    viz_tab1, viz_tab2, viz_tab3 = st.tabs(["Burn-down Chart", "Status Distribution", "Work Type Breakdown"])
    
    with viz_tab1:
        if start_date <= today <= end_date:
            sprint_duration = (end_date - start_date).days
            days_elapsed = (today - start_date).days
            ideal_burn = [total_committed - (total_committed/sprint_duration)*day for day in range(sprint_duration+1)]
            actual_burn = [total_committed] * (days_elapsed+1)
            actual_burn[-1] = total_committed - completed_items
            burn_data = pd.DataFrame({
                'Day': range(sprint_duration+1),
                'Ideal': ideal_burn,
                'Actual': actual_burn + [None]*(sprint_duration - days_elapsed)
            })
            st.line_chart(burn_data.set_index('Day'), color=['#7e22ce', '#ef4444'], height=400)
            st.caption("Burn-down chart showing ideal vs actual progress")
        else:
            st.info("Burn-down chart only available for sprints in progress")
    
    with viz_tab2:
        if not work_items_df.empty:
            status_counts = work_items_df['Status'].value_counts()
            st.bar_chart(status_counts, color='#7e22ce', height=400)
            st.caption("Distribution of work items by status")
        else:
            st.info("No work items to display status distribution")
    
    with viz_tab3:
        if not work_items_df.empty:
            type_counts = work_items_df['Demo'].value_counts()
            st.bar_chart(type_counts, color='#7e22ce', height=400)
            st.caption("Breakdown of work items requiring demo vs not")
        else:
            st.info("No work items to display type breakdown")
    
    with st.expander("📊 Detailed Metrics", expanded=True):
        st.markdown("### Efficiency Metrics")
        if total_capacity > 0:
            points_per_hour = total_committed / total_capacity
            efficiency = (completed_items / total_committed * 100) if total_committed > 0 else 0
        else:
            points_per_hour = 0
            efficiency = 0
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Points per Hour", f"{points_per_hour:.2f}")
        with col2:
            st.metric("Work Efficiency", f"{efficiency:.0f}%")
        st.markdown("### Sprint Timeline")
        if start_date <= today <= end_date:
            progress = (days_elapsed / sprint_duration) * 100
            st.progress(int(progress), text=f"Day {days_elapsed+1} of {sprint_duration} ({progress:.0f}% complete)")
            timeline_df = pd.DataFrame({
                'Event': ['Start', 'Current', 'End'],
                'Date': [start_date, today, end_date],
                'Day': [1, days_elapsed+1, sprint_duration+1]
            })
            st.dataframe(
                timeline_df.style.format({'Date': lambda x: x.strftime('%Y-%m-%d')}),
                hide_index=True,
                use_container_width=True
            )
            progress_data = pd.DataFrame({
                'Day': range(1, sprint_duration+2),
                'Ideal Progress': [100 - (100/sprint_duration)*day for day in range(sprint_duration+1)],
                'Actual Progress': [None]*(days_elapsed+1) + [100 - progress] + [None]*(sprint_duration - days_elapsed - 1)
            })
            st.line_chart(
                progress_data.set_index('Day'),
                color=['#7e22ce', '#ef4444'],
                height=300
            )
            st.caption("Sprint progress timeline (ideal vs actual)")
        else:
            st.info("Sprint timeline only available for sprints in progress")

st.markdown("</div>", unsafe_allow_html=True)