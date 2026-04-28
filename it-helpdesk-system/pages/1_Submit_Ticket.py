"""
Submit Ticket Page - IT Help Desk System
Allow users to create new support tickets
"""

import streamlit as st
import sys
import os
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from database import get_database
from ticket_manager import TicketManager
import yaml

# Page configuration
st.set_page_config(
    page_title="Submit Ticket - IT Help Desk",
    page_icon="📝",
    layout="wide"
)

# Load config
with open('config/config.yaml', 'r') as f:
    config = yaml.safe_load(f)

# Check if user is logged in
if 'user' not in st.session_state or st.session_state.user is None:
    st.warning("⚠️ Please login first")
    st.stop()

user = st.session_state.user
db = get_database()
tm = TicketManager()

# Header
st.title("📝 Submit a New Ticket")
st.markdown("---")

# Instructions
with st.expander("ℹ️ How to Submit a Ticket", expanded=False):
    st.markdown("""
    ### Before submitting a ticket:
    
    1. **Check the Knowledge Base** - Your issue might already be resolved
    2. **Be Specific** - Provide detailed information about the problem
    3. **Include Steps** - Describe what you were doing when the issue occurred
    4. **Screenshots** - If possible, describe what you see on screen
    
    ### Response Times (SLA):
    - **Urgent**: 4 hours
    - **High**: 8 hours
    - **Medium**: 24 hours
    - **Low**: 72 hours
    """)

st.markdown("---")

# Create ticket form
with st.form("submit_ticket_form", clear_on_submit=True):
    st.subheader("Ticket Details")
    
    # Basic Information
    col1, col2 = st.columns(2)
    
    with col1:
        category = st.selectbox(
            "Category *",
            config['tickets']['categories'],
            help="Select the category that best describes your issue"
        )
        
        priority = st.selectbox(
            "Priority *",
            config['tickets']['priorities'],
            index=1,  # Default to Medium
            help="Select priority level. Use Urgent only for critical issues."
        )
    
    with col2:
        # Display requester info
        st.text_input("Your Name", value=user['full_name'], disabled=True)
        st.text_input("Your Email", value=user['email'], disabled=True)
    
    # Subject
    subject = st.text_input(
        "Subject *",
        placeholder="Brief description of the issue",
        max_chars=200,
        help="Provide a clear, concise subject line"
    )
    
    # Description
    description = st.text_area(
        "Description *",
        placeholder="Provide detailed information about the issue...\n\n" + 
                   "• What is the problem?\n" +
                   "• When did it start?\n" +
                   "• What have you tried?\n" +
                   "• What should happen?",
        height=200,
        help="The more details you provide, the faster we can resolve your issue"
    )
    
    # Priority Guidelines
    st.markdown("---")
    with st.expander("📋 Priority Level Guidelines"):
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown("""
            **🔴 Urgent**
            - System down
            - Critical business impact
            - Security breach
            - Multiple users affected
            """)
        
        with col2:
            st.markdown("""
            **🟠 High**
            - Major functionality broken
            - Significant business impact
            - Single user unable to work
            - Workaround not available
            """)
        
        with col3:
            st.markdown("""
            **🟡 Medium**
            - Moderate impact
            - Workaround available
            - Feature request
            - Non-critical bug
            """)
        
        with col4:
            st.markdown("""
            **🟢 Low**
            - Minor issue
            - Cosmetic problem
            - Question
            - Enhancement request
            """)
    
    st.markdown("---")
    
    # Submit button
    col1, col2, col3 = st.columns([2, 1, 2])
    
    with col2:
        submitted = st.form_submit_button("🎫 Submit Ticket", use_container_width=True)
    
    if submitted:
        # Validation
        errors = []
        
        if not subject or subject.strip() == "":
            errors.append("Subject is required")
        
        if not description or description.strip() == "":
            errors.append("Description is required")
        
        if errors:
            for error in errors:
                st.error(f"❌ {error}")
        else:
            # Create ticket
            try:
                ticket_id = tm.create_ticket(
                    requester_id=user['user_id'],
                    subject=subject.strip(),
                    description=description.strip(),
                    category=category,
                    priority=priority
                )
                
                if ticket_id:
                    # Get the created ticket
                    ticket = tm.get_ticket_by_id(ticket_id)
                    
                    st.success(f"✅ Ticket created successfully!")
                    st.balloons()
                    
                    # Display ticket info
                    st.info(f"""
                    **Ticket Number:** {ticket['ticket_number']}  
                    **Status:** {ticket['status']}  
                    **Priority:** {ticket['priority']}  
                    **Category:** {ticket['category']}
                    
                    You will receive updates via email at: {user['email']}
                    
                    💡 Use the sidebar to navigate to "My Tickets" or submit another ticket.
                    """)
                    
                    # Set flag for action buttons outside form
                    st.session_state.ticket_created = True
                    st.session_state.last_ticket_number = ticket['ticket_number']
                else:
                    st.error("❌ Failed to create ticket. Please try again.")
                    
            except Exception as e:
                st.error(f"❌ Error creating ticket: {str(e)}")

# Action buttons OUTSIDE the form
if 'ticket_created' in st.session_state and st.session_state.ticket_created:
    st.markdown("---")
    st.subheader("✅ What's Next?")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📋 View My Tickets", use_container_width=True, type="primary"):
            st.session_state.ticket_created = False
            st.switch_page("pages/2_My_Tickets.py")
    
    with col2:
        if st.button("➕ Submit Another Ticket", use_container_width=True):
            st.session_state.ticket_created = False
            st.rerun()
    
    with col3:
        if st.button("🏠 Go Home", use_container_width=True):
            st.session_state.ticket_created = False
            st.switch_page("app.py")

# Recent tickets
st.markdown("---")
st.subheader("📋 Your Recent Tickets")

recent_tickets = tm.get_user_tickets(user['user_id'])[:5]

if recent_tickets:
    for ticket in recent_tickets:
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
        
        with st.expander(f"{status_emoji} **{ticket['ticket_number']}** - {ticket['subject'][:60]}..."):
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.write(f"**Priority:** {priority_emoji} {ticket['priority']}")
            
            with col2:
                st.write(f"**Status:** {ticket['status']}")
            
            with col3:
                st.write(f"**Category:** {ticket['category']}")
            
            with col4:
                created = datetime.fromisoformat(ticket['created_at'])
                st.write(f"**Created:** {created.strftime('%Y-%m-%d')}")
            
            if st.button("View Details", key=f"view_{ticket['ticket_id']}"):
                st.switch_page("pages/2_My_Tickets.py")
else:
    st.info("📭 No tickets yet. This will be your first one!")

# Sidebar
with st.sidebar:
    st.markdown("### 📞 Need Immediate Help?")
    st.markdown("""
    **For urgent issues:**
    
    📱 Call: +1 (555) 123-4567  
    📧 Email: support@company.com
    
    **Office Hours:**  
    Monday - Friday: 8:00 AM - 6:00 PM  
    Saturday: 9:00 AM - 2:00 PM  
    Sunday: Closed
    
    ---
    
    ### 💡 Quick Tips
    
    - Check Knowledge Base first
    - Provide error messages
    - Include screenshots
    - List steps to reproduce
    - Mention recent changes
    """)