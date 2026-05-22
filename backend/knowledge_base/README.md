# Knowledge Base

This folder contains reference documents, articles, and reports that the system uses to answer user queries.

## Folder Structure

```
knowledge_base/
├── documents/              # Drop your PDFs and articles here
│   ├── job_market/        # Job market trends, hiring reports
│   ├── ai_impact/         # AI automation impact studies
│   ├── career_guides/     # Career pivot guides, skill development
│   ├── certifications/    # Certification programs and their ROI
│   └── industry_reports/  # Industry-specific reports
├── processed/             # Processed and indexed documents (auto-generated)
└── vector_store/          # Vector embeddings for semantic search (auto-generated)
```

## How to Add Documents

1. **Drop files into the appropriate subfolder** under `documents/`
   - Supported formats: PDF, TXT, MD, DOCX
   - Use descriptive filenames (e.g., `software-engineer-market-2026.pdf`)

2. **The system will automatically:**
   - Extract text from documents
   - Create searchable embeddings
   - Index by topic and relevance

3. **Documents are prioritized over web search:**
   - System checks local docs first
   - Falls back to web search only if info not found locally

## Document Categories

### job_market/
- Salary surveys and reports
- Hiring trend analyses
- Job market outlook reports
- Employment statistics

### ai_impact/
- AI automation studies
- Future of work reports
- Skills obsolescence research
- AI adoption timelines

### career_guides/
- Career transition guides
- Skill development roadmaps
- Industry pivot strategies
- Professional development resources

### certifications/
- Certification program details
- ROI analyses
- Industry recognition studies
- Skills gap reports

### industry_reports/
- Sector-specific analyses
- Technology trend reports
- Economic impact studies
- Regulatory changes

## Tips for Best Results

1. **Use recent documents** (preferably within 1-2 years)
2. **Include source URLs** in document metadata or filename
3. **Keep file sizes reasonable** (< 50MB per file)
4. **Use descriptive filenames** for better organization
5. **Update regularly** to keep information current

## Automatic Processing

When you add documents, run:
```bash
python scripts/rebuild_knowledge_base.py
```

This will re-index all documents and update the vector store.

## Privacy Note

Documents stored here are processed locally and not sent to external services except for:
- Creating embeddings (can use local models)
- Web search fallback (only when local info insufficient)
