# Git Checker - GitHub Repository Explorer

A modern Flask web application with a sleek UI to explore GitHub repositories. View commits, file trees, branches, contributors, and more with an intuitive interface.

## Features

- 🔍 **Repository Search**: Search by GitHub URL or owner/repo name
- 🔗 **URL Parsing**: Paste any GitHub repository URL for instant parsing
- 📊 **Repository Overview**: View stars, forks, watchers, and basic info
- 📝 **Commit History**: Browse commit history with author details
- 🌳 **File Tree Explorer**: Navigate repository structure and view file contents
- 🌿 **Branch Management**: View all repository branches
- 👥 **Contributors**: See all contributors and their contribution counts
- 🔔 **Owner Notifications**: Send notifications to repository owners (public repos only)
- 📱 **Responsive Design**: Works perfectly on desktop and mobile
- 🎨 **Modern UI**: Clean, gradient-based design with smooth animations

## Screenshots

The application features:
- Beautiful gradient background
- Card-based layout with shadows
- Tabbed interface for different views
- Syntax highlighting for code files
- Responsive design for all screen sizes

## Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd ~/git_checker
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   python app.py
   ```

4. **Open your browser and visit:**
   ```
   http://localhost:5000
   ```

## Usage

### Method 1: Using GitHub URL
1. **Paste GitHub Repository URL:**
   - Copy any GitHub repository URL (e.g., `https://github.com/microsoft/vscode`)
   - Paste it in the "GitHub Repository URL" field
   - The owner and repo fields will auto-populate

### Method 2: Manual Entry
1. **Enter Repository Details:**
   - Repository Owner (e.g., `microsoft`)
   - Repository Name (e.g., `vscode`)

2. **Click "Explore Repository"** to load the data

3. **Navigate through tabs:**
   - **Commits**: View commit history with messages, authors, and timestamps
   - **File Tree**: Browse repository structure and click files to view content
   - **Branches**: See all repository branches
   - **Contributors**: View contributor statistics

### Notification Feature (Public Repositories Only)
For public repositories with issues enabled, you can notify the repository owner about your access:

1. **Click the "Notify Owner" button** (appears next to the repository title)
2. **Fill out the notification form:**
   - Your name (required)
   - Email (optional, for owner to contact you back)
   - Organization/Company (optional)
   - Purpose of access (required - select from dropdown)
   - Message to owner (optional)
3. **Click "Send Notification"**
4. **An issue will be created** in the repository with your information

**Note**: This feature only works for:
- Public repositories
- Repositories with issues enabled
- When you have a GitHub token configured (for creating issues)

## API Endpoints

The application provides several REST API endpoints:

- `GET /api/repo/<owner>/<repo>` - Get repository information
- `GET /api/repo/<owner>/<repo>/commits` - Get commit history
- `GET /api/repo/<owner>/<repo>/branches` - Get all branches
- `GET /api/repo/<owner>/<repo>/tree` - Get repository tree structure
- `GET /api/repo/<owner>/<repo>/file?path=<path>` - Get file content
- `GET /api/repo/<owner>/<repo>/contributors` - Get contributors
- `POST /api/parse-url` - Parse GitHub URL to extract owner/repo
- `POST /api/repo/<owner>/<repo>/notify` - Send notification to repository owner

## Configuration

### GitHub API Rate Limits

The application uses the GitHub API without authentication, which has rate limits:
- 60 requests per hour for unauthenticated requests
- 5000 requests per hour with authentication

### Adding GitHub Token (Required for Notifications)

To enable the notification feature, you need a GitHub personal access token:

1. **Create a GitHub Personal Access Token:**
   - Go to GitHub Settings > Developer settings > Personal access tokens
   - Generate a new token with `public_repo` and `issues` permissions

2. **Create a `.env` file in the project directory:**
   ```bash
   touch .env
   ```

3. **Add your GitHub token:**
   ```
   GITHUB_TOKEN=your_github_token_here
   ```

4. **Update the app.py to use the token:**
   ```python
   import os
   from dotenv import load_dotenv
   
   load_dotenv()
   github = GitHubExplorer(token=os.getenv('GITHUB_TOKEN'))
   ```

**Benefits of adding a token:**
- Enable notification feature for public repositories
- Increase API rate limits from 60 to 5000 requests per hour
- Access to create issues in repositories

## Technology Stack

- **Backend**: Flask (Python)
- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Styling**: Custom CSS with gradients and animations
- **Icons**: Font Awesome
- **Code Highlighting**: Prism.js
- **API**: GitHub REST API v3

## File Structure

```
git_checker/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
├── README.md          # This file
└── templates/
    └── index.html     # Main HTML template
```

## Features in Detail

### Repository Information
- Repository name, description, and owner details
- Star count, fork count, and watcher statistics
- Creation and last update dates
- Primary programming language

### Commit History
- Last 30 commits with full commit messages
- Author information with avatars
- Commit timestamps and SHA hashes
- Hover effects and smooth animations

### File Tree Explorer
- Complete repository structure
- File and folder icons
- Click to view file contents in modal
- Syntax highlighting for code files
- Support for multiple programming languages

### Branch Management
- List all repository branches
- Show latest commit SHA for each branch
- Clean, organized display

### Contributors
- All repository contributors
- Contribution counts
- User avatars and profiles
- Sorted by contribution count

## Browser Support

- Chrome/Chromium (recommended)
- Firefox
- Safari
- Edge

## Troubleshooting

### Common Issues

1. **Repository not found**: Ensure the owner and repository name are correct
2. **Rate limit exceeded**: Wait an hour or add a GitHub token
3. **Large files not loading**: GitHub API has file size limits
4. **Slow loading**: Large repositories may take time to load

### Error Messages

The application provides clear error messages for:
- Repository not found (404)
- API rate limits exceeded
- Network connectivity issues
- Invalid repository names

## Contributing

Feel free to contribute to this project by:
1. Adding new features
2. Improving the UI/UX
3. Fixing bugs
4. Adding tests
5. Improving documentation

## License

This project is open source and available under the MIT License.
