from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Literal
from datetime import datetime
from enum import Enum
import uuid

# Enums
class UserRole(str, Enum):
    STUDENT = "student"
    COMPANY = "company"

class ApplicationStatus(str, Enum):
    PENDING = "pending"
    SHORTLISTED = "shortlisted"
    REJECTED = "rejected"
    HIRED = "hired"

# Base models
class BaseModelWithId(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# User Profile Models
class ProfileBase(BaseModel):
    email: EmailStr
    role: UserRole

class ProfileCreate(ProfileBase):
    user_id: str

class Profile(BaseModelWithId, ProfileBase):
    user_id: str

# Student Models
class StudentBase(BaseModel):
    name: str
    phone: Optional[str] = None
    university: Optional[str] = None
    graduation_year: Optional[int] = None
    skills: List[str] = []

class StudentCreate(StudentBase):
    user_id: str

class Student(BaseModelWithId, StudentBase):
    user_id: str
    resume_url: Optional[str] = None

# Company Models
class CompanyBase(BaseModel):
    name: str
    description: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    size: Optional[str] = None

class CompanyCreate(CompanyBase):
    user_id: str

class Company(BaseModelWithId, CompanyBase):
    user_id: str
    logo_url: Optional[str] = None

# Internship Models
class InternshipBase(BaseModel):
    title: str
    stipend: Optional[int] = None
    duration: Optional[str] = None
    location: str
    description: str
    requirements: List[str] = []
    is_active: bool = True

class InternshipCreate(InternshipBase):
    pass

class InternshipUpdate(BaseModel):
    title: Optional[str] = None
    stipend: Optional[int] = None
    duration: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[List[str]] = None
    is_active: Optional[bool] = None

class Internship(BaseModelWithId, InternshipBase):
    company_id: str
    company_name: Optional[str] = None

# Application Models
class ApplicationBase(BaseModel):
    cover_letter: Optional[str] = None

class ApplicationCreate(ApplicationBase):
    internship_id: str

class ApplicationStatusUpdate(BaseModel):
    status: ApplicationStatus
    rejection_reason: Optional[str] = None

class Application(BaseModelWithId, ApplicationBase):
    internship_id: str
    student_id: str
    status: ApplicationStatus = ApplicationStatus.PENDING
    matching_score: Optional[float] = None
    acceptance_probability: Optional[float] = None
    rejection_reason: Optional[str] = None
    
    # Populated fields
    internship_title: Optional[str] = None
    company_name: Optional[str] = None
    student_name: Optional[str] = None

# Matching Models
class MatchingScore(BaseModel):
    internship_id: str
    matching_score: float
    acceptance_probability: float

# File Upload Models
class FileUploadResponse(BaseModel):
    file_url: str
    file_path: str
    message: str

# Notification Models
class NotificationBase(BaseModel):
    title: str
    message: str
    type: str
    read: bool = False

class Notification(BaseModelWithId, NotificationBase):
    user_id: str

# Company Stats Models
class CompanyHiringStats(BaseModel):
    company_id: str
    total_applications: int = 0
    total_hired: int = 0
    hire_rate: float = 0.0
    updated_at: datetime = Field(default_factory=datetime.utcnow)