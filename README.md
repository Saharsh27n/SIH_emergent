# Internship Portal Backend

A FastAPI-based backend for an internship portal with intelligent resume-job matching using vector embeddings and Supabase as the database with Clerk authentication.

## Features

- **Dual Role System**: Students and Companies with role-based access
- **Intelligent Matching**: Resume-JD matching using sentence transformers and cosine similarity
- **File Management**: PDF resume uploads with text extraction and embedding generation
- **Authentication**: Clerk-based JWT authentication with role management
- **Vector Search**: pgvector-powered similarity search for matching
- **Company Analytics**: Hiring statistics and acceptance probability calculation

## Architecture

- **Backend**: FastAPI with async support
- **Database**: Supabase (PostgreSQL) with pgvector extension
- **Authentication**: Clerk JWT validation
- **Storage**: Supabase Storage (private for resumes, public for logos)
- **ML**: Sentence Transformers (all-MiniLM-L6-v2) for 384-dim embeddings
- **File Processing**: PyMuPDF for PDF text extraction

## Setup

### 1. Environment Variables

Create a `.env` file with the following variables:

```bash
# Supabase Configuration
SUPABASE_URL=your_supabase_project_url_here
SUPABASE_SERVICE_KEY=your_supabase_service_key_here
SUPABASE_ANON_KEY=your_supabase_anon_key_here

# Clerk Configuration
CLERK_JWKS_URL=https://your-clerk-domain.clerk.accounts.dev/.well-known/jwks.json
CLERK_ISSUER=https://your-clerk-domain.clerk.accounts.dev
CLERK_AUDIENCE=your_clerk_audience_here

# Environment
ENVIRONMENT=development
```

### 2. Supabase Setup

1. Create a new Supabase project
2. Enable the pgvector extension:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
3. Run the database schema from `database/schema.sql`
4. Create storage buckets:
   - `resumes` (private bucket)
   - `company-logos` (public bucket)
5. Set up storage policies as needed

### 3. Clerk Setup

1. Create a Clerk application
2. Configure JWT settings and get:
   - JWKS URL
   - Issuer
   - Audience
3. Set up webhooks to call `/api/auth/provision` on user creation
4. Configure custom claims for user roles if needed

### 4. Installation

```bash
# Install Python dependencies
pip install -r requirements.txt

# Download sentence transformer model (happens automatically on first use)
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
```

### 5. Run the Application

```bash
# Development
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Production
uvicorn main:app --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

## API Endpoints

### Public Endpoints

- `GET /api/internships` - List all active internships with filtering
- `GET /api/internships/{id}` - Get internship details

### Authentication

- `POST /api/auth/provision` - Webhook for user provisioning from Clerk
- `POST /api/auth/profiles/create` - Manual profile creation (testing)

### Student Endpoints (Requires Authentication)

- `GET /api/students/me` - Get student profile
- `GET /api/students/me/applications` - Get student's applications
- `POST /api/students/uploads/resume` - Upload and process resume
- `GET /api/students/matching/internship/{id}/score` - Get matching score for internship
- `POST /api/students/applications/{internship_id}/apply` - Apply to internship

### Company Endpoints (Requires Authentication)

- `GET /api/companies/me` - Get company profile
- `GET /api/companies/me/internships` - Get company's internships
- `POST /api/companies/internships` - Create new internship
- `PUT /api/companies/internships/{id}` - Update internship
- `GET /api/companies/me/applications` - Get applications for company's internships
- `POST /api/companies/applications/{id}/status` - Update application status
- `POST /api/companies/uploads/company-logo` - Upload company logo

## Sample API Calls

### 1. Get Public Internships

```bash
curl -X GET "http://localhost:8000/api/internships?limit=10&location=Remote" \
  -H "Content-Type: application/json"
```

### 2. Student Resume Upload

```bash
curl -X POST "http://localhost:8000/api/students/uploads/resume" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "file=@resume.pdf"
```

### 3. Create Internship (Company)

```bash
curl -X POST "http://localhost:8000/api/companies/internships" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Software Engineering Intern",
    "stipend": 50000,
    "duration": "3 months",
    "location": "San Francisco, CA",
    "description": "Join our engineering team...",
    "requirements": ["Python", "React", "SQL"]
  }'
```

### 4. Apply to Internship (Student)

```bash
curl -X POST "http://localhost:8000/api/students/applications/internship_id_here/apply" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "cover_letter": "I am excited to apply..."
  }'
```

### 5. Get Matching Score (Student)

```bash
curl -X GET "http://localhost:8000/api/students/matching/internship/internship_id_here/score" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### 6. Update Application Status (Company)

```bash
curl -X POST "http://localhost:8000/api/companies/applications/application_id_here/status" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "shortlisted"
  }'
```

## Database Schema

The database includes the following main tables:

- `profiles` - User profiles with role information
- `students` - Student-specific data
- `companies` - Company-specific data  
- `internships` - Job postings
- `applications` - Student applications with matching scores
- `resume_embeddings` - Vector embeddings for resumes
- `jd_embeddings` - Vector embeddings for job descriptions
- `company_hiring_stats` - Company hiring statistics
- `notifications` - User notifications

## Matching Algorithm

1. **Text Extraction**: Extract text from PDF resumes using PyMuPDF
2. **Embedding Generation**: Use all-MiniLM-L6-v2 to generate 384-dim embeddings
3. **Similarity Calculation**: Calculate cosine similarity between resume and JD embeddings
4. **Acceptance Probability**: Blend matching score with company's historical hire rate

Formula: `acceptance_probability = (matching_score * 0.6) + (company_hire_rate * 0.4)`

## File Storage

- **Resumes**: Stored in private Supabase Storage bucket with signed URL access
- **Company Logos**: Stored in public Supabase Storage bucket
- **Chunked Uploads**: Supported for large files to bypass proxy limits

## Security

- **JWT Authentication**: Clerk-based token validation
- **Row Level Security**: Enabled on all tables with appropriate policies
- **Role-based Access**: Separate endpoints and permissions for students/companies
- **File Access Control**: Private resume storage with signed URLs

## Error Handling

- Comprehensive error handling with appropriate HTTP status codes
- Input validation using Pydantic models
- Graceful fallbacks for ML operations

## Development Notes

- Use `.env.example` as template for environment variables
- The embedding model downloads automatically on first use (~90MB)
- Vector indexes use HNSW for optimized similarity search
- RLS policies can be bypassed using service key for backend operations

## Production Considerations

- Set up proper CORS policies
- Configure storage bucket policies
- Monitor embedding generation performance
- Set up proper logging and monitoring
- Consider caching for frequently accessed data
- Scale vector operations as needed

## Dependencies

- `fastapi` - Web framework
- `supabase` - Database client
- `sentence-transformers` - ML embeddings
- `PyMuPDF` - PDF processing
- `python-jose` - JWT handling
- `uvicorn` - ASGI server

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with proper tests
4. Submit a pull request

## License

MIT License - see LICENSE file for details