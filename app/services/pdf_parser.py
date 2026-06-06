import PyPDF2
import re
import os

COMMON_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "ruby", "php", "go", "rust", "swift",
    "react", "angular", "vue", "node.js", "express", "django", "flask", "spring", "fastapi", "nestjs",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible", "jenkins", "git",
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "cassandra", "sql", "nosql",
    "machine learning", "deep learning", "nlp", "computer vision", "tensorflow", "pytorch", "scikit-learn",
    "html", "css", "sass", "less", "tailwind", "bootstrap", "material-ui", "graphql", "rest api",
    "linux", "unix", "bash", "powershell", "agile", "scrum", "kanban", "jira", "confluence"
]

def extract_text_from_pdf(file_path: str) -> str:
    """
    Extracts raw text from a PDF file using PyPDF2.
    """
    text = ""
    try:
        with open(file_path, "rb") as file:
            reader = PyPDF2.PdfReader(file)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
    except Exception as e:
        print(f"Error extracting text from {file_path}: {e}")
    return text

def extract_candidate_info(text: str, filename: str = "Unknown") -> dict:
    """
    Parses raw text to extract candidate information using Regex and keyword matching.
    """
    text_lower = text.lower()
    
    # 1. Extract Email
    email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    email = email_match.group(0) if email_match else None

    # 2. Extract Phone (basic regex)
    phone_match = re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', text)
    phone = phone_match.group(0) if phone_match else None

    # 3. Extract Skills via Keyword Matching
    found_skills = set()
    # Replace special characters with spaces for clean word matching, except for known skill chars (+, #, .)
    clean_text = re.sub(r'[^a-z0-9+#.]', ' ', text_lower)
    words = set(clean_text.split())
    
    for skill in COMMON_SKILLS:
        if skill in words or skill in text_lower:
            found_skills.add(skill.title())
            
    # 4. Extract Years of Experience (heuristic)
    exp_years = 0
    exp_match = re.search(r'(\d+)(?:\+)?\s*(?:years|yrs)(?:\s+of)?\s+experience', text_lower)
    if exp_match:
        try:
            exp_years = int(exp_match.group(1))
        except ValueError:
            pass

    # 5. Extract Education (heuristic)
    education = "Not Specified"
    if re.search(r'\b(b\.?s\.?|bachelor|b\.?e\.?|btech)\b', text_lower):
        education = "Bachelor's Degree"
    elif re.search(r'\b(m\.?s\.?|master|m\.?e\.?|mtech)\b', text_lower):
        education = "Master's Degree"
    elif re.search(r'\b(ph\.?d|doctorate)\b', text_lower):
        education = "PhD"

    # 6. Default Name to filename without extension if we can't reliably parse it
    name = os.path.splitext(os.path.basename(filename))[0]

    return {
        "name": name,
        "email": email,
        "phone": phone,
        "role": "Software Professional", # Default generic role
        "experience_years": exp_years,
        "education": education,
        "skills": list(found_skills),
        "certifications": []
    }
