# Contributing to AI Recruitment System

Thank you for your interest in contributing to the AI Recruitment System! This document provides guidelines and information for contributors.

## 🚀 Getting Started

### Prerequisites

- Python 3.8 or higher
- Git
- Basic understanding of AI/ML concepts
- Familiarity with FastAPI and async Python

### Development Setup

1. **Fork the repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/ai-recruitment-system.git
   cd ai-recruitment-system
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install development dependencies**
   ```bash
   pip install -r requirements.txt
   pip install black isort flake8 mypy pytest pytest-cov pre-commit
   ```

4. **Install pre-commit hooks**
   ```bash
   pre-commit install
   ```

5. **Run tests to ensure everything works**
   ```bash
   pytest tests/
   ```

## 📝 Development Guidelines

### Code Style

We use several tools to maintain code quality:

- **Black**: Code formatting
- **isort**: Import sorting
- **flake8**: Linting
- **mypy**: Type checking

Run these before committing:

```bash
# Format code
black src/ tests/
isort src/ tests/

# Check linting
flake8 src/ tests/

# Type checking
mypy src/
```

### Commit Messages

Use conventional commit format:

```
type(scope): description

[optional body]

[optional footer]
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

Examples:
```
feat(agents): add new CV parsing capabilities
fix(matching): resolve similarity calculation bug
docs(readme): update installation instructions
```

### Branch Naming

Use descriptive branch names:
- `feature/add-new-agent`
- `fix/matching-algorithm-bug`
- `docs/update-api-documentation`
- `refactor/improve-error-handling`

## 🧪 Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run specific test file
pytest tests/test_matching_agent.py

# Run tests with verbose output
pytest -v
```

### Writing Tests

- Write tests for all new features
- Maintain or improve test coverage
- Use descriptive test names
- Include both positive and negative test cases

Example test structure:
```python
import pytest
from src.agents.matching_agent import MatchingAgent

class TestMatchingAgent:
    @pytest.fixture
    def matching_agent(self):
        return MatchingAgent()
    
    def test_calculate_similarity_valid_input(self, matching_agent):
        # Test with valid input
        pass
    
    def test_calculate_similarity_invalid_input(self, matching_agent):
        # Test with invalid input
        pass
```

## 🏗️ Architecture Guidelines

### Adding New Agents

When adding new AI agents:

1. **Create the agent class** in `src/agents/`
2. **Inherit from base classes** if applicable
3. **Add comprehensive docstrings**
4. **Include type hints**
5. **Write unit tests**
6. **Update the orchestrator** if needed

Example agent structure:
```python
from typing import List, Dict, Any
from src.models.schemas import BaseModel

class NewAgent:
    """
    Brief description of what this agent does.
    
    Attributes:
        config: Configuration for the agent
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
    
    async def process(self, input_data: BaseModel) -> BaseModel:
        """
        Process the input data and return results.
        
        Args:
            input_data: The data to process
            
        Returns:
            Processed results
            
        Raises:
            ValueError: If input data is invalid
        """
        pass
```

### API Endpoints

When adding new API endpoints:

1. **Create routes** in `src/api/routes/`
2. **Use Pydantic models** for request/response
3. **Add proper error handling**
4. **Include OpenAPI documentation**
5. **Write integration tests**

### Database Changes

For database modifications:

1. **Update models** in `src/database/models.py`
2. **Create migration scripts** if needed
3. **Update schemas** in `src/models/schemas.py`
4. **Test with different data scenarios**

## 📋 Pull Request Process

1. **Create a feature branch** from `main`
2. **Make your changes** following the guidelines
3. **Write or update tests**
4. **Update documentation** if needed
5. **Run the full test suite**
6. **Submit a pull request**

### PR Checklist

- [ ] Code follows style guidelines
- [ ] Tests pass locally
- [ ] New tests added for new features
- [ ] Documentation updated
- [ ] Commit messages follow convention
- [ ] No merge conflicts with main branch

### PR Description Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Manual testing completed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] Tests added/updated
```

## 🐛 Reporting Issues

### Bug Reports

Include:
- **Clear description** of the issue
- **Steps to reproduce**
- **Expected vs actual behavior**
- **Environment details** (OS, Python version, etc.)
- **Error messages** or logs
- **Sample data** if applicable

### Feature Requests

Include:
- **Clear description** of the feature
- **Use case** and motivation
- **Proposed implementation** (if any)
- **Alternative solutions** considered

## 📚 Documentation

### Code Documentation

- Use clear, descriptive docstrings
- Include type hints
- Document complex algorithms
- Add usage examples

### API Documentation

- Use OpenAPI/Swagger annotations
- Include request/response examples
- Document error codes
- Provide clear descriptions

## 🤝 Community Guidelines

### Be Respectful

- Use inclusive language
- Be constructive in feedback
- Help newcomers
- Respect different perspectives

### Communication

- Use GitHub issues for bugs and features
- Use discussions for questions
- Be clear and concise
- Provide context and examples

## 📞 Getting Help

- **GitHub Issues**: For bugs and feature requests
- **GitHub Discussions**: For questions and general discussion
- **Documentation**: Check the README and code comments
- **Tests**: Look at existing tests for examples

## 🎉 Recognition

Contributors will be recognized in:
- README acknowledgments
- Release notes
- Contributor list

Thank you for contributing to the AI Recruitment System! 🚀