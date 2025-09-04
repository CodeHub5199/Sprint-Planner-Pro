import streamlit as st
import base64
import sqlite3
from pathlib import Path
from langchain.agents import create_sql_agent, initialize_agent, AgentType, Tool
from langchain.sql_database import SQLDatabase
from langchain.callbacks import StreamlitCallbackHandler
from langchain.agents.agent_toolkits import SQLDatabaseToolkit
from sqlalchemy import create_engine, text
from langchain_groq import ChatGroq
from langchain.memory import ConversationBufferMemory
from dotenv import load_dotenv
import re
import os
load_dotenv()

# LLM Model
groq_api_key = os.getenv('GROQ_API_KEY') 

class SQLCRUDAgent:
    def __init__(self, db_uri, llm=None):
        self.db_uri = db_uri
        self.engine = create_engine(db_uri)
        self.db = SQLDatabase.from_uri(db_uri)
        
        # Initialize LLM
        self.llm = ChatGroq(model='llama-3.3-70b-versatile', groq_api_key=groq_api_key, streaming=True, temperature=0)
        
        # Initialize toolkit
        self.toolkit = SQLDatabaseToolkit(db=self.db, llm=self.llm)
        
        # Custom tools for write operations
        self.custom_tools = self._create_custom_tools()
        
        # Memory for conversation
        self.memory = ConversationBufferMemory(memory_key="chat_history")
        
        # Initialize agent
        self.agent = self._initialize_agent()
    
    def _create_custom_tools(self):
        """Create custom tools for write operations"""
        
        def execute_write_query(query):
            """Execute INSERT, UPDATE, DELETE queries"""
            try:
                with self.engine.connect() as conn:
                    result = conn.execute(text(query))
                    conn.commit()
                return f"Operation successful. Rows affected: {result.rowcount}"
            except Exception as e:
                return f"Error: {str(e)}"
        
        def safe_execute_query(query):
            """Safely execute any SQL query with validation"""
            # Add validation logic here
            query_lower = query.lower().strip()
            
            # Prevent dangerous operations
            dangerous_keywords = ['drop', 'truncate', 'alter', 'create table']
            if any(keyword in query_lower for keyword in dangerous_keywords):
                return "Error: This operation is not allowed for safety reasons."
            
            try:
                with self.engine.connect() as conn:
                    if query_lower.startswith(('select', 'show', 'describe')):
                        result = conn.execute(text(query))
                        rows = result.fetchall()
                        return str(rows)
                    else:
                        result = conn.execute(text(query))
                        conn.commit()
                        return f"Operation successful. Rows affected: {result.rowcount}"
            except Exception as e:
                return f"Error: {str(e)}"
        
        return [
            Tool(
                name="execute_write_query",
                func=execute_write_query,
                description="Useful for executing INSERT, UPDATE, DELETE operations. Input should be a valid SQL query."
            ),
            Tool(
                name="safe_sql_executor",
                func=safe_execute_query,
                description="Safely execute any SQL query with validation. Use for both read and write operations."
            )
        ]
    
    def _initialize_agent(self):
        """Initialize the agent with both read and write capabilities"""
        
        # Get base tools from toolkit
        base_tools = self.toolkit.get_tools()
        
        # Combine base tools with custom tools
        all_tools = base_tools + self.custom_tools
        
        return initialize_agent(
            tools=all_tools,
            llm=self.llm,
            agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
            verbose=True,
            memory=self.memory,
            handle_parsing_errors=True,
            max_iterations=10, 
            max_execution_time=60, 
        )
    
    def run(self, query):
        """Execute a natural language query"""
        try:
            return self.agent.run(query)
                
        except Exception as e:
            # Provide helpful error messages
            error_msg = str(e)
            if "iteration" in error_msg or "time" in error_msg:
                return "⏰ Query took too long. Please try a more specific question or break it into smaller parts."
            return f"❌ Error: {error_msg}"

try:
    # Corrected database path handling
    dbfilepath = Path('sprint_management.db').absolute()
    if not dbfilepath.exists():
        st.error(f"SQLite database not found at: {dbfilepath}")
    
    # Create SQLite connection string
    sqlite_uri = f"sqlite:///{dbfilepath}"
    
    # Initialize our custom CRUD agent
    agent = SQLCRUDAgent(sqlite_uri)
    
except Exception as e:
    st.error(f"Error connecting to SQLite database: {str(e)}")

# Initialize connection with proper resource management
@st.cache_resource
def get_connection():
    conn = sqlite3.connect('sprint_management.db', check_same_thread=False)
    conn.execute("SELECT 1")
    return conn

# Set page configuration
st.set_page_config(
    page_title="Sprint Planner",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Function to add background image
def add_bg_from_local(image_file):
    with open(image_file, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode()
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image: linear-gradient(rgba(255,255,255,0.9), rgba(255,255,255,0.9)), 
                            url(data:image/jpg;base64,{encoded_string});
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
            background-repeat: no-repeat;
        }}
        </style>
        """,
        unsafe_allow_html=True
    )

# Add background
add_bg_from_local('images/home_background12.jpg')

# Custom CSS for improved UI
custom_css = """
<style>
    /* Hide sidebar nav and improve styling */
    [data-testid="stSidebarNav"] { display: none; }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: rgba(255, 255, 255, 0.95) !important;
        border-right: 1px solid #e5e7eb;
        box-shadow: 2px 0 10px rgba(0,0,0,0.1);
    }
    
    /* Button styling */
    .stButton>button {
        border: 1px solid #7e22ce;
        color: #7e22ce;
        background-color: white;
        transition: all 0.3s ease;
        width: 100%;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 500;
    }
    
    .stButton>button:hover {
        background-color: #7e22ce !important;
        color: white !important;
        border-color: #7e22ce !important;
        transform: translateY(-2px);
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    
    /* Text input styling */
    .stTextInput>div>div>input {
        background-color: rgba(255, 255, 255, 0.95) !important;
        border-radius: 8px !important;
        padding: 8px 12px !important;
        border: 1px solid #e5e7eb !important;
    }
    
    /* Team card styling */
    .team-card {
        background-color: white;
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        transition: all 0.3s ease;
        margin-bottom: 1rem;
        border-left: 4px solid #7e22ce;
        border: 1px solid #e5e7eb;
    }
    
    .team-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
        border-color: #7e22ce;
    }
    
    /* Main content container */
    .main-container {
        background-color: rgba(255, 255, 255, 0.95);
        border-radius: 16px;
        padding: 2.5rem;
        margin-bottom: 2rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        border: 1px solid #e5e7eb;
    }
    
    /* Logo styling */
    .logo-container {
        padding: 1rem 0;
        margin-bottom: 1.5rem;
        border-bottom: 1px solid #f3f4f6;
    }
    
    /* Navigation button styling */
    .nav-button {
        margin-bottom: 0.5rem;
    }
    
    /* Search bar styling */
    .search-container {
        margin-bottom: 1.5rem;
    }
    
    /* Team grid styling */
    .team-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
        gap: 1rem;
        margin-top: 1rem;
    }
</style>
"""

st.markdown(custom_css, unsafe_allow_html=True)

# Sidebar content
with st.sidebar:
    st.image('images/adient_logo.png', width=150)
    
    # Navigation buttons with icons
    st.markdown('<div class="nav-button">', unsafe_allow_html=True)
    if st.button("📊 Demo Dashboard", use_container_width=True):
        st.switch_page("pages/demo.py")
    st.markdown('</div>', unsafe_allow_html=True)
        
    st.markdown('<div class="nav-button">', unsafe_allow_html=True)
    if st.button("👥 Team Members", use_container_width=True):
        st.switch_page("pages/members.py")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="nav-button">', unsafe_allow_html=True)
    if st.button("⚙️ Admin Panel", use_container_width=True):
        st.switch_page("pages/admin.py")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="nav-button">', unsafe_allow_html=True)

    @st.dialog("💬 AI Assistant", width="large")
    def chatbot():
        # Custom CSS for the chatbot dialog
        st.markdown("""
        <style>
            .chat-container {
                background-color: rgba(255, 255, 255, 0.98);
                border-radius: 12px;
                padding: 1rem;
                border: 1px solid #e5e7eb;
            }
            .stChatMessage {
                padding: 0.75rem;
                border-radius: 12px;
                margin-bottom: 0.50rem;
            }
            [data-testid="stChatMessage"] {
                border-left: 4px solid #7e22ce;
            }
            [data-testid="stChatMessage"].user-message {
                border-left: 4px solid #10b981;
            }
            .chat-input {
                border-radius: 12px !important;
                border: 1px solid #e5e7eb !important;
                padding: 12px !important;
            }
            .chat-header {
                color: #7e22ce;
                font-weight: 700;
                font-size: 1.5rem;
                margin-bottom: 0.5rem;
                padding-bottom: 0.5rem;
                border-bottom: 2px solid #f3f4f6;
            }
            
            .warning-box {
                background-color: #fef3c7;
                border: 1px solid #f59e0b;
                border-radius: 8px;
                padding: 1rem;
                margin: 1rem 0;
            }
            
            .success-box {
                background-color: #d1fae5;
                border: 1px solid #10b981;
                border-radius: 8px;
                padding: 1rem;
                margin: 1rem 0;
            }
        </style>
        """, unsafe_allow_html=True)
        
        st.caption("Ask me anything about your sprint data. I can now perform both read and write operations.")
        
        # Messages container with custom styling
        messages = st.container(height=400)
        
        # Initialize messages if not exists
        if 'chat_messages' not in st.session_state:
            st.session_state['chat_messages'] = [
                {'role': 'assistant', 'content': 'Hello! I can help you analyze and modify your sprint data. Ask me anything about teams, tasks, or performance metrics. I can now perform both read and write operations.'}
            ]

        # Display all messages
        for msg in st.session_state.chat_messages:
            avatar = "💬" if msg['role'] == 'assistant' else "👤"
            css_class = "" if msg['role'] == 'assistant' else "user-message"
            with messages:
                st.chat_message(msg['role'], avatar=avatar).write(msg['content'])

        # Chat input with custom placeholder
        user_query = st.chat_input(
            'Ask anything about your sprint data...', 
            key="chat_input",
            on_submit=lambda: None
        )

        # In your chatbot function, modify the execution part:
        if user_query:
            # Add user message to history and display
            st.session_state.chat_messages.append({'role': 'user', 'content': user_query})
            messages.chat_message('user', avatar="👤").write(user_query)

            # Get and display assistant response
            with messages.chat_message('assistant', avatar="💬"):
                with st.spinner("Processing your request..."):
                    try:
                        # Check if this is a potentially dangerous operation
                        def is_dangerous_operation(query):
                            """Check if query contains dangerous operations"""
                            query_lower = query.lower()
                            dangerous_patterns = [
                                r'drop\s+table', r'truncate\s+table', r'alter\s+table', 
                                r'create\s+table', r'delete\s+from\s+\w+\s+where\s+1=1'
                            ]
                            
                            for pattern in dangerous_patterns:
                                if re.search(pattern, query_lower):
                                    return True
                            return False
                        
                        # Check if this is a dangerous operation
                        if is_dangerous_operation(user_query):
                            warning_msg = """
                            <div class="warning-box">
                            <h4>⚠️ Potentially Dangerous Operation</h4>
                            <p>This operation could potentially harm your database. For safety reasons, I cannot execute this type of operation through the chat interface.</p>
                            <p>If you need to perform administrative tasks, please use the dedicated Admin Panel available in the sidebar.</p>
                            </div>
                            """
                            
                            st.markdown(warning_msg, unsafe_allow_html=True)
                            st.session_state.chat_messages.append({'role': 'assistant', 'content': warning_msg})
                            
                        else:
                            # Process the query with our CRUD agent
                            response = agent.run(user_query)
                            
                            # Check if it was a write operation
                            if "rows affected" in response.lower() or "operation successful" in response.lower():
                                success_msg = f"""
                                <div class="success-box">
                                <h4>✅ Operation Completed Successfully</h4>
                                <p>{response}</p>
                                </div>
                                """
                                st.markdown(success_msg, unsafe_allow_html=True)
                                st.session_state.chat_messages.append({'role': 'assistant', 'content': success_msg})
                            else:
                                st.session_state.chat_messages.append({'role': 'assistant', 'content': response})
                                st.write(response)
                            
                    except Exception as e:
                        error_msg = f"Sorry, I encountered an error: {str(e)}"
                        st.session_state.chat_messages.append({'role': 'assistant', 'content': error_msg})
                        st.error(error_msg)

    if st.button("💬 AI Assistant", use_container_width=True):
        chatbot()
        
    st.markdown('</div>', unsafe_allow_html=True)

# Main content with improved layout
st.markdown("""
<div class="main-container">
    <div style="text-align: center; margin-bottom: 2rem;">
        <h1 style="font-size: 2.5rem; font-weight: 800; margin-bottom: 1rem; color: #1e293b; line-height: 1.2;">
            Sprint Planner <span style="color: #7e22ce;">Pro</span>
        </h1>
        <p style="font-size: 1.1rem; color: #4b5563; max-width: 800px; margin: 0 auto 1rem auto; line-height: 1.6;">
            Streamline your agile workflow with our intuitive Sprint Management System. 
            Track progress, analyze performance, and optimize your team's productivity.
        </p>
        <div style="height: 3px; width: 80px; background: #7e22ce; margin: 1rem auto;"></div>
    </div>
    

""", unsafe_allow_html=True)

# Team search and selection
search_query = st.text_input(
    "🔍 Search for your team", 
    "", 
    key="team_search",
    placeholder="Start typing team name...",
    help="Find your team quickly by typing any part of the name"
)

# Custom CSS for team buttons
st.markdown("""
<style>
    /* Style the team buttons */
    div[data-testid="stVerticalBlock"] > div[data-testid="stHorizontalBlock"] > div > div > div > button {
        background: white;
        border: 1px solid #e5e7eb !important;
        border-left: 4px solid #7e22ce !important;
        border-radius: 8px !important;
        padding: 1.25rem 1rem !important;
        transition: all 0.3s ease !important;
        font-weight: 600 !important;
        color: #7e22ce !important;
        text-align: center !important;
        width: 100% !important;
        margin-bottom: 1rem !important;
        box-shadow: none !important;
    }
    
    div[data-testid="stVerticalBlock"] > div[data-testid="stHorizontalBlock"] > div > div > div > button:hover {
        background: #f5f3ff !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1) !important;
    }
    
    /* Grid layout */
    .team-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
        gap: 1rem;
        margin-top: 1.5rem;
    }
</style>
""", unsafe_allow_html=True)

try:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM teams")
    teams = cursor.fetchall()
    teams = [team[1] for team in teams]
    
    filtered_teams = [t for t in teams if search_query.lower() in t.lower()]

    if filtered_teams:
        # Create grid container
        st.markdown('<div class="team-grid">', unsafe_allow_html=True)
        
        # Create buttons in grid layout
        cols_per_row = 6
        for i in range(0, len(filtered_teams), cols_per_row):
            cols = st.columns(cols_per_row)
            for j in range(cols_per_row):
                if i + j < len(filtered_teams):
                    team = filtered_teams[i + j]
                    with cols[j]:
                        if st.button(team, key=f"team_{team}"):
                            st.session_state.selected_team = team
                            st.switch_page("pages/team.py")
        
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.warning("No teams found matching your search. Try a different term.")
        
except sqlite3.Error as e:
    st.error(f"Database connection error: {str(e)}")
    st.cache_resource.clear()
except Exception as e:
    st.error(f"An unexpected error occurred: {str(e)}")

st.markdown("</div>", unsafe_allow_html=True)  # Close main-container div

# Add footer
st.markdown("""
<div style="text-align: center; margin-top: 3rem; color: #6b7280; font-size: 0.9rem;">
    <p>Sprint Planner Pro © 2025 | Version 1.0.0</p>
</div>
""", unsafe_allow_html=True)