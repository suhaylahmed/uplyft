#!/usr/bin/env python3
"""
Script to ingest documents into the Global Knowledge Base.
Usage: python scripts/ingest_kb.py [directory_path]
Default directory: backend/knowledge_base
"""

import sys
import os
import asyncio
from pathlib import Path

# Add backend directory to path
current_dir = Path(__file__).resolve().parent
backend_dir = current_dir.parent
sys.path.append(str(backend_dir))

from app.services.rag.rag_engine import RAGEngine
from app.services.rag.rag_config import RAGConfig

async def main():
    # Parse arguments
    kb_dir = "knowledge_base"
    if len(sys.argv) > 1:
        kb_dir = sys.argv[1]
    
    target_dir = backend_dir / kb_dir
    
    if not target_dir.exists():
        print(f"Error: Directory '{target_dir}' does not exist.")
        print(f"Please create it and add documents, or provide a valid path.")
        return

    print(f"Initializing RAG Engine for Global Knowledge Base...")
    
    # Initialize RAGEngine (no user_id needed for global ingestion)
    try:
        rag = RAGEngine()
    except Exception as e:
        print(f"Failed to initialize RAG Engine: {e}")
        return

    print(f"Scanning '{target_dir}' for documents...")
    
    files_processed = 0
    chunks_added = 0
    
    for file_path in target_dir.glob("**/*"):
        if file_path.is_file() and file_path.suffix.lower() in ['.txt', '.md', '.pdf', '.docx']:
            print(f"Processing: {file_path.name}...")
            
            try:
                # Read file content
                with open(file_path, "rb") as f:
                    content = f.read()
                
                # Ingest into GLOBAL index (is_global=True)
                result = rag.ingest_document(
                    file_content=content,
                    filename=file_path.name,
                    category="knowledge_base",
                    is_global=True
                )
                
                print(f"  -> Ingested {result['chunk_count']} chunks as {result['document_id']}")
                files_processed += 1
                chunks_added += result['chunk_count']
                
            except Exception as e:
                print(f"  -> Failed: {e}")
    
    print("\n" + "="*50)
    print(f"Ingestion Complete!")
    print(f"Files Processed: {files_processed}")
    print(f"Total Chunks Added: {chunks_added}")
    print("="*50)
    
    # Print updated stats
    try:
        stats = rag.get_stats()
        print("\nFinal Vector Store Stats:")
        print(f"Global Vectors: {stats['global_vector_count']}")
        print(f"User Vectors: {stats['user_vector_count']}")
    except:
        pass

if __name__ == "__main__":
    asyncio.run(main())
