from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from database.supabase_client import supabase
from models.schemas import Internship

router = APIRouter()

@router.get("/internships", response_model=List[Internship])
async def get_public_internships(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    location: Optional[str] = None,
    search: Optional[str] = None
):
    """
    Get all active internships (public endpoint)
    """
    try:
        query = supabase.table("internships").select("""
            *,
            companies!inner(name)
        """).eq("is_active", True)
        
        # Add filters
        if location:
            query = query.ilike("location", f"%{location}%")
        
        if search:
            query = query.or_(
                f"title.ilike.%{search}%,"
                f"description.ilike.%{search}%,"
                f"companies.name.ilike.%{search}%"
            )
        
        # Add pagination
        query = query.range(offset, offset + limit - 1).order("created_at", desc=True)
        
        response = query.execute()
        
        # Transform data to include company name
        internships = []
        for item in response.data:
            internship_data = item.copy()
            if 'companies' in item and item['companies']:
                internship_data['company_name'] = item['companies']['name']
            del internship_data['companies']
            internships.append(internship_data)
        
        return internships
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching internships: {str(e)}")

@router.get("/internships/{internship_id}", response_model=Internship)
async def get_internship_details(internship_id: str):
    """
    Get detailed information about a specific internship (public endpoint)
    """
    try:
        response = supabase.table("internships").select("""
            *,
            companies!inner(name, description, website, industry, logo_url)
        """).eq("id", internship_id).eq("is_active", True).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Internship not found")
        
        internship = response.data[0]
        
        # Transform data to include company info
        internship_data = internship.copy()
        if 'companies' in internship and internship['companies']:
            internship_data['company_name'] = internship['companies']['name']
            internship_data['company_info'] = internship['companies']
        del internship_data['companies']
        
        return internship_data
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching internship: {str(e)}")