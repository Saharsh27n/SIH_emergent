-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create enums
CREATE TYPE user_role AS ENUM ('student', 'company');
CREATE TYPE application_status AS ENUM ('pending', 'shortlisted', 'rejected', 'hired');

-- Create tables
CREATE TABLE profiles (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    role user_role NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE students (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    phone TEXT,
    university TEXT,
    graduation_year INTEGER,
    skills TEXT[] DEFAULT '{}',
    resume_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    FOREIGN KEY (user_id) REFERENCES profiles(user_id) ON DELETE CASCADE
);

CREATE TABLE companies (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    website TEXT,
    industry TEXT,
    size TEXT,
    logo_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    FOREIGN KEY (user_id) REFERENCES profiles(user_id) ON DELETE CASCADE
);

CREATE TABLE internships (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    company_id UUID NOT NULL,
    title TEXT NOT NULL,
    stipend INTEGER,
    duration TEXT,
    location TEXT NOT NULL,
    description TEXT NOT NULL,
    requirements TEXT[] DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
);

CREATE TABLE applications (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    internship_id UUID NOT NULL,
    student_id UUID NOT NULL,
    cover_letter TEXT,
    status application_status DEFAULT 'pending',
    matching_score DECIMAL(5,4),
    acceptance_probability DECIMAL(5,4),
    rejection_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    FOREIGN KEY (internship_id) REFERENCES internships(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    UNIQUE(internship_id, student_id) -- Prevent duplicate applications
);

CREATE TABLE resume_embeddings (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    student_id UUID UNIQUE NOT NULL,
    file_path TEXT NOT NULL,
    text_content TEXT,
    embedding vector(384), -- Dimension for all-MiniLM-L6-v2
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);

CREATE TABLE jd_embeddings (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    internship_id UUID UNIQUE NOT NULL,
    company_id UUID NOT NULL,
    text_content TEXT,
    embedding vector(384), -- Dimension for all-MiniLM-L6-v2
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    FOREIGN KEY (internship_id) REFERENCES internships(id) ON DELETE CASCADE,
    FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
);

CREATE TABLE company_hiring_stats (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    company_id UUID UNIQUE NOT NULL,
    total_applications INTEGER DEFAULT 0,
    total_hired INTEGER DEFAULT 0,
    hire_rate DECIMAL(5,4) DEFAULT 0,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
);

CREATE TABLE notifications (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    type TEXT NOT NULL,
    read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    FOREIGN KEY (user_id) REFERENCES profiles(user_id) ON DELETE CASCADE
);

-- Create indexes for better performance
CREATE INDEX idx_profiles_user_id ON profiles(user_id);
CREATE INDEX idx_profiles_role ON profiles(role);
CREATE INDEX idx_students_user_id ON students(user_id);
CREATE INDEX idx_companies_user_id ON companies(user_id);
CREATE INDEX idx_internships_company_id ON internships(company_id);
CREATE INDEX idx_internships_is_active ON internships(is_active);
CREATE INDEX idx_internships_location ON internships(location);
CREATE INDEX idx_applications_internship_id ON applications(internship_id);
CREATE INDEX idx_applications_student_id ON applications(student_id);
CREATE INDEX idx_applications_status ON applications(status);
CREATE INDEX idx_resume_embeddings_student_id ON resume_embeddings(student_id);
CREATE INDEX idx_jd_embeddings_internship_id ON jd_embeddings(internship_id);
CREATE INDEX idx_jd_embeddings_company_id ON jd_embeddings(company_id);
CREATE INDEX idx_notifications_user_id ON notifications(user_id);
CREATE INDEX idx_notifications_read ON notifications(read);

-- Create vector indexes for similarity search (using HNSW for better performance)
CREATE INDEX idx_resume_embeddings_vector ON resume_embeddings USING hnsw (embedding vector_cosine_ops);
CREATE INDEX idx_jd_embeddings_vector ON jd_embeddings USING hnsw (embedding vector_cosine_ops);

-- Create updated_at trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for updated_at
CREATE TRIGGER update_profiles_updated_at BEFORE UPDATE ON profiles FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_students_updated_at BEFORE UPDATE ON students FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_companies_updated_at BEFORE UPDATE ON companies FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_internships_updated_at BEFORE UPDATE ON internships FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_applications_updated_at BEFORE UPDATE ON applications FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Example Row Level Security (RLS) policies
-- Enable RLS on all tables
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE students ENABLE ROW LEVEL SECURITY;
ALTER TABLE companies ENABLE ROW LEVEL SECURITY;
ALTER TABLE internships ENABLE ROW LEVEL SECURITY;
ALTER TABLE applications ENABLE ROW LEVEL SECURITY;
ALTER TABLE resume_embeddings ENABLE ROW LEVEL SECURITY;
ALTER TABLE jd_embeddings ENABLE ROW LEVEL SECURITY;
ALTER TABLE company_hiring_stats ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;

-- Create policies for profiles (users can only access their own profile)
CREATE POLICY "Users can view own profile" ON profiles FOR SELECT USING (auth.uid()::text = user_id);
CREATE POLICY "Users can update own profile" ON profiles FOR UPDATE USING (auth.uid()::text = user_id);

-- Create policies for students (students can only access their own data)
CREATE POLICY "Students can view own data" ON students FOR SELECT USING (auth.uid()::text = user_id);
CREATE POLICY "Students can update own data" ON students FOR UPDATE USING (auth.uid()::text = user_id);

-- Create policies for companies (companies can only access their own data)
CREATE POLICY "Companies can view own data" ON companies FOR SELECT USING (auth.uid()::text = user_id);
CREATE POLICY "Companies can update own data" ON companies FOR UPDATE USING (auth.uid()::text = user_id);

-- Create policies for internships (public read, companies can manage their own)
CREATE POLICY "Anyone can view active internships" ON internships FOR SELECT USING (is_active = true);
CREATE POLICY "Companies can manage own internships" ON internships FOR ALL USING (
    company_id IN (SELECT id FROM companies WHERE user_id = auth.uid()::text)
);

-- Create policies for applications
CREATE POLICY "Students can view own applications" ON applications FOR SELECT USING (
    student_id IN (SELECT id FROM students WHERE user_id = auth.uid()::text)
);
CREATE POLICY "Companies can view applications for their internships" ON applications FOR SELECT USING (
    internship_id IN (
        SELECT i.id FROM internships i 
        JOIN companies c ON i.company_id = c.id 
        WHERE c.user_id = auth.uid()::text
    )
);
CREATE POLICY "Students can create applications" ON applications FOR INSERT WITH CHECK (
    student_id IN (SELECT id FROM students WHERE user_id = auth.uid()::text)
);
CREATE POLICY "Companies can update application status" ON applications FOR UPDATE USING (
    internship_id IN (
        SELECT i.id FROM internships i 
        JOIN companies c ON i.company_id = c.id 
        WHERE c.user_id = auth.uid()::text
    )
);

-- Note: In production, you might want to create service roles and bypass RLS for backend operations
-- This can be done by creating a service role and granting permissions to bypass RLS

-- Storage bucket policies (to be set in Supabase dashboard)
-- resumes bucket: private, only authenticated users can upload/access their own files
-- company-logos bucket: public read, authenticated companies can upload

-- Example function to calculate matching scores using vector similarity
CREATE OR REPLACE FUNCTION calculate_matching_scores(target_student_id UUID)
RETURNS TABLE(internship_id UUID, matching_score DECIMAL, company_hire_rate DECIMAL) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        jd.internship_id,
        (1 - (re.embedding <=> jd.embedding))::DECIMAL as matching_score,
        COALESCE(chs.hire_rate, 0.1)::DECIMAL as company_hire_rate
    FROM resume_embeddings re
    CROSS JOIN jd_embeddings jd
    LEFT JOIN company_hiring_stats chs ON jd.company_id = chs.company_id
    WHERE re.student_id = target_student_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;