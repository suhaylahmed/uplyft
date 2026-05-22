"""
Document retrieval service - searches and retrieves relevant information from knowledge base
"""

import json
import re
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime
from difflib import SequenceMatcher


class DocumentRetrievalService:
    """Service to retrieve relevant information from the knowledge base"""

    def __init__(self, base_path: str = None):
        if base_path is None:
            current_file = Path(__file__).resolve()
            backend_dir = current_file.parent.parent.parent
            base_path = str(backend_dir / "knowledge_base")

        self.base_path = Path(base_path)
        self.processed_path = self.base_path / "processed"
        self.ingestion_service = None  # Will be set externally if needed

    def search_documents(
        self, query: str, category: str = None, top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant documents based on query.
        Uses simple keyword matching (can be enhanced with embeddings).

        Args:
            query: Search query
            category: Optional category filter (job_market, ai_impact, etc.)
            top_k: Number of top results to return

        Returns:
            List of relevant document sections with scores
        """
        # Get all processed documents
        documents = self._get_all_documents()

        if not documents:
            return []

        # Filter by category if specified
        if category:
            documents = [d for d in documents if d.get("category") == category]

        # Score and rank documents
        scored_results = []

        for doc in documents:
            score, excerpts = self._score_document(doc, query)
            if score > 0:
                scored_results.append(
                    {
                        "document_id": doc.get("id"),
                        "filename": doc.get("filename"),
                        "category": doc.get("category"),
                        "score": score,
                        "excerpts": excerpts[:3],  # Top 3 excerpts
                        "word_count": doc.get("word_count", 0),
                    }
                )

        # Sort by score and return top_k
        scored_results.sort(key=lambda x: x["score"], reverse=True)
        return scored_results[:top_k]

    def _get_all_documents(self) -> List[Dict[str, Any]]:
        """Load all processed documents"""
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

    def _score_document(
        self, doc: Dict[str, Any], query: str
    ) -> Tuple[float, List[str]]:
        """Score document relevance to query and extract relevant excerpts"""
        text = doc.get("text", "")

        if not text:
            return 0.0, []

        # Normalize query
        query_lower = query.lower()
        query_terms = set(query_lower.split())

        # Split text into chunks/paragraphs
        chunks = self._split_into_chunks(text)

        # Score each chunk
        chunk_scores = []
        for chunk in chunks:
            score = self._calculate_chunk_score(chunk, query_terms, query_lower)
            if score > 0:
                chunk_scores.append((score, chunk))

        # Sort chunks by score
        chunk_scores.sort(key=lambda x: x[0], reverse=True)

        # Calculate overall document score
        if chunk_scores:
            avg_score = sum(score for score, _ in chunk_scores[:5]) / min(
                5, len(chunk_scores)
            )
            max_score = chunk_scores[0][0] if chunk_scores else 0
            # Combine average and max for overall score
            overall_score = (avg_score * 0.6) + (max_score * 0.4)

            # Get top excerpts
            excerpts = [chunk for _, chunk in chunk_scores[:5]]

            return overall_score, excerpts

        return 0.0, []

    def _split_into_chunks(self, text: str, chunk_size: int = 500) -> List[str]:
        """Split text into manageable chunks, preserving newlines for markdown structure"""
        # Split by paragraphs first
        paragraphs = [p.strip() for p in text.split("\n") if p.strip()]

        chunks = []
        current_chunk = ""

        for para in paragraphs:
            if len(current_chunk) + len(para) < chunk_size:
                current_chunk += "\n\n" + para if current_chunk else para
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = para

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    def _calculate_chunk_score(
        self, chunk: str, query_terms: set, query_lower: str
    ) -> float:
        """Calculate relevance score for a text chunk"""
        chunk_lower = chunk.lower()
        chunk_terms = set(chunk_lower.split())

        score = 0.0

        # Exact phrase match (high weight)
        if query_lower in chunk_lower:
            score += 10.0

        # Term overlap
        matching_terms = query_terms.intersection(chunk_terms)
        if query_terms:
            term_coverage = len(matching_terms) / len(query_terms)
            score += term_coverage * 5.0

        # Keyword density
        for term in query_terms:
            count = chunk_lower.count(term)
            score += count * 0.5

        # Title/heading bonus (if chunk looks like a heading)
        if chunk.isupper() or chunk.endswith(":") or len(chunk) < 100:
            score *= 1.2

        return score

    def get_market_data_for_role(self, job_role: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve market data for a specific job role from documents.
        Returns structured data if found, None otherwise.
        """
        # Normalize role name
        role_normalized = job_role.lower().replace(" ", "_")

        # Search in job_market category
        search_terms = [
            job_role,
            job_role.lower(),
            job_role.replace("Engineer", "").strip(),
            job_role.replace("Developer", "").strip(),
        ]

        all_results = []
        for term in search_terms:
            results = self.search_documents(term, category="job_market", top_k=3)
            all_results.extend(results)

        # Also search in ai_impact
        ai_results = self.search_documents(job_role, category="ai_impact", top_k=3)

        if not all_results and not ai_results:
            return None

        # Combine and extract relevant information
        combined_text = ""
        sources = []

        for result in all_results[:5]:
            for excerpt in result.get("excerpts", []):
                combined_text += excerpt + "\n\n"
            sources.append(
                {"filename": result.get("filename"), "category": result.get("category")}
            )

        for result in ai_results[:3]:
            for excerpt in result.get("excerpts", []):
                combined_text += excerpt + "\n\n"
            sources.append(
                {"filename": result.get("filename"), "category": result.get("category")}
            )

        if not combined_text.strip():
            return None

        # Structure the extracted information
        return {
            "found": True,
            "role": job_role,
            "source_documents": sources,
            "raw_text": combined_text[:10000],  # Limit text length
            "has_market_data": len(all_results) > 0,
            "has_ai_impact_data": len(ai_results) > 0,
        }

    def get_career_pivot_info(
        self, from_role: str, to_role: str = None
    ) -> Optional[Dict[str, Any]]:
        """Get career pivot information from documents"""

        # Search for pivot-related content
        search_query = f"career pivot from {from_role}"
        if to_role:
            search_query += f" to {to_role}"

        results = self.search_documents(search_query, category="career_guides", top_k=5)

        if not results:
            # Try broader search
            results = self.search_documents(
                f"{from_role} career change", category="career_guides", top_k=3
            )

        if not results:
            return None

        combined_text = ""
        sources = []

        for result in results:
            for excerpt in result.get("excerpts", []):
                combined_text += excerpt + "\n\n"
            sources.append(
                {"filename": result.get("filename"), "category": result.get("category")}
            )

        return {
            "found": True,
            "from_role": from_role,
            "to_role": to_role,
            "source_documents": sources,
            "raw_text": combined_text[:8000],
        }

    def get_certification_info(self, role: str) -> Optional[Dict[str, Any]]:
        """Get certification recommendations for a role"""

        search_query = f"{role} certification"
        results = self.search_documents(
            search_query, category="certifications", top_k=5
        )

        if not results:
            # Try general search
            results = self.search_documents(role, category="certifications", top_k=3)

        if not results:
            return None

        combined_text = ""
        sources = []

        for result in results:
            for excerpt in result.get("excerpts", []):
                combined_text += excerpt + "\n\n"
            sources.append(
                {"filename": result.get("filename"), "category": result.get("category")}
            )

        return {
            "found": True,
            "role": role,
            "source_documents": sources,
            "raw_text": combined_text[:6000],
        }

    def has_documents(self) -> bool:
        """Check if any documents exist in the knowledge base"""
        if not self.processed_path.exists():
            return False

        json_files = list(self.processed_path.glob("*.json"))
        return len(json_files) > 0

    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about the knowledge base"""
        documents = self._get_all_documents()

        categories = {}
        total_words = 0

        for doc in documents:
            cat = doc.get("category", "unknown")
            categories[cat] = categories.get(cat, 0) + 1
            total_words += doc.get("word_count", 0)

        return {
            "total_documents": len(documents),
            "categories": categories,
            "total_words": total_words,
            "last_updated": datetime.now().isoformat(),
        }


# Singleton instance
document_retrieval_service = DocumentRetrievalService()
