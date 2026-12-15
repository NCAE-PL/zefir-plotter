# Contributing

Thank you for your interest in contributing to this project.

This repository is maintained by **NCAE**. Please follow the guidelines below to ensure a smooth development process.

---

## 🚀 Getting Started

### 1. Clone the repository

```
git clone <repo-url>
cd <repo>
```

---

### 2. Set up environment (uv recommended)

```
uv venv
uv sync --dev
```

---

### 3. Install pre-commit hooks

```
uv run pre-commit install
```

---

## 🧪 Development Workflow

### Run tests

```
uv run pytest
```

---

### Run linting

```
uv run ruff check .
```

---

### Format code

```
uv run ruff format .
```

---

### Run all checks before commit

```
uv run pre-commit run --all-files
```

---

## ✅ Coding Guidelines

- Follow **PEP 8** (enforced via Ruff)
- Keep functions small and readable
- Prefer explicit over implicit
- Write tests for new functionality

---

## 🧪 Tests

- All new features should include tests
- Tests should be placed in `tests/`
- Naming convention: `test_*.py`

---

## 📝 Commit Message Convention

This project follows the Conventional Commits specification.

### Format

```
<type>(optional-scope): <description>
```

### Examples

***
feat(auth): add OAuth login
fix(api): handle empty response
docs(readme): update installation steps
refactor(core): simplify config loading
test(parser): add edge case coverage
chore(ci): update pipeline configuration
***

### Allowed Types

- `feat` – new feature
- `fix` – bug fix
- `docs` – documentation changes
- `refactor` – code refactoring
- `test` – tests added or updated
- `chore` – maintenance tasks
- `ci` – CI/CD related changes
- `build` – build system or dependency changes
- `perf` – performance improvements

---

## 🔀 Pull Requests

Before submitting a PR:

- ✅ Ensure tests pass
- ✅ Run pre-commit
- ✅ Keep PR focused and small
- ✅ Add description explaining the change

---

## 🐛 Issues

When reporting bugs, please include:

- Steps to reproduce
- Expected behavior
- Actual behavior
- Environment (Python version, OS)

---

## 🔒 License

By contributing, you agree that your contributions will be licensed under the project's **MIT License**, with ownership retained by **NCAE**.

---

## 📬 Questions

If you are unsure about anything, open an issue or contact the maintainers.