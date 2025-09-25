from fastapi import FastAPI, HTTPException, Depends, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import requests
import os
from datetime import datetime
import base64
import re
import secrets

# FastAPI app with automatic Swagger documentation
app = FastAPI(
    title="Git Checker API",
    description="A comprehensive API for exploring GitHub and GitLab repositories",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Pydantic models for request/response validation
class SearchQuery(BaseModel):
    q: str
    language: Optional[str] = None
    sort: str = "stars"
    size: Optional[str] = None

class Repository(BaseModel):
    name: str
    full_name: str
    description: Optional[str]
    html_url: str
    stargazers_count: int
    forks_count: int
    language: Optional[str]
    created_at: str
    updated_at: str

class UserInfo(BaseModel):
    login: str
    name: str
    avatar_url: str

class AuthResponse(BaseModel):
    logged_in: bool
    user: Optional[UserInfo] = None

class SearchResults(BaseModel):
    query: str
    filters: dict
    results: dict

class RepositorySummary(BaseModel):
    repository: Repository
    tech_stack: List[str]
    recent_commits: int
    last_commit: Optional[str]

# GitHub OAuth Configuration
GITHUB_CLIENT_ID = "Ov23liGzTV398wDZvd4w"
GITHUB_CLIENT_SECRET = "95a0dd6b91ed5af65a5bad022c05eecd5c0dc11f"

# Import your existing GitHubExplorer class here
# (You would copy the GitHubExplorer class from your Flask app)

# API Endpoints with automatic Swagger documentation
@app.get("/api/v1/search/repositories", 
         response_model=SearchResults,
         summary="Search GitHub repositories",
         description="Search GitHub repositories with advanced filters including language, size, and sorting options")
async def search_repositories(
    q: str = Query(..., description="Search query"),
    language: Optional[str] = Query(None, description="Programming language filter"),
    sort: str = Query("stars", description="Sort by: stars, forks, updated, created"),
    size: Optional[str] = Query(None, description="Repository size: small, medium, large")
):
    """
    Search GitHub repositories with advanced filtering options.
    
    - **q**: Search query (required)
    - **language**: Filter by programming language (optional)
    - **sort**: Sort results by stars, forks, updated, or created (default: stars)
    - **size**: Filter by repository size - small (<1MB), medium (1-10MB), large (>10MB)
    """
    if not q:
        raise HTTPException(status_code=400, detail="Query parameter required")
    
    # Build search query with filters
    search_query = q
    if language:
        search_query += f' language:{language}'
    if size == 'small':
        search_query += ' size:<1000'
    elif size == 'medium':
        search_query += ' size:1000..10000'
    elif size == 'large':
        search_query += ' size:>10000'
    
    # Use your existing GitHubExplorer
    # github_explorer = GitHubExplorer()
    # results = github_explorer.search_repositories(search_query, sort)
    
    # Mock response for now
    results = {"items": [], "total_count": 0}
    
    return SearchResults(
        query=q,
        filters={"language": language, "size": size, "sort": sort},
        results=results
    )

@app.get("/api/v1/repositories/{owner}/{repo}",
         response_model=Repository,
         summary="Get repository information",
         description="Get detailed information about a specific GitHub repository")
async def get_repository(owner: str, repo: str):
    """
    Get detailed information about a GitHub repository.
    
    - **owner**: Repository owner username
    - **repo**: Repository name
    """
    # Use your existing GitHubExplorer
    # github_explorer = GitHubExplorer()
    # repo_info = github_explorer.get_repo_info(owner, repo)
    
    # Mock response for now
    repo_info = None
    
    if not repo_info:
        raise HTTPException(status_code=404, detail="Repository not found")
    
    return Repository(**repo_info)

@app.get("/api/v1/repositories/{owner}/{repo}/summary",
         response_model=RepositorySummary,
         summary="Get repository summary",
         description="Get repository summary with tech stack analysis and recent activity")
async def get_repository_summary(owner: str, repo: str):
    """
    Get comprehensive repository summary including tech stack and activity.
    
    - **owner**: Repository owner username
    - **repo**: Repository name
    """
    # Use your existing GitHubExplorer
    # Implementation would go here
    
    raise HTTPException(status_code=501, detail="Not implemented yet")

@app.get("/api/v1/auth/user",
         response_model=AuthResponse,
         summary="Get current user",
         description="Get information about the currently authenticated user")
async def get_current_user(request: Request):
    """
    Get information about the currently authenticated user.
    Returns login status and user details if authenticated.
    """
    # Implementation would check session/JWT token
    return AuthResponse(logged_in=False)

# Web routes (HTML pages)
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/search", response_class=HTMLResponse)
async def search_page(request: Request):
    return templates.TemplateResponse("search.html", {"request": request})

@app.get("/gitlab", response_class=HTMLResponse)
async def gitlab_page(request: Request):
    return templates.TemplateResponse("gitlab.html", {"request": request})

# OAuth routes
@app.get("/login")
async def login():
    """Redirect to GitHub OAuth"""
    state = secrets.token_urlsafe(32)
    # In a real app, you'd store state in session/database
    
    params = {
        'client_id': GITHUB_CLIENT_ID,
        'redirect_uri': 'http://localhost:8000/callback',
        'scope': 'user:email,public_repo',
        'state': state
    }
    
    auth_url = f"https://github.com/login/oauth/authorize?" + "&".join([f"{k}={v}" for k, v in params.items()])
    return RedirectResponse(auth_url)

@app.get("/callback")
async def oauth_callback(code: str, state: str):
    """Handle GitHub OAuth callback"""
    # Implementation would handle OAuth flow
    return RedirectResponse("/")

@app.get("/logout")
async def logout():
    """Logout user"""
    return RedirectResponse("/")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
