# CI/CD Pipeline Documentation

## Overview

This project uses GitHub Actions for continuous integration and deployment. The pipeline automates testing, quality checks, security scanning, and deployment processes.

## Workflow Files

### 1. Main CI/CD Pipeline (`ci.yml`)

**Triggers:**
- Push to `main` or `develop` branches
- Pull requests to `main` or `develop` branches

**Jobs:**

#### Test Suite
- **Matrix Testing:** Python 3.9, 3.10, 3.11
- **Linting:** flake8 for syntax and style checks
- **Formatting:** black for code formatting
- **Type Checking:** mypy for static type analysis
- **Testing:** pytest with coverage reporting
- **Coverage Upload:** codecov integration

#### Build Test
- **Workflow Execution:** Tests actual workflow execution with mock LLM
- **Artifact Verification:** Ensures all required artifacts are generated
- **Database Test:** Validates database module functionality
- **Web Server Test:** Tests web server startup

#### Security Scan
- **Bandit:** Security linter for Python code
- **Safety:** Dependency vulnerability scanner
- **Report Generation:** JSON security reports

#### Deploy Staging
- **Trigger:** Push to `develop` branch
- **Database Migrations:** Run database setup
- **Deployment:** Deploy to staging environment

#### Deploy Production
- **Trigger:** Push to `main` branch
- **Pre-deployment Checks:** Verify environment variables
- **Deployment:** Deploy to production environment
- **Notifications:** Deployment status notifications

### 2. Code Quality Checks (`code-quality.yml`)

**Jobs:**

#### Quality Analysis
- **Radon:** Cyclomatic complexity analysis
- **Xenon:** Complexity threshold enforcement
- **Pylint:** Code quality reports
- **Metrics:**
  - Maintainability Index
  - Raw metrics (LOC, comment ratio, etc.)

### 3. Artifact Validation (`artifact-validation.yml`)

**Jobs:**

#### Validation
- **Artifact Generation:** Run workflow to generate artifacts
- **Structure Validation:** Verify all required artifacts exist
- **Quality Validation:** Check quality scores meet thresholds
- **Database Validation:** Verify database entries are created
- **Artifact Upload:** Upload artifacts for review

## Workflow Status Badges

Add these badges to your README.md:

```markdown
![CI/CD Pipeline](https://github.com/YOUR_USERNAME/ai-native-workflow-mvp/workflows/AI%20Native%20Workflow%20CI/CD/badge.svg)
![Code Quality](https://github.com/YOUR_USERNAME/ai-native-workflow-mvp/workflows/Code%20Quality%20Checks/badge.svg)
![Artifact Validation](https://github.com/YOUR_USERNAME/ai-native-workflow-mvp/workflows/Artifact%20Validation/badge.svg)
```

## Required Secrets

For full CI/CD functionality, configure these secrets in GitHub repository settings:

### LLM Provider Secrets
- `OPENAI_API_KEY` - OpenAI API key
- `ANTHROPIC_API_KEY` - Anthropic API key
- `AZURE_OPENAI_KEY` - Azure OpenAI key
- `GEMINI_API_KEY` - Google Gemini API key

### Deployment Secrets
- `STAGING_SSH_KEY` - SSH key for staging server
- `PRODUCTION_SSH_KEY` - SSH key for production server
- `STAGING_SERVER` - Staging server address
- `PRODUCTION_SERVER` - Production server address

### Notification Secrets
- `SLACK_WEBHOOK` - Slack webhook for notifications
- `DISCORD_WEBHOOK` - Discord webhook for notifications

## Environment Variables

The CI/CD pipeline uses these environment variables:

```yaml
LLM_PROVIDER: mock  # Use mock for CI testing
PYTHON_VERSION: '3.11'
```

## Branch Protection Rules

Recommended branch protection rules for `main`:

1. **Required status checks:**
   - Test Suite (Python 3.11)
   - Build Test
   - Security Scan
   - Code Quality Analysis

2. **Require branches to be up to date** before merging

3. **Require pull request reviews** before merging

4. **Restrict force pushes**

## Manual Deployment

### Deploy to Staging
```bash
# Trigger staging deployment
git push origin develop
```

### Deploy to Production
```bash
# Trigger production deployment
git checkout main
git merge develop
git push origin main
```

## Troubleshooting

### Common Issues

1. **Tests failing with import errors**
   - Ensure all dependencies are in `requirements.txt`
   - Check Python version compatibility

2. **Coverage too low**
   - Add more unit tests
   - Review coverage report to identify gaps

3. **Security scan failures**
   - Review Bandit report
   - Update vulnerable dependencies
   - Fix code security issues

4. **Artifact validation failures**
   - Check workflow execution logs
   - Verify artifact generation logic
   - Ensure database is properly initialized

### Debug Mode

To debug CI/CD issues, add `ACTIONS_STEP_DEBUG` secret with value `true` to enable verbose logging.

## Local Testing

Test CI/CD locally before pushing:

```bash
# Run linting
flake8 mvp-impl/ mvp-web/

# Run formatting check
black --check mvp-impl/ mvp-web/

# Run tests
pytest mvp-impl/ --cov=mvp-impl -v

# Run security scan
bandit -r mvp-impl/ mvp-web/

# Run quality checks
radon cc mvp-impl/ mvp-web/ -a
```

## Performance Optimization

The CI/CD pipeline includes several optimizations:

1. **Dependency Caching:** Caches pip dependencies to speed up builds
2. **Matrix Testing:** Parallel testing across Python versions
3. **Conditional Deployment:** Only deploys on relevant branches
4. **Fail-fast:** Stops early on critical failures

## Monitoring and Alerts

- **GitHub Actions:** Built-in workflow status monitoring
- **Codecov:** Coverage trend tracking
- **Security Alerts:** GitHub Dependabot integration
- **Custom Webhooks:** Slack/Discord notifications

## Future Improvements

1. **Database Migrations:** Add Alembic migration scripts
2. **Docker Integration:** Build and push Docker images
3. **Performance Testing:** Add load testing jobs
4. **Integration Tests:** End-to-end workflow testing
5. **Deployment Strategies:** Blue-green or canary deployments
6. **Rollback Automation:** Automated rollback on deployment failures
