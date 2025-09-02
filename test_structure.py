#!/usr/bin/env python3
"""
Test script to validate the FastAPI application structure without requiring real credentials
"""
import os
import sys
from pathlib import Path

def test_file_structure():
    """Test that all required files are present"""
    required_files = [
        "main.py",
        "requirements.txt",
        ".env",
        ".env.example",
        "README.md",
        "database/supabase_client.py",
        "database/schema.sql",
        "middleware/auth_middleware.py",
        "models/schemas.py",
        "utils/embeddings.py",
        "routers/public.py",
        "routers/auth.py",
        "routers/students.py",
        "routers/companies.py"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ Missing files: {missing_files}")
        return False
    else:
        print("✅ All required files are present")
        return True

def test_imports():
    """Test that all modules can be imported (without instantiation)"""
    test_modules = [
        "models.schemas",
        "utils.embeddings",
        "middleware.auth_middleware",
        "routers.public",
        "routers.auth", 
        "routers.students",
        "routers.companies"
    ]
    
    failed_imports = []
    for module in test_modules:
        try:
            __import__(module)
            print(f"✅ {module} imports successfully")
        except ImportError as e:
            print(f"❌ {module} import failed: {e}")
            failed_imports.append(module)
        except Exception as e:
            # Some modules might fail due to missing env vars, that's ok for structure test
            print(f"⚠️ {module} import has runtime dependency: {e}")
    
    return len(failed_imports) == 0

def test_embeddings():
    """Test the embeddings module functionality"""
    try:
        from utils.embeddings import extract_text_from_pdf, generate_embedding, calculate_cosine_similarity
        
        # Test text embedding
        test_text = "This is a test sentence for embedding generation."
        embedding = generate_embedding(test_text)
        
        print(f"✅ Generated embedding with dimension: {len(embedding)}")
        
        if len(embedding) == 384:
            print("✅ Embedding dimension matches expected 384")
        else:
            print(f"⚠️ Embedding dimension is {len(embedding)}, expected 384")
        
        # Test cosine similarity
        embedding2 = generate_embedding("Another test sentence.")
        similarity = calculate_cosine_similarity(embedding, embedding2)
        
        print(f"✅ Cosine similarity calculated: {similarity:.4f}")
        
        return True
        
    except Exception as e:
        print(f"❌ Embeddings test failed: {e}")
        return False

def test_pydantic_models():
    """Test that Pydantic models are correctly defined"""
    try:
        from models.schemas import (
            UserRole, ApplicationStatus, 
            InternshipCreate, StudentCreate, CompanyCreate,
            Application, Internship, Student, Company
        )
        
        # Test enum values
        assert UserRole.STUDENT == "student"
        assert UserRole.COMPANY == "company"
        assert ApplicationStatus.PENDING == "pending"
        
        # Test model creation
        internship = InternshipCreate(
            title="Test Internship",
            location="Remote",
            description="Test description",
            requirements=["Python", "FastAPI"]
        )
        
        print("✅ Pydantic models are correctly defined")
        print(f"✅ Sample internship model: {internship.title}")
        
        return True
        
    except Exception as e:
        print(f"❌ Pydantic models test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Testing FastAPI Internship Portal Structure")
    print("=" * 50)
    
    tests = [
        ("File Structure", test_file_structure),
        ("Module Imports", test_imports),
        ("Pydantic Models", test_pydantic_models),
        ("Embeddings System", test_embeddings)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n📋 Running {test_name} Test:")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    print("\n" + "=" * 50)
    print("📊 TEST RESULTS SUMMARY:")
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\n🎯 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! FastAPI structure is ready.")
        print("\n📝 Next steps:")
        print("1. Set up Supabase project and get credentials")
        print("2. Set up Clerk authentication and get credentials") 
        print("3. Update .env file with real credentials")
        print("4. Run database schema setup in Supabase")
        print("5. Start the FastAPI server with: uvicorn main:app --reload")
    else:
        print("⚠️ Some tests failed. Please check the issues above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)