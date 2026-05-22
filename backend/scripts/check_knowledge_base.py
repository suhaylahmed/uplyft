#!/usr/bin/env python3
"""
Check knowledge base status and statistics
"""

import sys
import os

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from app.services.document_retrieval_service import document_retrieval_service
from app.services.document_ingestion_service import document_ingestion_service


def main():
    print("=" * 60)
    print("KNOWLEDGE BASE STATUS")
    print("=" * 60)
    print()

    # Check for raw documents
    raw_docs = document_ingestion_service.get_all_documents()
    print(f"📁 Documents in knowledge_base/documents/: {len(raw_docs)}")

    if raw_docs:
        categories = {}
        for doc in raw_docs:
            cat = doc["category"]
            categories[cat] = categories.get(cat, 0) + 1

        print("\nBy category:")
        for cat, count in sorted(categories.items()):
            print(f"  - {cat}: {count}")

    # Check for processed documents
    has_processed = document_retrieval_service.has_documents()
    print(f"\n📄 Processed documents: {'Yes' if has_processed else 'No'}")

    if has_processed:
        stats = document_retrieval_service.get_statistics()
        print(f"\nStatistics:")
        print(f"  - Total documents: {stats['total_documents']}")
        print(f"  - Total words: {stats['total_words']:,}")
        print(f"  - Categories: {', '.join(stats['categories'].keys())}")

    print()
    print("=" * 60)

    if not raw_docs:
        print("\n⚠ No documents found!")
        print("\nTo add documents:")
        print("  1. Copy PDFs/articles to knowledge_base/documents/")
        print("     - job_market/      (salary reports, hiring trends)")
        print("     - ai_impact/       (AI automation studies)")
        print("     - career_guides/   (career pivot guides)")
        print("     - certifications/  (certification info)")
        print("     - industry_reports/(industry-specific reports)")
        print("\n  2. Run: python scripts/rebuild_knowledge_base.py")
    elif not has_processed:
        print("\n⚠ Documents found but not processed!")
        print("\nRun: python scripts/rebuild_knowledge_base.py")
    else:
        print("\n✓ Knowledge base is ready!")
        print("  Documents will be used as primary source for market data.")

    print()


if __name__ == "__main__":
    main()
