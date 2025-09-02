from fastapi import APIRouter, HTTPException, Request
from database.supabase_client import supabase
from models.schemas import UserRole, ProfileCreate, StudentCreate, CompanyCreate
import json

router = APIRouter()

@router.post("/provision")
async def provision_user(request: Request):
    """
    Webhook endpoint to create user profiles when they sign up via Clerk
    This should be called from Clerk webhook after user creation
    """
    try:
        # Parse webhook payload
        body = await request.body()
        payload = json.loads(body)
        
        # Extract user data from Clerk webhook
        event_type = payload.get("type")
        if event_type != "user.created":
            return {"message": "Event type not handled"}
        
        user_data = payload.get("data", {})
        user_id = user_data.get("id")
        email = user_data.get("email_addresses", [{}])[0].get("email_address")
        
        # Get role from user metadata or default to student
        # In production, you might set this during signup or have a separate endpoint
        role = user_data.get("public_metadata", {}).get("role", "student")
        
        if not user_id or not email:
            raise HTTPException(status_code=400, detail="Missing required user data")
        
        # Create profile
        profile_data = {
            "user_id": user_id,
            "email": email,
            "role": role
        }
        
        profile_response = supabase.table("profiles").insert(profile_data).execute()
        
        if profile_response.data:
            # Create role-specific record
            if role == UserRole.STUDENT:
                student_data = {
                    "user_id": user_id,
                    "name": user_data.get("first_name", "") + " " + user_data.get("last_name", "")
                }
                supabase.table("students").insert(student_data).execute()
                
            elif role == UserRole.COMPANY:
                company_data = {
                    "user_id": user_id,
                    "name": user_data.get("first_name", "") + " " + user_data.get("last_name", "")
                }
                supabase.table("companies").insert(company_data).execute()
                
                # Initialize hiring stats
                stats_data = {
                    "company_id": profile_response.data[0]["id"],
                    "total_applications": 0,
                    "total_hired": 0,
                    "hire_rate": 0.0
                }
                supabase.table("company_hiring_stats").insert(stats_data).execute()
        
        return {"message": "User provisioned successfully", "user_id": user_id, "role": role}
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error provisioning user: {str(e)}")

@router.post("/profiles/create")
async def create_profile_manually(profile_data: ProfileCreate):
    """
    Manual endpoint to create user profile (for testing or manual provisioning)
    """
    try:
        # Check if profile already exists
        existing = supabase.table("profiles").select("*").eq("user_id", profile_data.user_id).execute()
        
        if existing.data:
            raise HTTPException(status_code=400, detail="Profile already exists")
        
        # Create profile
        profile_response = supabase.table("profiles").insert(profile_data.dict()).execute()
        
        if profile_response.data:
            profile_id = profile_response.data[0]["id"]
            
            # Create role-specific record
            if profile_data.role == UserRole.STUDENT:
                student_data = {"user_id": profile_data.user_id, "name": "New Student"}
                supabase.table("students").insert(student_data).execute()
                
            elif profile_data.role == UserRole.COMPANY:
                company_data = {"user_id": profile_data.user_id, "name": "New Company"}
                supabase.table("companies").insert(company_data).execute()
                
                # Initialize hiring stats
                stats_data = {
                    "company_id": profile_id,
                    "total_applications": 0,
                    "total_hired": 0,
                    "hire_rate": 0.0
                }
                supabase.table("company_hiring_stats").insert(stats_data).execute()
        
        return {"message": "Profile created successfully", "profile": profile_response.data[0]}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating profile: {str(e)}")