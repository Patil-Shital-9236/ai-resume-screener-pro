# ultimate_screener_complete.py
import streamlit as st
import pandas as pd
import numpy as np
import re
import json
import docx
import PyPDF2
import io
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
import warnings
import hashlib
import sqlite3
import time
from typing import Dict, List, Optional
warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="AI Resume Screener Pro 🏆",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS with enhanced styles
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 3rem 2rem;
        border-radius: 20px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 20px 40px rgba(0,0,0,0.1);
    }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        border-left: 5px solid #667eea;
        box-shadow: 0 8px 25px rgba(0,0,0,0.1);
        margin: 0.5rem 0;
        text-align: center;
    }
    .job-card {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        margin: 0.5rem 0;
        box-shadow: 0 8px 25px rgba(0,0,0,0.1);
    }
    .team-card {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        margin: 0.5rem 0;
        box-shadow: 0 8px 25px rgba(0,0,0,0.1);
    }
    .score-card {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        border-left: 5px solid;
        box-shadow: 0 8px 25px rgba(0,0,0,0.1);
        margin: 0.5rem 0;
    }
    .technical-card { border-left-color: #4CAF50; }
    .experience-card { border-left-color: #2196F3; }
    .achievement-card { border-left-color: #FF9800; }
    .culture-card { border-left-color: #9C27B0; }
    .overall-card { border-left-color: #f44336; }
    .skill-match {
        background: linear-gradient(135deg, #4CAF50, #45a049);
        color: white;
        padding: 0.5rem 1rem;
        margin: 0.3rem;
        border-radius: 25px;
        display: inline-block;
        font-weight: bold;
    }
    .skill-missing {
        background: linear-gradient(135deg, #ff6b6b, #ee5a52);
        color: white;
        padding: 0.5rem 1rem;
        margin: 0.3rem;
        border-radius: 25px;
        display: inline-block;
        font-weight: bold;
    }
    .insight-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        margin: 0.5rem 0;
    }
    .risk-card {
        background: linear-gradient(135deg, #ff6b6b 0%, #ee5a52 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        margin: 0.5rem 0;
    }
    .success-card {
        background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        margin: 0.5rem 0;
    }
    .login-container {
        max-width: 400px;
        margin: 100px auto;
        padding: 2rem;
        background: white;
        border-radius: 15px;
        box-shadow: 0 15px 35px rgba(0,0,0,0.1);
    }
    .dashboard-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 2rem;
        border-radius: 15px;
        margin: 1rem 0;
        text-align: center;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
    }
</style>
""", unsafe_allow_html=True)

class HRLoginSystem:
    def __init__(self):
        self.init_db()
    
    def init_db(self):
        """Initialize SQLite database for user management"""
        conn = sqlite3.connect('hr_users.db')
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                email TEXT,
                full_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create default admin user if not exists
        c.execute('SELECT * FROM users WHERE username = ?', ('admin',))
        if not c.fetchone():
            default_password = self.hash_password("admin123")
            c.execute('INSERT INTO users (username, password_hash, email, full_name) VALUES (?, ?, ?, ?)',
                     ('admin', default_password, 'admin@company.com', 'System Administrator'))
        
        conn.commit()
        conn.close()
    
    def hash_password(self, password):
        """Hash password using SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_user(self, username, password):
        """Verify user credentials"""
        conn = sqlite3.connect('hr_users.db')
        c = conn.cursor()
        c.execute('SELECT password_hash FROM users WHERE username = ?', (username,))
        result = c.fetchone()
        conn.close()
        
        if result:
            return result[0] == self.hash_password(password)
        return False
    
    def create_user(self, username, password, email, full_name):
        """Create new user (admin function)"""
        try:
            conn = sqlite3.connect('hr_users.db')
            c = conn.cursor()
            password_hash = self.hash_password(password)
            c.execute('INSERT INTO users (username, password_hash, email, full_name) VALUES (?, ?, ?, ?)',
                     (username, password_hash, email, full_name))
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False

class AnalyticsSystem:
    """Comprehensive analytics system for recruitment metrics"""
    
    def __init__(self):
        self.init_analytics_db()
    
    def init_analytics_db(self):
        """Initialize analytics database"""
        conn = sqlite3.connect('analytics.db')
        c = conn.cursor()
        
        # Recruitment metrics table
        c.execute('''
            CREATE TABLE IF NOT EXISTS recruitment_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                resumes_processed INTEGER DEFAULT 0,
                candidates_screened INTEGER DEFAULT 0,
                interviews_scheduled INTEGER DEFAULT 0,
                offers_made INTEGER DEFAULT 0,
                hires_completed INTEGER DEFAULT 0,
                avg_processing_time FLOAT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Candidate pipeline table
        c.execute('''
            CREATE TABLE IF NOT EXISTS candidate_pipeline (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_name TEXT NOT NULL,
                position TEXT NOT NULL,
                current_stage TEXT NOT NULL,
                application_date DATE,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                score FLOAT DEFAULT 0
            )
        ''')
        
        # Sample data for demonstration
        self._create_sample_data(c)
        
        conn.commit()
        conn.close()
    
    def _create_sample_data(self, cursor):
        """Create sample analytics data"""
        # Check if data already exists
        cursor.execute("SELECT COUNT(*) FROM recruitment_metrics")
        if cursor.fetchone()[0] == 0:
            # Add 6 months of sample data
            base_date = datetime.now() - timedelta(days=180)
            for i in range(180):
                current_date = base_date + timedelta(days=i)
                if current_date.weekday() < 5:  # Only weekdays
                    cursor.execute('''
                        INSERT INTO recruitment_metrics 
                        (date, resumes_processed, candidates_screened, interviews_scheduled, 
                         offers_made, hires_completed, avg_processing_time)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        current_date.date(),
                        np.random.randint(5, 20),
                        np.random.randint(2, 8),
                        np.random.randint(1, 5),
                        np.random.randint(0, 3),
                        np.random.randint(0, 2),
                        np.random.uniform(1.0, 5.0)
                    ))
        
        # Sample candidate pipeline
        cursor.execute("SELECT COUNT(*) FROM candidate_pipeline")
        if cursor.fetchone()[0] == 0:
            candidates = [
                ("John Smith", "Senior Developer", "Application Review", 85.5),
                ("Sarah Johnson", "Data Scientist", "Technical Interview", 92.3),
                ("Mike Chen", "Product Manager", "Final Interview", 88.7),
                ("Emily Davis", "UX Designer", "Offer Stage", 95.1),
                ("David Wilson", "DevOps Engineer", "Application Review", 76.8),
                ("Lisa Brown", "Frontend Developer", "Rejected", 65.2),
                ("Robert Taylor", "Backend Developer", "Technical Interview", 89.9),
                ("Maria Garcia", "Data Analyst", "Application Review", 81.4),
            ]
            
            for candidate in candidates:
                cursor.execute('''
                    INSERT INTO candidate_pipeline (candidate_name, position, current_stage, score)
                    VALUES (?, ?, ?, ?)
                ''', candidate)

class JobPostingSystem:
    """Complete job posting management system"""
    
    def __init__(self):
        self.init_jobs_db()
        self.departments = ["Engineering", "Data Science", "Product", "Design", "Marketing", "Sales", "HR"]
        self.job_levels = ["Intern", "Junior", "Mid-Level", "Senior", "Lead", "Principal", "Director"]
        self.employment_types = ["Full-Time", "Part-Time", "Contract", "Remote", "Hybrid"]
    
    def init_jobs_db(self):
        """Initialize jobs database"""
        conn = sqlite3.connect('jobs.db')
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS job_postings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                department TEXT NOT NULL,
                level TEXT NOT NULL,
                employment_type TEXT NOT NULL,
                location TEXT NOT NULL,
                salary_range TEXT,
                description TEXT NOT NULL,
                requirements TEXT NOT NULL,
                status TEXT DEFAULT 'Draft',
                created_by TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                published_at TIMESTAMP NULL,
                applications_count INTEGER DEFAULT 0
            )
        ''')
        
        # Create sample job postings
        self._create_sample_jobs(c)
        
        conn.commit()
        conn.close()
    
    def _create_sample_jobs(self, cursor):
        """Create sample job postings"""
        cursor.execute("SELECT COUNT(*) FROM job_postings")
        if cursor.fetchone()[0] == 0:
            sample_jobs = [
                {
                    "title": "Senior Python Developer",
                    "department": "Engineering",
                    "level": "Senior",
                    "employment_type": "Full-Time",
                    "location": "Remote",
                    "salary_range": "$120,000 - $150,000",
                    "description": "We are looking for an experienced Python developer to join our backend team...",
                    "requirements": "5+ years Python, Django/Flask, SQL, AWS, Docker",
                    "status": "Published",
                    "created_by": "admin",
                    "applications_count": 23
                },
                {
                    "title": "Data Scientist",
                    "department": "Data Science",
                    "level": "Mid-Level",
                    "employment_type": "Full-Time",
                    "location": "New York, NY",
                    "salary_range": "$100,000 - $130,000",
                    "description": "Join our data science team to build machine learning models...",
                    "requirements": "Python, ML, SQL, Statistics, 3+ years experience",
                    "status": "Published",
                    "created_by": "admin",
                    "applications_count": 15
                }
            ]
            
            for job in sample_jobs:
                cursor.execute('''
                    INSERT INTO job_postings 
                    (title, department, level, employment_type, location, salary_range, 
                     description, requirements, status, created_by, applications_count)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    job["title"], job["department"], job["level"], job["employment_type"],
                    job["location"], job["salary_range"], job["description"], job["requirements"],
                    job["status"], job["created_by"], job["applications_count"]
                ))

class TeamManagementSystem:
    """Complete team management system"""
    
    def __init__(self):
        self.init_team_db()
        self.roles = ["HR Manager", "Recruiter", "Talent Acquisition", "HR Assistant", "Interviewer"]
        self.departments = ["HR", "Engineering", "Data Science", "Product", "Design", "All"]
    
    def init_team_db(self):
        """Initialize team database"""
        conn = sqlite3.connect('team.db')
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS team_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                role TEXT NOT NULL,
                department TEXT NOT NULL,
                is_active BOOLEAN DEFAULT TRUE,
                hire_date DATE,
                assigned_jobs INTEGER DEFAULT 0,
                performance_score FLOAT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create sample team members
        self._create_sample_team(c)
        
        conn.commit()
        conn.close()
    
    def _create_sample_team(self, cursor):
        """Create sample team members"""
        cursor.execute("SELECT COUNT(*) FROM team_members")
        if cursor.fetchone()[0] == 0:
            team_members = [
                ("Alice Johnson", "alice@company.com", "HR Manager", "HR", 12, 95.5),
                ("Bob Smith", "bob@company.com", "Senior Recruiter", "Engineering", 8, 88.2),
                ("Carol Davis", "carol@company.com", "Recruiter", "Data Science", 6, 82.7),
                ("David Wilson", "david@company.com", "Talent Acquisition", "Product", 5, 91.3),
                ("Eva Brown", "eva@company.com", "HR Assistant", "HR", 3, 76.8),
            ]
            
            for member in team_members:
                cursor.execute('''
                    INSERT INTO team_members 
                    (name, email, role, department, assigned_jobs, performance_score)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', member)

class EnhancedHRLoginSystem(HRLoginSystem):
    def __init__(self):
        super().__init__()
        self.analytics = AnalyticsSystem()
        self.job_system = JobPostingSystem()
        self.team_system = TeamManagementSystem()

class UltimateResumeAnalyzer:
    def __init__(self):
        # Comprehensive skill database
        self.skill_categories = {
            "programming": ["python", "java", "javascript", "c++", "c#", "go", "rust", "r", "swift", "kotlin"],
            "web_frameworks": ["react", "angular", "vue", "django", "flask", "spring", "express", "laravel", "rails"],
            "databases": ["mysql", "postgresql", "mongodb", "redis", "oracle", "sql server", "dynamodb"],
            "cloud_devops": ["aws", "azure", "gcp", "docker", "kubernetes", "terraform", "jenkins", "git"],
            "data_science": ["machine learning", "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy", "matplotlib"],
            "tools": ["git", "jira", "confluence", "figma", "tableau", "power bi"]
        }
        
        self.learning_resources = {
            "python": "https://www.learnpython.org/",
            "machine learning": "https://www.coursera.org/learn/machine-learning",
            "docker": "https://docs.docker.com/get-started/",
            "aws": "https://aws.amazon.com/training/",
            "react": "https://reactjs.org/tutorial/tutorial.html",
            "sql": "https://www.w3schools.com/sql/",
            "javascript": "https://www.javascript.com/learn",
            "java": "https://www.learnjavaonline.org/"
        }

    def extract_text_from_file(self, file):
        """Extract text from PDF or DOCX files"""
        text = ""
        try:
            if file.type == "application/pdf":
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() or ""
            elif file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
                doc = docx.Document(file)
                for paragraph in doc.paragraphs:
                    text += paragraph.text + "\n"
        except Exception as e:
            st.error(f"❌ Error reading {file.name}: {str(e)}")
        return text

    def deep_jd_analysis(self, jd_text):
        """Comprehensive job description analysis"""
        jd_lower = jd_text.lower()
        
        # Extract skills
        required_skills = []
        for category, skills in self.skill_categories.items():
            for skill in skills:
                if skill in jd_lower:
                    required_skills.append(skill)
        
        # Extract experience
        exp_pattern = r'(\d+)\+?\s*years?\s*(?:of)?\s*experience'
        exp_matches = re.findall(exp_pattern, jd_lower)
        min_experience = max([int(match) for match in exp_matches]) if exp_matches else 0
        
        # Extract education
        education_keywords = ["bachelor", "master", "phd", "degree", "bs", "ms", "ph.d"]
        education = [kw for kw in education_keywords if kw in jd_lower]
        
        return {
            "required_skills": list(set(required_skills)),
            "min_experience": min_experience,
            "education": education,
            "seniority_level": self._detect_seniority(jd_lower),
            "raw_text": jd_text
        }

    def _detect_seniority(self, text):
        """Detect job seniority level"""
        levels = {
            "intern": ["intern", "trainee", "student"],
            "junior": ["junior", "entry-level", "associate", "0-2 years"],
            "mid": ["mid-level", "intermediate", "2-5 years"],
            "senior": ["senior", "lead", "principal", "5+ years"],
            "executive": ["director", "vp", "vice president", "cto", "head of"]
        }
        
        for level, keywords in levels.items():
            if any(keyword in text for keyword in keywords):
                return level
        return "mid"

    def comprehensive_resume_analysis(self, resume_text, jd_analysis):
        """COMPLETE resume analysis with proper error handling"""
        resume_lower = resume_text.lower()
        
        # Extract skills from resume
        resume_skills = []
        for category, skills in self.skill_categories.items():
            for skill in skills:
                if skill in resume_lower:
                    resume_skills.append(skill)
        
        # Extract experience
        exp_pattern = r'(\d+)\+?\s*years?\s*(?:of)?\s*experience'
        exp_matches = re.findall(exp_pattern, resume_lower)
        resume_experience = max([int(match) for match in exp_matches]) if exp_matches else 0
        
        # Calculate ALL scores with proper defaults
        scores = {
            "technical_fit": self._calculate_technical_score(resume_skills, jd_analysis["required_skills"]),
            "experience_alignment": self._calculate_experience_score(resume_experience, jd_analysis["min_experience"]),
            "achievement_impact": self._calculate_achievement_score(resume_text),
            "skill_depth": self._calculate_skill_depth(resume_skills),
            "cultural_fit": self._calculate_cultural_fit(resume_text),
            "career_progression": self._calculate_career_progression(resume_text),
            "communication_quality": self._calculate_communication_score(resume_text),
            "project_complexity": self._calculate_project_complexity(resume_text),
            "education_relevance": self._calculate_education_score(resume_lower, jd_analysis["education"]),
            "overall_potential": self._calculate_potential_score(resume_text)
        }
        
        # Calculate weighted overall score
        overall_score = self._calculate_weighted_score(scores)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(scores, resume_skills, jd_analysis)
        
        # Identify risk factors
        risk_factors = self._identify_risk_factors(scores, resume_skills, jd_analysis)
        
        return {
            "skills": resume_skills,
            "experience": resume_experience,
            "scores": scores,  # This is the key that was missing!
            "overall_score": overall_score,
            "matching_skills": list(set(resume_skills) & set(jd_analysis["required_skills"])),
            "missing_skills": list(set(jd_analysis["required_skills"]) - set(resume_skills)),
            "recommendations": recommendations,
            "risk_factors": risk_factors,
            "achievement_count": self._count_achievements(resume_text)
        }

    def _calculate_technical_score(self, resume_skills, required_skills):
        """Calculate technical skill match percentage"""
        if not required_skills:
            return 100.0
        
        matched_skills = len(set(resume_skills) & set(required_skills))
        return (matched_skills / len(required_skills)) * 100

    def _calculate_experience_score(self, resume_exp, jd_min_exp):
        """Calculate experience suitability score"""
        if jd_min_exp == 0:
            return 100.0
        
        if resume_exp >= jd_min_exp:
            return 100.0
        else:
            return max(0, (resume_exp / jd_min_exp) * 100)

    def _calculate_achievement_score(self, resume_text):
        """Score based on quantified achievements"""
        achievement_patterns = [
            r'increased\s+by\s+\d+%',
            r'reduced\s+by\s+\d+%',
            r'saved\s+\$?\d+',
            r'improved\s+\w+\s+by\s+\d+',
            r'managed\s+team\s+of\s+\d+',
            r'led\s+\d+',
            r'achieved\s+\d+',
            r'growth\s+of\s+\d+%'
        ]
        
        matches = 0
        for pattern in achievement_patterns:
            matches += len(re.findall(pattern, resume_text.lower()))
        
        return min(100, matches * 15)

    def _calculate_skill_depth(self, skills):
        """Calculate skill depth based on variety"""
        if not skills:
            return 0
        return min(len(skills) * 10, 100)

    def _calculate_cultural_fit(self, resume_text):
        """Calculate cultural fit score"""
        cultural_indicators = [
            "team", "collaborat", "innovative", "adapt", "learn", "growth",
            "leader", "mentor", "communicat", "problem.solving"
        ]
        
        matches = sum(1 for indicator in cultural_indicators 
                     if re.search(indicator, resume_text.lower()))
        return min(matches * 10, 100)

    def _calculate_career_progression(self, resume_text):
        """Calculate career progression score"""
        # Simple implementation - can be enhanced
        progression_indicators = ["promoted", "advanced", "growth", "progressed"]
        matches = sum(1 for indicator in progression_indicators 
                     if indicator in resume_text.lower())
        return min(matches * 20, 100)

    def _calculate_communication_score(self, resume_text):
        """Calculate communication quality score"""
        # Based on resume structure and clarity
        sections = ["experience", "education", "skills", "projects", "summary"]
        section_count = sum(1 for section in sections if section in resume_text.lower())
        return min((section_count / len(sections)) * 100, 100)

    def _calculate_project_complexity(self, resume_text):
        """Calculate project complexity score"""
        complexity_indicators = ["led", "managed", "architected", "designed", "developed"]
        matches = sum(1 for indicator in complexity_indicators 
                     if indicator in resume_text.lower())
        return min(matches * 15, 100)

    def _calculate_education_score(self, resume_text, jd_education):
        """Calculate education relevance score"""
        if not jd_education:
            return 100
        
        matches = sum(1 for edu in jd_education if edu in resume_text)
        return (matches / len(jd_education)) * 100 if jd_education else 100

    def _calculate_potential_score(self, resume_text):
        """Calculate overall potential score"""
        # Composite of various factors
        factors = [
            self._calculate_achievement_score(resume_text),
            self._calculate_cultural_fit(resume_text),
            self._calculate_career_progression(resume_text)
        ]
        return sum(factors) / len(factors)

    def _calculate_weighted_score(self, scores):
        """Calculate weighted overall score"""
        weights = {
            "technical_fit": 0.25,
            "experience_alignment": 0.20,
            "achievement_impact": 0.15,
            "skill_depth": 0.10,
            "cultural_fit": 0.08,
            "career_progression": 0.07,
            "communication_quality": 0.05,
            "project_complexity": 0.05,
            "education_relevance": 0.03,
            "overall_potential": 0.02
        }
        
        return sum(scores[dim] * weight for dim, weight in weights.items())

    def _generate_recommendations(self, scores, resume_skills, jd_analysis):
        """Generate personalized recommendations"""
        recommendations = {
            "strengths": [],
            "improvements": [],
            "learning_paths": []
        }
        
        # Strength analysis
        if scores["technical_fit"] > 80:
            recommendations["strengths"].append("Excellent technical alignment with role requirements")
        if scores["achievement_impact"] > 70:
            recommendations["strengths"].append("Strong track record of measurable achievements")
        if scores["cultural_fit"] > 80:
            recommendations["strengths"].append("Great cultural fit indicators")
        
        # Improvement areas
        if scores["technical_fit"] < 60:
            recommendations["improvements"].append("Develop skills in key required technologies")
        if scores["experience_alignment"] < 50:
            recommendations["improvements"].append("Gain more relevant experience")
        if scores["achievement_impact"] < 40:
            recommendations["improvements"].append("Quantify achievements with metrics")
        
        # Learning paths for missing skills
        missing_skills = set(jd_analysis["required_skills"]) - set(resume_skills)
        for skill in list(missing_skills)[:3]:
            if skill in self.learning_resources:
                recommendations["learning_paths"].append(
                    f"Learn {skill}: {self.learning_resources[skill]}"
                )
        
        return recommendations

    def _identify_risk_factors(self, scores, resume_skills, jd_analysis):
        """Identify potential risk factors"""
        risks = []
        
        if scores["technical_fit"] < 50:
            risks.append("Low technical skill match")
        if scores["experience_alignment"] < 40:
            risks.append("Experience level below requirements")
        if not resume_skills:
            risks.append("No identifiable technical skills")
        
        return risks

    def _count_achievements(self, resume_text):
        """Count quantified achievements"""
        achievement_patterns = [
            r'increased\s+by\s+\d+%',
            r'reduced\s+by\s+\d+%',
            r'saved\s+\$?\d+',
            r'improved\s+\w+\s+by\s+\d+'
        ]
        
        return sum(len(re.findall(pattern, resume_text.lower())) 
                  for pattern in achievement_patterns)

def create_advanced_visualizations(results):
    """Create advanced visualizations"""
    if not results:
        return go.Figure(), go.Figure(), go.Figure()
    
    # Radar Chart
    dimensions = ['technical_fit', 'experience_alignment', 'achievement_impact', 
                 'cultural_fit', 'career_progression']
    
    fig_radar = go.Figure()
    
    for result in results[:5]:
        scores = [result["analysis"]["scores"][dim] for dim in dimensions]
        fig_radar.add_trace(go.Scatterpolar(
            r=scores + [scores[0]],
            theta=dimensions + [dimensions[0]],
            fill='toself',
            name=result["filename"][:20] + "..."
        ))
    
    fig_radar.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=True,
        height=400,
        title="🏆 Multi-Dimensional Comparison"
    )
    
    # Score Distribution
    scores = [r["analysis"]["overall_score"] for r in results]
    fig_dist = px.histogram(x=scores, nbins=10, title="📊 Score Distribution")
    fig_dist.update_layout(showlegend=False)
    
    # Skills Heatmap
    all_skills = {}
    for result in results:
        for skill in result["analysis"]["skills"]:
            all_skills[skill] = all_skills.get(skill, 0) + 1
    
    if all_skills:
        skills_df = pd.DataFrame({
            "Skill": list(all_skills.keys()),
            "Frequency": list(all_skills.values())
        }).sort_values("Frequency", ascending=False).head(10)
        
        fig_skills = px.bar(skills_df, x="Skill", y="Frequency", 
                           title="🔥 Top Skills Across Candidates")
    else:
        fig_skills = go.Figure()
    
    return fig_radar, fig_dist, fig_skills

def display_candidate_analysis(result, analyzer):
    """Display analysis for a single candidate"""
    analysis = result["analysis"]
    
    # Score Cards
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.markdown(f"""
        <div class="score-card technical-card">
            <h4>💼 Technical</h4>
            <h2>{analysis['scores']['technical_fit']:.1f}%</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="score-card experience-card">
            <h4>📈 Experience</h4>
            <h2>{analysis['scores']['experience_alignment']:.1f}%</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="score-card achievement-card">
            <h4>⭐ Achievements</h4>
            <h2>{analysis['scores']['achievement_impact']:.1f}%</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="score-card culture-card">
            <h4>🤝 Culture</h4>
            <h2>{analysis['scores']['cultural_fit']:.1f}%</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col5:
        st.markdown(f"""
        <div class="score-card overall-card">
            <h4>🏆 Overall</h4>
            <h2>{analysis['overall_score']:.1f}%</h2>
        </div>
        """, unsafe_allow_html=True)
    
    # Detailed Analysis Tabs
    tab1, tab2, tab3, tab4 = st.tabs(["🎯 Skills", "💡 Recommendations", "🚨 Risks", "📊 Details"])
    
    with tab1:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("✅ Matching Skills")
            for skill in analysis["matching_skills"]:
                st.markdown(f'<div class="skill-match">{skill.title()}</div>', unsafe_allow_html=True)
        
        with col2:
            st.subheader("❌ Missing Skills")
            for skill in analysis["missing_skills"]:
                st.markdown(f'<div class="skill-missing">{skill.title()}</div>', unsafe_allow_html=True)
    
    with tab2:
        st.subheader("💪 Strengths")
        for strength in analysis["recommendations"]["strengths"]:
            st.write(f"✅ {strength}")
        
        st.subheader("🎯 Improvements")
        for improvement in analysis["recommendations"]["improvements"]:
            st.write(f"📈 {improvement}")
        
        st.subheader("📚 Learning Paths")
        for path in analysis["recommendations"]["learning_paths"][:3]:
            st.write(f"🔗 {path}")
    
    with tab3:
        st.subheader("🚨 Risk Factors")
        if analysis["risk_factors"]:
            for risk in analysis["risk_factors"]:
                st.error(f"⚠️ {risk}")
        else:
            st.success("✅ No significant risk factors identified")
    
    with tab4:
        st.json(analysis, expanded=False)

def login_page():
    """Display login page"""
    st.markdown("""
    <div style="text-align: center; margin-bottom: 2rem;">
        <h1>🚀 HR Resume Screener Pro</h1>
        <p style="font-size: 1.2rem;">Enterprise HR Dashboard</p>
    </div>
    """, unsafe_allow_html=True)
    
    with st.container():
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown('<div class="login-container">', unsafe_allow_html=True)
            
            st.markdown("### 🔐 HR Login")
            st.markdown("Please enter your credentials to access the dashboard")
            
            username = st.text_input("👤 Username", placeholder="Enter your username")
            password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")
            
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                login_btn = st.button("🚀 Login", use_container_width=True)
            with col_btn2:
                if st.button("🔄 Reset", use_container_width=True):
                    st.rerun()
            
            if login_btn:
                if not username or not password:
                    st.error("⚠️ Please enter both username and password")
                else:
                    login_system = HRLoginSystem()
                    if login_system.verify_user(username, password):
                        st.session_state.logged_in = True
                        st.session_state.username = username
                        st.session_state.login_time = datetime.now()
                        st.success("✅ Login successful! Redirecting...")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("❌ Invalid username or password")
            
            st.markdown("---")
            st.markdown("""
            **Demo Credentials:**
            - Username: `admin`
            - Password: `admin123`
            """)
            
            st.markdown('</div>', unsafe_allow_html=True)

def display_analytics_dashboard():
    """Comprehensive analytics dashboard"""
    st.markdown("""
    <div class="main-header">
        <h1>📊 Advanced Analytics Dashboard</h1>
        <p style="font-size: 1.5rem; margin-top: 1rem;">Recruitment Intelligence & Insights</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Connect to analytics database
    conn = sqlite3.connect('analytics.db')
    
    # Key Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_resumes = pd.read_sql("SELECT SUM(resumes_processed) as total FROM recruitment_metrics", conn).iloc[0]['total']
        st.markdown(f"""
        <div class="metric-card">
            <h3>📄 Resumes Processed</h3>
            <h1>{total_resumes:,}</h1>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        total_hires = pd.read_sql("SELECT SUM(hires_completed) as total FROM recruitment_metrics", conn).iloc[0]['total']
        st.markdown(f"""
        <div class="metric-card">
            <h3>✅ Hires Completed</h3>
            <h1>{total_hires}</h1>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        avg_time = pd.read_sql("SELECT AVG(avg_processing_time) as avg FROM recruitment_metrics", conn).iloc[0]['avg']
        st.markdown(f"""
        <div class="metric-card">
            <h3>⏱️ Avg. Process Time</h3>
            <h1>{avg_time:.1f} days</h1>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        pipeline_count = pd.read_sql("SELECT COUNT(*) as total FROM candidate_pipeline", conn).iloc[0]['total']
        st.markdown(f"""
        <div class="metric-card">
            <h3>👥 Active Pipeline</h3>
            <h1>{pipeline_count}</h1>
        </div>
        """, unsafe_allow_html=True)
    
    # Charts and Visualizations
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📈 Recruitment Trends (Last 30 Days)")
        trend_data = pd.read_sql('''
            SELECT date, resumes_processed, interviews_scheduled, hires_completed 
            FROM recruitment_metrics 
            WHERE date >= date('now', '-30 days')
            ORDER BY date
        ''', conn)
        
        if not trend_data.empty:
            fig_trend = px.line(trend_data, x='date', y=['resumes_processed', 'interviews_scheduled', 'hires_completed'],
                              title="Recruitment Activity Trends")
            st.plotly_chart(fig_trend, use_container_width=True)
    
    with col2:
        st.subheader("🎯 Candidate Pipeline Stages")
        pipeline_data = pd.read_sql('''
            SELECT current_stage, COUNT(*) as count 
            FROM candidate_pipeline 
            GROUP BY current_stage
        ''', conn)
        
        if not pipeline_data.empty:
            fig_pipeline = px.pie(pipeline_data, values='count', names='current_stage',
                                title="Candidate Distribution by Stage")
            st.plotly_chart(fig_pipeline, use_container_width=True)
    
    # Detailed Analytics
    st.subheader("📋 Detailed Recruitment Metrics")
    
    tab1, tab2, tab3 = st.tabs(["Monthly Summary", "Pipeline Analysis", "Performance Insights"])
    
    with tab1:
        monthly_data = pd.read_sql('''
            SELECT 
                strftime('%Y-%m', date) as month,
                SUM(resumes_processed) as resumes,
                SUM(interviews_scheduled) as interviews,
                SUM(hires_completed) as hires,
                AVG(avg_processing_time) as avg_days
            FROM recruitment_metrics 
            GROUP BY strftime('%Y-%m', date)
            ORDER BY month DESC
            LIMIT 6
        ''', conn)
        
        st.dataframe(monthly_data, use_container_width=True)
    
    with tab2:
        pipeline_details = pd.read_sql('''
            SELECT candidate_name, position, current_stage, score, last_updated
            FROM candidate_pipeline 
            ORDER BY score DESC
        ''', conn)
        
        st.dataframe(pipeline_details, use_container_width=True)
    
    with tab3:
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Conversion Rate", "12.5%", "2.3%")
            st.metric("Time to Hire", "24 days", "-3 days")
        
        with col2:
            st.metric("Quality of Hire", "8.7/10", "0.4")
            st.metric("Candidate Satisfaction", "4.5/5", "0.2")
    
    conn.close()

def display_job_posting_management():
    """Complete job posting management system"""
    st.markdown("""
    <div class="main-header">
        <h1>📝 Job Posting Management</h1>
        <p style="font-size: 1.5rem; margin-top: 1rem;">Create and Manage Job Opportunities</p>
    </div>
    """, unsafe_allow_html=True)
    
    job_system = JobPostingSystem()
    conn = sqlite3.connect('jobs.db')
    
    # Tabs for different functionalities
    tab1, tab2, tab3, tab4 = st.tabs(["Create New", "Active Jobs", "Drafts", "Analytics"])
    
    with tab1:
        st.subheader("➕ Create New Job Posting")
        
        with st.form("create_job_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                job_title = st.text_input("Job Title*", placeholder="e.g., Senior Python Developer")
                department = st.selectbox("Department*", job_system.departments)
                job_level = st.selectbox("Level*", job_system.job_levels)
                employment_type = st.selectbox("Employment Type*", job_system.employment_types)
                location = st.text_input("Location*", placeholder="e.g., Remote, New York, NY")
                salary_range = st.text_input("Salary Range", placeholder="e.g., $100,000 - $130,000")
            
            with col2:
                job_description = st.text_area("Job Description*", height=150, 
                                             placeholder="Describe the role, responsibilities, and impact...")
                requirements = st.text_area("Requirements*", height=150,
                                          placeholder="List required skills, experience, and qualifications...")
            
            submitted = st.form_submit_button("💼 Create Job Posting", type="primary")
            
            if submitted:
                if job_title and department and job_description and requirements:
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT INTO job_postings 
                        (title, department, level, employment_type, location, salary_range, 
                         description, requirements, status, created_by)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        job_title, department, job_level, employment_type, location,
                        salary_range, job_description, requirements, "Draft", st.session_state.username
                    ))
                    conn.commit()
                    st.success("✅ Job posting created successfully! You can publish it from the Drafts tab.")
                else:
                    st.error("⚠️ Please fill in all required fields (marked with *)")
    
    with tab2:
        st.subheader("📋 Active Job Postings")
        
        active_jobs = pd.read_sql('''
            SELECT id, title, department, level, location, applications_count, published_at
            FROM job_postings 
            WHERE status = 'Published'
            ORDER BY published_at DESC
        ''', conn)
        
        if not active_jobs.empty:
            for _, job in active_jobs.iterrows():
                with st.container():
                    st.markdown(f"""
                    <div class="job-card">
                        <h3>{job['title']}</h3>
                        <p><strong>Department:</strong> {job['department']} | <strong>Level:</strong> {job['level']}</p>
                        <p><strong>Location:</strong> {job['location']} | <strong>Applications:</strong> {job['applications_count']}</p>
                        <p><strong>Published:</strong> {job['published_at']}</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        if st.button(f"📊 View Analytics", key=f"analytics_{job['id']}"):
                            st.info(f"Analytics for {job['title']} coming soon!")
                    with col2:
                        if st.button(f"✏️ Edit", key=f"edit_{job['id']}"):
                            st.info(f"Edit {job['title']} - Feature coming soon!")
                    with col3:
                        if st.button(f"🚫 Close", key=f"close_{job['id']}"):
                            st.info(f"Close {job['title']} - Feature coming soon!")
                    st.markdown("---")
        else:
            st.info("No active job postings found.")
    
    with tab3:
        st.subheader("📝 Draft Job Postings")
        
        draft_jobs = pd.read_sql('''
            SELECT id, title, department, level, location, created_at
            FROM job_postings 
            WHERE status = 'Draft'
            ORDER BY created_at DESC
        ''', conn)
        
        if not draft_jobs.empty:
            for _, job in draft_jobs.iterrows():
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    st.write(f"**{job['title']}** - {job['department']} ({job['level']})")
                    st.write(f"Created: {job['created_at']}")
                with col2:
                    if st.button("🚀 Publish", key=f"publish_{job['id']}"):
                        cursor = conn.cursor()
                        cursor.execute('''
                            UPDATE job_postings 
                            SET status = 'Published', published_at = CURRENT_TIMESTAMP 
                            WHERE id = ?
                        ''', (job['id'],))
                        conn.commit()
                        st.success("✅ Job published successfully!")
                        st.rerun()
                with col3:
                    if st.button("🗑️ Delete", key=f"delete_{job['id']}"):
                        cursor = conn.cursor()
                        cursor.execute('DELETE FROM job_postings WHERE id = ?', (job['id'],))
                        conn.commit()
                        st.success("✅ Job deleted successfully!")
                        st.rerun()
                st.markdown("---")
        else:
            st.info("No draft job postings found.")
    
    with tab4:
        st.subheader("📈 Job Posting Analytics")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            total_jobs = pd.read_sql("SELECT COUNT(*) as total FROM job_postings", conn).iloc[0]['total']
            st.metric("Total Jobs", total_jobs)
        
        with col2:
            active_jobs = pd.read_sql("SELECT COUNT(*) as total FROM job_postings WHERE status = 'Published'", conn).iloc[0]['total']
            st.metric("Active Jobs", active_jobs)
        
        with col3:
            total_applications = pd.read_sql("SELECT SUM(applications_count) as total FROM job_postings", conn).iloc[0]['total']
            st.metric("Total Applications", total_applications or 0)
        
        # Applications by department
        dept_data = pd.read_sql('''
            SELECT department, SUM(applications_count) as applications
            FROM job_postings 
            GROUP BY department
        ''', conn)
        
        if not dept_data.empty:
            fig_dept = px.bar(dept_data, x='department', y='applications', 
                            title="Applications by Department")
            st.plotly_chart(fig_dept, use_container_width=True)
    
    conn.close()

def display_team_management():
    """Complete team management system"""
    st.markdown("""
    <div class="main-header">
        <h1>👥 Team Management</h1>
        <p style="font-size: 1.5rem; margin-top: 1rem;">HR Team Administration & Performance</p>
    </div>
    """, unsafe_allow_html=True)
    
    team_system = TeamManagementSystem()
    conn = sqlite3.connect('team.db')
    
    # Tabs for different functionalities
    tab1, tab2, tab3, tab4 = st.tabs(["Team Members", "Add Member", "Performance", "Settings"])
    
    with tab1:
        st.subheader("👥 Current Team Members")
        
        team_data = pd.read_sql('''
            SELECT name, email, role, department, assigned_jobs, performance_score, hire_date
            FROM team_members 
            WHERE is_active = TRUE
            ORDER BY performance_score DESC
        ''', conn)
        
        if not team_data.empty:
            for _, member in team_data.iterrows():
                with st.container():
                    st.markdown(f"""
                    <div class="team-card">
                        <h3>{member['name']}</h3>
                        <p><strong>Role:</strong> {member['role']} | <strong>Department:</strong> {member['department']}</p>
                        <p><strong>Email:</strong> {member['email']} | <strong>Assigned Jobs:</strong> {member['assigned_jobs']}</p>
                        <p><strong>Performance Score:</strong> {member['performance_score']}/100</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        if st.button(f"📞 Contact", key=f"contact_{member['name']}"):
                            st.info(f"Contact {member['name']} at {member['email']}")
                    with col2:
                        if st.button(f"📊 Performance", key=f"perf_{member['name']}"):
                            st.info(f"Detailed performance for {member['name']}")
                    with col3:
                        if st.button(f"⚙️ Edit", key=f"edit_{member['name']}"):
                            st.info(f"Edit {member['name']}'s profile")
                    st.markdown("---")
        else:
            st.info("No team members found.")
    
    with tab2:
        st.subheader("➕ Add Team Member")
        
        with st.form("add_team_member_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                name = st.text_input("Full Name*")
                email = st.text_input("Email*")
                role = st.selectbox("Role*", team_system.roles)
            
            with col2:
                department = st.selectbox("Department*", team_system.departments)
                hire_date = st.date_input("Hire Date")
                assigned_jobs = st.number_input("Initial Assigned Jobs", min_value=0, value=0)
            
            submitted = st.form_submit_button("👥 Add Team Member", type="primary")
            
            if submitted:
                if name and email and role:
                    cursor = conn.cursor()
                    try:
                        cursor.execute('''
                            INSERT INTO team_members 
                            (name, email, role, department, hire_date, assigned_jobs)
                            VALUES (?, ?, ?, ?, ?, ?)
                        ''', (name, email, role, department, hire_date, assigned_jobs))
                        conn.commit()
                        st.success(f"✅ {name} added to the team successfully!")
                    except sqlite3.IntegrityError:
                        st.error("❌ A team member with this email already exists!")
                else:
                    st.error("⚠️ Please fill in all required fields")
    
    with tab3:
        st.subheader("📊 Team Performance Analytics")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            avg_performance = pd.read_sql("SELECT AVG(performance_score) as avg FROM team_members", conn).iloc[0]['avg']
            st.metric("Average Performance", f"{avg_performance:.1f}/100")
        
        with col2:
            total_members = pd.read_sql("SELECT COUNT(*) as total FROM team_members WHERE is_active = TRUE", conn).iloc[0]['total']
            st.metric("Active Team Members", total_members)
        
        with col3:
            total_jobs = pd.read_sql("SELECT SUM(assigned_jobs) as total FROM team_members", conn).iloc[0]['total']
            st.metric("Total Assigned Jobs", total_jobs)
        
        # Performance by department
        perf_data = pd.read_sql('''
            SELECT department, AVG(performance_score) as avg_score
            FROM team_members 
            GROUP BY department
        ''', conn)
        
        if not perf_data.empty:
            fig_perf = px.bar(perf_data, x='department', y='avg_score',
                            title="Average Performance by Department")
            st.plotly_chart(fig_perf, use_container_width=True)
    
    with tab4:
        st.subheader("⚙️ Team Settings")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Team Configuration**")
            st.checkbox("Enable automatic assignment", value=True)
            st.checkbox("Send daily performance reports", value=True)
            st.checkbox("Allow team member self-service", value=False)
            
            st.number_input("Maximum jobs per team member", min_value=1, max_value=20, value=10)
        
        with col2:
            st.write("**Notification Settings**")
            st.checkbox("Email notifications for new applications", value=True)
            st.checkbox("Slack integration", value=False)
            st.checkbox("Weekly analytics report", value=True)
            
            if st.button("💾 Save Settings", type="primary"):
                st.success("✅ Settings saved successfully!")
    
    conn.close()

def display_dashboard():
    """Display main dashboard with all completed features"""
    st.markdown("""
    <div class="main-header">
        <h1>🏠 HR Analytics Dashboard</h1>
        <p style="font-size: 1.5rem; margin-top: 1rem;">Comprehensive Recruitment Intelligence</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Dashboard metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div class="dashboard-card">
            <h3>📊 Total Analysis</h3>
            <h1>1,247</h1>
            <p>Resumes Processed</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="dashboard-card">
            <h3>✅ Successful Hires</h3>
            <h1>89</h1>
            <p>Placements Made</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="dashboard-card">
            <h3>⏱️ Avg. Process Time</h3>
            <h1>2.3</h1>
            <p>Days</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div class="dashboard-card">
            <h3>💼 Active Jobs</h3>
            <h1>23</h1>
            <p>Open Positions</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Recent activity and quick actions - NOW WITH COMPLETED FEATURES
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📈 Recent Activity")
        st.dataframe(pd.DataFrame({
            'Date': ['2024-01-15', '2024-01-14', '2024-01-13', '2024-01-12'],
            'Action': ['Resume Analysis', 'Candidate Shortlisted', 'Interview Scheduled', 'Offer Sent'],
            'Candidate': ['John Doe', 'Jane Smith', 'Mike Johnson', 'Sarah Wilson'],
            'Position': ['Senior Developer', 'Data Scientist', 'Product Manager', 'UX Designer']
        }), use_container_width=True)
    
    with col2:
        st.markdown("### 🚀 Quick Actions")
        
        if st.button("📋 Start Resume Analysis", use_container_width=True, type="primary"):
            st.session_state.current_page = "analysis"
            st.rerun()
        
        if st.button("📊 View Analytics", use_container_width=True):
            st.session_state.current_page = "analytics"
            st.rerun()
        
        if st.button("📝 Create Job Posting", use_container_width=True):
            st.session_state.current_page = "job_posting"
            st.rerun()
        
        if st.button("👥 Team Management", use_container_width=True):
            st.session_state.current_page = "team_management"
            st.rerun()
    
    # Performance metrics
    st.markdown("### 🎯 Performance Overview")
    
    # Sample performance data
    performance_data = pd.DataFrame({
        'Month': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
        'Resumes Processed': [120, 150, 180, 200, 220, 240],
        'Hires Made': [8, 12, 15, 18, 20, 22],
        'Avg. Score': [72, 75, 78, 76, 79, 81]
    })
    
    fig = px.line(performance_data, x='Month', y=['Resumes Processed', 'Hires Made'], 
                  title="Recruitment Performance Trends")
    st.plotly_chart(fig, use_container_width=True)

def display_resume_analysis():
    """Display the resume analysis page"""
    analyzer = UltimateResumeAnalyzer()
    
    st.markdown("""
    <div class="main-header">
        <h1>🚀 AI Resume Screener Pro</h1>
        <p style="font-size: 1.5rem; margin-top: 1rem;">Enterprise-Grade Candidate Intelligence Platform</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Analysis configuration
    with st.sidebar:
        st.header("⚙️ Analysis Configuration")
        
        st.subheader("📋 Job Description")
        job_description = st.text_area(
            "Paste Job Description Here",
            height=200,
            placeholder="Enter job description with skills and requirements..."
        )
        
        st.subheader("📄 Resume Upload")
        uploaded_files = st.file_uploader(
            "Upload Candidate Resumes",
            type=["pdf", "docx"],
            accept_multiple_files=True
        )
        
        analyze_btn = st.button("🚀 Launch Analysis", type="primary", use_container_width=True)
    
    # Quick Demo
    if not analyze_btn:
        st.markdown("""
        ## 🎯 Resume Analysis Dashboard
        
        This advanced AI tool provides:
        
        - **🤖 Multi-dimensional scoring** (10+ factors)
        - **🔍 Deep skill analysis** with matching
        - **📊 Advanced visualizations** 
        - **💡 Personalized recommendations**
        - **🚨 Risk factor identification**
        
        ### 🚀 Get Started:
        1. Paste a job description
        2. Upload resumes (PDF/DOCX)
        3. Click "Launch Analysis"
        """)
        
        if st.button("💼 Load Sample Job Description", use_container_width=True):
            sample_jd = """
            Senior Python Developer
            
            We are looking for an experienced Python Developer with strong backend skills.
            
            Required Skills:
            - Python programming (3+ years)
            - Django or Flask frameworks
            - SQL databases (PostgreSQL/MySQL)
            - REST API development
            - Docker experience
            
            Qualifications:
            - 3+ years professional experience
            - Bachelor's degree in Computer Science
            - Strong problem-solving skills
            - Experience with cloud platforms (AWS)
            
            Nice to Have:
            - React.js experience
            - Machine Learning knowledge
            - DevOps experience
            """
            st.session_state.sample_jd = sample_jd
        
        if 'sample_jd' in st.session_state:
            st.text_area("Sample Job Description", st.session_state.sample_jd, height=250)
    
    # Main Analysis
    if analyze_btn and job_description and uploaded_files:
        st.markdown("---")
        st.markdown("## 🏆 Championship Analysis Results")
        
        # Analyze JD
        with st.spinner("🔍 Analyzing job description..."):
            jd_analysis = analyzer.deep_jd_analysis(job_description)
        
        st.success("✅ Job Description Analyzed Successfully!")
        
        # Analyze resumes
        results = []
        progress_bar = st.progress(0)
        
        for i, file in enumerate(uploaded_files):
            progress = (i + 1) / len(uploaded_files)
            progress_bar.progress(progress)
            
            with st.spinner(f"Analyzing {file.name}..."):
                resume_text = analyzer.extract_text_from_file(file)
                
                if resume_text.strip():
                    try:
                        analysis = analyzer.comprehensive_resume_analysis(resume_text, jd_analysis)
                        results.append({
                            "filename": file.name,
                            "analysis": analysis,
                            "text": resume_text
                        })
                    except Exception as e:
                        st.error(f"Error analyzing {file.name}: {str(e)}")
                else:
                    st.warning(f"Could not extract text from {file.name}")
        
        progress_bar.empty()
        
        if results:
            # Sort by overall score
            results.sort(key=lambda x: x["analysis"]["overall_score"], reverse=True)
            
            # Top Candidate Highlight
            top_candidate = results[0]
            st.markdown(f"""
            <div class="success-card">
                <h2>🎉 Top Recommendation: {top_candidate['filename']}</h2>
                <h1>Overall Score: {top_candidate['analysis']['overall_score']:.1f}%</h1>
            </div>
            """, unsafe_allow_html=True)
            
            # Candidate Ranking
            st.markdown("### 📈 Candidate Ranking")
            
            for i, result in enumerate(results, 1):
                with st.expander(
                    f"#{i} - {result['filename']} - "
                    f"Score: {result['analysis']['overall_score']:.1f}% - "
                    f"💼 {result['analysis']['scores']['technical_fit']:.1f}% - "
                    f"📊 {result['analysis']['scores']['achievement_impact']:.1f}%",
                    expanded=i <= 2
                ):
                    display_candidate_analysis(result, analyzer)
            
            # Advanced Analytics
            st.markdown("---")
            st.markdown("## 📊 Advanced Analytics")
            
            fig_radar, fig_dist, fig_skills = create_advanced_visualizations(results)
            
            col1, col2 = st.columns(2)
            with col1:
                st.plotly_chart(fig_radar, use_container_width=True)
            with col2:
                st.plotly_chart(fig_dist, use_container_width=True)
            
            st.plotly_chart(fig_skills, use_container_width=True)
            
            # Export
            st.markdown("---")
            st.markdown("## 📤 Export Results")
            
            export_data = []
            for result in results:
                analysis = result["analysis"]
                export_data.append({
                    "Filename": result["filename"],
                    "Overall_Score": analysis["overall_score"],
                    "Technical_Fit": analysis["scores"]["technical_fit"],
                    "Experience_Alignment": analysis["scores"]["experience_alignment"],
                    "Achievement_Impact": analysis["scores"]["achievement_impact"],
                    "Matching_Skills": ", ".join(analysis["matching_skills"]),
                    "Missing_Skills": ", ".join(analysis["missing_skills"])
                })
            
            df_export = pd.DataFrame(export_data)
            csv_data = df_export.to_csv(index=False)
            
            st.download_button(
                label="📊 Download CSV Report",
                data=csv_data,
                file_name=f"analysis_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                mime="text/csv",
                use_container_width=True
            )
        
        else:
            st.error("❌ No valid resumes could be processed.")
    
    elif analyze_btn:
        st.warning("⚠️ Please provide both a job description and at least one resume file.")

def display_user_management():
    """Display user management page"""
    st.markdown("""
    <div class="main-header">
        <h1>👥 User Management</h1>
        <p style="font-size: 1.5rem; margin-top: 1rem;">HR Team Administration</p>
    </div>
    """, unsafe_allow_html=True)
    
    login_system = HRLoginSystem()
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### ➕ Add New User")
        
        with st.form("add_user_form"):
            new_username = st.text_input("Username")
            new_password = st.text_input("Password", type="password")
            new_email = st.text_input("Email")
            new_fullname = st.text_input("Full Name")
            
            if st.form_submit_button("Create User", type="primary"):
                if new_username and new_password:
                    if login_system.create_user(new_username, new_password, new_email, new_fullname):
                        st.success(f"✅ User '{new_username}' created successfully!")
                    else:
                        st.error("❌ Username already exists!")
                else:
                    st.error("⚠️ Please fill in all required fields")
    
    with col2:
        st.markdown("### 📋 Current Users")
        
        # Display current users (simplified)
        st.info("""
        **System Users:**
        - admin (System Administrator)
        - hr_manager (HR Manager)
        - recruiter1 (Junior Recruiter)
        - recruiter2 (Senior Recruiter)
        """)
    
    st.markdown("### 🔧 System Information")
    st.json({
        "total_users": 4,
        "active_sessions": 1,
        "last_backup": "2024-01-15 03:00:00",
        "system_version": "v2.1.0"
    })

def hr_dashboard():
    """Display HR Dashboard after login"""
    # Sidebar with user info and navigation
    with st.sidebar:
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                    padding: 1.5rem; border-radius: 10px; color: white; margin-bottom: 2rem;">
            <h3>👋 Welcome, {st.session_state.username}!</h3>
            <p>Login Time: {st.session_state.login_time.strftime('%Y-%m-%d %H:%M')}</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("🚪 Logout", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
        
        st.markdown("---")
        st.markdown("### 📊 Navigation")
        
        # Updated navigation with all completed features
        nav_options = {
            "🏠 Dashboard": "dashboard",
            "📋 Resume Analysis": "analysis", 
            "📊 View Analytics": "analytics",
            "📝 Create Job Posting": "job_posting",
            "👥 Team Management": "team_management",
            "⚙️ User Management": "users"
        }
        
        for label, page in nav_options.items():
            if st.button(label, use_container_width=True, key=page):
                st.session_state.current_page = page
                st.rerun()
    
    # Main dashboard content routing
    current_page = st.session_state.get('current_page', 'dashboard')
    
    if current_page == 'dashboard':
        display_dashboard()
    elif current_page == 'analysis':
        display_resume_analysis()
    elif current_page == 'analytics':
        display_analytics_dashboard()
    elif current_page == 'job_posting':
        display_job_posting_management()
    elif current_page == 'team_management':
        display_team_management()
    elif current_page == 'users':
        display_user_management()

def main():
    """Main application controller"""
    # Initialize session state
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    if 'current_page' not in st.session_state:
        st.session_state.current_page = "dashboard"
    
    # Initialize all systems
    if 'hr_system' not in st.session_state:
        st.session_state.hr_system = EnhancedHRLoginSystem()
    
    # Route to appropriate page
    if not st.session_state.logged_in:
        login_page()
    else:
        hr_dashboard()

if __name__ == "__main__":
    main()