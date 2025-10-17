"""
Legal Document Data API
RESTful service for accessing processed legal documents and case data.

Provides endpoints for:
- Document retrieval with filtering
- Text search and classification
- Data quality metrics
- Case reference lookup
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict
import sqlite3
import pandas as pd
from datetime import datetime
import logging
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Legal Document Data API",
    description="API for accessing processed legal documents, case data, and email communications",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

DB_PATH = "legal_pipeline.db"


def get_db_connection():
    """Create database connection with error handling"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        logger.error(f"Database connection failed: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Database connection failed: {str(e)}"
        )


@app.get("/")
def health_check():
    """API health check and status endpoint"""
    return {
        "status": "operational",
        "service": "Legal Document Data API",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "database": DB_PATH
    }


@app.get("/tables")
def list_available_tables():
    """
    List all available data tables in the system.
    Useful for discovery and understanding available data sources.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT name, sql 
            FROM sqlite_master 
            WHERE type='table' 
            ORDER BY name
        """)
        
        tables = []
        for row in cursor.fetchall():
            table_name = row[0]
            # Get record count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            
            tables.append({
                "name": table_name,
                "record_count": count
            })
        
        conn.close()
        
        return {
            "tables": tables,
            "total_tables": len(tables),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to list tables: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cases")
def get_cases(
    limit: int = Query(default=50, le=500, description="Maximum records to return"),
    offset: int = Query(default=0, ge=0, description="Records to skip"),
    case_type: Optional[str] = Query(default=None, description="Filter by case type"),
    status: Optional[str] = Query(default=None, description="Filter by case status")
):
    """
    Retrieve case documents with optional filtering.
    
    This endpoint provides access to structured case metadata.
    """
    try:
        conn = get_db_connection()
        
        # Build query with filters
        query = "SELECT * FROM case_documents WHERE 1 = 1"
        params = []
        
        if case_type:
            query += " AND case_type = ?"
            params.append(case_type)
        
        if status:
            query += " AND status = ?"
            params.append(status)
        
        query += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        df = pd.read_sql_query(query, conn, params=params)
        
        # Get total count for pagination
        count_query = "SELECT COUNT(*) as total FROM case_documents WHERE 1 = 1"
        count_params = []
        if case_type:
            count_query += " AND case_type = ?"
            count_params.append(case_type)
        if status:
            count_query += " AND status = ?"
            count_params.append(status)
        
        total_count = pd.read_sql_query(count_query, conn, params=count_params)['total'][0]
        
        conn.close()
        
        return {
            "data": df.to_dict(orient='records'),
            "metadata": {
                "count": len(df),
                "total_count": total_count,
                "limit": limit,
                "offset": offset,
                "has_more": (offset + limit) < total_count
            }
        }
    except Exception as e:
        logger.error(f"Failed to retrieve cases: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cases/{case_id}")
def get_case_by_id(case_id: str):
    """
    Retrieve detailed information for a specific case.
    Includes all related documents and communications.
    """
    try:
        conn = get_db_connection()
        
        # Get case details
        case_query = "SELECT * FROM case_documents WHERE case_id = ?"
        case_df = pd.read_sql_query(case_query, conn, params=[case_id])
        
        if len(case_df) == 0:
            conn.close()
            raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
        
        # Get related emails (if they reference this case)
        email_query = "SELECT * FROM email_communications WHERE case_reference = ?"
        try:
            email_df = pd.read_sql_query(email_query, conn, params=[case_id])
            related_emails = email_df.to_dict(orient='records')
        except:
            related_emails = []
        
        conn.close()
        
        return {
            "case": case_df.to_dict(orient='records')[0],
            "related_emails": related_emails,
            "email_count": len(related_emails)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve case: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/emails")
def get_emails(
    limit: int = Query(default=50, le=500),
    offset: int = Query(default=0, ge=0),
    case_reference: Optional[str] = None,
    search: Optional[str] = Query(default=None, description="Search in subject and body")
):
    """
    Retrieve email communications with filtering and search.
    
    Useful for finding case-related communications and analyzing correspondence patterns.
    """
    try:
        conn = get_db_connection()
        
        query = "SELECT * FROM email_communications WHERE 1 = 1"
        params = []
        
        if case_reference:
            query += " AND case_reference = ?"
            params.append(case_reference)
        
        if search:
            query += " AND (subject LIKE ? OR body LIKE ?)"
            search_term = f"%{search}%"
            params.extend([search_term, search_term])
        
        query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        df = pd.read_sql_query(query, conn, params=params)
        
        # Count total
        count_query = "SELECT COUNT(*) as total FROM email_communications WHERE 1 = 1"
        count_params = []
        if case_reference:
            count_query += " AND case_reference = ?"
            count_params.append(case_reference)
        if search:
            count_query += " AND (subject LIKE ? OR body LIKE ?)"
            count_params.extend([search_term, search_term])
        
        total_count = pd.read_sql_query(count_query, conn, params=count_params)['total'][0]
        
        conn.close()
        
        return {
            "data": df.to_dict(orient='records'),
            "metadata": {
                "count": len(df),
                "total_count": total_count,
                "limit": limit,
                "offset": offset,
                "filters_applied": {
                    "case_reference": case_reference,
                    "search": search
                }
            }
        }
    except Exception as e:
        logger.error(f"Failed to retrieve emails: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/search")
def search_documents(
    query: str = Query(..., min_length=3, description="Search term"),
    limit: int = Query(default=20, le=100)
):
    """
    Full-text search across all legal documents.
    
    Design note: Using simple LIKE queries for demo. Production would use
    full-text search (FTS5) or vector similarity search for better results.
    """
    try:
        conn = get_db_connection()
        
        search_term = f"%{query}%"
        
        # Search across multiple tables
        results = {
            "cases": [],
            "emails": [],
            "documents": []
        }
        
        # Search case documents
        case_query = """
            SELECT case_id, case_type, description, 'case_documents' as source
            FROM case_documents 
            WHERE description LIKE ? 
            LIMIT ?
        """
        case_df = pd.read_sql_query(case_query, conn, params=[search_term, limit])
        results["cases"] = case_df.to_dict(orient='records')
        
        # Search emails
        email_query = """
            SELECT email_id, subject, body, case_reference, 'email_communications' as source
            FROM email_communications 
            WHERE subject LIKE ? OR body LIKE ?
            LIMIT ?
        """
        email_df = pd.read_sql_query(email_query, conn, params=[search_term, search_term, limit])
        results["emails"] = email_df.to_dict(orient='records')
        
        # Search legal documents
        doc_query = """
            SELECT record_id, content, data_source, 'legal_documents' as source
            FROM legal_documents 
            WHERE content LIKE ?
            LIMIT ?
        """
        doc_df = pd.read_sql_query(doc_query, conn, params=[search_term, limit])
        results["documents"] = doc_df.to_dict(orient='records')
        
        conn.close()
        
        total_results = len(results["cases"]) + len(results["emails"]) + len(results["documents"])
        
        return {
            "query": query,
            "results": results,
            "total_results": total_results,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Search failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/statistics/overview")
def get_data_statistics():
    """
    Get overview statistics across all data sources.
    
    Useful for monitoring data quality and pipeline health.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        stats = {}
        
        # Case statistics
        cursor.execute("""
            SELECT 
                COUNT(*) as total_cases,
                COUNT(DISTINCT case_type) as unique_case_types,
                COUNT(DISTINCT status) as unique_statuses
            FROM case_documents
        """)
        case_stats = cursor.fetchone()
        stats['cases'] = {
            'total': case_stats[0],
            'unique_types': case_stats[1],
            'unique_statuses': case_stats[2]
        }
        
        # Email statistics
        cursor.execute("""
            SELECT 
                COUNT(*) as total_emails,
                COUNT(DISTINCT case_reference) as cases_referenced,
                COUNT(DISTINCT "from") as unique_senders
            FROM email_communications
        """)
        email_stats = cursor.fetchone()
        stats['emails'] = {
            'total': email_stats[0],
            'cases_referenced': email_stats[1],
            'unique_senders': email_stats[2]
        }
        
        # Document statistics
        cursor.execute("""
            SELECT 
                COUNT(*) as total_documents,
                AVG(text_length) as avg_length,
                SUM(CASE WHEN contains_legal_terms = 1 THEN 1 ELSE 0 END) as legal_content_count
            FROM legal_documents
        """)
        doc_stats = cursor.fetchone()
        stats['documents'] = {
            'total': doc_stats[0],
            'avg_text_length': round(doc_stats[1], 2) if doc_stats[1] else 0,
            'legal_content_count': doc_stats[2]
        }
        
        # Data quality metrics
        cursor.execute("""
            SELECT data_source, COUNT(*) as count
            FROM (
                SELECT data_source FROM case_documents
                UNION ALL
                SELECT data_source FROM email_communications
                UNION ALL
                SELECT data_source FROM legal_documents
            )
            GROUP BY data_source
        """)
        
        source_distribution = {}
        for row in cursor.fetchall():
            source_distribution[row[0]] = row[1]
        
        stats['data_sources'] = source_distribution
        
        conn.close()
        
        return {
            "statistics": stats,
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to generate statistics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/data-quality/report")
def get_data_quality_report():
    """
    Generate data quality report.
    
    Identifies potential issues: missing values, duplicates, invalid formats.
    Critical for legal applications where data integrity is paramount.
    """
    try:
        conn = get_db_connection()
        
        quality_report = {
            "timestamp": datetime.now().isoformat(),
            "tables": {}
        }
        
        # Check case documents quality
        case_df = pd.read_sql_query("SELECT * FROM case_documents", conn)
        quality_report["tables"]["case_documents"] = {
            "total_records": len(case_df),
            "null_counts": case_df.isnull().sum().to_dict(),
            "duplicate_count": len(case_df) - len(case_df.drop_duplicates()),
            "data_sources": case_df['data_source'].value_counts().to_dict() if 'data_source' in case_df.columns else {}
        }
        
        # Check email communications quality
        email_df = pd.read_sql_query("SELECT * FROM email_communications", conn)
        quality_report["tables"]["email_communications"] = {
            "total_records": len(email_df),
            "null_counts": email_df.isnull().sum().to_dict(),
            "missing_case_references": email_df['case_reference'].isnull().sum(),
            "emails_with_classification": (~email_df['has_case_reference'].isnull()).sum() if 'has_case_reference' in email_df.columns else 0
        }
        
        # Check legal documents quality
        doc_df = pd.read_sql_query("SELECT * FROM legal_documents", conn)
        quality_report["tables"]["legal_documents"] = {
            "total_records": len(doc_df),
            "null_counts": doc_df.isnull().sum().to_dict(),
            "invalid_content_count": (~doc_df['valid_content']).sum() if 'valid_content' in doc_df.columns else 0,
            "avg_text_length": doc_df['text_length'].mean() if 'text_length' in doc_df.columns else 0
        }
        
        conn.close()
        
        # Calculate overall quality score (simple heuristic)
        total_records = sum(t['total_records'] for t in quality_report['tables'].values())
        total_issues = sum(
            sum(t['null_counts'].values()) + t.get('duplicate_count', 0) + t.get('invalid_content_count', 0)
            for t in quality_report['tables'].values()
        )
        
        quality_report["overall_quality_score"] = round(
            max(0, 100 - (total_issues / total_records * 100)) if total_records > 0 else 0,
            2
        )
        
        return quality_report
        
    except Exception as e:
        logger.error(f"Failed to generate quality report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/schema/{table_name}")
def get_table_schema(table_name: str):
    """Get detailed schema information for a specific table"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Verify table exists
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name=?
        """, (table_name,))
        
        if not cursor.fetchone():
            conn.close()
            raise HTTPException(status_code=404, detail=f"Table '{table_name}' not found")
        
        # Get schema
        cursor.execute(f"PRAGMA table_info({table_name})")
        schema = cursor.fetchall()
        
        # Get sample data
        cursor.execute(f"SELECT * FROM {table_name} LIMIT 3")
        sample_data = [dict(row) for row in cursor.fetchall()]
        
        conn.close()
        
        columns = [
            {
                "name": row[1],
                "type": row[2],
                "nullable": not row[3],
                "default_value": row[4],
                "primary_key": bool(row[5])
            }
            for row in schema
        ]
        
        return {
            "table": table_name,
            "columns": columns,
            "column_count": len(columns),
            "sample_data": sample_data
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get schema: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/query/execute")
def execute_custom_query(request: Dict):
    """
    Execute custom SQL query (READ-ONLY for security).
    
    Security note: Only SELECT statements allowed. No modifications permitted.
    In production, would add additional query validation and rate limiting.
    """
    try:
        query = request.get('query', '').strip()
        
        if not query:
            raise HTTPException(status_code=400, detail="Query is required")
        
        # Security: Only allow SELECT statements
        query_upper = query.upper()
        if not query_upper.startswith('SELECT'):
            raise HTTPException(
                status_code=403,
                detail="Only SELECT queries are permitted for security"
            )
        
        # Additional security: Block dangerous keywords
        dangerous_keywords = ['DROP', 'DELETE', 'INSERT', 'UPDATE', 'ALTER', 'CREATE']
        if any(keyword in query_upper for keyword in dangerous_keywords):
            raise HTTPException(
                status_code=403,
                detail="Query contains prohibited keywords"
            )
        
        conn = get_db_connection()
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        return {
            "query": query,
            "data": df.to_dict(orient='records'),
            "row_count": len(df),
            "columns": list(df.columns),
            "executed_at": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Query execution failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    
    logger.info("Starting Legal Document Data API...")
    logger.info(f"Database: {DB_PATH}")
    logger.info("API Documentation available at: http://localhost:8000/docs")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
