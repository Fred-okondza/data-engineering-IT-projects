"""
IT Help Desk System - Main Application
Streamlit web application for IT support ticket management
"""

import streamlit as st
import sys
import os
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from database import get_database
from ticket_manager import TicketManager
from knowledge_base import KnowledgeBase

# Page configuration
st.set_page_config(
    page_title="IT Help Desk System",
    page_icon="🎫",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS - GLOBAL STYLING FOR ALL PAGES
st.markdown("""
    <style>
    /* Main Header */
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    
    /* Cards with visible text */
    .card {
        background-color: #f0f2f6;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
    }
    .card h3 {
        color: #1f77b4 !important;
        margin-top: 0;
        margin-bottom: 0.5rem;
    }
    .card h4 {
        color: #1f77b4 !important;
        margin-top: 0;
        margin-bottom: 0.5rem;
    }
    .card p {
        color: #262730 !important;
        margin: 0;
    }
    .card small {
        color: #666 !important;
    }
    
    /* Comment boxes - FIX FOR WHITE TEXT */
    div[style*='background-color: #f0f2f6'],
    div[style*='background-color: #ffe6e6'] {
        color: #262730 !important;
    }
    div[style*='background-color: #f0f2f6'] strong,
    div[style*='background-color: #ffe6e6'] strong {
        color: #1f77b4 !important;
    }
    div[style*='background-color: #f0f2f6'] small,
    div[style*='background-color: #ffe6e6'] small {
        color: #666 !important;
    }
    div[style*='background-color: #f0f2f6'] p,
    div[style*='background-color: #ffe6e6'] p {
        color: #262730 !important;
    }
    
    /* Metrics */
    .metric-card {
        text-align: center;
        padding: 1rem;
    }
    
    /* Buttons */
    .stButton>button {
        width: 100%;
    }
    
    /* Expanders */
    .streamlit-expanderHeader {
        background-color: #f0f2f6;
        border-radius: 5px;
    }
    
    /* Make all markdown text visible */
    .stMarkdown {
        color: #262730 !important;
    }
    </style>
""", unsafe_allow_html=True)


def initialize_database():
    """Initialize database if not exists"""
    db = get_database()
    
    if not db.check_database_exists():
        with st.spinner("Initializing database..."):
            if db.initialize_schema():
                st.success("✅ Database initialized successfully!")
                return True
            else:
                st.error("❌ Failed to initialize database")
                return False
    return True


def initialize_session_state():
    """Initialize session state variables"""
    if 'user' not in st.session_state:
        st.session_state.user = None
    if 'user_role' not in st.session_state:
        st.session_state.user_role = None


def login_user():
    """Simple login interface"""
    st.markdown("<h2 style='text-align: center;'>🔐 Login</h2>", unsafe_allow_html=True)
    
    with st.form("login_form"):
        email = st.text_input("Email", placeholder="user@company.com")
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col2:
            submit = st.form_submit_button("Login", use_container_width=True)
        
        if submit:
            if email:
                db = get_database()
                user = db.get_user_by_email(email)
                
                if user:
                    st.session_state.user = user
                    st.session_state.user_role = user['role']
                    db.update_last_login(user['user_id'])
                    st.success(f"✅ Welcome, {user['full_name']}!")
                    st.rerun()
                else:
                    st.error("❌ User not found. Please check your email.")
            else:
                st.warning("⚠️ Please enter your email")
    
    # Quick login buttons for demo
    st.markdown("---")
    st.markdown("#### 🚀 Quick Login (Demo)")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("👤 Login as User", use_container_width=True):
            db = get_database()
            user = db.get_user_by_email("user1@company.com")
            if user:
                st.session_state.user = user
                st.session_state.user_role = user['role']
                st.rerun()
    
    with col2:
        if st.button("🔧 Login as Technician", use_container_width=True):
            db = get_database()
            user = db.get_user_by_email("tech1@company.com")
            if user:
                st.session_state.user = user
                st.session_state.user_role = user['role']
                st.rerun()
    
    with col3:
        if st.button("👑 Login as Admin", use_container_width=True):
            db = get_database()
            user = db.get_user_by_email("admin@company.com")
            if user:
                st.session_state.user = user
                st.session_state.user_role = user['role']
                st.rerun()


def show_home_page():
    """Display home page"""
    user = st.session_state.user
    
    # Header
    st.markdown(f"""
        <div class='main-header'>
            🎫 IT Help Desk System
        </div>
        <p style='text-align: center; font-size: 1.2rem; color: #666;'>
            Welcome, <strong>{user['full_name']}</strong> ({user['role']})
        </p>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Quick Stats
    st.subheader("📊 System Overview")
    
    db = get_database()
    tm = TicketManager()
    kb = KnowledgeBase()
    
    # Get statistics
    stats = db.get_ticket_stats()
    user_stats = db.get_user_stats(user['user_id'])
    kb_stats = kb.get_article_stats()
    
    # Display metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="📝 My Total Tickets",
            value=user_stats['total_tickets'],
            delta=f"{user_stats['open_tickets']} open"
        )
    
    with col2:
        st.metric(
            label="🎫 System Tickets",
            value=stats['total_tickets'],
            delta=stats.get('by_status', {}).get('Open', 0)
        )
    
    with col3:
        st.metric(
            label="📚 KB Articles",
            value=kb_stats['total_articles'],
            delta=f"{kb_stats['total_views']} views"
        )
    
    with col4:
        avg_time = stats.get('avg_resolution_hours', 0)
        st.metric(
            label="⏱️ Avg Resolution",
            value=f"{avg_time:.1f}h"
        )
    
    st.markdown("---")
    
    # Quick Actions
    st.subheader("🚀 Quick Actions")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
            <div class='card'>
                <h3>📝 Submit a Ticket</h3>
                <p>Report an issue or request assistance</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Create New Ticket", key="home_new_ticket", use_container_width=True):
            st.switch_page("pages/1_Submit_Ticket.py")
    
    with col2:
        st.markdown("""
            <div class='card'>
                <h3>🎫 View My Tickets</h3>
                <p>Check status of your submitted tickets</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("My Tickets", key="home_my_tickets", use_container_width=True):
            st.switch_page("pages/2_My_Tickets.py")
    
    with col3:
        st.markdown("""
            <div class='card'>
                <h3>📚 Knowledge Base</h3>
                <p>Browse help articles and FAQs</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Browse Articles", key="home_kb", use_container_width=True):
            st.switch_page("pages/4_Knowledge_Base.py")
    
    # Admin-only section
    if user['role'] in ['Administrator', 'Technician']:
        st.markdown("---")
        st.subheader("🔧 Technician/Admin Tools")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📊 Admin Dashboard", key="home_admin", use_container_width=True):
                st.switch_page("pages/3_Admin_Dashboard.py")
        
        with col2:
            # Get overdue tickets
            overdue = tm.get_overdue_tickets()
            st.metric("⚠️ Overdue Tickets", len(overdue))
        
        with col3:
            # Get unassigned tickets
            unassigned = tm.get_all_tickets(status='New')
            st.metric("🆕 Unassigned Tickets", len(unassigned))
    
    st.markdown("---")
    
    # Recent Activity
    st.subheader("📋 Recent Tickets")
    
    recent_tickets = tm.get_user_tickets(user['user_id'])[:5]
    
    if recent_tickets:
        for ticket in recent_tickets:
            status_color = {
                'New': '🔵',
                'Open': '🟢',
                'In Progress': '🟡',
                'Pending User': '🟠',
                'Resolved': '✅',
                'Closed': '⚫'
            }.get(ticket['status'], '⚪')
            
            priority_color = {
                'Urgent': '🔴',
                'High': '🟠',
                'Medium': '🟡',
                'Low': '🟢'
            }.get(ticket['priority'], '⚪')
            
            with st.expander(f"{status_color} **{ticket['ticket_number']}** - {ticket['subject'][:50]}..."):
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.write(f"**Priority:** {priority_color} {ticket['priority']}")
                
                with col2:
                    st.write(f"**Status:** {ticket['status']}")
                
                with col3:
                    st.write(f"**Category:** {ticket['category']}")
                
                with col4:
                    created = datetime.fromisoformat(ticket['created_at'])
                    st.write(f"**Created:** {created.strftime('%Y-%m-%d %H:%M')}")
    else:
        st.info("📭 No tickets yet. Create your first ticket!")
    
    st.markdown("---")
    
    # Featured KB Articles
    st.subheader("⭐ Featured Help Articles")
    
    featured = kb.get_featured_articles(limit=3)
    
    if featured:
        cols = st.columns(3)
        for idx, article in enumerate(featured):
            with cols[idx]:
                st.markdown(f"""
                    <div class='card'>
                        <h4>{article['title']}</h4>
                        <p><small>📁 {article['category']}</small></p>
                        <p><small>👁️ {article['view_count']} views</small></p>
                    </div>
                """, unsafe_allow_html=True)
                if st.button(f"Read Article", key=f"article_{article['article_id']}", use_container_width=True):
                    st.switch_page("pages/4_Knowledge_Base.py")
    else:
        st.info("📚 No featured articles yet")


def main():
    """Main application"""
    # Initialize
    initialize_session_state()
    
    # Initialize database
    if not initialize_database():
        st.stop()
    
    # Sidebar
    with st.sidebar:
        st.image("https://via.placeholder.com/200x80/1f77b4/ffffff?text=IT+Help+Desk", use_container_width=True)
        st.markdown("---")
        
        if st.session_state.user:
            user = st.session_state.user
            st.markdown(f"""
                **👤 Logged in as:**  
                {user['full_name']}  
                *{user['role']}*  
                📧 {user['email']}
            """)
            
            st.markdown("---")
            
            if st.button("🚪 Logout", use_container_width=True):
                st.session_state.user = None
                st.session_state.user_role = None
                st.rerun()
        else:
            st.info("👋 Please login to continue")
        
        st.markdown("---")
        st.markdown("""
            ### 📌 Quick Links
            - 📝 Submit Ticket
            - 🎫 My Tickets
            - 📊 Dashboard
            - 📚 Knowledge Base
            
            ---
            
            ### 📞 Need Help?
            📧 support@company.com  
            📱 +1 (555) 123-4567
            
            ---
            
            <small>IT Help Desk v1.0</small>
        """, unsafe_allow_html=True)
    
    # Main content
    if not st.session_state.user:
        login_user()
    else:
        show_home_page()


if __name__ == "__main__":
    main()