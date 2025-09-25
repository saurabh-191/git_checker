#!/usr/bin/env python3
"""
Git Checker CLI Tool
Usage: python cli.py <command> [options]
"""

import argparse
import requests
import json
import sys
from datetime import datetime

class GitCheckerCLI:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
    
    def search_repos(self, query, language=None, sort="stars", limit=10):
        """Search repositories via CLI"""
        params = {"q": query, "sort": sort}
        if language:
            params["language"] = language
        
        try:
            response = requests.get(f"{self.base_url}/api/v1/search", params=params)
            data = response.json()
            
            if "results" in data and data["results"]["items"]:
                repos = data["results"]["items"][:limit]
                print(f"\n🔍 Found {len(repos)} repositories for '{query}':\n")
                
                for i, repo in enumerate(repos, 1):
                    print(f"{i}. {repo['full_name']}")
                    print(f"   ⭐ {repo['stargazers_count']} stars | 🍴 {repo['forks_count']} forks")
                    print(f"   📝 {repo['description'][:80]}..." if repo['description'] else "   📝 No description")
                    print(f"   🔗 {repo['html_url']}\n")
            else:
                print("No repositories found.")
                
        except requests.exceptions.ConnectionError:
            print("❌ Error: Git Checker server not running. Start with 'python app.py'")
        except Exception as e:
            print(f"❌ Error: {e}")
    
    def repo_summary(self, owner, repo):
        """Get repository summary"""
        try:
            response = requests.get(f"{self.base_url}/api/v1/repo/{owner}/{repo}/summary")
            if response.status_code == 404:
                print(f"❌ Repository {owner}/{repo} not found")
                return
            
            data = response.json()
            repo_info = data["repository"]
            
            print(f"\n📊 Repository Summary: {repo_info['name']}\n")
            print(f"📝 Description: {repo_info['description'] or 'No description'}")
            print(f"⭐ Stars: {repo_info['stars']:,}")
            print(f"🍴 Forks: {repo_info['forks']:,}")
            print(f"💻 Language: {repo_info['language'] or 'Unknown'}")
            print(f"📅 Created: {datetime.fromisoformat(repo_info['created_at'].replace('Z', '+00:00')).strftime('%Y-%m-%d')}")
            print(f"🔄 Updated: {datetime.fromisoformat(repo_info['updated_at'].replace('Z', '+00:00')).strftime('%Y-%m-%d')}")
            
            if data["tech_stack"]:
                print(f"🛠️  Tech Stack: {', '.join(data['tech_stack'])}")
            
            print(f"📈 Recent Commits: {data['recent_commits']}")
            
        except requests.exceptions.ConnectionError:
            print("❌ Error: Git Checker server not running. Start with 'python app.py'")
        except Exception as e:
            print(f"❌ Error: {e}")

def main():
    parser = argparse.ArgumentParser(description="Git Checker CLI Tool")
    parser.add_argument("--server", default="http://localhost:5000", help="Git Checker server URL")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Search command
    search_parser = subparsers.add_parser("search", help="Search repositories")
    search_parser.add_argument("query", help="Search query")
    search_parser.add_argument("--language", help="Filter by programming language")
    search_parser.add_argument("--sort", default="stars", choices=["stars", "forks", "updated"], help="Sort results")
    search_parser.add_argument("--limit", type=int, default=10, help="Number of results to show")
    
    # Summary command
    summary_parser = subparsers.add_parser("summary", help="Get repository summary")
    summary_parser.add_argument("owner", help="Repository owner")
    summary_parser.add_argument("repo", help="Repository name")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    cli = GitCheckerCLI(args.server)
    
    if args.command == "search":
        cli.search_repos(args.query, args.language, args.sort, args.limit)
    elif args.command == "summary":
        cli.repo_summary(args.owner, args.repo)

if __name__ == "__main__":
    main()
