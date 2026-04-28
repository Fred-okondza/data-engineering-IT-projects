-- IT Help Desk System Database Schema
-- Database: SQLite
-- Created: 2025

-- Drop tables if they exist (for clean setup)
DROP TABLE IF EXISTS ticket_comments;
DROP TABLE IF EXISTS ticket_attachments;
DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS knowledge_base_articles;
DROP TABLE IF EXISTS users;

-- ============================================================================
-- Users Table
-- ============================================================================
CREATE TABLE users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    department TEXT,
    role TEXT NOT NULL DEFAULT 'End User',  -- 'End User', 'Technician', 'Administrator'
    phone TEXT,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP,
    CONSTRAINT check_role CHECK (role IN ('End User', 'Technician', 'Administrator'))
);

-- ============================================================================
-- Tickets Table
-- ============================================================================
CREATE TABLE tickets (
    ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_number TEXT NOT NULL UNIQUE,  -- Format: TKT-YYYYMMDD-XXXX
    
    -- User Information
    requester_id INTEGER NOT NULL,
    assigned_to_id INTEGER,
    
    -- Ticket Details
    subject TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'Medium',
    status TEXT NOT NULL DEFAULT 'New',
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP,
    closed_at TIMESTAMP,
    due_date TIMESTAMP,
    
    -- Resolution
    resolution TEXT,
    resolution_time_hours REAL,
    
    -- Satisfaction
    satisfaction_rating INTEGER,  -- 1-5 stars
    satisfaction_comment TEXT,
    
    -- Foreign Keys
    FOREIGN KEY (requester_id) REFERENCES users(user_id),
    FOREIGN KEY (assigned_to_id) REFERENCES users(user_id),
    
    -- Constraints
    CONSTRAINT check_priority CHECK (priority IN ('Low', 'Medium', 'High', 'Urgent')),
    CONSTRAINT check_status CHECK (status IN ('New', 'Open', 'In Progress', 'Pending User', 'Resolved', 'Closed')),
    CONSTRAINT check_rating CHECK (satisfaction_rating BETWEEN 1 AND 5 OR satisfaction_rating IS NULL)
);

-- ============================================================================
-- Ticket Comments Table
-- ============================================================================
CREATE TABLE ticket_comments (
    comment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    comment_text TEXT NOT NULL,
    is_internal INTEGER DEFAULT 0,  -- 0 = visible to requester, 1 = internal only
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (ticket_id) REFERENCES tickets(ticket_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- ============================================================================
-- Ticket Attachments Table (placeholder for future implementation)
-- ============================================================================
CREATE TABLE ticket_attachments (
    attachment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    file_path TEXT NOT NULL,
    file_size INTEGER,
    uploaded_by INTEGER NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (ticket_id) REFERENCES tickets(ticket_id) ON DELETE CASCADE,
    FOREIGN KEY (uploaded_by) REFERENCES users(user_id)
);

-- ============================================================================
-- Knowledge Base Articles Table
-- ============================================================================
CREATE TABLE knowledge_base_articles (
    article_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    content TEXT NOT NULL,
    keywords TEXT,  -- Comma-separated for search
    
    -- Author Information
    author_id INTEGER NOT NULL,
    
    -- Status
    is_published INTEGER DEFAULT 0,
    is_featured INTEGER DEFAULT 0,
    
    -- Metrics
    view_count INTEGER DEFAULT 0,
    helpful_count INTEGER DEFAULT 0,
    not_helpful_count INTEGER DEFAULT 0,
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    published_at TIMESTAMP,
    
    FOREIGN KEY (author_id) REFERENCES users(user_id)
);

-- ============================================================================
-- Indexes for Performance
-- ============================================================================

-- Users indexes
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_is_active ON users(is_active);

-- Tickets indexes
CREATE INDEX idx_tickets_number ON tickets(ticket_number);
CREATE INDEX idx_tickets_requester ON tickets(requester_id);
CREATE INDEX idx_tickets_assigned ON tickets(assigned_to_id);
CREATE INDEX idx_tickets_status ON tickets(status);
CREATE INDEX idx_tickets_priority ON tickets(priority);
CREATE INDEX idx_tickets_category ON tickets(category);
CREATE INDEX idx_tickets_created ON tickets(created_at);
CREATE INDEX idx_tickets_status_priority ON tickets(status, priority);

-- Comments indexes
CREATE INDEX idx_comments_ticket ON ticket_comments(ticket_id);
CREATE INDEX idx_comments_user ON ticket_comments(user_id);

-- Knowledge Base indexes
CREATE INDEX idx_kb_category ON knowledge_base_articles(category);
CREATE INDEX idx_kb_published ON knowledge_base_articles(is_published);
CREATE INDEX idx_kb_featured ON knowledge_base_articles(is_featured);

-- ============================================================================
-- Insert Default Users
-- ============================================================================
INSERT INTO users (username, email, full_name, department, role) VALUES
    ('admin', 'admin@company.com', 'System Administrator', 'IT Department', 'Administrator'),
    ('tech1', 'tech1@company.com', 'John Technician', 'IT Support', 'Technician'),
    ('user1', 'user1@company.com', 'Jane User', 'Sales', 'End User');

-- ============================================================================
-- Insert Sample Knowledge Base Articles
-- ============================================================================
INSERT INTO knowledge_base_articles (title, category, content, keywords, author_id, is_published, is_featured) VALUES
    (
        'How to Reset Your Password',
        'Account & Access',
        '**Step 1:** Go to the login page
**Step 2:** Click on "Forgot Password"
**Step 3:** Enter your email address
**Step 4:** Check your email for reset link
**Step 5:** Follow the link and create a new password

**Note:** Passwords must be at least 8 characters long and contain uppercase, lowercase, and numbers.',
        'password, reset, forgot, login, account',
        1,
        1,
        1
    ),
    (
        'Printer Not Responding - Quick Fix',
        'Hardware Troubleshooting',
        '**Common Solutions:**

1. **Check Power and Connections**
   - Ensure printer is plugged in and turned on
   - Verify USB/Network cable is connected properly

2. **Restart Print Spooler**
   - Open Services (services.msc)
   - Find "Print Spooler"
   - Right-click and select Restart

3. **Check Printer Queue**
   - Open Devices and Printers
   - Right-click your printer
   - Click "See what''s printing"
   - Cancel any stuck jobs

4. **Update Drivers**
   - Visit manufacturer website
   - Download latest drivers for your model

If issue persists, submit a ticket to IT Support.',
        'printer, not responding, printing, troubleshooting',
        1,
        1,
        1
    ),
    (
        'How to Connect to VPN',
        'Network Issues',
        '**VPN Connection Guide:**

**Windows:**
1. Click the network icon in system tray
2. Select VPN connection
3. Enter your credentials
4. Click Connect

**Mac:**
1. Open System Preferences
2. Click Network
3. Select VPN connection
4. Click Connect

**Troubleshooting:**
- Ensure you have internet connection
- Verify VPN credentials are correct
- Try restarting your computer
- Contact IT if error persists

**Security Note:** Always disconnect VPN when not in use.',
        'vpn, remote access, connection, network',
        1,
        1,
        0
    );

-- ============================================================================
-- Views for Common Queries
-- ============================================================================

-- Active Tickets View
CREATE VIEW vw_active_tickets AS
SELECT 
    t.ticket_id,
    t.ticket_number,
    t.subject,
    t.category,
    t.priority,
    t.status,
    t.created_at,
    t.due_date,
    u_req.full_name as requester_name,
    u_req.email as requester_email,
    u_req.department as requester_department,
    u_tech.full_name as assigned_to_name
FROM tickets t
INNER JOIN users u_req ON t.requester_id = u_req.user_id
LEFT JOIN users u_tech ON t.assigned_to_id = u_tech.user_id
WHERE t.status NOT IN ('Closed');

-- Ticket Statistics View
CREATE VIEW vw_ticket_stats AS
SELECT 
    category,
    priority,
    status,
    COUNT(*) as ticket_count,
    AVG(resolution_time_hours) as avg_resolution_hours
FROM tickets
GROUP BY category, priority, status;