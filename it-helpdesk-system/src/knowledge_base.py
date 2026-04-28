"""
Knowledge Base Module - IT Help Desk System
Handles knowledge base articles and FAQs
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
from database import get_database

logger = logging.getLogger(__name__)


class KnowledgeBase:
    """Manages knowledge base articles and operations"""
    
    def __init__(self):
        """Initialize knowledge base manager"""
        self.db = get_database()
    
    # ========================================================================
    # Article Creation & Management
    # ========================================================================
    
    def create_article(self, title: str, category: str, content: str,
                      keywords: str, author_id: int, is_published: bool = False,
                      is_featured: bool = False) -> Optional[int]:
        """
        Create a new knowledge base article
        
        Args:
            title: Article title
            category: Article category
            content: Article content (markdown supported)
            keywords: Comma-separated keywords for search
            author_id: ID of article author
            is_published: Whether to publish immediately
            is_featured: Whether article is featured
            
        Returns:
            Article ID if successful, None otherwise
        """
        try:
            query = """
                INSERT INTO knowledge_base_articles (
                    title, category, content, keywords, author_id,
                    is_published, is_featured, published_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            published_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S') if is_published else None
            
            article_id = self.db.execute_update(
                query,
                (title, category, content, keywords, author_id, 
                 1 if is_published else 0, 1 if is_featured else 0, published_at)
            )
            
            if article_id:
                logger.info(f"Article created: {title} (ID: {article_id})")
                return article_id
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to create article: {str(e)}", exc_info=True)
            return None
    
    def update_article(self, article_id: int, title: str = None, category: str = None,
                      content: str = None, keywords: str = None) -> bool:
        """
        Update an existing article
        
        Args:
            article_id: Article ID
            title: New title (optional)
            category: New category (optional)
            content: New content (optional)
            keywords: New keywords (optional)
            
        Returns:
            True if successful
        """
        try:
            updates = []
            params = []
            
            if title:
                updates.append("title = ?")
                params.append(title)
            
            if category:
                updates.append("category = ?")
                params.append(category)
            
            if content:
                updates.append("content = ?")
                params.append(content)
            
            if keywords:
                updates.append("keywords = ?")
                params.append(keywords)
            
            if not updates:
                return False
            
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(article_id)
            
            query = f"UPDATE knowledge_base_articles SET {', '.join(updates)} WHERE article_id = ?"
            
            return self.db.execute_update(query, tuple(params)) > 0
            
        except Exception as e:
            logger.error(f"Failed to update article: {str(e)}")
            return False
    
    def delete_article(self, article_id: int) -> bool:
        """
        Delete an article
        
        Args:
            article_id: Article ID
            
        Returns:
            True if successful
        """
        try:
            query = "DELETE FROM knowledge_base_articles WHERE article_id = ?"
            return self.db.execute_update(query, (article_id,)) > 0
        except Exception as e:
            logger.error(f"Failed to delete article: {str(e)}")
            return False
    
    def publish_article(self, article_id: int) -> bool:
        """
        Publish an article
        
        Args:
            article_id: Article ID
            
        Returns:
            True if successful
        """
        try:
            query = """
                UPDATE knowledge_base_articles 
                SET is_published = 1, published_at = CURRENT_TIMESTAMP
                WHERE article_id = ?
            """
            return self.db.execute_update(query, (article_id,)) > 0
        except Exception as e:
            logger.error(f"Failed to publish article: {str(e)}")
            return False
    
    def unpublish_article(self, article_id: int) -> bool:
        """
        Unpublish an article
        
        Args:
            article_id: Article ID
            
        Returns:
            True if successful
        """
        try:
            query = "UPDATE knowledge_base_articles SET is_published = 0 WHERE article_id = ?"
            return self.db.execute_update(query, (article_id,)) > 0
        except Exception as e:
            logger.error(f"Failed to unpublish article: {str(e)}")
            return False
    
    def toggle_featured(self, article_id: int) -> bool:
        """
        Toggle featured status of an article
        
        Args:
            article_id: Article ID
            
        Returns:
            True if successful
        """
        try:
            query = """
                UPDATE knowledge_base_articles 
                SET is_featured = CASE WHEN is_featured = 1 THEN 0 ELSE 1 END
                WHERE article_id = ?
            """
            return self.db.execute_update(query, (article_id,)) > 0
        except Exception as e:
            logger.error(f"Failed to toggle featured: {str(e)}")
            return False
    
    # ========================================================================
    # Article Retrieval
    # ========================================================================
    
    def get_article_by_id(self, article_id: int) -> Optional[Dict[str, Any]]:
        """
        Get article by ID
        
        Args:
            article_id: Article ID
            
        Returns:
            Article dict or None
        """
        query = """
            SELECT 
                a.*,
                u.full_name as author_name
            FROM knowledge_base_articles a
            INNER JOIN users u ON a.author_id = u.user_id
            WHERE a.article_id = ?
        """
        results = self.db.execute_query(query, (article_id,))
        
        if results:
            article = dict(results[0])
            # Increment view count
            self._increment_view_count(article_id)
            return article
        
        return None
    
    def get_published_articles(self, category: str = None, 
                              featured_only: bool = False) -> List[Dict[str, Any]]:
        """
        Get all published articles
        
        Args:
            category: Filter by category (optional)
            featured_only: Only return featured articles
            
        Returns:
            List of article dicts
        """
        query = """
            SELECT 
                a.*,
                u.full_name as author_name
            FROM knowledge_base_articles a
            INNER JOIN users u ON a.author_id = u.user_id
            WHERE a.is_published = 1
        """
        params = []
        
        if category:
            query += " AND a.category = ?"
            params.append(category)
        
        if featured_only:
            query += " AND a.is_featured = 1"
        
        query += " ORDER BY a.is_featured DESC, a.view_count DESC, a.created_at DESC"
        
        results = self.db.execute_query(query, tuple(params))
        return [dict(row) for row in results]
    
    def get_all_articles(self, published_only: bool = False) -> List[Dict[str, Any]]:
        """
        Get all articles (for admin)
        
        Args:
            published_only: Only return published articles
            
        Returns:
            List of article dicts
        """
        query = """
            SELECT 
                a.*,
                u.full_name as author_name
            FROM knowledge_base_articles a
            INNER JOIN users u ON a.author_id = u.user_id
        """
        
        if published_only:
            query += " WHERE a.is_published = 1"
        
        query += " ORDER BY a.created_at DESC"
        
        results = self.db.execute_query(query)
        return [dict(row) for row in results]
    
    def get_featured_articles(self, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Get featured articles
        
        Args:
            limit: Maximum number of articles to return
            
        Returns:
            List of featured article dicts
        """
        query = """
            SELECT 
                a.*,
                u.full_name as author_name
            FROM knowledge_base_articles a
            INNER JOIN users u ON a.author_id = u.user_id
            WHERE a.is_published = 1 AND a.is_featured = 1
            ORDER BY a.view_count DESC
            LIMIT ?
        """
        results = self.db.execute_query(query, (limit,))
        return [dict(row) for row in results]
    
    def get_popular_articles(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get most popular articles by view count
        
        Args:
            limit: Maximum number of articles to return
            
        Returns:
            List of popular article dicts
        """
        query = """
            SELECT 
                a.*,
                u.full_name as author_name
            FROM knowledge_base_articles a
            INNER JOIN users u ON a.author_id = u.user_id
            WHERE a.is_published = 1
            ORDER BY a.view_count DESC
            LIMIT ?
        """
        results = self.db.execute_query(query, (limit,))
        return [dict(row) for row in results]
    
    def get_articles_by_category(self, category: str) -> List[Dict[str, Any]]:
        """
        Get articles in a specific category
        
        Args:
            category: Category name
            
        Returns:
            List of article dicts
        """
        query = """
            SELECT 
                a.*,
                u.full_name as author_name
            FROM knowledge_base_articles a
            INNER JOIN users u ON a.author_id = u.user_id
            WHERE a.category = ? AND a.is_published = 1
            ORDER BY a.is_featured DESC, a.view_count DESC
        """
        results = self.db.execute_query(query, (category,))
        return [dict(row) for row in results]
    
    def get_categories(self) -> List[str]:
        """
        Get all unique categories
        
        Returns:
            List of category names
        """
        query = """
            SELECT DISTINCT category 
            FROM knowledge_base_articles 
            WHERE is_published = 1
            ORDER BY category
        """
        results = self.db.execute_query(query)
        return [row['category'] for row in results]
    
    # ========================================================================
    # Search
    # ========================================================================
    
    def search_articles(self, search_term: str) -> List[Dict[str, Any]]:
        """
        Search articles by title, content, or keywords
        
        Args:
            search_term: Search term
            
        Returns:
            List of matching article dicts
        """
        query = """
            SELECT 
                a.*,
                u.full_name as author_name
            FROM knowledge_base_articles a
            INNER JOIN users u ON a.author_id = u.user_id
            WHERE a.is_published = 1
              AND (
                  a.title LIKE ? 
                  OR a.content LIKE ? 
                  OR a.keywords LIKE ?
              )
            ORDER BY a.is_featured DESC, a.view_count DESC
        """
        
        search_pattern = f"%{search_term}%"
        results = self.db.execute_query(query, (search_pattern, search_pattern, search_pattern))
        return [dict(row) for row in results]
    
    # ========================================================================
    # Article Metrics
    # ========================================================================
    
    def _increment_view_count(self, article_id: int):
        """Increment view count for an article"""
        query = "UPDATE knowledge_base_articles SET view_count = view_count + 1 WHERE article_id = ?"
        self.db.execute_update(query, (article_id,))
    
    def mark_helpful(self, article_id: int) -> bool:
        """
        Mark article as helpful
        
        Args:
            article_id: Article ID
            
        Returns:
            True if successful
        """
        try:
            query = "UPDATE knowledge_base_articles SET helpful_count = helpful_count + 1 WHERE article_id = ?"
            return self.db.execute_update(query, (article_id,)) > 0
        except Exception as e:
            logger.error(f"Failed to mark helpful: {str(e)}")
            return False
    
    def mark_not_helpful(self, article_id: int) -> bool:
        """
        Mark article as not helpful
        
        Args:
            article_id: Article ID
            
        Returns:
            True if successful
        """
        try:
            query = "UPDATE knowledge_base_articles SET not_helpful_count = not_helpful_count + 1 WHERE article_id = ?"
            return self.db.execute_update(query, (article_id,)) > 0
        except Exception as e:
            logger.error(f"Failed to mark not helpful: {str(e)}")
            return False
    
    def get_article_stats(self) -> Dict[str, Any]:
        """
        Get knowledge base statistics
        
        Returns:
            Dictionary with statistics
        """
        stats = {}
        
        # Total articles
        query = "SELECT COUNT(*) as count FROM knowledge_base_articles WHERE is_published = 1"
        result = self.db.execute_query(query)
        stats['total_articles'] = result[0]['count'] if result else 0
        
        # Articles by category
        query = """
            SELECT category, COUNT(*) as count 
            FROM knowledge_base_articles 
            WHERE is_published = 1
            GROUP BY category
        """
        results = self.db.execute_query(query)
        stats['by_category'] = {row['category']: row['count'] for row in results}
        
        # Total views
        query = "SELECT SUM(view_count) as total FROM knowledge_base_articles WHERE is_published = 1"
        result = self.db.execute_query(query)
        stats['total_views'] = result[0]['total'] if result and result[0]['total'] else 0
        
        # Most viewed article
        query = """
            SELECT title, view_count 
            FROM knowledge_base_articles 
            WHERE is_published = 1 
            ORDER BY view_count DESC 
            LIMIT 1
        """
        result = self.db.execute_query(query)
        if result:
            stats['most_viewed'] = {'title': result[0]['title'], 'views': result[0]['view_count']}
        else:
            stats['most_viewed'] = {'title': 'N/A', 'views': 0}
        
        return stats