from supabase import create_client, Client
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Supabase client
supabase_url: str = os.getenv("SUPABASE_URL", "")
supabase_service_key: str = os.getenv("SUPABASE_SERVICE_KEY", "")

if not supabase_url or not supabase_service_key:
    raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_KEY must be set in environment variables")

supabase: Client = create_client(supabase_url, supabase_service_key)

# Helper function to get signed URL for private files
def get_signed_url(bucket: str, file_path: str, expires_in: int = 3600) -> Optional[str]:
    """Generate signed URL for private file access"""
    try:
        response = supabase.storage.from_(bucket).create_signed_url(file_path, expires_in)
        return response.get('signedURL')
    except Exception as e:
        print(f"Error generating signed URL: {e}")
        return None