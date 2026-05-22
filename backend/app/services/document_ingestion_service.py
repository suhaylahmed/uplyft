"""
Document ingestion service - processes PDFs and articles for the knowledge base
"""

import os
import json
import hashlib
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime


class DocumentIngestionService:
    """Service to ingest and process documents into the knowledge base"""

    def __init__(self, base_path: str = None):
        if base_path is None:
            # Get the backend directory
            current_file = Path(__file__).resolve()
            backend_dir = current_file.parent.parent.parent
            base_path = str(backend_dir / "knowledge_base")

        self.base_path = Path(base_path)
        self.documents_path = self.base_path / "documents"
        self.processed_path = self.base_path / "processed"
        self.metadata_file = self.processed_path / "document_metadata.json"

        # Ensure directories exist
        self.processed_path.mkdir(parents=True, exist_ok=True)

    def get_all_documents(self) -> List[Dict[str, Any]]:
        """Get list of all documents in the knowledge base"""
        documents = []

        if not self.documents_path.exists():
            return documents

        for category_dir in self.documents_path.iterdir():
            if category_dir.is_dir():
                category = category_dir.name
                for file_path in category_dir.iterdir():
                    if file_path.is_file() and self._is_supported_format(
                        file_path.suffix
                    ):
                        documents.append(
                            {
                                "path": str(file_path),
                                "category": category,
                                "filename": file_path.name,
                                "extension": file_path.suffix.lower(),
                                "size": file_path.stat().st_size,
                                "modified": datetime.fromtimestamp(
                                    file_path.stat().st_mtime
                                ).isoformat(),
                            }
                        )

        return documents

    def _is_supported_format(self, extension: str) -> bool:
        """Check if file format is supported"""
        supported = {".pdf", ".txt", ".md", ".docx", ".doc"}
        return extension.lower() in supported

    def process_document(self, file_path: str) -> Dict[str, Any]:
        """Process a single document and extract text"""
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")

        # Extract text based on file type
        if path.suffix.lower() == ".pdf":
            text = self._extract_pdf_text(path)
        elif path.suffix.lower() in [".txt", ".md"]:
            text = self._extract_text_file(path)
        elif path.suffix.lower() in [".docx", ".doc"]:
            text = self._extract_docx_text(path)
        else:
            raise ValueError(f"Unsupported file format: {path.suffix}")

        # Generate document ID
        doc_id = self._generate_doc_id(path)

        # Create processed document record
        processed_doc = {
            "id": doc_id,
            "original_path": str(path),
            "filename": path.name,
            "category": path.parent.name,
            "text": text,
            "word_count": len(text.split()),
            "processed_at": datetime.now().isoformat(),
            "file_hash": self._calculate_file_hash(path),
        }

        # Save processed document
        self._save_processed_document(processed_doc)

        return processed_doc

    def _extract_pdf_text(self, path: Path) -> str:
        """Extract text from PDF file"""
        try:
            import PyPDF2

            text = ""
            with open(path, "rb") as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
            return text.strip()
        except ImportError:
            print("PyPDF2 not installed. Install with: pip install PyPDF2")
            return ""
        except Exception as e:
            print(f"Error extracting PDF {path}: {e}")
            return ""

    def _extract_text_file(self, path: Path) -> str:
        """Extract text from text or markdown file"""
        try:
            with open(path, "r", encoding="utf-8") as file:
                return file.read()
        except Exception as e:
            print(f"Error reading text file {path}: {e}")
            return ""

    def _extract_docx_text(self, path: Path) -> str:
        """Extract text from DOCX file"""
        try:
            import docx

            doc = docx.Document(path)
            text = ""
            for para in doc.paragraphs:
                text += para.text + "\n"
            return text.strip()
        except ImportError:
            print("python-docx not installed. Install with: pip install python-docx")
            return ""
        except Exception as e:
            print(f"Error extracting DOCX {path}: {e}")
            return ""

    def _generate_doc_id(self, path: Path) -> str:
        """Generate unique document ID"""
        content = f"{path.name}_{path.stat().st_mtime}"
        return hashlib.md5(content.encode()).hexdigest()[:12]

    def _calculate_file_hash(self, path: Path) -> str:
        """Calculate MD5 hash of file"""
        hash_md5 = hashlib.md5()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    def _save_processed_document(self, doc: Dict[str, Any]):
        """Save processed document to disk"""
        output_path = self.processed_path / f"{doc['id']}.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2, ensure_ascii=False)

    def process_all_documents(self) -> Dict[str, Any]:
        """Process all documents in the knowledge base"""
        documents = self.get_all_documents()
        results = {
            "total": len(documents),
            "processed": 0,
            "failed": 0,
            "documents": [],
        }

        for doc_info in documents:
            try:
                processed = self.process_document(doc_info["path"])
                results["processed"] += 1
                results["documents"].append(
                    {
                        "id": processed["id"],
                        "filename": processed["filename"],
                        "category": processed["category"],
                        "word_count": processed["word_count"],
                    }
                )
                print(f"✓ Processed: {doc_info['filename']}")
            except Exception as e:
                results["failed"] += 1
                print(f"✗ Failed: {doc_info['filename']} - {e}")

        # Save summary
        self._save_metadata(results)

        return results

    def _save_metadata(self, results: Dict[str, Any]):
        """Save processing metadata"""
        metadata = {
            "last_updated": datetime.now().isoformat(),
            "total_documents": results["total"],
            "processed": results["processed"],
            "failed": results["failed"],
            "documents": results["documents"],
        }

        with open(self.metadata_file, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

    def get_document_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a processed document by ID"""
        doc_path = self.processed_path / f"{doc_id}.json"
        if doc_path.exists():
            with open(doc_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def get_all_processed_documents(self) -> List[Dict[str, Any]]:
        """Get all processed documents"""
        documents = []

        if not self.processed_path.exists():
            return documents

        for file_path in self.processed_path.glob("*.json"):
            if file_path.name != "document_metadata.json":
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        doc = json.load(f)
                        documents.append(doc)
                except Exception as e:
                    print(f"Error loading document {file_path}: {e}")

        return documents


# Singleton instance
document_ingestion_service = DocumentIngestionService()
