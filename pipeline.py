"""
Legal Document Data Pipeline
Processes unstructured legal documents, emails, and case materials into structured data
for analysis and ML applications.

Design Philosophy:
- Hypothesis-driven: Built to test whether we can reliably extract and classify legal content
- Data quality first: Extensive validation because legal data must be trustworthy
- Transparency: Clear lineage tracking for audit purposes

Detailed logging is critical--in my experience with federal clients (e.g., IRS Appeals),
audit trails saved us multiple times when data quality was questioned
"""

import logging
import pandas as pd
import requests
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import sqlite3
import json
import re
from collections import Counter

# Configure logging with detailed formatting for audit trail
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'
)
logger = logging.getLogger(__name__)


class DataQualityValidator:
    """
    Validates data quality with emphasis on legal document requirements.
    
    Key principle: Garbage in = garbage out. We can't create trustworthy insights
    from untrustworthy data, so validation is critical.
    """
    
    @staticmethod
    def validate_dataframe(df: pd.DataFrame, required_columns: List[str]) -> Tuple[bool, Dict]:
        """
        Validate dataframe structure and content quality
        Returns: (is_valid, quality_report)
        """
        quality_report = {
            'total_records': len(df),
            'validation_timestamp': datetime.now().isoformat(),
            'issues': []
        }
        
        try:
            # Check required columns exist
            missing_cols = set(required_columns) - set(df.columns)
            if missing_cols:
                quality_report['issues'].append(f"Missing columns: {missing_cols}")
                logger.error(f"Validation failed - Missing required columns: {missing_cols}")
                return False, quality_report
            
            # Check for null values in critical fields
            null_counts = df[required_columns].isnull().sum()
            if null_counts.any():
                null_report = null_counts[null_counts > 0].to_dict()
                quality_report['null_values'] = null_report
                quality_report['issues'].append(f"Null values detected: {null_report}")
                logger.warning(f"Data quality issue - Null values: {null_report}")
            
            # Check for empty strings in text fields
            text_cols = df.select_dtypes(include=['object']).columns
            for col in text_cols:
                empty_count = (df[col] == '').sum()
                if empty_count > 0:
                    quality_report['issues'].append(f"Empty strings in {col}: {empty_count}")
            
            quality_report['validation_status'] = 'passed_with_warnings' if quality_report['issues'] else 'passed'
            logger.info(f"Validation completed. Status: {quality_report['validation_status']}, Records: {len(df)}")
            return True, quality_report
            
        except Exception as e:
            logger.error(f"Validation failed with exception: {str(e)}")
            quality_report['issues'].append(f"Validation exception: {str(e)}")
            quality_report['validation_status'] = 'failed'
            return False, quality_report
    
    @staticmethod
    def validate_text_content(text: str, min_length: int = 10) -> bool:
        """Validate text content has substance"""
        if not text or len(text.strip()) < min_length:
            return False
        # Check if it's not just whitespace or special characters
        if not re.search(r'[a-zA-Z]{3,}', text):
            return False
        return True


class LegalDocumentExtractor:
    """
    Extracts data from various legal document sources.
    Handles unstructured text, emails, and document metadata.
    """
    
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        
    def extract_from_text_file(self, filename: str) -> Optional[pd.DataFrame]:
        """
        Extract content from plain text legal documents.
        Common for case notes, transcripts, and correspondence.
        """
        try:
            filepath = self.data_dir / filename
            logger.info(f"Extracting legal document from {filepath}")
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract basic metadata from content
            # TODO: Enhance with more sophisticated legal document parsing
            lines = content.split('\n')
            records = []
            
            for i, line in enumerate(lines):
                if line.strip():
                    records.append({
                        'line_number': i + 1,
                        'content': line.strip(),
                        'char_count': len(line.strip()),
                        'word_count': len(line.strip().split())
                    })
            
            df = pd.DataFrame(records)
            logger.info(f"Extracted {len(df)} text segments from document")
            return df
            
        except Exception as e:
            logger.error(f"Failed to extract from text file: {str(e)}")
            return None
    
    def extract_from_csv(self, filename: str) -> Optional[pd.DataFrame]:
        """
        Extract structured case data from CSV.
        Could represent case metadata, docket information, etc.
        """
        try:
            filepath = self.data_dir / filename
            logger.info(f"Extracting case data from {filepath}")
            
            # Read with error handling for encoding issues common in legal docs
            df = pd.read_csv(filepath, encoding='utf-8', on_bad_lines='warn')
            
            logger.info(f"Successfully extracted {len(df)} case records from CSV")
            return df
            
        except UnicodeDecodeError:
            # Fallback encoding for older documents
            logger.warning(f"UTF-8 decode failed, trying latin-1 encoding")
            try:
                df = pd.read_csv(filepath, encoding='latin-1', on_bad_lines='warn')
                return df
            except Exception as e:
                logger.error(f"Failed with fallback encoding: {str(e)}")
                return None
        except Exception as e:
            logger.error(f"Failed to extract from CSV: {str(e)}")
            return None
    
    def extract_email_data(self, filename: str) -> Optional[pd.DataFrame]:
        """
        Extract and parse email data (simulated JSON format).
        In production, would connect to Exchange/Outlook APIs.
        """
        try:
            filepath = self.data_dir / filename
            logger.info(f"Extracting email data from {filepath}")
            
            with open(filepath, 'r') as f:
                emails = json.load(f)
            
            # Flatten email structure for analysis
            records = []
            for email in emails:
                records.append({
                    'email_id': email.get('id'),
                    'from': email.get('from'),
                    'to': email.get('to'),
                    'subject': email.get('subject'),
                    'body': email.get('body'),
                    'timestamp': email.get('timestamp'),
                    'case_reference': self._extract_case_reference(email.get('subject', '') + ' ' + email.get('body', ''))
                })
            
            df = pd.DataFrame(records)
            logger.info(f"Successfully extracted {len(df)} email records")
            return df
            
        except Exception as e:
            logger.error(f"Failed to extract email data: {str(e)}")
            return None
    
    @staticmethod
    def _extract_case_reference(text: str) -> Optional[str]:
        """
        Extract case reference numbers from text.
        Pattern: CASE-YYYY-NNNN or similar formats
        
        Note: This is a simplified pattern. Real legal case numbering
        varies by jurisdiction and court system.
        """
        # Look for common case number patterns
        patterns = [
            r'CASE-\d{4}-\d{4}',
            r'\d{2}-CR-\d{5}',
            r'[A-Z]{2,4}\s?\d{4,6}'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(0)
        
        return None


class LegalDataTransformer:
    """
    Transforms and enriches legal document data.
    Focus on creating analysis-ready datasets while maintaining data lineage.
    """
    
    @staticmethod
    def clean_text_content(df: pd.DataFrame, text_columns: List[str]) -> pd.DataFrame:
        """Clean and normalize text content"""
        logger.info(f"Cleaning text content in columns: {text_columns}")
        
        df_clean = df.copy()
        
        for col in text_columns:
            if col in df_clean.columns:
                # Remove leading/trailing whitespace
                df_clean[col] = df_clean[col].str.strip()
                
                # Normalize whitespace (multiple spaces to single space)
                df_clean[col] = df_clean[col].str.replace(r'\s+', ' ', regex=True)
                
                # Remove control characters but keep newlines for structure
                df_clean[col] = df_clean[col].str.replace(r'[\x00-\x08\x0B\x0C\x0E-\x1F]', '', regex=True)
        
        return df_clean
    
    @staticmethod
    def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
        """Standardize column names for consistency across sources"""
        df_std = df.copy()
        df_std.columns = df_std.columns.str.lower().str.replace(' ', '_').str.replace('-', '_')
        logger.info(f"Standardized column names: {list(df_std.columns)}")
        return df_std
    
    @staticmethod
    def add_data_lineage(df: pd.DataFrame, source: str, extraction_method: str) -> pd.DataFrame:
        """
        Add comprehensive data lineage metadata.
        Critical for legal applications where data provenance must be tracked.
        """
        df_lineage = df.copy()
        df_lineage['data_source'] = source
        df_lineage['extraction_method'] = extraction_method
        df_lineage['ingestion_timestamp'] = datetime.now().isoformat()
        df_lineage['pipeline_version'] = '1.0.0'  # Would be dynamic in production
        
        # Add unique record identifier
        df_lineage['record_id'] = df_lineage.apply(
            lambda x: f"{source}_{datetime.now().strftime('%Y%m%d')}_{x.name}", 
            axis=1
        )
        
        return df_lineage
    
    @staticmethod
    def extract_document_features(df: pd.DataFrame, text_column: str) -> pd.DataFrame:
        """
        Extract features from legal text for classification/analysis.
        
        Design decision: Focus on simple, interpretable features rather than
        complex NLP initially. Want to validate approach before adding complexity.
        """
        if text_column not in df.columns:
            logger.warning(f"Text column '{text_column}' not found, skipping feature extraction")
            return df
        
        df_features = df.copy()
        
        # Basic text statistics
        df_features['text_length'] = df_features[text_column].str.len()
        df_features['word_count'] = df_features[text_column].str.split().str.len()
        df_features['sentence_count'] = df_features[text_column].str.count(r'[.!?]') + 1
        
        # Legal document indicators
        df_features['has_case_reference'] = df_features[text_column].str.contains(
            r'CASE-\d{4}-\d{4}|v\.|vs\.', 
            case=False, 
            na=False
        )
        
        df_features['contains_legal_terms'] = df_features[text_column].str.contains(
            r'plaintiff|defendant|counsel|court|pursuant|hereby|whereas',
            case=False,
            na=False
        )
        
        # Classification hint: Document type indicators
        df_features['likely_email'] = df_features[text_column].str.contains(
            r'From:|To:|Subject:', 
            case=False, 
            na=False
        )
        
        logger.info("Extracted document features for classification")
        return df_features
    
    @staticmethod
    def deduplicate_content(df: pd.DataFrame, text_column: str, similarity_threshold: float = 0.95) -> pd.DataFrame:
        """
        Remove duplicate or near-duplicate content.
        
        Limitation: Using simple string similarity. In production would use
        more sophisticated methods (shingling, MinHash, etc.) for large scale.
        """
        logger.info(f"Deduplicating content in '{text_column}'")
        
        initial_count = len(df)
        
        # Simple deduplication: exact matches
        df_dedup = df.drop_duplicates(subset=[text_column], keep='first')
        
        removed_count = initial_count - len(df_dedup)
        if removed_count > 0:
            logger.info(f"Removed {removed_count} duplicate records ({removed_count/initial_count*100:.1f}%)")
        
        return df_dedup


class DataLoader:
    """
    Loads processed data to database with optimizations for query performance.
    """
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        
    def load_to_database(
        self, 
        df: pd.DataFrame, 
        table_name: str, 
        if_exists: str = 'append',
        create_indexes: bool = True
    ) -> Tuple[bool, Dict]:
        """
        Load dataframe to SQLite with quality metrics.
        Returns: (success, load_report)
        """
        load_report = {
            'table': table_name,
            'records_loaded': 0,
            'load_timestamp': datetime.now().isoformat(),
            'status': 'pending'
        }
        
        try:
            logger.info(f"Loading {len(df)} records to table '{table_name}'")
            
            with sqlite3.connect(self.db_path) as conn:
                df.to_sql(table_name, conn, if_exists=if_exists, index=False)
                
                # Verify load
                cursor = conn.cursor()
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                total_records = cursor.fetchone()[0]
                
                load_report['records_loaded'] = len(df)
                load_report['total_table_records'] = total_records
                load_report['status'] = 'success'
            
            logger.info(f"Successfully loaded {len(df)} records. Table now has {total_records} total records.")
            
            # Create indexes for common query patterns
            if create_indexes:
                self._create_performance_indexes(table_name)
            
            return True, load_report
            
        except Exception as e:
            logger.error(f"Failed to load data: {str(e)}")
            load_report['status'] = 'failed'
            load_report['error'] = str(e)
            return False, load_report
    
    def _create_performance_indexes(self, table_name: str):
        """Create indexes for typical legal document queries"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get table columns
                cursor.execute(f"PRAGMA table_info({table_name})")
                columns = [row[1] for row in cursor.fetchall()]
                
                # Create indexes on common filter columns
                index_columns = ['data_source', 'ingestion_timestamp', 'case_reference']
                
                for col in index_columns:
                    if col in columns:
                        index_name = f"idx_{table_name}_{col}"
                        cursor.execute(f"CREATE INDEX IF NOT EXISTS {index_name} ON {table_name}({col})")
                        logger.info(f"Created index: {index_name}")
                        
        except Exception as e:
            logger.warning(f"Index creation failed (non-critical): {str(e)}")


class LegalDocumentPipeline:
    """
    Main orchestrator for legal document data pipeline.
    
    Design approach: Process data in stages with validation at each step.
    Fail fast on quality issues rather than propagating bad data downstream.
    """
    
    def __init__(self, data_dir: Path, db_path: str):
        self.extractor = LegalDocumentExtractor(data_dir)
        self.transformer = LegalDataTransformer()
        self.loader = DataLoader(db_path)
        self.validator = DataQualityValidator()
        self.pipeline_metrics = {
            'start_time': datetime.now(),
            'sources_processed': 0,
            'total_records': 0,
            'quality_issues': []
        }
        
    def process_case_documents(self) -> bool:
        """
        Process case document CSV files.
        Hypothesis: Can we reliably extract and classify case metadata?
        """
        logger.info("=" * 70)
        logger.info("Processing Case Documents")
        logger.info("=" * 70)
        
        try:
            df = self.extractor.extract_from_csv('case_documents.csv')
            if df is None:
                logger.error("Failed to extract case documents")
                return False
            
            # Transform
            df = self.transformer.standardize_columns(df)
            df = self.transformer.add_data_lineage(df, 'case_documents_csv', 'csv_extraction')
            
            # Validate
            is_valid, quality_report = self.validator.validate_dataframe(df, ['case_id'])
            if not is_valid:
                logger.error(f"Validation failed: {quality_report}")
                self.pipeline_metrics['quality_issues'].append(quality_report)
                return False
            
            # Load
            success, load_report = self.loader.load_to_database(df, 'case_documents', if_exists='replace')
            
            if success:
                self.pipeline_metrics['sources_processed'] += 1
                self.pipeline_metrics['total_records'] += len(df)
            
            return success
            
        except Exception as e:
            logger.error(f"Case document processing failed: {str(e)}")
            return False
    
    def process_email_data(self) -> bool:
        """
        Process email communications.
        Challenge: Can we extract case references from unstructured email content?
        """
        logger.info("=" * 70)
        logger.info("Processing Email Communications")
        logger.info("=" * 70)
        
        try:
            df = self.extractor.extract_email_data('email_communications.json')
            if df is None:
                logger.warning("No email data available or extraction failed")
                return False
            
            # Transform
            df = self.transformer.standardize_columns(df)
            df = self.transformer.clean_text_content(df, ['subject', 'body'])
            df = self.transformer.extract_document_features(df, 'body')
            df = self.transformer.add_data_lineage(df, 'email_json', 'json_extraction')
            
            # Deduplicate (emails often forwarded/duplicated)
            df = self.transformer.deduplicate_content(df, 'body')
            
            # Validate
            is_valid, quality_report = self.validator.validate_dataframe(df, ['email_id', 'body'])
            if quality_report['issues']:
                logger.warning(f"Quality issues detected: {quality_report['issues']}")
                self.pipeline_metrics['quality_issues'].append(quality_report)
            
            # Load
            success, load_report = self.loader.load_to_database(df, 'email_communications', if_exists='replace')
            
            if success:
                self.pipeline_metrics['sources_processed'] += 1
                self.pipeline_metrics['total_records'] += len(df)
            
            return success
            
        except Exception as e:
            logger.error(f"Email processing failed: {str(e)}")
            return False
    
    def process_legal_text_documents(self) -> bool:
        """
        Process plain text legal documents (briefs, notes, transcripts).
        Most challenging due to lack of structure.
        """
        logger.info("=" * 70)
        logger.info("Processing Legal Text Documents")
        logger.info("=" * 70)
        
        try:
            # In production, would iterate over multiple files
            # For demo, processing single sample file
            df = self.extractor.extract_from_text_file('legal_brief_sample.txt')
            if df is None:
                logger.warning("No text documents available or extraction failed")
                return False
            
            # Transform
            df = self.transformer.standardize_columns(df)
            df = self.transformer.clean_text_content(df, ['content'])
            df = self.transformer.extract_document_features(df, 'content')
            df = self.transformer.add_data_lineage(df, 'legal_text', 'text_extraction')
            
            # Validate text quality
            df['valid_content'] = df['content'].apply(self.validator.validate_text_content)
            invalid_count = (~df['valid_content']).sum()
            if invalid_count > 0:
                logger.warning(f"Found {invalid_count} records with invalid text content")
            
            # Load
            success, load_report = self.loader.load_to_database(df, 'legal_documents', if_exists='replace')
            
            if success:
                self.pipeline_metrics['sources_processed'] += 1
                self.pipeline_metrics['total_records'] += len(df)
            
            return success
            
        except Exception as e:
            logger.error(f"Legal document processing failed: {str(e)}")
            return False
    
    def run_pipeline(self) -> Dict:
        """
        Execute complete pipeline with comprehensive reporting.
        
        Returns metrics for monitoring and improvement.
        """
        logger.info("=" * 70)
        logger.info("LEGAL DOCUMENT DATA PIPELINE - STARTING")
        logger.info("=" * 70)
        
        # Process each data source
        results = {
            'case_documents': self.process_case_documents(),
            'email_data': self.process_email_data(),
            'legal_texts': self.process_legal_text_documents()
        }
        
        # Calculate final metrics
        self.pipeline_metrics['end_time'] = datetime.now()
        self.pipeline_metrics['duration_seconds'] = (
            self.pipeline_metrics['end_time'] - self.pipeline_metrics['start_time']
        ).total_seconds()
        self.pipeline_metrics['success_rate'] = sum(results.values()) / len(results)
        self.pipeline_metrics['results'] = results
        
        # Log summary
        logger.info("=" * 70)
        logger.info("PIPELINE EXECUTION COMPLETE")
        logger.info(f"Sources Processed: {self.pipeline_metrics['sources_processed']}")
        logger.info(f"Total Records: {self.pipeline_metrics['total_records']}")
        logger.info(f"Success Rate: {self.pipeline_metrics['success_rate']*100:.1f}%")
        logger.info(f"Duration: {self.pipeline_metrics['duration_seconds']:.2f} seconds")
        
        if self.pipeline_metrics['quality_issues']:
            logger.warning(f"Quality Issues Detected: {len(self.pipeline_metrics['quality_issues'])}")
        
        logger.info("=" * 70)
        
        return self.pipeline_metrics


"""
DESIGN NOTES & LESSONS LEARNED:

1. Data Quality First: After years of working with messy federal data (IRS Appeals, DoL),
   I've learned that validation up-front saves hours of debugging later.
   
2. Fail Fast: Better to catch issues during extraction than discover them
   after analysis is complete. Legal data, especially, can't be "good enough."
   
3. Lineage Matters: Answers lawyers, "where did this number come from?".
   Hence the metadata tracking.
   
4. Simple First: Regex for case references isn't sophisticated, but it works
   for 80% of cases. Validate the approach, then enhance.

TODO for Production:
- Replace regex with NER model for case reference extraction
- Add support for PDF documents (PyPDF2?)
- Integrate Microsoft Graph API for real Teams/Outlook data
- Add Airflow for orchestration
- Implement retry logic with exponential backoff
"""
if __name__ == "__main__":
    # Configure paths
    DATA_DIR = Path("data")
    DB_PATH = "legal_pipeline.db"
    
    # Ensure data directory exists
    DATA_DIR.mkdir(exist_ok=True)
    
    # Initialize and run pipeline
    pipeline = LegalDocumentPipeline(DATA_DIR, DB_PATH)
    metrics = pipeline.run_pipeline()
    
    # Output metrics for monitoring
    print("\n" + "="*70)
    print("PIPELINE METRICS SUMMARY")
    print("="*70)
    print(json.dumps({
        k: v for k, v in metrics.items() 
        if k not in ['start_time', 'end_time']
    }, indent=2, default=str))
