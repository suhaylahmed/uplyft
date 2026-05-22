#!/usr/bin/env python3
"""
Script to rebuild the knowledge base from documents folder.
Run this after adding new documents.
"""

import sys
import os

# Add backend to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from app.services.document_ingestion_service import DocumentIngestionService


def main():
    print("=" * 60)
    print("KNOWLEDGE BASE REBUILD")
    print("=" * 60)
    print()

    service = DocumentIngestionService()

    # Get current documents
    all_docs = service.get_all_documents()
    print(f"Found {len(all_docs)} documents in knowledge_base/documents/")

    if not all_docs:
        print()
        print("No documents found! Add PDFs/Articles to:")
        print("  - knowledge_base/documents/job_market/")
        print("  - knowledge_base/documents/ai_impact/")
        print("  - knowledge_base/documents/career_guides/")
        print("  - knowledge_base/documents/certifications/")
        print("  - knowledge_base/documents/industry_reports/")
        print()
        print("Then run this script again.")
        return

    print()
    print("Categories found:")
    categories = {}
    for doc in all_docs:
        cat = doc["category"]
        categories[cat] = categories.get(cat, 0) + 1

    for cat, count in sorted(categories.items()):
        print(f"  - {cat}: {count} documents")

    print()
    print("Processing documents...")
    print("-" * 60)

    results = service.process_all_documents()

    print()
    print("=" * 60)
    print("PROCESSING COMPLETE")
    print("=" * 60)
    print(f"Total documents: {results['total']}")
    print(f"Successfully processed: {results['processed']}")
    print(f"Failed: {results['failed']}")
    print()

    if results["processed"] > 0:
        print("Documents ready for search and retrieval!")
        print("The system will now use these documents as the primary source")
        print("for market trends and career information.")

    print()


if __name__ == "__main__":
    main()
