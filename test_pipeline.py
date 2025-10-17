"""
Unit tests for legal document data pipeline components.

Testing philosophy: Focus on data quality validation and transformation logic,
as these are critical for legal applications where data integrity is paramount.
"""

import pytest
import pandas as pd
from pathlib import Path
import sqlite3
from datetime import datetime
from pipeline import (
    DataQualityValidator, 
    LegalDataTransformer, 
    DataLoader,
    LegalDocumentExtractor
)


class TestDataQualityValidator:
    """Test data quality validation logic"""
    
    def test_validate_dataframe_success(self):
        """Test successful validation with all required columns"""
        df = pd.DataFrame({
            'case_id': ['CASE-2024-0001', 'CASE-2024-0002', 'CASE-2024-0003'],
            'case_type': ['Criminal', 'Civil', 'Administrative'],
            'description': ['Case A', 'Case B', 'Case C']
        })
        
        validator = DataQualityValidator()
        is_valid, report = validator.validate_dataframe(df, ['case_id', 'case_type'])
        
        assert is_valid is True
        assert report['total_records'] == 3
        assert report['validation_status'] in ['passed', 'passed_with_warnings']
    
    def test_validate_dataframe_missing_columns(self):
        """Test validation fails when required columns are missing"""
        df = pd.DataFrame({
            'case_id': ['CASE-2024-0001', 'CASE-2024-0002'],
            'description': ['Case A', 'Case B']
        })
        
        validator = DataQualityValidator()
        is_valid, report = validator.validate_dataframe(df, ['case_id', 'missing_column'])
        
        assert is_valid is False
        assert len(report['issues']) > 0
        assert 'Missing columns' in report['issues'][0]
    
    def test_validate_dataframe_with_nulls(self):
        """Test validation detects null values"""
        df = pd.DataFrame({
            'case_id': ['CASE-2024-0001', None, 'CASE-2024-0003'],
            'case_type': ['Criminal', 'Civil', 'Administrative']
        })
        
        validator = DataQualityValidator()
        is_valid, report = validator.validate_dataframe(df, ['case_id'])
        
        # Should pass but report warnings
        assert is_valid is True
        assert 'null_values' in report
    
    def test_validate_text_content_valid(self):
        """Test text content validation with valid text"""
        validator = DataQualityValidator()
        
        valid_text = "This is a valid legal document with sufficient content."
        assert validator.validate_text_content(valid_text) is True
    
    def test_validate_text_content_too_short(self):
        """Test text content validation rejects short text"""
        validator = DataQualityValidator()
        
        short_text = "Too short"
        assert validator.validate_text_content(short_text, min_length=20) is False
    
    def test_validate_text_content_no_words(self):
        """Test text content validation rejects non-textual content"""
        validator = DataQualityValidator()
        
        invalid_text = "123 456 789 !!!"
        assert validator.validate_text_content(invalid_text) is False


class TestLegalDataTransformer:
    """Test data transformation and enrichment logic"""
    
    def test_clean_text_content(self):
        """Test text cleaning removes excess whitespace"""
        df = pd.DataFrame({
            'content': [
                '  Extra   spaces  here  ',
                'Normal text',
                '\tTabs\tand\nnewlines\n'
            ]
        })
        
        transformer = LegalDataTransformer()
        cleaned_df = transformer.clean_text_content(df, ['content'])
        
        # Check whitespace is normalized
        assert cleaned_df['content'].iloc[0] == 'Extra spaces here'
        assert '  ' not in cleaned_df['content'].iloc[0]
    
    def test_standardize_columns(self):
        """Test column name standardization"""
        df = pd.DataFrame({
            'Case ID': [1, 2],
            'Case-Type': ['A', 'B'],
            'Filing Date': ['2024-01-01', '2024-01-02']
        })
        
        transformer = LegalDataTransformer()
        standardized_df = transformer.standardize_columns(df)
        
        expected_columns = ['case_id', 'case_type', 'filing_date']
        assert list(standardized_df.columns) == expected_columns
    
    def test_add_data_lineage(self):
        """Test metadata and lineage tracking"""
        df = pd.DataFrame({
            'case_id': ['CASE-2024-0001', 'CASE-2024-0002']
        })
        
        transformer = LegalDataTransformer()
        df_with_lineage = transformer.add_data_lineage(
            df, 
            source='test_source',
            extraction_method='test_method'
        )
        
        # Check lineage fields exist
        assert 'data_source' in df_with_lineage.columns
        assert 'extraction_method' in df_with_lineage.columns
        assert 'ingestion_timestamp' in df_with_lineage.columns
        assert 'record_id' in df_with_lineage.columns
        
        # Check values are correct
        assert df_with_lineage['data_source'].iloc[0] == 'test_source'
        assert df_with_lineage['extraction_method'].iloc[0] == 'test_method'
    
    def test_extract_document_features(self):
        """Test feature extraction from legal text"""
        df = pd.DataFrame({
            'content': [
                'This is a case regarding plaintiff vs. defendant in CASE-2024-0001',
                'Normal text without legal terms',
                'From: john@example.com\nTo: jane@example.com\nSubject: Meeting'
            ]
        })
        
        transformer = LegalDataTransformer()
        df_features = transformer.extract_document_features(df, 'content')
        
        # Check features were extracted
        assert 'text_length' in df_features.columns
        assert 'word_count' in df_features.columns
        assert 'has_case_reference' in df_features.columns
        assert 'contains_legal_terms' in df_features.columns
        assert 'likely_email' in df_features.columns
        
        # Check feature values
        assert df_features['has_case_reference'].iloc[0] == True
        assert df_features['contains_legal_terms'].iloc[0] == True
        assert df_features['likely_email'].iloc[2] == True
    
    def test_deduplicate_content(self):
        """Test deduplication removes exact duplicates"""
        df = pd.DataFrame({
            'case_id': ['CASE-001', 'CASE-002', 'CASE-003'],
            'content': [
                'This is duplicate content',
                'This is unique content',
                'This is duplicate content'  # Duplicate of first
            ]
        })
        
        transformer = LegalDataTransformer()
        deduped_df = transformer.deduplicate_content(df, 'content')
        
        assert len(deduped_df) == 2  # Should have 2 unique records
        assert 'This is unique content' in deduped_df['content'].values


class TestDataLoader:
    """Test database loading functionality"""
    
    @pytest.fixture
    def temp_db(self, tmp_path):
        """Create temporary database for testing"""
        db_path = tmp_path / "test_legal.db"
        return str(db_path)
    
    def test_load_to_database_success(self, temp_db):
        """Test successful data loading"""
        df = pd.DataFrame({
            'case_id': ['CASE-2024-0001', 'CASE-2024-0002', 'CASE-2024-0003'],
            'case_type': ['Criminal', 'Civil', 'Administrative'],
            'status': ['Open', 'Closed', 'Pending']
        })
        
        loader = DataLoader(temp_db)
        success, report = loader.load_to_database(df, 'test_cases', if_exists='replace')
        
        assert success is True
        assert report['status'] == 'success'
        assert report['records_loaded'] == 3
        
        # Verify data was actually loaded
        conn = sqlite3.connect(temp_db)
        loaded_df = pd.read_sql_query("SELECT * FROM test_cases", conn)
        conn.close()
        
        assert len(loaded_df) == 3
        assert list(loaded_df['case_id']) == list(df['case_id'])
    
    def test_load_to_database_append(self, temp_db):
        """Test appending data to existing table"""
        # Load initial data
        df1 = pd.DataFrame({
            'case_id': ['CASE-001', 'CASE-002'],
            'status': ['Open', 'Closed']
        })
        
        loader = DataLoader(temp_db)
        loader.load_to_database(df1, 'test_table', if_exists='replace')
        
        # Append more data
        df2 = pd.DataFrame({
            'case_id': ['CASE-003', 'CASE-004'],
            'status': ['Pending', 'Open']
        })
        
        success, report = loader.load_to_database(df2, 'test_table', if_exists='append')
        
        assert success is True
        
        # Verify total count
        conn = sqlite3.connect(temp_db)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM test_table")
        count = cursor.fetchone()[0]
        conn.close()
        
        assert count == 4  # 2 + 2
    
    def test_load_handles_special_characters(self, temp_db):
        """Test loading data with special characters in legal text"""
        df = pd.DataFrame({
            'case_id': ['CASE-001'],
            'description': ["Text with 'quotes', \"double quotes\", and special chars: §, ¶, ©"]
        })
        
        loader = DataLoader(temp_db)
        success, report = loader.load_to_database(df, 'special_chars_test')
        
        assert success is True
        
        # Verify data integrity
        conn = sqlite3.connect(temp_db)
        loaded_df = pd.read_sql_query("SELECT * FROM special_chars_test", conn)
        conn.close()
        
        assert loaded_df['description'].iloc[0] == df['description'].iloc[0]


class TestLegalDocumentExtractor:
    """Test document extraction from various sources"""
    
    @pytest.fixture
    def temp_data_dir(self, tmp_path):
        """Create temporary data directory with sample files"""
        data_dir = tmp_path / "data"
        data_dir.mkdir()
        
        # Create sample CSV
        df = pd.DataFrame({
            'case_id': ['CASE-001', 'CASE-002'],
            'case_type': ['Criminal', 'Civil']
        })
        df.to_csv(data_dir / 'test_cases.csv', index=False)
        
        # Create sample JSON
        emails = [
            {'id': 1, 'subject': 'Test', 'body': 'Test email'},
            {'id': 2, 'subject': 'Test 2', 'body': 'Another test'}
        ]
        import json
        with open(data_dir / 'test_emails.json', 'w') as f:
            json.dump(emails, f)
        
        # Create sample text file
        with open(data_dir / 'test_document.txt', 'w') as f:
            f.write("Line 1: Legal content\nLine 2: More content\nLine 3: Final content")
        
        return data_dir
    
    def test_extract_from_csv(self, temp_data_dir):
        """Test CSV extraction"""
        extractor = LegalDocumentExtractor(temp_data_dir)
        df = extractor.extract_from_csv('test_cases.csv')
        
        assert df is not None
        assert len(df) == 2
        assert 'case_id' in df.columns
    
    def test_extract_from_email_data(self, temp_data_dir):
        """Test email JSON extraction"""
        extractor = LegalDocumentExtractor(temp_data_dir)
        df = extractor.extract_email_data('test_emails.json')
        
        assert df is not None
        assert len(df) == 2
        assert 'email_id' in df.columns
        assert 'subject' in df.columns
        assert 'body' in df.columns
    
    def test_extract_from_text_file(self, temp_data_dir):
        """Test plain text extraction"""
        extractor = LegalDocumentExtractor(temp_data_dir)
        df = extractor.extract_from_text_file('test_document.txt')
        
        assert df is not None
        assert len(df) == 3  # 3 lines
        assert 'content' in df.columns
        assert 'line_number' in df.columns
    
    def test_extract_case_reference(self):
        """Test case reference extraction from text"""
        extractor = LegalDocumentExtractor(Path('.'))
        
        # Test various case reference formats
        text1 = "Regarding CASE-2024-0001, we need to review..."
        ref1 = extractor._extract_case_reference(text1)
        assert ref1 == 'CASE-2024-0001'
        
        # Test with no case reference
        text2 = "This is just regular text with no case number"
        ref2 = extractor._extract_case_reference(text2)
        assert ref2 is None


class TestIntegration:
    """Integration tests for full pipeline"""
    
    def test_end_to_end_pipeline(self, tmp_path):
        """Test complete pipeline execution"""
        # This would be a more complex test that runs the full pipeline
        # For now, testing that components work together
        
        # Create test data
        df = pd.DataFrame({
            'case_id': ['CASE-001'],
            'content': ['  This is a legal document with proper content.  ']
        })
        
        # Transform
        transformer = LegalDataTransformer()
        df = transformer.standardize_columns(df)
        df = transformer.clean_text_content(df, ['content'])
        df = transformer.add_data_lineage(df, 'test', 'test_method')
        
        # Validate
        validator = DataQualityValidator()
        is_valid, report = validator.validate_dataframe(df, ['case_id'])
        assert is_valid is True
        
        # Load
        db_path = tmp_path / "integration_test.db"
        loader = DataLoader(str(db_path))
        success, load_report = loader.load_to_database(df, 'test_data')
        
        assert success is True
        assert load_report['records_loaded'] == 1


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
