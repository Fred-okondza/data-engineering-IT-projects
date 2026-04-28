"""
Admin Dashboard Page - IT Help Desk System
For technicians and administrators to manage tickets
"""

import streamlit as st
import sys
import os
from datetime import datetime
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from database import get_database
from ticket_manager import TicketManager
from knowledge_base import KnowledgeBase

# Page configuration
st.set_page_config(
    page_title="Admin Dashboard - IT Help Desk",
    page_icon="📊",
    layout="wide"
)

# CSS FIX FOR COMMENT VISIBILITY
st.markdown("""
    <style>
    /* Force visible text in comment boxes */
    div[style*='background-color: #f0f2f6'] {
        color: #262730 !important;
    }
    div[style*='background-color: #f0f2f6'] strong {
        color: #1f77b4 !important;
    }
    div[style*='background-color: #f0f2f6'] small {
        color: #666 !important;
    }
    div[style*='background-color: #f0f2f6'] p {
        color: #262730 !important;
    }
    div[style*='background-color: #ffe6e6'] {
        color: #262730 !important;
    }
    div[style*='background-color: #ffe6e6'] strong {
        color: #d32f2f !important;
    }
    div[style*='background-color: #ffe6e6'] small {
        color: #666 !important;
    }
    div[style*='background-color: #ffe6e6'] p {
        color: #262730 !important;
    }
    </style>
""", unsafe_allow_html=True)

# Check if user is logged in and has proper role
if 'user' not in st.session_state or st.session_state.user is None:
    st.warning("⚠️ Please login first")
    st.stop()

user = st.session_state.user

if user['role'] not in ['Technician', 'Administrator']:
    st.error("🚫 Access Denied - This page is for Technicians and Administrators only")
    st.stop()

db = get_database()
tm = TicketManager()
kb = KnowledgeBase()

# Header
st.title("📊 Admin Dashboard")
st.markdown(f"*Welcome, {user['full_name']} ({user['role']})*")
st.markdown("---")

# Tabs
tab1, tab2, tab3, tab4 = st.tabs(["📋 All Tickets", "📊 Analytics", "⚙️ Manage", "📚 Knowledge Base"])

# ============================================================================
# TAB 1: ALL TICKETS
# ============================================================================
with tab1:
    st.subheader("🎫 Ticket Queue")
    
    # Filters
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        status_filter = st.selectbox(
            "Status",
            ["All", "New", "Open", "In Progress", "Pending User", "Resolved", "Closed"],
            key="admin_status_filter"
        )
    
    with col2:
        priority_filter = st.selectbox(
            "Priority",
            ["All", "Urgent", "High", "Medium", "Low"],
            key="admin_priority_filter"
        )
    
    with col3:
        category_filter = st.selectbox(
            "Category",
            ["All", "Hardware Issue", "Software Issue", "Network Issue", 
             "Access & Permissions", "Email Issue", "Printer Issue", 
             "Phone/Mobile", "Other"],
            key="admin_category_filter"
        )
    
    with col4:
        technicians = db.get_all_users(role='Technician')
        tech_options = ["All"] + [f"{t['full_name']}" for t in technicians]
        assigned_filter = st.selectbox(
            "Assigned To",
            tech_options,
            key="admin_assigned_filter"
        )
    
    # Get tickets
    tickets = tm.get_all_tickets(
        status=None if status_filter == "All" else status_filter,
        priority=None if priority_filter == "All" else priority_filter,
        category=None if category_filter == "All" else category_filter
    )
    
    # Quick stats
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Total Tickets", len(tickets))
    
    with col2:
        new_count = len([t for t in tickets if t['status'] == 'New'])
        st.metric("New", new_count, delta="Unassigned" if new_count > 0 else None)
    
    with col3:
        urgent_count = len([t for t in tickets if t['priority'] == 'Urgent'])
        st.metric("Urgent", urgent_count, delta="High Priority" if urgent_count > 0 else None)
    
    with col4:
        overdue = tm.get_overdue_tickets()
        st.metric("Overdue", len(overdue), delta="⚠️" if len(overdue) > 0 else None)
    
    with col5:
        in_progress = len([t for t in tickets if t['status'] == 'In Progress'])
        st.metric("In Progress", in_progress)
    
    st.markdown("---")
    
    # Display tickets
    if tickets:
        for ticket in tickets:
            status_emoji = {
                'New': '🔵',
                'Open': '🟢',
                'In Progress': '🟡',
                'Pending User': '🟠',
                'Resolved': '✅',
                'Closed': '⚫'
            }.get(ticket['status'], '⚪')
            
            priority_emoji = {
                'Urgent': '🔴',
                'High': '🟠',
                'Medium': '🟡',
                'Low': '🟢'
            }.get(ticket['priority'], '⚪')
            
            with st.expander(
                f"{status_emoji} {priority_emoji} **{ticket['ticket_number']}** | {ticket['subject']} | *{ticket['requester_name']}*",
                expanded=False
            ):
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.markdown(f"**Subject:** {ticket['subject']}")
                    st.markdown(f"**Description:**")
                    st.write(ticket['description'])
                    
                    # Ticket info
                    info_col1, info_col2, info_col3, info_col4 = st.columns(4)
                    
                    with info_col1:
                        st.write(f"**Category:** {ticket['category']}")
                    
                    with info_col2:
                        st.write(f"**Priority:** {priority_emoji} {ticket['priority']}")
                    
                    with info_col3:
                        st.write(f"**Status:** {status_emoji} {ticket['status']}")
                    
                    with info_col4:
                        created = datetime.fromisoformat(ticket['created_at'])
                        st.write(f"**Created:** {created.strftime('%Y-%m-%d %H:%M')}")
                    
                    # Requester info
                    st.markdown("---")
                    req_col1, req_col2 = st.columns(2)
                    
                    with req_col1:
                        st.write(f"**Requester:** {ticket['requester_name']}")
                        st.write(f"**Department:** {ticket.get('requester_department', 'N/A')}")
                    
                    with req_col2:
                        st.write(f"**Assigned To:** {ticket.get('assigned_to_name', 'Unassigned')}")
                
                with col2:
                    st.markdown("### ⚙️ Actions")
                    
                    # Assign ticket
                    if ticket['status'] in ['New', 'Open']:
                        technicians = db.get_all_users(role='Technician') + db.get_all_users(role='Administrator')
                        tech_names = {f"{t['full_name']}": t['user_id'] for t in technicians}
                        
                        selected_tech = st.selectbox(
                            "Assign to",
                            ["Select..."] + list(tech_names.keys()),
                            key=f"assign_{ticket['ticket_id']}"
                        )
                        
                        if selected_tech != "Select...":
                            if st.button("✅ Assign", key=f"btn_assign_{ticket['ticket_id']}"):
                                tech_id = tech_names[selected_tech]
                                if tm.assign_ticket(ticket['ticket_id'], tech_id, user['user_id']):
                                    st.success(f"Assigned to {selected_tech}")
                                    st.rerun()
                    
                    # Update status
                    new_status = st.selectbox(
                        "Update Status",
                        ["New", "Open", "In Progress", "Pending User", "Resolved", "Closed"],
                        index=["New", "Open", "In Progress", "Pending User", "Resolved", "Closed"].index(ticket['status']),
                        key=f"status_{ticket['ticket_id']}"
                    )
                    
                    if new_status != ticket['status']:
                        if st.button("💾 Update Status", key=f"btn_status_{ticket['ticket_id']}"):
                            if tm.update_ticket_status(ticket['ticket_id'], new_status, user['user_id']):
                                st.success(f"Status updated to {new_status}")
                                st.rerun()
                    
                    # Update priority
                    new_priority = st.selectbox(
                        "Update Priority",
                        ["Urgent", "High", "Medium", "Low"],
                        index=["Urgent", "High", "Medium", "Low"].index(ticket['priority']),
                        key=f"priority_{ticket['ticket_id']}"
                    )
                    
                    if new_priority != ticket['priority']:
                        if st.button("⚡ Update Priority", key=f"btn_priority_{ticket['ticket_id']}"):
                            if tm.update_ticket_priority(ticket['ticket_id'], new_priority, user['user_id']):
                                st.success(f"Priority updated to {new_priority}")
                                st.rerun()
                
                # Comments - WITH INLINE STYLES FOR VISIBILITY
                st.markdown("---")
                st.markdown("### 💬 Comments")
                
                comments = tm.get_ticket_comments(ticket['ticket_id'], include_internal=True)
                
                if comments:
                    for comment in comments:
                        comment_time = datetime.fromisoformat(comment['created_at'])
                        internal_badge = "🔒 INTERNAL" if comment['is_internal'] else ""
                        bg_color = "#ffe6e6" if comment["is_internal"] else "#f0f2f6"
                        text_color = "#d32f2f" if comment["is_internal"] else "#1f77b4"
                        
                        st.markdown(f"""
                        <div style='background-color: {bg_color}; 
                                    padding: 10px; border-radius: 5px; margin-bottom: 10px;'>
                            <strong style='color: {text_color};'>{comment['user_name']}</strong> {internal_badge}
                            <small style='color: #666;'>({comment['user_role']}) - {comment_time.strftime('%Y-%m-%d %H:%M')}</small>
                            <p style='margin-top: 5px; color: #262730;'>{comment['comment_text']}</p>
                        </div>
                        """, unsafe_allow_html=True)
                
                # Add comment
                comment_text = st.text_area(
                    "Add comment",
                    key=f"comment_{ticket['ticket_id']}",
                    placeholder="Add a comment..."
                )
                
                col1, col2 = st.columns(2)
                
                with col1:
                    is_internal = st.checkbox("Internal only", key=f"internal_{ticket['ticket_id']}")
                
                with col2:
                    if st.button("💬 Post Comment", key=f"post_{ticket['ticket_id']}"):
                        if comment_text and comment_text.strip():
                            if tm.add_comment(ticket['ticket_id'], user['user_id'], 
                                            comment_text.strip(), is_internal):
                                st.success("Comment added!")
                                st.rerun()
                
                # Resolve ticket
                if ticket['status'] not in ['Resolved', 'Closed']:
                    st.markdown("---")
                    resolution_text = st.text_area(
                        "Resolution",
                        key=f"resolution_{ticket['ticket_id']}",
                        placeholder="Describe how the issue was resolved..."
                    )
                    
                    if st.button("✅ Resolve Ticket", key=f"resolve_{ticket['ticket_id']}"):
                        if resolution_text and resolution_text.strip():
                            if tm.resolve_ticket(ticket['ticket_id'], resolution_text.strip(), user['user_id']):
                                st.success("Ticket resolved!")
                                st.balloons()
                                st.rerun()
                        else:
                            st.warning("Please provide a resolution description")
    else:
        st.info("No tickets found")

# ============================================================================
# TAB 2: ANALYTICS
# ============================================================================
with tab2:
    st.subheader("📊 Ticket Analytics")
    
    # Get statistics
    stats = tm.get_ticket_metrics()
    
    # KPIs
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Tickets", stats.get('total_tickets', 0))
    
    with col2:
        avg_time = stats.get('avg_resolution_hours', 0)
        st.metric("Avg Resolution Time", f"{avg_time:.1f}h")
    
    with col3:
        open_tickets = stats.get('by_status', {}).get('Open', 0) + stats.get('by_status', {}).get('In Progress', 0)
        st.metric("Active Tickets", open_tickets)
    
    with col4:
        resolved = stats.get('by_status', {}).get('Resolved', 0) + stats.get('by_status', {}).get('Closed', 0)
        total = stats.get('total_tickets', 1)
        resolution_rate = (resolved / total * 100) if total > 0 else 0
        st.metric("Resolution Rate", f"{resolution_rate:.1f}%")
    
    st.markdown("---")
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        # Tickets by status
        st.subheader("Tickets by Status")
        status_data = stats.get('by_status', {})
        
        if status_data:
            fig = px.pie(
                values=list(status_data.values()),
                names=list(status_data.keys()),
                color_discrete_sequence=px.colors.qualitative.Set3
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Tickets by priority
        st.subheader("Tickets by Priority")
        priority_data = stats.get('by_priority', {})
        
        if priority_data:
            fig = px.bar(
                x=list(priority_data.keys()),
                y=list(priority_data.values()),
                color=list(priority_data.keys()),
                color_discrete_map={
                    'Urgent': '#ff4444',
                    'High': '#ff8800',
                    'Medium': '#ffbb00',
                    'Low': '#00cc00'
                }
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
    
    # Technician workload
    st.markdown("---")
    st.subheader("👥 Technician Workload")
    
    workload = db.get_technician_workload() if hasattr(db, 'get_technician_workload') else []
    
    if workload:
        df = pd.DataFrame(workload)
        
        fig = go.Figure()
        fig.add_trace(go.Bar(name='Active Tickets', x=df['full_name'], y=df['active_tickets']))
        fig.add_trace(go.Bar(name='Urgent', x=df['full_name'], y=df['urgent_tickets']))
        fig.add_trace(go.Bar(name='High', x=df['full_name'], y=df['high_tickets']))
        
        fig.update_layout(barmode='group', xaxis_title='Technician', yaxis_title='Tickets')
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No workload data available")

# ============================================================================
# TAB 3: MANAGE
# ============================================================================
with tab3:
    st.subheader("⚙️ System Management")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 👥 User Management")
        
        users = db.get_all_users()
        
        if users:
            for u in users:
                role_emoji = {'Administrator': '👑', 'Technician': '🔧', 'End User': '👤'}.get(u['role'], '👤')
                st.write(f"{role_emoji} **{u['full_name']}** - {u['role']}")
                st.write(f"   📧 {u['email']}")
                st.write(f"   🏢 {u.get('department', 'N/A')}")
                st.markdown("---")
    
    with col2:
        st.markdown("### 📊 System Statistics")
        
        all_stats = db.get_ticket_stats()
        
        st.write(f"**Total Users:** {len(users)}")
        st.write(f"**Total Tickets:** {all_stats.get('total_tickets', 0)}")
        st.write(f"**Avg Resolution:** {all_stats.get('avg_resolution_hours', 0):.1f} hours")
        
        kb_stats = kb.get_article_stats()
        st.write(f"**KB Articles:** {kb_stats.get('total_articles', 0)}")
        st.write(f"**Total Views:** {kb_stats.get('total_views', 0)}")

# ============================================================================
# TAB 4: KNOWLEDGE BASE MANAGEMENT
# ============================================================================
with tab4:
    st.subheader("📚 Knowledge Base Management")
    
    articles = kb.get_all_articles()
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 📝 Articles")
        
        if articles:
            for article in articles:
                status_badge = "✅ Published" if article['is_published'] else "📝 Draft"
                featured_badge = "⭐ Featured" if article['is_featured'] else ""
                
                with st.expander(f"{status_badge} {featured_badge} **{article['title']}**"):
                    st.write(f"**Category:** {article['category']}")
                    st.write(f"**Author:** {article['author_name']}")
                    st.write(f"**Views:** {article['view_count']}")
                    st.write(f"**Helpful:** 👍 {article['helpful_count']} | 👎 {article['not_helpful_count']}")
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        if article['is_published']:
                            if st.button("📝 Unpublish", key=f"unpub_{article['article_id']}"):
                                kb.unpublish_article(article['article_id'])
                                st.rerun()
                        else:
                            if st.button("✅ Publish", key=f"pub_{article['article_id']}"):
                                kb.publish_article(article['article_id'])
                                st.rerun()
                    
                    with col2:
                        if st.button("⭐ Toggle Featured", key=f"feat_{article['article_id']}"):
                            kb.toggle_featured(article['article_id'])
                            st.rerun()
                    
                    with col3:
                        if st.button("🗑️ Delete", key=f"del_{article['article_id']}"):
                            kb.delete_article(article['article_id'])
                            st.success("Article deleted")
                            st.rerun()
        else:
            st.info("No articles yet")
    
    with col2:
        st.markdown("### ➕ New Article")
        
        with st.form("new_article_form"):
            title = st.text_input("Title")
            category = st.selectbox("Category", [
                "Hardware Troubleshooting",
                "Software Guides",
                "Network Issues",
                "Account & Access",
                "FAQ",
                "Best Practices"
            ])
            content = st.text_area("Content (Markdown supported)", height=200)
            keywords = st.text_input("Keywords (comma-separated)")
            
            col1, col2 = st.columns(2)
            with col1:
                is_published = st.checkbox("Publish immediately")
            with col2:
                is_featured = st.checkbox("Mark as featured")
            
            if st.form_submit_button("➕ Create Article"):
                if title and content:
                    article_id = kb.create_article(
                        title=title,
                        category=category,
                        content=content,
                        keywords=keywords,
                        author_id=user['user_id'],
                        is_published=is_published,
                        is_featured=is_featured
                    )
                    
                    if article_id:
                        st.success("Article created!")
                        st.rerun()
                else:
                    st.error("Title and content are required")

# Sidebar
with st.sidebar:
    st.markdown("### 🔧 Admin Tools")
    
    overdue = tm.get_overdue_tickets()
    if overdue:
        st.warning(f"⚠️ {len(overdue)} overdue tickets!")
    
    st.markdown("---")
    
    if st.button("🏠 Home", use_container_width=True):
        st.switch_page("app.py")