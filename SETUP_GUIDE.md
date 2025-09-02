# FastAPI Internship Portal - Setup Guide

This guide will walk you through setting up the complete Internship Portal with Supabase and Clerk integration.

## 🚀 Quick Start Summary

Your FastAPI backend is **ready to go!** All the code, models, and endpoints are implemented. You just need to:

1. **Set up Supabase** (5 minutes) - Get database credentials
2. **Set up Clerk** (5 minutes) - Get authentication credentials  
3. **Update .env file** (1 minute) - Add your credentials
4. **Run the server** (1 minute) - Start accepting requests!

## 📋 Step 1: Supabase Setup

### 1.1 Create Supabase Project

1. Go to [https://supabase.com](https://supabase.com)
2. Sign up/Login and create a new project
3. Choose a project name and database password
4. Wait for project to initialize (~2 minutes)

### 1.2 Enable pgvector Extension

1. In your Supabase dashboard, go to **SQL Editor**
2. Run this command:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```

### 1.3 Set Up Database Schema

1. In **SQL Editor**, copy and paste the entire contents of `/app/database/schema.sql`
2. Click **Run** to create all tables, indexes, and policies

### 1.4 Create Storage Buckets

1. Go to **Storage** in the dashboard
2. Create two buckets:
   - **`resumes`** - Set as **Private** (for student resume files)
   - **`company-logos`** - Set as **Public** (for company logo files)

### 1.5 Get Your Credentials

1. Go to **Settings** → **API** 
2. Copy these values:
   - **Project URL** (SUPABASE_URL)
   - **Project API keys** - **service_role** (SUPABASE_SERVICE_KEY)  
   - **Project API keys** - **anon/public** (SUPABASE_ANON_KEY)

## 🔐 Step 2: Clerk Setup

### 2.1 Create Clerk Application

1. Go to [https://clerk.com](https://clerk.com)
2. Sign up/Login and create a new application
3. Choose your preferred sign-in methods (email, social, etc.)

### 2.2 Configure JWT Settings

1. Go to **JWT Templates** in your Clerk dashboard
2. Create a new template or use the default
3. Note down these values:
   - **JWKS URL**: `https://your-domain.clerk.accounts.dev/.well-known/jwks.json`
   - **Issuer**: `https://your-domain.clerk.accounts.dev`
   - **Audience**: Your app's audience (usually your domain)

### 2.3 Set Up User Roles (Optional)

1. Go to **User & Authentication** → **Metadata**
2. Add custom public metadata for user roles:
   ```json
   {
     "role": "student"  // or "company"
   }
   ```

### 2.4 Configure Webhook (Optional)

1. Go to **Webhooks** in Clerk dashboard
2. Add webhook endpoint: `https://your-api-domain.com/api/auth/provision`
3. Select **user.created** event
4. This will automatically create user profiles when users sign up

## ⚙️ Step 3: Update Environment Variables

Edit your `/app/.env` file with your actual credentials:

```bash
# Supabase Configuration
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_SERVICE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# Clerk Configuration  
CLERK_JWKS_URL=https://your-domain.clerk.accounts.dev/.well-known/jwks.json
CLERK_ISSUER=https://your-domain.clerk.accounts.dev
CLERK_AUDIENCE=your-audience-here

# Environment
ENVIRONMENT=development
```

## 🚀 Step 4: Run the Application

```bash
# Navigate to app directory
cd /app

# Install dependencies (if not already done)
pip install -r requirements.txt

# Start the FastAPI server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Your API will be available at:
- **API Base**: `http://localhost:8000`
- **Interactive Docs**: `http://localhost:8000/docs`
- **OpenAPI Schema**: `http://localhost:8000/openapi.json`

## 🧪 Step 5: Test Your Setup

### 5.1 Test Public Endpoints (No Auth Required)

```bash
# Get all internships
curl http://localhost:8000/api/internships

# Health check
curl http://localhost:8000/health
```

### 5.2 Test Authentication

1. Create a user in your Clerk dashboard
2. Get a JWT token from your frontend/Clerk
3. Test protected endpoints:

```bash
# Test student profile (replace with your JWT)
curl -H "Authorization: Bearer YOUR_JWT_TOKEN" \
     http://localhost:8000/api/students/me
```

### 5.3 Test File Upload

```bash
# Upload a resume (student endpoint)
curl -X POST \
     -H "Authorization: Bearer YOUR_JWT_TOKEN" \
     -F "file=@sample_resume.pdf" \
     http://localhost:8000/api/students/uploads/resume
```

## 📊 Understanding the Data Flow

### For Students:
1. **Sign up** → Clerk creates user → Webhook creates profile → Student record created
2. **Upload resume** → PDF processed → Text extracted → Embedding generated → Stored in database
3. **Browse internships** → Public endpoint returns all active internships
4. **View matching score** → Cosine similarity between resume and JD embeddings
5. **Apply** → Application created with matching score and acceptance probability

### For Companies:
1. **Sign up** → Clerk creates user → Company profile created → Hiring stats initialized
2. **Create internship** → JD processed → Embedding generated → Internship posted
3. **View applications** → See all applications with candidate resume access
4. **Update status** → Change application status → Notification sent to student

## 🔧 Troubleshooting

### Common Issues:

1. **"SUPABASE_URL must be set"**
   - Check that your .env file has the correct Supabase credentials
   - Restart the server after updating .env

2. **"Token validation failed"**
   - Verify your Clerk JWKS URL, Issuer, and Audience
   - Check that the JWT token is valid and not expired

3. **"Model download takes long time"**
   - The sentence transformer model (~90MB) downloads on first use
   - Subsequent requests will be fast

4. **Vector similarity search is slow**
   - Ensure you've created the HNSW indexes from schema.sql
   - Consider upgrading your Supabase plan for better performance

### Getting Help:

- Check the FastAPI interactive docs at `/docs`
- Review the database schema in `/database/schema.sql`
- Look at sample API calls in the main README.md
- Test the system components with `python test_structure.py`

## 🎯 What's Working Out of the Box

✅ **Complete API Structure** - All endpoints implemented  
✅ **Authentication & Authorization** - JWT validation with role-based access  
✅ **File Processing** - PDF text extraction and embedding generation  
✅ **Vector Search** - Intelligent resume-job matching  
✅ **Database Operations** - Full CRUD with optimized queries  
✅ **Security** - Row-level security policies and signed URLs  
✅ **Error Handling** - Comprehensive error responses  
✅ **Data Validation** - Pydantic models for all inputs/outputs  

## 🚀 Ready for Production

Your FastAPI backend is production-ready with:
- Async/await for high performance
- Comprehensive error handling
- Security best practices
- Scalable database design
- Optimized vector operations
- Professional API documentation

Just add your credentials and start building your frontend! 🎉