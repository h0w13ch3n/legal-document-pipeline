# Legal Document Data Pipeline

A production-ready data engineering solution for processing unstructured legal documents, case metadata, and email communications. Built to demonstrate enterprise-level data pipeline development with emphasis on data quality, lineage tracking, and scalability.

## 🎯 Project Overview

This pipeline addresses the challenge of transforming disparate, unstructured legal data sources into a unified, analysis-ready format. Designed with legal/compliance applications in mind where data integrity and audit trails are critical.

### Key Features

- **Multi-source data ingestion**: CSV, JSON, plain text documents
- **Unstructured text processing**: Email parsing, legal document feature extraction
- **Data quality validation**: Comprehensive validation with detailed reporting
- **Data lineage tracking**: Full audit trail for compliance
- **RESTful API**: Easy data access for downstream applications
- **Classification-ready**: Extract features for ML/NLP tasks

## 🏗️ Architecture

```
┌─────────────────┐
│  Data Sources   │
│  (CSV/JSON/TXT) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Extraction    │
│   Layer         │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Transformation  │
│ & Validation    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   SQLite DB     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   FastAPI       │
│   Service       │
└─────────────────┘
```

## 📋 Prerequisites

- Python 3.11+
- pip or conda for package management
- (Optional) Docker for containerized deployment

## 🚀 Quick Start

### 1. Clone and Setup

```bash
# Clone repository
git clone <your-repo-url>
cd legal-document-pipeline

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Generate Sample Data

```bash
python generate_sample_data.py
```

This creates realistic sample legal documents in the `data/` directory:
- `case_documents.csv` - 50 case records
- `email_communications.json` - 75 email records
- `legal_brief_sample.txt` - Sample legal brief

### 3. Run the Pipeline

```bash
python pipeline.py
```

Expected output:
```
======================================================================
LEGAL DOCUMENT DATA PIPELINE - STARTING
======================================================================
Processing Case Documents
   ✓ Extracted 50 records from CSV
   ✓ Validation passed
   ✓ Loaded 50 records to database

Processing Email Communications
   ✓ Extracted 75 email records
   ✓ Validation passed with warnings
   ✓ Loaded 75 records to database
   
...
======================================================================
PIPELINE EXECUTION COMPLETE
Sources Processed: 3
Total Records: 150+
Success Rate: 100.0%
Duration: 2.34 seconds
======================================================================
```

### 4. Start the API

```bash
python api.py
```

API will be available at:
- Documentation: http://localhost:8000/docs
- Alternative docs: http://localhost:8000/redoc
- Health check: http://localhost:8000/

### 5. Run Tests

```bash
pytest test_pipeline.py -v
```

## 🐳 Docker Deployment

```bash
# Build and run
docker-compose up --build

# Or manually
docker build -t legal-pipeline .
docker run -p 8000:8000 legal-pipeline
```

## 📊 API Examples

### Get All Cases
```bash
curl http://localhost:8000/cases?limit=10
```

### Search Documents
```bash
curl "http://localhost:8000/documents/search?query=plaintiff&limit=5"
```

### Get Case Details
```bash
curl http://localhost:8000/cases/CASE-2024-0001
```

### Data Quality Report
```bash
curl http://localhost:8000/data-quality/report
```

### Execute Custom Query
```bash
curl -X POST http://localhost:8000/query/execute \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT case_type, COUNT(*) as count FROM case_documents GROUP BY case_type"}'
```

## 🧪 Testing Strategy

The test suite covers:
- **Unit tests**: Individual component validation
- **Integration tests**: End-to-end pipeline execution
- **Data quality tests**: Validation logic
- **Transformation tests**: Text cleaning and feature extraction

```bash
# Run all tests
pytest test_pipeline.py -v

# Run specific test class
pytest test_pipeline.py::TestDataQualityValidator -v

# Run with coverage
pytest test_pipeline.py --cov=pipeline --cov-report=html
```

## 🎨 Design Decisions & Trade-offs

### Why SQLite?
**Decision**: Use SQLite for demo/prototype
**Rationale**: 
- Zero configuration
- Perfect for demonstrating pipeline logic
- Easy to inspect/debug
- Production would use PostgreSQL/Azure SQL

**Trade-off**: Limited concurrency, but acceptable for prototype scale

### Why Simple Text Features?
**Decision**: Extract basic features (word count, legal terms) vs. complex NLP
**Rationale**:
- Validate approach before adding complexity
- Interpretable features for stakeholders
- Can layer on word embeddings/transformers later

**Trade-off**: Less sophisticated, but faster to implement and explain

### Why Extensive Logging?
**Decision**: Verbose logging at every pipeline stage
**Rationale**:
- Critical for legal applications (audit trail)
- Debugging unstructured data issues
- Quality monitoring in production

**Trade-off**: Performance overhead, but worth it for data integrity

### Data Validation Philosophy
**Approach**: "Fail fast" - validate early, log issues, continue with warnings
**Rationale**:
- Legal data quality is paramount
- Better to catch issues immediately
- Provides actionable feedback

## 🔮 Future Enhancements

### Short-term (Next Sprint)
- [ ] Add document similarity scoring (cosine similarity on TF-IDF)
- [ ] Implement full-text search (SQLite FTS5)
- [ ] Add batch processing for large file sets
- [ ] Create data quality dashboard

### Medium-term
- [ ] Integrate with Azure Blob Storage for document storage
- [ ] Add support for PDF extraction (PyPDF2)
- [ ] Implement graph database connections (Neo4j) for case relationships
- [ ] Add ML model serving endpoint (case classification)

### Long-term
- [ ] Real-time streaming with Kafka/Azure Event Hubs
- [ ] Advanced NLP: Named Entity Recognition for legal entities
- [ ] Vector embeddings for semantic search
- [ ] Multi-tenant support with Row-Level Security

## 🐛 Known Limitations

1. **Case Reference Extraction**: Uses regex patterns - may miss non-standard formats
   - *Mitigation*: Expand pattern library based on actual data
   
2. **Deduplication**: Only handles exact matches
   - *Future*: Implement fuzzy matching (Levenshtein, MinHash)
   
3. **Scalability**: Single-process execution
   - *Future*: Add Airflow/Spark for distributed processing
   
4. **Email Parsing**: Assumes JSON format
   - *Future*: Add Microsoft Graph API integration for real Outlook data

## 📁 Project Structure

```
legal-document-pipeline/
├── pipeline.py                 # Main ETL pipeline
├── api.py                      # FastAPI service
├── generate_sample_data.py     # Sample data generator
├── test_pipeline.py            # Unit tests
├── requirements.txt            # Dependencies
├── Dockerfile                  # Container definition
├── docker-compose.yml          # Multi-container setup
├── README.md                   # This file
├── data/                       # Data directory (generated)
│   ├── case_documents.csv
│   ├── email_communications.json
│   └── legal_brief_sample.txt
└── legal_pipeline.db           # SQLite database (generated)
```

## 🤝 Contributing

This is a portfolio/demonstration project, but suggestions are welcome:

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Submit a pull request

## 📝 Code Quality Standards

- **Type hints**: Used throughout for clarity
- **Docstrings**: Google-style for all public functions
- **Logging**: Structured logging at INFO level
- **Error handling**: Graceful degradation with detailed error messages
- **Testing**: Aim for 80%+ coverage on core logic

## 📄 License

MIT License - feel free to use this as a reference or starting point.

## 📧 Contact

[Your Name]  
[Your Email]  
[LinkedIn Profile]

---

**Built with**: Python 3.11, FastAPI, pandas, SQLite  
**Last Updated**: October 2024