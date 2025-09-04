# GitHub Push Helper Script
# Run this after creating your GitHub repository

param(
    [Parameter(Mandatory=$true)]
    [string]$GitHubUsername,
    
    [Parameter(Mandatory=$true)]
    [string]$RepositoryName
)

Write-Host "🚀 Pushing AI Recruitment System to GitHub..." -ForegroundColor Green
Write-Host ""

# Construct the GitHub URL
$githubUrl = "https://github.com/$GitHubUsername/$RepositoryName.git"

Write-Host "Repository URL: $githubUrl" -ForegroundColor Yellow
Write-Host ""

# Add remote origin
Write-Host "Adding remote origin..." -ForegroundColor Cyan
git remote add origin $githubUrl

# Push to GitHub
Write-Host "Pushing to GitHub..." -ForegroundColor Cyan
git push -u origin main

Write-Host ""
Write-Host "✅ Successfully pushed to GitHub!" -ForegroundColor Green
Write-Host "🌐 Your repository is now available at: https://github.com/$GitHubUsername/$RepositoryName" -ForegroundColor Yellow
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Magenta
Write-Host "1. Visit your repository on GitHub" -ForegroundColor White
Write-Host "2. Update the badge URLs in README.md with your actual username/repo" -ForegroundColor White
Write-Host "3. Enable GitHub Actions if not already enabled" -ForegroundColor White
Write-Host "4. Consider adding topics/tags to your repository" -ForegroundColor White