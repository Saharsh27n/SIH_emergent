from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query
from typing import List, Optional
from database.supabase_client import supabase, get_signed_url
from middleware.auth_middleware import get_current_user
from models.schemas import (
    Internship, InternshipCreate, InternshipUpdate, 
    Application, ApplicationStatusUpdate, Company
)
from utils.embeddings import generate_embedding, prepare_text_for_embedding
import uuid

router = APIRouter()

@router.post("/internships", response_model=Internship)
async def create_internship(
    internship: InternshipCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a new internship posting"""
    try:
        # Get company record
        company_response = supabase.table("companies").select("id, name").eq("user_id", current_user["user_id"]).execute()
        
        if not company_response.data:
            raise HTTPException(status_code=404, detail="Company profile not found")
        
        company_id = company_response.data[0]["id"]
        company_name = company_response.data[0]["name"]
        
        # Create internship
        internship_data = internship.dict()
        internship_data["company_id"] = company_id
        
        response = supabase.table("internships").insert(internship_data).execute()
        
        if response.data:
            internship_id = response.data[0]["id"]
            
            # Generate and store JD embedding
            try:
                # Combine title, description, and requirements for embedding
                jd_text = f"{internship.title}\n\n{internship.description}\n\nRequirements:\n" + "\n".join(internship.requirements)
                prepared_text = prepare_text_for_embedding(jd_text)
                embedding = generate_embedding(prepared_text)
                
                embedding_data = {
                    "internship_id": internship_id,
                    "company_id": company_id,
                    "text_content": prepared_text[:5000],  # Store first 5000 chars
                    "embedding": embedding
                }
                
                supabase.table("jd_embeddings").insert(embedding_data).execute()
                
            except Exception as e:
                print(f"Error generating JD embedding: {e}")
                # Don't fail the internship creation if embedding fails
            
            # Add company name to response
            internship_result = response.data[0]
            internship_result["company_name"] = company_name
            
            return internship_result
        else:
            raise HTTPException(status_code=500, detail="Failed to create internship")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating internship: {str(e)}")

@router.put("/internships/{internship_id}", response_model=Internship)
async def update_internship(
    internship_id: str,
    internship_update: InternshipUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update an existing internship"""
    try:
        # Get company record
        company_response = supabase.table("companies").select("id, name").eq("user_id", current_user["user_id"]).execute()
        
        if not company_response.data:
            raise HTTPException(status_code=404, detail="Company profile not found")
        
        company_id = company_response.data[0]["id"]
        company_name = company_response.data[0]["name"]
        
        # Verify ownership
        internship_response = supabase.table("internships").select("*").eq("id", internship_id).eq("company_id", company_id).execute()
        
        if not internship_response.data:
            raise HTTPException(status_code=404, detail="Internship not found or not owned by your company")
        
        # Update internship
        update_data = {k: v for k, v in internship_update.dict().items() if v is not None}
        if not update_data:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        response = supabase.table("internships").update(update_data).eq("id", internship_id).execute()
        
        if response.data:
            # If description or requirements changed, update embedding
            if "description" in update_data or "requirements" in update_data or "title" in update_data:
                try:
                    current_internship = response.data[0]
                    jd_text = f"{current_internship['title']}\n\n{current_internship['description']}\n\nRequirements:\n" + "\n".join(current_internship['requirements'])
                    prepared_text = prepare_text_for_embedding(jd_text)
                    embedding = generate_embedding(prepared_text)
                    
                    embedding_update = {
                        "text_content": prepared_text[:5000],
                        "embedding": embedding
                    }
                    
                    supabase.table("jd_embeddings").update(embedding_update).eq("internship_id", internship_id).execute()
                    
                except Exception as e:
                    print(f"Error updating JD embedding: {e}")
            
            result = response.data[0]
            result["company_name"] = company_name
            return result
        else:
            raise HTTPException(status_code=500, detail="Failed to update internship")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating internship: {str(e)}")

@router.get("/me/applications", response_model=List[Application])
async def get_company_applications(
    posting_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    """Get applications for company's internships"""
    try:
        # Get company record
        company_response = supabase.table("companies").select("id").eq("user_id", current_user["user_id"]).execute()
        
        if not company_response.data:
            raise HTTPException(status_code=404, detail="Company profile not found")
        
        company_id = company_response.data[0]["id"]
        
        # Build query for applications
        query = supabase.table("applications").select("""
            *,
            internships!inner(title, company_id),
            students!inner(name, resume_url)
        """).eq("internships.company_id", company_id)
        
        # Add filters
        if posting_id:
            query = query.eq("internship_id", posting_id)
        
        if status:
            query = query.eq("status", status)
        
        response = query.order("created_at", desc=True).execute()
        
        # Transform data and add signed URLs
        applications = []
        for app in response.data:
            app_data = app.copy()
            
            if 'internships' in app and app['internships']:
                app_data['internship_title'] = app['internships']['title']
            
            if 'students' in app and app['students']:
                app_data['student_name'] = app['students']['name']
                # Generate signed URL for resume
                if app['students'].get('resume_url'):
                    signed_url = get_signed_url("resumes", app['students']['resume_url'])
                    if signed_url:
                        app_data['resume_signed_url'] = signed_url
            
            # Clean up nested objects
            del app_data['internships']
            del app_data['students']
            
            applications.append(app_data)
        
        return applications
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching applications: {str(e)}")

@router.post("/applications/{application_id}/status")
async def update_application_status(
    application_id: str,
    status_update: ApplicationStatusUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update application status (shortlist/reject/hire)"""
    try:
        # Get company record
        company_response = supabase.table("companies").select("id").eq("user_id", current_user["user_id"]).execute()
        
        if not company_response.data:
            raise HTTPException(status_code=404, detail="Company profile not found")
        
        company_id = company_response.data[0]["id"]
        
        # Verify application belongs to company
        app_response = supabase.table("applications").select("""
            *,
            internships!inner(company_id),
            students!inner(user_id, name)
        """).eq("id", application_id).eq("internships.company_id", company_id).execute()
        
        if not app_response.data:
            raise HTTPException(status_code=404, detail="Application not found or not accessible")
        
        application = app_response.data[0]
        
        # Update application status
        update_data = {
            "status": status_update.status.value,
            "updated_at": "now()"
        }
        
        if status_update.rejection_reason:
            update_data["rejection_reason"] = status_update.rejection_reason
        
        response = supabase.table("applications").update(update_data).eq("id", application_id).execute()
        
        if response.data:
            # Update hiring stats if hired
            if status_update.status.value == "hired":
                stats_response = supabase.table("company_hiring_stats").select("*").eq("company_id", company_id).execute()
                
                if stats_response.data:
                    stats = stats_response.data[0]
                    new_hired = stats["total_hired"] + 1
                    new_hire_rate = new_hired / stats["total_applications"] if stats["total_applications"] > 0 else 0
                    
                    supabase.table("company_hiring_stats").update({
                        "total_hired": new_hired,
                        "hire_rate": new_hire_rate
                    }).eq("company_id", company_id).execute()
            
            # Create notification for student
            if application.get('students', {}).get('user_id'):
                notification_data = {
                    "user_id": application['students']['user_id'],
                    "title": f"Application Status Update",
                    "message": f"Your application status has been updated to: {status_update.status.value}",
                    "type": "application_status"
                }
                
                try:
                    supabase.table("notifications").insert(notification_data).execute()
                except Exception as e:
                    print(f"Error creating notification: {e}")
            
            return {"message": "Application status updated successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to update application status")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating application status: {str(e)}")

@router.post("/uploads/company-logo")
async def upload_company_logo(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload company logo"""
    try:
        # Validate file type
        if not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="Only image files are allowed")
        
        # Get company record
        company_response = supabase.table("companies").select("id").eq("user_id", current_user["user_id"]).execute()
        
        if not company_response.data:
            raise HTTPException(status_code=404, detail="Company profile not found")
        
        company_id = company_response.data[0]["id"]
        
        # Read file content
        file_content = await file.read()
        
        # Generate unique filename
        file_extension = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
        unique_filename = f"{current_user['user_id']}/logo_{uuid.uuid4()}.{file_extension}"
        
        # Upload to Supabase Storage (public bucket)
        upload_response = supabase.storage.from_("company-logos").upload(
            unique_filename,
            file_content,
            {"content-type": file.content_type}
        )
        
        if upload_response.data:
            # Get public URL
            public_url = supabase.storage.from_("company-logos").get_public_url(unique_filename)
            
            # Update company record
            supabase.table("companies").update({
                "logo_url": public_url.public_url
            }).eq("id", company_id).execute()
            
            return {
                "message": "Logo uploaded successfully",
                "logo_url": public_url.public_url
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to upload logo")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading logo: {str(e)}")

@router.get("/me", response_model=Company)
async def get_company_profile(current_user: dict = Depends(get_current_user)):
    """Get current company's profile"""
    try:
        response = supabase.table("companies").select("*").eq("user_id", current_user["user_id"]).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Company profile not found")
        
        return response.data[0]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching profile: {str(e)}")

@router.get("/me/internships", response_model=List[Internship])
async def get_company_internships(current_user: dict = Depends(get_current_user)):
    """Get all internships posted by the company"""
    try:
        # Get company record
        company_response = supabase.table("companies").select("id, name").eq("user_id", current_user["user_id"]).execute()
        
        if not company_response.data:
            raise HTTPException(status_code=404, detail="Company profile not found")
        
        company_id = company_response.data[0]["id"]
        company_name = company_response.data[0]["name"]
        
        # Get internships
        response = supabase.table("internships").select("*").eq("company_id", company_id).order("created_at", desc=True).execute()
        
        # Add company name to each internship
        internships = []
        for internship in response.data:
            internship["company_name"] = company_name
            internships.append(internship)
        
        return internships
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching internships: {str(e)}")