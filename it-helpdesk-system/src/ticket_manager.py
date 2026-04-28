"""
Ticket Manager Module - IT Help Desk System
Handles all ticket-related business logic
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
from database import get_database

logger = logging.getLogger(__name__)


class TicketManager:
    """Manages ticket operations and business logic"""
    
    def __init__(self):
        """Initialize ticket manager"""
        self.db = get_database()
        
        # SLA configuration (in hours)
        self.sla_hours = {
            'Urgent': 4,
            'High': 8,
            'Medium': 24,
            'Low': 72
        }
    
    # ========================================================================
    # Ticket Creation
    # ========================================================================
    
    def create_ticket(self, requester_id: int, subject: str, description: str,
                     category: str, priority: str = "Medium") -> Optional[int]:
        """
        Create a new ticket
        
        Args:
            requester_id: ID of user creating the ticket
            subject: Ticket subject/title
            description: Detailed description
            category: Ticket category
            priority: Ticket priority (Low, Medium, High, Urgent)
            
        Returns:
            Ticket ID if successful, None otherwise
        """
        try:
            # Generate unique ticket number
            ticket_number = self.db.generate_ticket_number()
            
            # Calculate due date based on SLA
            due_date = self._calculate_due_date(priority)
            
            # Insert ticket
            query = """
                INSERT INTO tickets (
                    ticket_number, requester_id, subject, description,
                    category, priority, status, due_date
                ) VALUES (?, ?, ?, ?, ?, ?, 'New', ?)
            """
            
            ticket_id = self.db.execute_update(
                query,
                (ticket_number, requester_id, subject, description, 
                 category, priority, due_date)
            )
            
            if ticket_id:
                logger.info(f"Ticket created: {ticket_number} (ID: {ticket_id})")
                return ticket_id
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to create ticket: {str(e)}", exc_info=True)
            return None
    
    def _calculate_due_date(self, priority: str) -> str:
        """Calculate due date based on priority and SLA"""
        hours = self.sla_hours.get(priority, 24)
        due_date = datetime.now() + timedelta(hours=hours)
        return due_date.strftime('%Y-%m-%d %H:%M:%S')
    
    # ========================================================================
    # Ticket Retrieval
    # ========================================================================
    
    def get_ticket_by_id(self, ticket_id: int) -> Optional[Dict[str, Any]]:
        """Get ticket details by ID"""
        query = """
            SELECT 
                t.*,
                u_req.full_name as requester_name,
                u_req.email as requester_email,
                u_req.department as requester_department,
                u_tech.full_name as assigned_to_name,
                u_tech.email as assigned_to_email
            FROM tickets t
            INNER JOIN users u_req ON t.requester_id = u_req.user_id
            LEFT JOIN users u_tech ON t.assigned_to_id = u_tech.user_id
            WHERE t.ticket_id = ?
        """
        results = self.db.execute_query(query, (ticket_id,))
        return dict(results[0]) if results else None
    
    def get_ticket_by_number(self, ticket_number: str) -> Optional[Dict[str, Any]]:
        """Get ticket details by ticket number"""
        query = """
            SELECT 
                t.*,
                u_req.full_name as requester_name,
                u_tech.full_name as assigned_to_name
            FROM tickets t
            INNER JOIN users u_req ON t.requester_id = u_req.user_id
            LEFT JOIN users u_tech ON t.assigned_to_id = u_tech.user_id
            WHERE t.ticket_number = ?
        """
        results = self.db.execute_query(query, (ticket_number,))
        return dict(results[0]) if results else None
    
    def get_user_tickets(self, user_id: int, status_filter: str = None) -> List[Dict[str, Any]]:
        """
        Get all tickets for a specific user
        
        Args:
            user_id: User ID
            status_filter: Optional status filter (e.g., 'Open', 'Closed')
            
        Returns:
            List of tickets
        """
        if status_filter:
            query = """
                SELECT 
                    t.*,
                    u_tech.full_name as assigned_to_name
                FROM tickets t
                LEFT JOIN users u_tech ON t.assigned_to_id = u_tech.user_id
                WHERE t.requester_id = ? AND t.status = ?
                ORDER BY t.created_at DESC
            """
            results = self.db.execute_query(query, (user_id, status_filter))
        else:
            query = """
                SELECT 
                    t.*,
                    u_tech.full_name as assigned_to_name
                FROM tickets t
                LEFT JOIN users u_tech ON t.assigned_to_id = u_tech.user_id
                WHERE t.requester_id = ?
                ORDER BY t.created_at DESC
            """
            results = self.db.execute_query(query, (user_id,))
        
        return [dict(row) for row in results]
    
    def get_all_tickets(self, status: str = None, priority: str = None, 
                       category: str = None, assigned_to: int = None) -> List[Dict[str, Any]]:
        """
        Get all tickets with optional filters
        
        Args:
            status: Filter by status
            priority: Filter by priority
            category: Filter by category
            assigned_to: Filter by assigned technician
            
        Returns:
            List of tickets
        """
        query = """
            SELECT 
                t.*,
                u_req.full_name as requester_name,
                u_req.department as requester_department,
                u_tech.full_name as assigned_to_name
            FROM tickets t
            INNER JOIN users u_req ON t.requester_id = u_req.user_id
            LEFT JOIN users u_tech ON t.assigned_to_id = u_tech.user_id
            WHERE 1=1
        """
        params = []
        
        if status:
            query += " AND t.status = ?"
            params.append(status)
        
        if priority:
            query += " AND t.priority = ?"
            params.append(priority)
        
        if category:
            query += " AND t.category = ?"
            params.append(category)
        
        if assigned_to:
            query += " AND t.assigned_to_id = ?"
            params.append(assigned_to)
        
        query += " ORDER BY CASE t.priority WHEN 'Urgent' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END, t.created_at DESC"
        
        results = self.db.execute_query(query, tuple(params))
        return [dict(row) for row in results]
    
    # ========================================================================
    # Ticket Updates
    # ========================================================================
    
    def update_ticket_status(self, ticket_id: int, new_status: str, 
                            updated_by: int) -> bool:
        """Update ticket status"""
        try:
            query = "UPDATE tickets SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE ticket_id = ?"
            result = self.db.execute_update(query, (new_status, ticket_id))
            
            # If resolved, calculate resolution time
            if new_status == 'Resolved':
                self._update_resolution_time(ticket_id)
            
            # Add comment about status change
            self.add_comment(ticket_id, updated_by, f"Status changed to: {new_status}", is_internal=True)
            
            return result > 0
            
        except Exception as e:
            logger.error(f"Failed to update status: {str(e)}")
            return False
    
    def assign_ticket(self, ticket_id: int, technician_id: int, assigned_by: int) -> bool:
        """Assign ticket to a technician"""
        try:
            # Update ticket
            query = """
                UPDATE tickets 
                SET assigned_to_id = ?, 
                    status = CASE WHEN status = 'New' THEN 'Open' ELSE status END,
                    updated_at = CURRENT_TIMESTAMP 
                WHERE ticket_id = ?
            """
            result = self.db.execute_update(query, (technician_id, ticket_id))
            
            # Get technician name
            tech = self.db.get_user_by_id(technician_id)
            tech_name = tech['full_name'] if tech else 'Technician'
            
            # Add comment
            self.add_comment(ticket_id, assigned_by, f"Ticket assigned to {tech_name}", is_internal=True)
            
            return result > 0
            
        except Exception as e:
            logger.error(f"Failed to assign ticket: {str(e)}")
            return False
    
    def update_ticket_priority(self, ticket_id: int, new_priority: str, updated_by: int) -> bool:
        """Update ticket priority and recalculate due date"""
        try:
            # Calculate new due date
            due_date = self._calculate_due_date(new_priority)
            
            query = """
                UPDATE tickets 
                SET priority = ?, due_date = ?, updated_at = CURRENT_TIMESTAMP 
                WHERE ticket_id = ?
            """
            result = self.db.execute_update(query, (new_priority, due_date, ticket_id))
            
            # Add comment
            self.add_comment(ticket_id, updated_by, f"Priority changed to: {new_priority}", is_internal=True)
            
            return result > 0
            
        except Exception as e:
            logger.error(f"Failed to update priority: {str(e)}")
            return False
    
    def resolve_ticket(self, ticket_id: int, resolution: str, resolved_by: int) -> bool:
        """Resolve a ticket"""
        try:
            query = """
                UPDATE tickets 
                SET status = 'Resolved', 
                    resolution = ?,
                    resolved_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE ticket_id = ?
            """
            result = self.db.execute_update(query, (resolution, ticket_id))
            
            if result:
                # Calculate resolution time
                self._update_resolution_time(ticket_id)
                
                # Add comment
                self.add_comment(ticket_id, resolved_by, f"Ticket resolved. Resolution: {resolution}")
            
            return result > 0
            
        except Exception as e:
            logger.error(f"Failed to resolve ticket: {str(e)}")
            return False
    
    def _update_resolution_time(self, ticket_id: int):
        """Calculate and update resolution time"""
        query = """
            UPDATE tickets
            SET resolution_time_hours = ROUND(
                (julianday(CURRENT_TIMESTAMP) - julianday(created_at)) * 24, 2
            )
            WHERE ticket_id = ?
        """
        self.db.execute_update(query, (ticket_id,))
    
    def close_ticket(self, ticket_id: int) -> bool:
        """Close a ticket"""
        query = """
            UPDATE tickets 
            SET status = 'Closed', 
                closed_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_id = ?
        """
        return self.db.execute_update(query, (ticket_id,)) > 0
    
    # ========================================================================
    # Comments
    # ========================================================================
    
    def add_comment(self, ticket_id: int, user_id: int, comment_text: str, 
                   is_internal: bool = False) -> bool:
        """Add a comment to a ticket"""
        try:
            query = """
                INSERT INTO ticket_comments (ticket_id, user_id, comment_text, is_internal)
                VALUES (?, ?, ?, ?)
            """
            result = self.db.execute_update(query, (ticket_id, user_id, comment_text, 1 if is_internal else 0))
            
            # Update ticket timestamp
            self.db.execute_update(
                "UPDATE tickets SET updated_at = CURRENT_TIMESTAMP WHERE ticket_id = ?",
                (ticket_id,)
            )
            
            return result > 0
            
        except Exception as e:
            logger.error(f"Failed to add comment: {str(e)}")
            return False
    
    def get_ticket_comments(self, ticket_id: int, include_internal: bool = False) -> List[Dict[str, Any]]:
        """Get all comments for a ticket"""
        if include_internal:
            query = """
                SELECT 
                    c.*,
                    u.full_name as user_name,
                    u.role as user_role
                FROM ticket_comments c
                INNER JOIN users u ON c.user_id = u.user_id
                WHERE c.ticket_id = ?
                ORDER BY c.created_at ASC
            """
        else:
            query = """
                SELECT 
                    c.*,
                    u.full_name as user_name,
                    u.role as user_role
                FROM ticket_comments c
                INNER JOIN users u ON c.user_id = u.user_id
                WHERE c.ticket_id = ? AND c.is_internal = 0
                ORDER BY c.created_at ASC
            """
        
        results = self.db.execute_query(query, (ticket_id,))
        return [dict(row) for row in results]
    
    # ========================================================================
    # Analytics
    # ========================================================================
    
    def get_ticket_metrics(self) -> Dict[str, Any]:
        """Get comprehensive ticket metrics"""
        return self.db.get_ticket_stats()
    
    def get_overdue_tickets(self) -> List[Dict[str, Any]]:
        """Get tickets that are past their due date"""
        query = """
            SELECT 
                t.*,
                u_req.full_name as requester_name,
                u_tech.full_name as assigned_to_name
            FROM tickets t
            INNER JOIN users u_req ON t.requester_id = u_req.user_id
            LEFT JOIN users u_tech ON t.assigned_to_id = u_tech.user_id
            WHERE t.status NOT IN ('Resolved', 'Closed')
              AND datetime(t.due_date) < datetime('now')
            ORDER BY t.due_date ASC
        """
        results = self.db.execute_query(query)
        return [dict(row) for row in results]