"""
My Tickets Page - IT Help Desk System
View and manage user's submitted tickets
"""

import streamlit as st
import sys
import os
from datetime import datetime
import pandas as pd

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from database import get_database
from ticket_manager import TicketManager

# Page configuration
st.set_page_config(
    page_title="My Tickets - IT Help Desk",
    page_icon="🎫",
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
    </style>
""", unsafe_allow_html=True)

# Check if user is logged in
if 'user' not in st.session_state or st.session_state.user is None:
    st.warning("⚠️ Please login first")
    st.stop()

user = st.session_state.user
db = get_database()
tm = TicketManager()

# Header
st.title("🎫 My Tickets")
st.markdown("---")

# Filters
col1, col2, col3, col4 = st.columns(4)

with col1:
    status_filter = st.selectbox(
        "Filter by Status",
        ["All", "New", "Open", "In Progress", "Pending User", "Resolved", "Closed"]
    )

with col2:
    priority_filter = st.selectbox(
        "Filter by Priority",
        ["All", "Urgent", "High", "Medium", "Low"]
    )

with col3:
    # Sort options
    sort_by = st.selectbox(
        "Sort by",
        ["Newest First", "Oldest First", "Priority", "Status"]
    )

with col4:
    # Quick stats
    user_stats = db.get_user_stats(user['user_id'])
    st.metric("Total Tickets", user_stats['total_tickets'], f"{user_stats['open_tickets']} open")

st.markdown("---")

# Get tickets
tickets = tm.get_user_tickets(user['user_id'])

# Apply filters
if status_filter != "All":
    tickets = [t for t in tickets if t['status'] == status_filter]

if priority_filter != "All":
    tickets = [t for t in tickets if t['priority'] == priority_filter]

# Apply sorting
if sort_by == "Newest First":
    tickets = sorted(tickets, key=lambda x: x['created_at'], reverse=True)
elif sort_by == "Oldest First":
    tickets = sorted(tickets, key=lambda x: x['created_at'])
elif sort_by == "Priority":
    priority_order = {'Urgent': 0, 'High': 1, 'Medium': 2, 'Low': 3}
    tickets = sorted(tickets, key=lambda x: priority_order.get(x['priority'], 4))
elif sort_by == "Status":
    tickets = sorted(tickets, key=lambda x: x['status'])

# Display tickets
if tickets:
    st.subheader(f"📋 {len(tickets)} Ticket(s) Found")
    
    for ticket in tickets:
        # Status and priority emojis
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
        
        # Ticket card
        with st.expander(
            f"{status_emoji} **{ticket['ticket_number']}** | {priority_emoji} {ticket['priority']} | {ticket['subject']}",
            expanded=False
        ):
            # Ticket details
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.markdown(f"### {ticket['subject']}")
                st.markdown(f"**Description:**")
                st.write(ticket['description'])
                
                # Additional info
                st.markdown("---")
                info_col1, info_col2, info_col3, info_col4 = st.columns(4)
                
                with info_col1:
                    st.write(f"**Category:**")
                    st.write(ticket['category'])
                
                with info_col2:
                    st.write(f"**Status:**")
                    st.write(f"{status_emoji} {ticket['status']}")
                
                with info_col3:
                    st.write(f"**Priority:**")
                    st.write(f"{priority_emoji} {ticket['priority']}")
                
                with info_col4:
                    st.write(f"**Assigned To:**")
                    st.write(ticket.get('assigned_to_name', 'Unassigned'))
            
            with col2:
                # Timeline
                st.markdown("#### 📅 Timeline")
                
                created = datetime.fromisoformat(ticket['created_at'])
                st.write(f"**Created:**")
                st.write(created.strftime('%Y-%m-%d %H:%M'))
                
                updated = datetime.fromisoformat(ticket['updated_at'])
                st.write(f"**Last Updated:**")
                st.write(updated.strftime('%Y-%m-%d %H:%M'))
                
                if ticket['resolved_at']:
                    resolved = datetime.fromisoformat(ticket['resolved_at'])
                    st.write(f"**Resolved:**")
                    st.write(resolved.strftime('%Y-%m-%d %H:%M'))
                
                if ticket['closed_at']:
                    closed = datetime.fromisoformat(ticket['closed_at'])
                    st.write(f"**Closed:**")
                    st.write(closed.strftime('%Y-%m-%d %H:%M'))
                
                # Resolution time
                if ticket['resolution_time_hours']:
                    st.write(f"**Resolution Time:**")
                    hours = ticket['resolution_time_hours']
                    if hours < 24:
                        st.write(f"{hours:.1f} hours")
                    else:
                        st.write(f"{hours/24:.1f} days")
            
            # Comments section
            st.markdown("---")
            st.markdown("#### 💬 Comments")
            
            comments = tm.get_ticket_comments(ticket['ticket_id'], include_internal=False)
            
            if comments:
                for comment in comments:
                    comment_time = datetime.fromisoformat(comment['created_at'])
                    
                    # Comment card - WITH INLINE STYLES FOR VISIBILITY
                    st.markdown(f"""
                    <div style='background-color: #f0f2f6; padding: 10px; border-radius: 5px; margin-bottom: 10px;'>
                        <strong style='color: #1f77b4;'>{comment['user_name']}</strong> 
                        <small style='color: #666;'>({comment['user_role']}) - {comment_time.strftime('%Y-%m-%d %H:%M')}</small>
                        <p style='margin-top: 5px; color: #262730;'>{comment['comment_text']}</p>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("No comments yet")
            
            # Add comment form
            if ticket['status'] not in ['Closed']:
                st.markdown("**Add a comment:**")
                
                comment_key = f"comment_{ticket['ticket_id']}"
                comment_text = st.text_area(
                    "Your comment",
                    key=comment_key,
                    placeholder="Add additional information or updates...",
                    label_visibility="collapsed"
                )
                
                if st.button(f"💬 Post Comment", key=f"post_{ticket['ticket_id']}"):
                    if comment_text and comment_text.strip():
                        success = tm.add_comment(
                            ticket['ticket_id'],
                            user['user_id'],
                            comment_text.strip()
                        )
                        
                        if success:
                            st.success("✅ Comment added!")
                            st.rerun()
                        else:
                            st.error("❌ Failed to add comment")
                    else:
                        st.warning("⚠️ Please enter a comment")
            
            # Resolution feedback
            if ticket['status'] == 'Resolved' and not ticket['satisfaction_rating']:
                st.markdown("---")
                st.markdown("#### ⭐ Was this helpful?")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    if st.button("👍 Yes, close ticket", key=f"close_{ticket['ticket_id']}"):
                        tm.close_ticket(ticket['ticket_id'])
                        st.success("✅ Ticket closed. Thank you!")
                        st.rerun()
                
                with col2:
                    if st.button("👎 No, needs more work", key=f"reopen_{ticket['ticket_id']}"):
                        tm.update_ticket_status(ticket['ticket_id'], 'Open', user['user_id'])
                        st.info("🔄 Ticket reopened")
                        st.rerun()

else:
    st.info("📭 No tickets found matching your filters")
    
    if st.button("➕ Create Your First Ticket"):
        st.switch_page("pages/1_Submit_Ticket.py")

# Sidebar - Ticket Statistics
with st.sidebar:
    st.markdown("### 📊 Your Ticket Statistics")
    
    stats = db.get_user_stats(user['user_id'])
    
    st.metric("Total Tickets", stats['total_tickets'])
    st.metric("Open Tickets", stats['open_tickets'])
    st.metric("Resolved Tickets", stats['resolved_tickets'])
    
    if stats['total_tickets'] > 0:
        resolution_rate = (stats['resolved_tickets'] / stats['total_tickets']) * 100
        st.metric("Resolution Rate", f"{resolution_rate:.1f}%")
    
    st.markdown("---")
    
    st.markdown("### 🎫 Quick Actions")
    
    if st.button("➕ New Ticket", use_container_width=True):
        st.switch_page("pages/1_Submit_Ticket.py")
    
    if st.button("📚 Knowledge Base", use_container_width=True):
        st.switch_page("pages/4_Knowledge_Base.py")
    
    if st.button("🏠 Home", use_container_width=True):
        st.switch_page("app.py")