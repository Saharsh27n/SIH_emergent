import fitz  # PyMuPDF
import numpy as np
from typing import List
import os

# Initialize the model globally to avoid reloading
try:
    from sentence_transformers import SentenceTransformer
    model = None  # Will be initialized on first use
except ImportError as e:
    print(f"Warning: SentenceTransformer import failed: {e}")
    model = None

def _get_model():
    """Lazy initialization of the SentenceTransformer model"""
    global model
    if model is None:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
    return model

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF bytes"""
    try:
        doc = fitz.open("pdf", file_bytes)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text.strip()
    except Exception as e:
        raise Exception(f"Error extracting text from PDF: {str(e)}")

def generate_embedding(text: str) -> List[float]:
    """Generate embedding for given text using SentenceTransformer"""
    if not text or not text.strip():
        raise ValueError("Text cannot be empty")
    
    try:
        model = _get_model()
        embedding = model.encode([text])[0].tolist()
        return embedding
    except Exception as e:
        raise Exception(f"Error generating embedding: {str(e)}")

def calculate_cosine_similarity(embedding1: List[float], embedding2: List[float]) -> float:
    """Calculate cosine similarity between two embeddings"""
    try:
        # Convert to numpy arrays
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        # Calculate cosine similarity
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        return float(similarity)
    except Exception as e:
        raise Exception(f"Error calculating cosine similarity: {str(e)}")

def calculate_acceptance_probability(matching_score: float, hire_rate: float, base_weight: float = 0.4) -> float:
    """
    Calculate acceptance probability based on matching score and company's historical hire rate
    
    Args:
        matching_score: Cosine similarity score (0-1)
        hire_rate: Company's historical hire rate (0-1)
        base_weight: Weight for base probability (default 0.4)
    
    Returns:
        Acceptance probability (0-1)
    """
    try:
        # Normalize matching score to 0-1 range (cosine similarity can be -1 to 1)
        normalized_score = (matching_score + 1) / 2
        
        # Blend matching score with company hire rate
        acceptance_prob = (normalized_score * (1 - base_weight)) + (hire_rate * base_weight)
        
        # Ensure result is between 0 and 1
        return max(0.0, min(1.0, acceptance_prob))
    except Exception as e:
        raise Exception(f"Error calculating acceptance probability: {str(e)}")

def validate_embedding_dimension(embedding: List[float], expected_dim: int = 384) -> bool:
    """Validate that embedding has the expected dimension"""
    return len(embedding) == expected_dim

# Utility function to prepare text for embedding
def prepare_text_for_embedding(text: str) -> str:
    """Clean and prepare text for embedding generation"""
    if not text:
        return ""
    
    # Basic text cleaning
    text = text.strip()
    # Remove excessive whitespace
    text = " ".join(text.split())
    
    return text