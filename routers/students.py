from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from typing import List, Optional
from database.supabase_client import supabase, get_signed_url
from middleware.auth_middleware import get_current_user
from models.schemas import Application, MatchingScore, ApplicationCreate, Student
from utils.embeddings import extract_text_from_pdf, generate_embedding, calculate_cosine_similarity, calculate_acceptance_probability
import uuid
from datetime import datetime

router = APIRouter()

@router.get("/me/applications", response_model=List[Application])
async def get_my_applications(current_user: dict = Depends(get_current_user)):
    """Get all applications for the current student"""
    try:
        # Get student record
        student_response = supabase.table("students").select("id").eq("user_id", current_user["user_id"]).execute()
        
        if not student_response.data:
            raise HTTPException(status_code=404, detail="Student profile not found")
        
        student_id = student_response.data[0]["id"]
        
        # Get applications with internship and company details
        response = supabase.table("applications").select("""
            *,
            internships!inner(title, company_id, companies!inner(name))
        """).eq("student_id", student_id).order("created_at", desc=True).execute()
        
        # Transform data
        applications = []
        for app in response.data:
            app_data = app.copy()
            if 'internships' in app and app['internships']:
                app_data['internship_title'] = app['internships']['title']
                if 'companies' in app['internships'] and app['internships']['companies']:
                    app_data['company_name'] = app['internships']['companies']['name']
            del app_data['internships']
            applications.append(app_data)
        
        return applications
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching applications: {str(e)}")

@router.post("/uploads/resume")
async def upload_resume(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload and process student resume"""
    try:
        # Validate file type
        if not file.content_type == "application/pdf":
            raise HTTPException(status_code=400, detail="Only PDF files are allowed")
        
        # Get student record
        student_response = supabase.table("students").select("id").eq("user_id", current_user["user_id"]).execute()
        
        if not student_response.data:
            raise HTTPException(status_code=404, detail="Student profile not found")
        
        student_id = student_response.data[0]["id"]
        
        # Read file content
        file_content = await file.read()
        
        # Generate unique filename
        file_extension = file.filename.split('.')[-1] if '.' in file.filename else 'pdf'
        unique_filename = f"{current_user['user_id']}/resume_{uuid.uuid4()}.{file_extension}"
        
        # Upload to Supabase Storage
        upload_response = supabase.storage.from_("resumes").upload(
            unique_filename,
            file_content,
            {"content-type": file.content_type}
        )
        
        if upload_response.data:
            # Extract text and generate embedding
            try:
                text_content = extract_text_from_pdf(file_content)
                if not text_content.strip():
                    raise HTTPException(status_code=400, detail="Could not extract text from PDF")
                
                embedding = generate_embedding(text_content)
                
                # Store embedding in database
                embedding_data = {
                    "student_id": student_id,
                    "file_path": unique_filename,
                    "text_content": text_content[:5000],  # Store first 5000 chars
                    "embedding": embedding
                }
                
                # Delete previous embedding if exists
                supabase.table("resume_embeddings").delete().eq("student_id", student_id).execute()
                
                # Insert new embedding
                supabase.table("resume_embeddings").insert(embedding_data).execute()
                
                # Update student record with resume URL
                public_url = supabase.storage.from_("resumes").get_public_url(unique_filename)
                supabase.table("students").update({
                    "resume_url": unique_filename  # Store path, not public URL since it's private
                }).eq("id", student_id).execute()
                
                return {
                    "message": "Resume uploaded and processed successfully",
                    "file_path": unique_filename,
                    "text_preview": text_content[:200] + "..." if len(text_content) > 200 else text_content
                }
                
            except Exception as e:
                # Clean up uploaded file if processing fails
                supabase.storage.from_("resumes").remove([unique_filename])
                raise HTTPException(status_code=500, detail=f"Error processing resume: {str(e)}")
        else:
            raise HTTPException(status_code=500, detail="Failed to upload file")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading resume: {str(e)}")

@router.get("/matching/internship/{internship_id}/score", response_model=MatchingScore)
async def get_matching_score(
    internship_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Calculate matching score between student's resume and internship JD"""
    try:
        # Get student record
        student_response = supabase.table("students").select("id").eq("user_id", current_user["user_id"]).execute()
        
        if not student_response.data:
            raise HTTPException(status_code=404, detail="Student profile not found")
        
        student_id = student_response.data[0]["id"]
        
        # Get resume embedding
        resume_response = supabase.table("resume_embeddings").select("embedding").eq("student_id", student_id).execute()
        
        if not resume_response.data:
            raise HTTPException(status_code=404, detail="Resume not found. Please upload your resume first.")
        
        resume_embedding = resume_response.data[0]["embedding"]
        
        # Get JD embedding
        jd_response = supabase.table("jd_embeddings").select("embedding, company_id").eq("internship_id", internship_id).execute()
        
        if not jd_response.data:
            raise HTTPException(status_code=404, detail="Job description embedding not found")
        
        jd_embedding = jd_response.data[0]["embedding"]
        company_id = jd_response.data[0]["company_id"]
        
        # Calculate cosine similarity
        matching_score = calculate_cosine_similarity(resume_embedding, jd_embedding)
        
        # Get company hiring stats
        stats_response = supabase.table("company_hiring_stats").select("hire_rate").eq("company_id", company_id).execute()
        
        hire_rate = 0.1  # Default hire rate
        if stats_response.data:
            hire_rate = stats_response.data[0]["hire_rate"]
        
        # Calculate acceptance probability
        acceptance_probability = calculate_acceptance_probability(matching_score, hire_rate)
        
        return MatchingScore(
            internship_id=internship_id,
            matching_score=matching_score,
            acceptance_probability=acceptance_probability
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error calculating matching score: {str(e)}")

@router.post("/applications/{internship_id}/apply")
async def apply_to_internship(
    internship_id: str,
    application: ApplicationCreate,
    current_user: dict = Depends(get_current_user)
):
    """Apply to an internship"""
    try:
        # Get student record
        student_response = supabase.table("students").select("id").eq("user_id", current_user["user_id"]).execute()
        
        if not student_response.data:
            raise HTTPException(status_code=404, detail="Student profile not found")
        
        student_id = student_response.data[0]["id"]
        
        # Check if already applied (idempotent)
        existing_response = supabase.table("applications").select("id").eq("internship_id", internship_id).eq("student_id", student_id).execute()
        
        if existing_response.data:
            raise HTTPException(status_code=400, detail="You have already applied to this internship")
        
        # Verify internship exists and is active
        internship_response = supabase.table("internships").select("id, company_id").eq("id", internship_id).eq("is_active", True).execute()
        
        if not internship_response.data:
            raise HTTPException(status_code=404, detail="Internship not found or inactive")
        
        company_id = internship_response.data[0]["company_id"]
        
        # Calculate matching score and acceptance probability
        try:
            matching_data = await get_matching_score(internship_id, current_user)
            matching_score = matching_data.matching_score
            acceptance_probability = matching_data.acceptance_probability
        except:
            # If matching fails, set default values
            matching_score = 0.5
            acceptance_probability = 0.3
        
        # Create application
        application_data = {
            "internship_id": internship_id,
            "student_id": student_id,
            "cover_letter": application.cover_letter,
            "matching_score": matching_score,
            "acceptance_probability": acceptance_probability,
            "status": "pending"
        }
        
        response = supabase.table("applications").insert(application_data).execute()
        
        if response.data:
            # Update company hiring stats
            stats_response = supabase.table("company_hiring_stats").select("total_applications").eq("company_id", company_id).execute()
            
            if stats_response.data:
                current_total = stats_response.data[0]["total_applications"]
                supabase.table("company_hiring_stats").update({
                    "total_applications": current_total + 1
                }).eq("company_id", company_id).execute()
            
            return {"message": "Application submitted successfully", "application_id": response.data[0]["id"]}
        else:
            raise HTTPException(status_code=500, detail="Failed to create application")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error submitting application: {str(e)}")

@router.get("/me", response_model=Student)
async def get_student_profile(current_user: dict = Depends(get_current_user)):
    """Get current student's profile"""
    try:
        response = supabase.table("students").select("*").eq("user_id", current_user["user_id"]).execute()
        
        if not response.data:
            raise HTTPException(status_code=404, detail="Student profile not found")
        
        student = response.data[0]
        
        # Generate signed URL for resume if exists
        if student.get("resume_url"):
            signed_url = get_signed_url("resumes", student["resume_url"])
            if signed_url:
                student["resume_signed_url"] = signed_url
        
        return student
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching profile: {str(e)}")