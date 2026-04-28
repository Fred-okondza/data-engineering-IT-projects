"""
Database Module - IT Help Desk System
Handles all database operations and connections
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Database:
    """Database manager for IT Help Desk System"""
    
    def __init__(self, db_path: str = 'data/helpdesk.db'):
        """Initialize database connection"""
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._initialize_database()
        logger.info(f"Database initialized: {db_path}")
    
    def get_connection(self) -> sqlite3.Connection:
        """Create and return a database connection"""
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _initialize_database(self):
        """Initialize database schema if not exists"""
        schema_path = 'sql/schema.sql'
        
        # Check if database already has tables
        if self._has_tables():
            logger.info("Database already initialized, skipping schema creation")
            return
        
        if not os.path.exists(schema_path):
            logger.warning(f"Schema file not found: {schema_path}")
            return
        
        try:
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.executescript(schema_sql)
            conn.commit()
            conn.close()
            
            logger.info("Database schema initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {str(e)}")
            raise
    
    def _has_tables(self) -> bool:
        """Check if database has tables"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
            result = cursor.fetchone()
            conn.close()
            return result is not None
        except:
            return False
    
    def execute_query(self, query: str, params: tuple = ()) -> List[sqlite3.Row]:
        """
        Execute a SELECT query and return results
        
        Args:
            query: SQL query string
            params: Query parameters
            
        Returns:
            List of rows
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        results = cursor.fetchall()
        conn.close()
        return results
    
    def execute_update(self, query: str, params: tuple = ()) -> int:
        """
        Execute an INSERT/UPDATE/DELETE query
        
        Args:
            query: SQL query string
            params: Query parameters
            
        Returns:
            Last row ID for INSERT, affected rows for UPDATE/DELETE
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        last_id = cursor.lastrowid if cursor.lastrowid > 0 else cursor.rowcount
        conn.close()
        return last_id
    
    # ========================================================================
    # USER OPERATIONS
    # ========================================================================
    
    def create_user(self, username: str, email: str, full_name: str, 
                   department: str = None, role: str = "End User") -> Optional[int]:
        """
        Create a new user
        
        Args:
            username: Unique username
            email: User email
            full_name: Full name
            department: Department
            role: User role
            
        Returns:
            User ID if successful, None otherwise
        """
        try:
            query = """
                INSERT INTO users (username, email, full_name, department, role)
                VALUES (?, ?, ?, ?, ?)
            """
            user_id = self.execute_update(query, (username, email, full_name, department, role))
            logger.info(f"User created: {username} (ID: {user_id})")
            return user_id
        except Exception as e:
            logger.error(f"Error creating user: {str(e)}")
            return None
    
    def get_user_by_email(self, email: str) -> Optional[Dict]:
        """
        Get user by email
        
        Args:
            email: User email
            
        Returns:
            User dict or None
        """
        query = "SELECT * FROM users WHERE email = ? AND is_active = 1"
        results = self.execute_query(query, (email,))
        return dict(results[0]) if results else None
    
    def get_user_by_id(self, user_id: int) -> Optional[Dict]:
        """
        Get user by ID
        
        Args:
            user_id: User ID
            
        Returns:
            User dict or None
        """
        query = "SELECT * FROM users WHERE user_id = ?"
        results = self.execute_query(query, (user_id,))
        return dict(results[0]) if results else None
    
    def get_all_users(self, role: str = None) -> List[Dict]:
        """
        Get all users, optionally filtered by role
        
        Args:
            role: Filter by role (optional)
            
        Returns:
            List of user dicts
        """
        if role:
            query = "SELECT * FROM users WHERE role = ? AND is_active = 1 ORDER BY full_name"
            results = self.execute_query(query, (role,))
        else:
            query = "SELECT * FROM users WHERE is_active = 1 ORDER BY full_name"
            results = self.execute_query(query)
        
        return [dict(row) for row in results]
    
    def get_technicians(self) -> List[Dict]:
        """
        Get all technicians
        
        Returns:
            List of technician users
        """
        query = """
            SELECT * FROM users 
            WHERE role IN ('Technician', 'Administrator') 
            AND is_active = 1 
            ORDER BY full_name
        """
        results = self.execute_query(query)
        return [dict(row) for row in results]
    
    def update_last_login(self, user_id: int) -> bool:
        """
        Update user's last login timestamp
        
        Args:
            user_id: User ID
            
        Returns:
            True if successful
        """
        try:
            query = "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE user_id = ?"
            self.execute_update(query, (user_id,))
            return True
        except Exception as e:
            logger.error(f"Error updating last login: {str(e)}")
            return False
    
    # ========================================================================
    # TICKET OPERATIONS
    # ========================================================================
    
    def generate_ticket_number(self) -> str:
        """Generate unique ticket number in format: TKT-YYYYMMDD-XXXX"""
        today = datetime.now().strftime('%Y%m%d')
        query = "SELECT COUNT(*) as count FROM tickets WHERE ticket_number LIKE ?"
        results = self.execute_query(query, (f"TKT-{today}-%",))
        count = results[0]['count'] if results else 0
        return f"TKT-{today}-{count + 1:04d}"
    
    # ========================================================================
    # STATISTICS
    # ========================================================================
    
    def get_ticket_stats(self) -> Dict:
        """
        Get overall ticket statistics
        
        Returns:
            Dictionary with statistics
        """
        stats = {}
        
        # Total tickets
        query = "SELECT COUNT(*) as count FROM tickets"
        result = self.execute_query(query)
        stats['total_tickets'] = result[0]['count'] if result else 0
        
        # Tickets by status
        query = "SELECT status, COUNT(*) as count FROM tickets GROUP BY status"
        results = self.execute_query(query)
        stats['by_status'] = {row['status']: row['count'] for row in results}
        
        # Tickets by priority
        query = "SELECT priority, COUNT(*) as count FROM tickets GROUP BY priority"
        results = self.execute_query(query)
        stats['by_priority'] = {row['priority']: row['count'] for row in results}
        
        # Tickets by category
        query = """
            SELECT category, COUNT(*) as count 
            FROM tickets 
            GROUP BY category 
            ORDER BY count DESC 
            LIMIT 5
        """
        results = self.execute_query(query)
        stats['by_category'] = {row['category']: row['count'] for row in results}
        
        # Average resolution time
        query = """
            SELECT AVG(resolution_time_hours) as avg_time 
            FROM tickets 
            WHERE resolution_time_hours IS NOT NULL
        """
        result = self.execute_query(query)
        stats['avg_resolution_hours'] = result[0]['avg_time'] if result and result[0]['avg_time'] else 0
        
        return stats
    
    def get_user_stats(self, user_id: int) -> Dict:
        """
        Get statistics for a specific user
        
        Args:
            user_id: User ID
            
        Returns:
            Dictionary with user statistics
        """
        stats = {}
        
        # Total tickets by user
        query = "SELECT COUNT(*) as count FROM tickets WHERE requester_id = ?"
        result = self.execute_query(query, (user_id,))
        stats['total_tickets'] = result[0]['count'] if result else 0
        
        # Open tickets
        query = """
            SELECT COUNT(*) as count FROM tickets 
            WHERE requester_id = ? AND status NOT IN ('Resolved', 'Closed')
        """
        result = self.execute_query(query, (user_id,))
        stats['open_tickets'] = result[0]['count'] if result else 0
        
        # Resolved tickets
        query = """
            SELECT COUNT(*) as count FROM tickets 
            WHERE requester_id = ? AND status IN ('Resolved', 'Closed')
        """
        result = self.execute_query(query, (user_id,))
        stats['resolved_tickets'] = result[0]['count'] if result else 0
        
        return stats
    
    def get_technician_workload(self) -> List[Dict]:
        """Get current workload for all technicians"""
        query = """
            SELECT 
                u.user_id,
                u.full_name,
                COUNT(t.ticket_id) as active_tickets,
                COUNT(CASE WHEN t.priority = 'Urgent' THEN 1 END) as urgent_tickets,
                COUNT(CASE WHEN t.priority = 'High' THEN 1 END) as high_tickets
            FROM users u
            LEFT JOIN tickets t ON u.user_id = t.assigned_to_id 
                AND t.status NOT IN ('Resolved', 'Closed')
            WHERE u.role = 'Technician' AND u.is_active = 1
            GROUP BY u.user_id, u.full_name
            ORDER BY active_tickets DESC
        """
        results = self.execute_query(query)
        return [dict(row) for row in results]
    
    def check_database_exists(self) -> bool:
        """
        Check if database file exists and has tables
        
        Returns:
            True if database exists with tables
        """
        if not os.path.exists(self.db_path):
            return False
        
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
            result = cursor.fetchone()
            conn.close()
            return result is not None
        except:
            return False
    
    def initialize_schema(self, schema_file: str = "sql/schema.sql") -> bool:
        """Initialize database schema from SQL file"""
        try:
            logger.info("Initializing database schema...")
            
            with open(schema_file, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.executescript(schema_sql)
            conn.commit()
            conn.close()
            
            logger.info("Database schema initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {str(e)}", exc_info=True)
            return False


# Singleton instance
_db_instance = None

def get_database(db_path: str = "data/helpdesk.db"):
    """Get database singleton instance"""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database(db_path)
    return _db_instance