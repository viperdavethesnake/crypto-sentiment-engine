#!/usr/bin/env python3
"""
Documentation Organizer

A utility script to help maintain organized documentation structure.
Provides commands to list, find, and manage documentation files.

Usage:
    python docs_organizer.py list
    python docs_organizer.py find <keyword>
    python docs_organizer.py check
    python docs_organizer.py stats
"""

import os
import sys
from pathlib import Path
from typing import Dict, List

class DocsOrganizer:
    """Documentation organization utility."""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.docs_root = self.project_root / 'docs'
        
        # Documentation categories
        self.categories = {
            'setup': 'Setup & Getting Started',
            'architecture': 'Architecture & Design', 
            'status': 'Status & Reports',
            'management': 'Management & Operations',
            'api': 'API Documentation'
        }
    
    def list_docs(self):
        """List all documentation files organized by category."""
        print("📚 DOCUMENTATION STRUCTURE")
        print("=" * 50)
        
        for category, description in self.categories.items():
            category_path = self.docs_root / category
            if category_path.exists():
                print(f"\n📁 {description}")
                print("-" * len(description))
                
                md_files = list(category_path.glob('*.md'))
                if md_files:
                    for md_file in sorted(md_files):
                        # Get file size
                        size_kb = md_file.stat().st_size / 1024
                        print(f"  📄 {md_file.name:<40} ({size_kb:.1f} KB)")
                else:
                    print("  (No markdown files)")
            else:
                print(f"\n📁 {description}")
                print("-" * len(description))
                print("  (Directory not found)")
        
        # Check for orphaned MD files in root
        root_md_files = [f for f in self.project_root.glob('*.md') 
                        if f.name not in ['README.md', 'CHANGELOG.md']]
        
        if root_md_files:
            print(f"\n⚠️  ORPHANED FILES IN ROOT")
            print("-" * 30)
            for md_file in root_md_files:
                print(f"  📄 {md_file.name}")
            print(f"\n💡 Consider moving these to appropriate docs/ subdirectories")
    
    def find_docs(self, keyword: str):
        """Find documentation files containing a keyword."""
        print(f"🔍 SEARCHING FOR: '{keyword}'")
        print("=" * 50)
        
        found_files = []
        
        # Search in docs directory
        for md_file in self.docs_root.rglob('*.md'):
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read().lower()
                    if keyword.lower() in content:
                        found_files.append(md_file)
            except Exception as e:
                print(f"Error reading {md_file}: {e}")
        
        # Search in root MD files
        for md_file in self.project_root.glob('*.md'):
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read().lower()
                    if keyword.lower() in content:
                        found_files.append(md_file)
            except Exception as e:
                print(f"Error reading {md_file}: {e}")
        
        if found_files:
            print(f"Found {len(found_files)} files containing '{keyword}':")
            for md_file in found_files:
                rel_path = md_file.relative_to(self.project_root)
                print(f"  📄 {rel_path}")
        else:
            print(f"No files found containing '{keyword}'")
    
    def check_organization(self):
        """Check documentation organization and suggest improvements."""
        print("🔍 DOCUMENTATION ORGANIZATION CHECK")
        print("=" * 50)
        
        issues = []
        
        # Check if docs directory exists
        if not self.docs_root.exists():
            issues.append("❌ docs/ directory not found")
            return issues
        
        # Check category directories
        for category in self.categories.keys():
            category_path = self.docs_root / category
            if not category_path.exists():
                issues.append(f"❌ Missing category directory: docs/{category}/")
            elif not list(category_path.glob('*.md')):
                issues.append(f"⚠️  Empty category directory: docs/{category}/")
        
        # Check for orphaned files in root
        root_md_files = [f for f in self.project_root.glob('*.md') 
                        if f.name not in ['README.md', 'CHANGELOG.md']]
        
        if root_md_files:
            issues.append(f"⚠️  {len(root_md_files)} orphaned MD files in root directory")
            for md_file in root_md_files:
                issues.append(f"    - {md_file.name}")
        
        # Check for broken links (basic check)
        broken_links = self._check_broken_links()
        if broken_links:
            issues.append(f"❌ {len(broken_links)} potentially broken links found")
            for link in broken_links[:5]:  # Show first 5
                issues.append(f"    - {link}")
        
        if issues:
            print("Issues found:")
            for issue in issues:
                print(f"  {issue}")
        else:
            print("✅ Documentation organization looks good!")
        
        return issues
    
    def _check_broken_links(self) -> List[str]:
        """Check for potentially broken markdown links."""
        broken_links = []
        
        for md_file in self.docs_root.rglob('*.md'):
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                    # Simple link pattern matching
                    import re
                    links = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', content)
                    
                    for link_text, link_url in links:
                        if link_url.startswith('http'):
                            continue  # Skip external links
                        
                        # Check if linked file exists
                        if link_url.startswith('/'):
                            target_path = self.project_root / link_url[1:]
                        else:
                            target_path = md_file.parent / link_url
                        
                        if not target_path.exists():
                            broken_links.append(f"{md_file.name}: {link_text} -> {link_url}")
                            
            except Exception:
                continue
        
        return broken_links
    
    def show_stats(self):
        """Show documentation statistics."""
        print("📊 DOCUMENTATION STATISTICS")
        print("=" * 50)
        
        total_files = 0
        total_size = 0
        category_stats = {}
        
        # Count files in each category
        for category in self.categories.keys():
            category_path = self.docs_root / category
            if category_path.exists():
                md_files = list(category_path.glob('*.md'))
                category_size = sum(f.stat().st_size for f in md_files)
                category_stats[category] = {
                    'files': len(md_files),
                    'size_kb': category_size / 1024
                }
                total_files += len(md_files)
                total_size += category_size
        
        # Root files
        root_md_files = list(self.project_root.glob('*.md'))
        root_size = sum(f.stat().st_size for f in root_md_files)
        
        print(f"📁 Categories: {len(self.categories)}")
        print(f"📄 Total MD files: {total_files + len(root_md_files)}")
        print(f"💾 Total size: {(total_size + root_size) / 1024:.1f} KB")
        print()
        
        print("📊 By Category:")
        for category, stats in category_stats.items():
            description = self.categories[category]
            print(f"  📁 {description}")
            print(f"     Files: {stats['files']}, Size: {stats['size_kb']:.1f} KB")
        
        if root_md_files:
            print(f"  📁 Root Directory")
            print(f"     Files: {len(root_md_files)}, Size: {root_size / 1024:.1f} KB")

def main():
    """Main CLI interface."""
    if len(sys.argv) < 2:
        print("""
📚 Documentation Organizer

Usage:
    python docs_organizer.py <command> [options]

Commands:
    list                    List all documentation files
    find <keyword>          Find files containing keyword
    check                   Check organization and find issues
    stats                   Show documentation statistics

Examples:
    python docs_organizer.py list
    python docs_organizer.py find "API"
    python docs_organizer.py check
    python docs_organizer.py stats
        """)
        return
    
    organizer = DocsOrganizer()
    command = sys.argv[1].lower()
    
    if command == 'list':
        organizer.list_docs()
    elif command == 'find':
        if len(sys.argv) < 3:
            print("❌ Please provide a keyword to search for")
            return
        keyword = sys.argv[2]
        organizer.find_docs(keyword)
    elif command == 'check':
        organizer.check_organization()
    elif command == 'stats':
        organizer.show_stats()
    else:
        print(f"❌ Unknown command: {command}")

if __name__ == '__main__':
    main()
