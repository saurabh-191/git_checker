from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_restx import Api, Resource, fields, Namespace
import requests
import os
from datetime import datetime
import base64
import re
from urllib.parse import urlparse

app = Flask(__name__)
CORS(app)  # Enable CORS for API integrations

# Swagger API Documentation
api = Api(app, 
    version='1.0', 
    title='Git Checker API',
    description='A comprehensive API for exploring GitHub and GitLab repositories',
    doc='/docs/',
    prefix='/api/v1'
)

# API Namespaces
search_ns = Namespace('search', description='Repository search operations')
repo_ns = Namespace('repositories', description='Repository information operations')

api.add_namespace(search_ns)
api.add_namespace(repo_ns)

# API Models for documentation
search_model = api.model('SearchQuery', {
    'q': fields.String(required=True, description='Search query'),
    'language': fields.String(description='Programming language filter'),
    'sort': fields.String(description='Sort by: stars, forks, updated, created'),
    'size': fields.String(description='Repository size: small, medium, large')
})

repo_model = api.model('Repository', {
    'name': fields.String(description='Repository name'),
    'full_name': fields.String(description='Full repository name (owner/repo)'),
    'description': fields.String(description='Repository description'),
    'html_url': fields.String(description='Repository URL'),
    'stargazers_count': fields.Integer(description='Number of stars'),
    'forks_count': fields.Integer(description='Number of forks'),
    'language': fields.String(description='Primary programming language')
})

# GitHub API configuration
GITHUB_API_BASE = "https://api.github.com"

class GitHubExplorer:
    def __init__(self, token=None):
        self.token = token
        self.headers = {
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'GitChecker-App'
        }
        if token:
            self.headers['Authorization'] = f'token {token}'
        
        # Tech stack detection patterns
        self.tech_patterns = {
            'package.json': ['Node.js', 'JavaScript', 'npm'],
            'requirements.txt': ['Python', 'pip'],
            'Pipfile': ['Python', 'pipenv'],
            'setup.py': ['Python'],
            'pom.xml': ['Java', 'Maven'],
            'build.gradle': ['Java', 'Gradle'],
            'Cargo.toml': ['Rust', 'Cargo'],
            'go.mod': ['Go'],
            'composer.json': ['PHP', 'Composer'],
            'Gemfile': ['Ruby', 'Bundler'],
            'Dockerfile': ['Docker'],
            'docker-compose.yml': ['Docker', 'Docker Compose'],
            'yarn.lock': ['Node.js', 'Yarn'],
            'package-lock.json': ['Node.js', 'npm'],
            '.gitignore': [],
            'README.md': [],
            'CMakeLists.txt': ['C++', 'CMake'],
            'Makefile': ['C/C++', 'Make'],
            'tsconfig.json': ['TypeScript'],
            'angular.json': ['Angular', 'TypeScript'],
            'vue.config.js': ['Vue.js'],
            'next.config.js': ['Next.js', 'React'],
            'nuxt.config.js': ['Nuxt.js', 'Vue.js'],
            'webpack.config.js': ['Webpack'],
            'gulpfile.js': ['Gulp'],
            'gruntfile.js': ['Grunt']
        }
    
    def parse_github_url(self, url):
        """Parse GitHub URL to extract owner and repo"""
        # Handle different GitHub URL formats
        patterns = [
            r'github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$',  # https://github.com/owner/repo or https://github.com/owner/repo.git
            r'github\.com/([^/]+)/([^/]+)/.*',  # https://github.com/owner/repo/anything
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                owner, repo = match.groups()
                # Remove .git suffix if present
                if repo.endswith('.git'):
                    repo = repo[:-4]
                return owner, repo
        
        return None, None
    
    def get_repo_info(self, owner, repo):
        """Get basic repository information"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}"
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            return response.json()
        return None
    
    def get_commits(self, owner, repo, branch='main', per_page=30):
        """Get commit history"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/commits"
        params = {'sha': branch, 'per_page': per_page}
        response = requests.get(url, headers=self.headers, params=params)
        if response.status_code == 200:
            return response.json()
        return []
    
    def get_branches(self, owner, repo):
        """Get all branches"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/branches"
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            return response.json()
        return []
    
    def get_tree(self, owner, repo, sha='main'):
        """Get repository tree structure"""
        # First try with 'main' branch
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/git/trees/{sha}"
        params = {'recursive': 1}
        response = requests.get(url, headers=self.headers, params=params)
        
        if response.status_code == 200:
            return response.json()
        
        # If 'main' fails, try 'master' branch
        if sha == 'main':
            url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/git/trees/master"
            response = requests.get(url, headers=self.headers, params=params)
            if response.status_code == 200:
                return response.json()
        
        # If both fail, try to get the default branch from repo info
        repo_info = self.get_repo_info(owner, repo)
        if repo_info and repo_info.get('default_branch'):
            default_branch = repo_info['default_branch']
            if default_branch != sha:  # Avoid infinite recursion
                url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/git/trees/{default_branch}"
                response = requests.get(url, headers=self.headers, params=params)
                if response.status_code == 200:
                    return response.json()
        
        # If all else fails, try getting contents from root
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents"
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            contents = response.json()
            # Convert contents format to tree format
            tree_items = []
            for item in contents:
                tree_items.append({
                    'path': item['name'],
                    'type': 'tree' if item['type'] == 'dir' else 'blob',
                    'sha': item.get('sha', ''),
                    'size': item.get('size', 0)
                })
            return {'tree': tree_items}
        
        return None
    
    def get_file_content(self, owner, repo, path, ref='main'):
        """Get file content"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}"
        params = {'ref': ref}
        response = requests.get(url, headers=self.headers, params=params)
        if response.status_code == 200:
            data = response.json()
            if data.get('content'):
                content = base64.b64decode(data['content']).decode('utf-8')
                return content
        return None
    
    def get_contributors(self, owner, repo):
        """Get repository contributors"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contributors"
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            return response.json()
        return []
    
    def create_notification_issue(self, owner, repo, visitor_info):
        """Create an issue to notify repository owner about visitor access"""
        return {'error': 'GitHub authentication required for creating issues'}
    
    def detect_tech_stack(self, owner, repo):
        """Detect technology stack based on files and languages"""
        tech_stack = set()
        
        # Get repository languages
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/languages"
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            languages = response.json()
            tech_stack.update(languages.keys())
        
        # Get root directory contents to check for config files
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents"
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            contents = response.json()
            for item in contents:
                filename = item['name'].lower()
                for pattern, techs in self.tech_patterns.items():
                    if pattern.lower() in filename:
                        tech_stack.update(techs)
        
        return list(tech_stack)
    
    def get_repository_analytics(self, owner, repo):
        """Get comprehensive repository analytics"""
        analytics = {}
        
        # Basic repo info
        repo_info = self.get_repo_info(owner, repo)
        if not repo_info:
            return None
            
        # Commit activity analysis
        commits = self.get_commits(owner, repo, per_page=100)
        analytics['commit_activity'] = self._analyze_commit_activity(commits)
        
        # Contributor analysis
        contributors = self.get_contributors(owner, repo)
        analytics['contributor_stats'] = self._analyze_contributors(contributors)
        
        # Repository health score
        analytics['health_score'] = self._calculate_health_score(repo_info, commits, contributors)
        
        # Code quality metrics
        analytics['code_metrics'] = self._analyze_code_metrics(owner, repo)
        
        return analytics
    
    def _analyze_commit_activity(self, commits):
        """Analyze commit patterns and frequency"""
        if not commits:
            return {'total': 0, 'recent_activity': 'Low', 'frequency': []}
        
        from collections import defaultdict
        import datetime as dt
        
        # Group commits by date
        commit_dates = defaultdict(int)
        for commit in commits:
            date = commit['commit']['author']['date'][:10]  # YYYY-MM-DD
            commit_dates[date] += 1
        
        # Calculate activity level
        now = dt.datetime.now(dt.timezone.utc)
        recent_commits = 0
        for commit in commits:
            commit_date = dt.datetime.fromisoformat(commit['commit']['author']['date'].replace('Z', '+00:00'))
            if (now - commit_date).days <= 30:
                recent_commits += 1
        
        activity_level = 'High' if recent_commits > 10 else 'Medium' if recent_commits > 3 else 'Low'
        
        return {
            'total': len(commits),
            'recent_activity': activity_level,
            'recent_commits_30d': recent_commits,
            'frequency': dict(list(commit_dates.items())[-30:])  # Last 30 days
        }
    
    def _analyze_contributors(self, contributors):
        """Analyze contributor distribution and activity"""
        if not contributors:
            return {'total': 0, 'distribution': 'N/A'}
        
        total_contributions = sum(c['contributions'] for c in contributors)
        top_contributor_ratio = contributors[0]['contributions'] / total_contributions if contributors else 0
        
        distribution = 'Concentrated' if top_contributor_ratio > 0.7 else 'Balanced'
        
        return {
            'total': len(contributors),
            'distribution': distribution,
            'top_contributor_ratio': round(top_contributor_ratio, 2),
            'total_contributions': total_contributions
        }
    
    def _calculate_health_score(self, repo_info, commits, contributors):
        """Calculate repository health score (0-100)"""
        score = 0
        
        # Documentation (README, description)
        if repo_info.get('description'):
            score += 15
        if any(f.get('name', '').lower() == 'readme.md' for f in self._get_root_files(repo_info['owner']['login'], repo_info['name'])):
            score += 15
        
        # Activity (recent commits)
        if commits:
            import datetime as dt
            now = dt.datetime.now(dt.timezone.utc)
            recent_commits = 0
            for commit in commits:
                commit_date = dt.datetime.fromisoformat(commit['commit']['author']['date'].replace('Z', '+00:00'))
                if (now - commit_date).days <= 90:
                    recent_commits += 1
            score += min(20, recent_commits * 2)
        
        # Community (stars, forks, contributors)
        score += min(15, repo_info.get('stargazers_count', 0) // 10)
        score += min(10, repo_info.get('forks_count', 0) // 5)
        score += min(15, len(contributors) * 3)
        
        # Issues management
        if repo_info.get('has_issues') and repo_info.get('open_issues_count', 0) < 50:
            score += 10
        
        return min(100, score)
    
    def _analyze_code_metrics(self, owner, repo):
        """Analyze code structure and quality indicators"""
        tree = self.get_tree(owner, repo)
        if not tree or 'tree' not in tree:
            return {'total_files': 0, 'avg_file_size': 0, 'file_types': {}}
        
        files = [item for item in tree['tree'] if item['type'] == 'blob']
        total_size = sum(item.get('size', 0) for item in files)
        
        # File type distribution
        file_types = {}
        for item in files:
            ext = item['path'].split('.')[-1].lower() if '.' in item['path'] else 'no_ext'
            file_types[ext] = file_types.get(ext, 0) + 1
        
        return {
            'total_files': len(files),
            'avg_file_size': round(total_size / len(files)) if files else 0,
            'total_size': total_size,
            'file_types': dict(sorted(file_types.items(), key=lambda x: x[1], reverse=True)[:10])
        }
    
    def _get_root_files(self, owner, repo):
        """Get root directory files"""
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents"
        response = requests.get(url, headers=self.headers)
        return response.json() if response.status_code == 200 else []
    
    def search_repositories(self, query, sort='stars', order='desc', per_page=30):
        """Search GitHub repositories"""
        url = f"{GITHUB_API_BASE}/search/repositories"
        params = {
            'q': query,
            'sort': sort,
            'order': order,
            'per_page': per_page
        }
        response = requests.get(url, headers=self.headers, params=params)
        if response.status_code == 200:
            return response.json()
        return {'items': [], 'total_count': 0}
    
    def check_issues_enabled(self, owner, repo):
        """Check if issues are enabled for the repository"""
        repo_info = self.get_repo_info(owner, repo)
        if repo_info:
            return repo_info.get('has_issues', False)
        return False

class GitLabExplorer:
    def __init__(self, token=None, base_url="https://gitlab.com"):
        self.token = token
        self.base_url = base_url.rstrip('/')
        self.api_base = f"{self.base_url}/api/v4"
        self.headers = {
            'Accept': 'application/json',
            'User-Agent': 'GitChecker-App'
        }
        if token:
            self.headers['Authorization'] = f'Bearer {token}'
    
    def set_instance(self, base_url, token=None):
        """Set custom GitLab instance"""
        self.base_url = base_url.rstrip('/')
        self.api_base = f"{self.base_url}/api/v4"
        if token:
            self.token = token
            self.headers['Authorization'] = f'Bearer {token}'
    
    def parse_gitlab_url(self, url):
        """Parse GitLab URL to extract project path"""
        # Support custom GitLab instances
        patterns = [
            r'gitlab\.sofmen\.com/([^/]+/[^/]+?)(?:\.git)?/?$',
            r'gitlab\.sofmen\.com/([^/]+/[^/]+)/.*',
            r'gitlab\.com/([^/]+/[^/]+?)(?:\.git)?/?$',
            r'gitlab\.com/([^/]+/[^/]+)/.*',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                project_path = match.group(1)
                if project_path.endswith('.git'):
                    project_path = project_path[:-4]
                
                # Set the correct base URL based on the URL
                if 'gitlab.sofmen.com' in url:
                    self.set_instance('https://gitlab.sofmen.com')
                else:
                    self.set_instance('https://gitlab.com')
                
                return project_path
        return None
    
    def get_project_info(self, project_path):
        """Get GitLab project information"""
        encoded_path = requests.utils.quote(project_path, safe='')
        url = f"{self.api_base}/projects/{encoded_path}"
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            return response.json()
        return None
    
    def get_commits(self, project_path, per_page=30):
        """Get commit history"""
        encoded_path = requests.utils.quote(project_path, safe='')
        url = f"{self.api_base}/projects/{encoded_path}/repository/commits"
        params = {'per_page': per_page}
        response = requests.get(url, headers=self.headers, params=params)
        if response.status_code == 200:
            return response.json()
        return []
    
    def get_branches(self, project_path):
        """Get all branches"""
        encoded_path = requests.utils.quote(project_path, safe='')
        url = f"{self.api_base}/projects/{encoded_path}/repository/branches"
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            return response.json()
        return []
    
    def get_tree(self, project_path, ref='main'):
        """Get repository tree structure"""
        encoded_path = requests.utils.quote(project_path, safe='')
        url = f"{self.api_base}/projects/{encoded_path}/repository/tree"
        params = {'recursive': True, 'ref': ref}
        response = requests.get(url, headers=self.headers, params=params)
        if response.status_code == 200:
            return {'tree': response.json()}
        return None
    
    def get_file_content(self, project_path, file_path, ref='main'):
        """Get file content"""
        encoded_path = requests.utils.quote(project_path, safe='')
        encoded_file = requests.utils.quote(file_path, safe='')
        url = f"{self.api_base}/projects/{encoded_path}/repository/files/{encoded_file}/raw"
        params = {'ref': ref}
        response = requests.get(url, headers=self.headers, params=params)
        if response.status_code == 200:
            return response.text
        return None
    
    def get_contributors(self, project_path):
        """Get project contributors"""
        encoded_path = requests.utils.quote(project_path, safe='')
        url = f"{self.api_base}/projects/{encoded_path}/repository/contributors"
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            return response.json()
        return []
    
    def compare_branches(self, project_path, source_branch, target_branch):
        """Compare two branches and get commits not in target"""
        encoded_path = requests.utils.quote(project_path, safe='')
        url = f"{self.api_base}/projects/{encoded_path}/repository/compare"
        params = {
            'from': target_branch,
            'to': source_branch
        }
        response = requests.get(url, headers=self.headers, params=params)
        if response.status_code == 200:
            return response.json()
        return None
    
    def detect_tech_stack(self, project_path):
        """Detect technology stack"""
        tech_stack = set()
        
        # Get project languages
        encoded_path = requests.utils.quote(project_path, safe='')
        url = f"{self.api_base}/projects/{encoded_path}/languages"
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            languages = response.json()
            tech_stack.update(languages.keys())
        
        # Check root directory for config files
        tree = self.get_tree(project_path)
        if tree and 'tree' in tree:
            for item in tree['tree']:
                if item['type'] == 'blob':
                    filename = item['name'].lower()
                    for pattern, techs in github.tech_patterns.items():
                        if pattern.lower() in filename:
                            tech_stack.update(techs)
        
        return list(tech_stack)

# Initialize explorers
github = GitHubExplorer()
gitlab = GitLabExplorer()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search')
def search_page():
    return render_template('search.html')

@app.route('/gitlab')
def gitlab_page():
    return render_template('gitlab.html')

@app.route('/compare')
def compare_page():
    return render_template('compare.html')

@app.route('/static/<path:filename>')
def static_files(filename):
    """Serve static files"""
    return send_from_directory('static', filename)

@app.route('/api/gitlab/project/<path:project_path>/compare')
def compare_gitlab_branches(project_path):
    """API endpoint to compare GitLab branches"""
    auth_header = request.headers.get('Authorization')
    if auth_header:
        gitlab.headers['Authorization'] = auth_header
    
    # Set GitLab Sofmen instance
    gitlab.set_instance('https://gitlab.sofmen.com')
    
    source_branch = request.args.get('source')
    target_branch = request.args.get('target')
    
    if not source_branch or not target_branch:
        return jsonify({'error': 'Source and target branches required'}), 400
    
    comparison = gitlab.compare_branches(project_path, source_branch, target_branch)
    if comparison:
        return jsonify(comparison)
    return jsonify({'error': 'Unable to compare branches'}), 404

@app.route('/api/search/repositories')
def search_repositories():
    """API endpoint to search repositories"""
    query = request.args.get('q', '')
    sort = request.args.get('sort', 'stars')
    order = request.args.get('order', 'desc')
    per_page = int(request.args.get('per_page', 30))
    
    if not query:
        return jsonify({'error': 'Query parameter required'}), 400
    
    results = github.search_repositories(query, sort, order, per_page)
    return jsonify(results)

@app.route('/api/repo/<owner>/<repo>/analytics')
def get_repo_analytics(owner, repo):
    """API endpoint to get repository analytics"""
    analytics = github.get_repository_analytics(owner, repo)
    if analytics:
        return jsonify(analytics)
    return jsonify({'error': 'Unable to generate analytics'}), 404

@app.route('/api/repo/<owner>/<repo>/tech-stack')
def get_tech_stack(owner, repo):
    """API endpoint to get repository tech stack"""
    tech_stack = github.detect_tech_stack(owner, repo)
    return jsonify({'tech_stack': tech_stack})

@app.route('/api/gitlab/parse-url', methods=['POST'])
def parse_gitlab_url():
    """API endpoint to parse GitLab URL"""
    data = request.get_json()
    url = data.get('url', '')
    token = data.get('token', '')
    
    project_path = gitlab.parse_gitlab_url(url)
    if project_path:
        if token:
            gitlab.token = token
            gitlab.headers['Authorization'] = f'Bearer {token}'
        return jsonify({
            'project_path': project_path, 
            'success': True,
            'base_url': gitlab.base_url
        })
    else:
        return jsonify({'error': 'Invalid GitLab URL', 'success': False}), 400

@app.route('/api/gitlab/project/<path:project_path>')
def get_gitlab_project(project_path):
    """API endpoint to get GitLab project information"""
    token = request.headers.get('X-GitLab-Token')
    if token:
        gitlab.token = token
        gitlab.headers['Authorization'] = f'Bearer {token}'
    
    project_info = gitlab.get_project_info(project_path)
    if project_info:
        return jsonify(project_info)
    return jsonify({'error': 'Project not found or access denied'}), 404

@app.route('/api/gitlab/project/<path:project_path>/commits')
def get_gitlab_commits(project_path):
    """API endpoint to get GitLab commit history"""
    token = request.headers.get('X-GitLab-Token')
    if token:
        gitlab.token = token
        gitlab.headers['Authorization'] = f'Bearer {token}'
    
    per_page = int(request.args.get('per_page', 30))
    commits = gitlab.get_commits(project_path, per_page)
    return jsonify(commits)

@app.route('/api/gitlab/project/<path:project_path>/branches')
def get_gitlab_branches(project_path):
    """API endpoint to get GitLab branches"""
    auth_header = request.headers.get('Authorization')
    if auth_header:
        if auth_header.startswith('Basic '):
            # Basic auth (username:password)
            gitlab.headers['Authorization'] = auth_header
        elif auth_header.startswith('Bearer '):
            # Token auth
            token = auth_header.replace('Bearer ', '')
            gitlab.token = token
            gitlab.headers['Authorization'] = f'Bearer {token}'
    
    # Set GitLab Sofmen instance
    gitlab.set_instance('https://gitlab.sofmen.com')
    
    branches = gitlab.get_branches(project_path)
    return jsonify(branches)

@app.route('/api/gitlab/project/<path:project_path>/tree')
def get_gitlab_tree(project_path):
    """API endpoint to get GitLab repository tree"""
    token = request.headers.get('X-GitLab-Token')
    if token:
        gitlab.token = token
        gitlab.headers['Authorization'] = f'Bearer {token}'
    
    ref = request.args.get('ref', 'main')
    tree = gitlab.get_tree(project_path, ref)
    if tree:
        return jsonify(tree)
    return jsonify({'error': 'Unable to load repository tree', 'tree': []}), 404

@app.route('/api/gitlab/project/<path:project_path>/file')
def get_gitlab_file(project_path):
    """API endpoint to get GitLab file content"""
    token = request.headers.get('X-GitLab-Token')
    if token:
        gitlab.token = token
        gitlab.headers['Authorization'] = f'Bearer {token}'
    
    file_path = request.args.get('path')
    ref = request.args.get('ref', 'main')
    if not file_path:
        return jsonify({'error': 'Path parameter required'}), 400
    
    content = gitlab.get_file_content(project_path, file_path, ref)
    if content is not None:
        return jsonify({'content': content, 'path': file_path})
    return jsonify({'error': 'File not found'}), 404

@app.route('/api/gitlab/project/<path:project_path>/contributors')
def get_gitlab_contributors(project_path):
    """API endpoint to get GitLab contributors"""
    token = request.headers.get('X-GitLab-Token')
    if token:
        gitlab.token = token
        gitlab.headers['Authorization'] = f'Bearer {token}'
    
    contributors = gitlab.get_contributors(project_path)
    return jsonify(contributors)

@app.route('/api/gitlab/project/<path:project_path>/tech-stack')
def get_gitlab_tech_stack(project_path):
    """API endpoint to get GitLab project tech stack"""
    token = request.headers.get('X-GitLab-Token')
    if token:
        gitlab.token = token
        gitlab.headers['Authorization'] = f'Bearer {token}'
    
    tech_stack = gitlab.detect_tech_stack(project_path)
    return jsonify({'tech_stack': tech_stack})

# API Routes for external integrations
@app.route('/api/v1/search', methods=['GET'])
def api_search():
    """Public API endpoint for repository search"""
    query = request.args.get('q', '')
    sort = request.args.get('sort', 'stars')
    language = request.args.get('language', '')
    size = request.args.get('size', '')
    
    if not query:
        return jsonify({'error': 'Query parameter required'}), 400
    
    # Build search query with filters
    search_query = query
    if language:
        search_query += f' language:{language}'
    if size == 'small':
        search_query += ' size:<1000'
    elif size == 'medium':
        search_query += ' size:1000..10000'
    elif size == 'large':
        search_query += ' size:>10000'
    
    results = github.search_repositories(search_query, sort)
    return jsonify({
        'query': query,
        'filters': {'language': language, 'size': size, 'sort': sort},
        'results': results
    })

@app.route('/api/v1/repo/<owner>/<repo>/summary')
def api_repo_summary(owner, repo):
    """API endpoint for repository summary"""
    repo_info = github.get_repo_info(owner, repo)
    if not repo_info:
        return jsonify({'error': 'Repository not found'}), 404
    
    tech_stack = github.detect_tech_stack(owner, repo)
    commits = github.get_commits(owner, repo, per_page=10)
    
    return jsonify({
        'repository': {
            'name': repo_info['full_name'],
            'description': repo_info['description'],
            'stars': repo_info['stargazers_count'],
            'forks': repo_info['forks_count'],
            'language': repo_info['language'],
            'created_at': repo_info['created_at'],
            'updated_at': repo_info['updated_at']
        },
        'tech_stack': tech_stack,
        'recent_commits': len(commits),
        'last_commit': commits[0]['commit']['author']['date'] if commits else None
    })

@app.route('/api/v1/bookmarks', methods=['GET', 'POST'])
def api_bookmarks():
    """API endpoint for managing bookmarks"""
    if request.method == 'POST':
        data = request.get_json()
        # In a real app, save to database
        return jsonify({'success': True, 'message': 'Bookmark saved'})
    else:
        # In a real app, fetch from database
        return jsonify({'bookmarks': []})

@app.route('/api/parse-url', methods=['POST'])
def parse_github_url():
    """API endpoint to parse GitHub URL"""
    data = request.get_json()
    url = data.get('url', '')
    
    owner, repo = github.parse_github_url(url)
    if owner and repo:
        return jsonify({'owner': owner, 'repo': repo, 'success': True})
    else:
        return jsonify({'error': 'Invalid GitHub URL', 'success': False}), 400

@app.route('/api/repo/<owner>/<repo>/notify', methods=['POST'])
def send_notification(owner, repo):
    """API endpoint to send notification to repository owner"""
    return jsonify({'error': 'Notification functionality has been disabled'}), 403

@app.route('/api/repo/<owner>/<repo>')
def get_repo(owner, repo):
    """API endpoint to get repository information"""
    repo_info = github.get_repo_info(owner, repo)
    if repo_info:
        # Disable notification functionality
        repo_info['can_notify'] = False
        return jsonify(repo_info)
    return jsonify({'error': 'Repository not found'}), 404

@app.route('/api/repo/<owner>/<repo>/commits')
def get_repo_commits(owner, repo):
    """API endpoint to get commit history"""
    branch = request.args.get('branch', 'main')
    per_page = int(request.args.get('per_page', 30))
    commits = github.get_commits(owner, repo, branch, per_page)
    return jsonify(commits)

@app.route('/api/repo/<owner>/<repo>/branches')
def get_repo_branches(owner, repo):
    """API endpoint to get branches"""
    branches = github.get_branches(owner, repo)
    return jsonify(branches)

@app.route('/api/repo/<owner>/<repo>/tree')
def get_repo_tree(owner, repo):
    """API endpoint to get repository tree"""
    sha = request.args.get('sha', 'main')
    tree = github.get_tree(owner, repo, sha)
    if tree:
        return jsonify(tree)
    return jsonify({
        'error': 'Unable to load repository tree. This could be due to an empty repository, private repository, or network issues.',
        'tree': []
    }), 404

@app.route('/api/repo/<owner>/<repo>/file')
def get_file(owner, repo):
    """API endpoint to get file content"""
    path = request.args.get('path')
    ref = request.args.get('ref', 'main')
    if not path:
        return jsonify({'error': 'Path parameter required'}), 400
    
    content = github.get_file_content(owner, repo, path, ref)
    if content is not None:
        return jsonify({'content': content, 'path': path})
    return jsonify({'error': 'File not found'}), 404

@app.route('/api/repo/<owner>/<repo>/contributors')
def get_repo_contributors(owner, repo):
    """API endpoint to get contributors"""
    contributors = github.get_contributors(owner, repo)
    return jsonify(contributors)

@app.route('/api/repo/<owner>/<repo>/contents')
def get_repo_contents(owner, repo):
    """API endpoint to get repository contents as fallback"""
    path = request.args.get('path', '')
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}"
    response = requests.get(url, headers=github.headers)
    if response.status_code == 200:
        return jsonify(response.json())
    return jsonify({'error': 'Contents not found'}), 404

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
