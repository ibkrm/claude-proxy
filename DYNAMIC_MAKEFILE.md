# Dynamic Makefile & Auto-Linting Setup

This repository now has a **fully dynamic Makefile** and **automatic linting** to ensure agents always maintain code quality.

## 🎯 What's New

### 1. Dynamic Makefile Configuration

The Makefile is now fully configurable via environment variables or command-line overrides:

```bash
# Override via command line
make dev PORT=3000 HOST=127.0.0.1

# Override via environment variables
export SERVER__PORT=9000
make dev

# See current configuration
make show-config
```

**Configurable Variables:**
- `HOST` - Server host (default: 0.0.0.0)
- `PORT` - Server port (default: 8000)
- `WORKERS` - Number of workers (default: 4)
- `RELOAD` - Enable hot reload (default: true)
- `SRC_DIR` - Source directory (default: src)
- `TESTS_DIR` - Tests directory (default: tests)

### 2. Automatic Linting for Agents

Three mechanisms ensure agents always lint code:

#### A. Git Pre-Commit Hook (Automatic)
```bash
make hook-install    # Install once
git commit ...       # Auto-runs linting every commit
```

#### B. Make Commands (Manual)
```bash
make format          # Format + lint fix
make lint-modified   # Lint only changed files
make lint-all        # Lint everything
```

#### C. Agent Write Script (Built-In)
```bash
python scripts/agent_write.py path/to/file.py "content"
```

## 📋 Agent Workflow

### Standard Agent Pattern

```python
# 1. Read file
[Read tool: src/claude_proxy/example.py]

# 2. Make changes
[Edit tool: src/claude_proxy/example.py]

# 3. IMMEDIATELY lint
[Bash tool: make format]

# 4. Verify
[Bash tool: make check]
```

### Quick Reference Card

| Action | Command | When to Use |
|--------|---------|-------------|
| After file edit | `make format` | Every time! |
| Before finishing | `make check` | Verify quality |
| Lint only changed | `make lint-modified` | After multiple edits |
| Full project lint | `make lint-all` | Before major milestone |
| Show config | `make show-config` | Check settings |
| Run dev server | `make dev` | Development |
| Run prod server | `make run` | Production |

## 🔧 How It Works

### Makefile Dynamics

Variables are read in this order (later overrides earlier):

1. **Makefile defaults** - Fallback values
2. **Environment variables** - `SERVER__PORT`, `SERVER__HOST`, etc.
3. **Command line** - `make dev PORT=3000`

Example:
```bash
# Uses default 8000
make dev

# Uses env var 9000
SERVER__PORT=9000 make dev

# Uses command line 3000 (overrides both)
make dev PORT=3000
```

### Auto-Linting Hook

The pre-commit hook (`.git/hooks/pre-commit`) automatically:

1. Runs `make format` on all code
2. Checks if files changed after formatting
3. If changed → Stops commit and asks you to review
4. Runs `make lint` to verify no errors
5. If errors → Stops commit and shows errors
6. If all good → Allows commit to proceed

## 📚 Documentation

- **AGENTS.md** - Standard format for guiding AI coding agents (setup, conventions, testing)
- **Makefile** - Run `make help` for all commands

## 🚀 Quick Start

### For New Developers

```bash
# Install dependencies
make install

# Install pre-commit hook
make hook-install

# Start development
make dev
```

### For Agents

```bash
# After making changes
make format

# Before completing task
make check
```

### For CI/CD

```bash
# Check code quality
make check

# Run tests
make test
```

## ⚠️ Important Reminders

### For Agents
- **ALWAYS** run `make format` after using Write/Edit tools
- **NEVER** skip linting to "save time"
- **VERIFY** with `make check` before saying you're done

### For Humans
- Install hooks: `make hook-install`
- Review auto-formatted changes before committing
- Run `make check` before pushing

### For Everyone
- The Makefile is dynamic - use `make show-config` to verify settings
- Override settings with environment vars or command-line args
- All Python files are automatically formatted/linted

## 🎓 Examples

### Override Server Port
```bash
make dev PORT=3000
# Starts server on http://0.0.0.0:3000
```

### Override Multiple Settings
```bash
make dev HOST=127.0.0.1 PORT=9000 RELOAD=false
# Starts on localhost:9000 without reload
```

### Use Environment Variables
```bash
export SERVER__PORT=8080
export SERVER__HOST=localhost
make dev
# Uses port 8080 and localhost
```

### Lint After Agent Work
```bash
# Agent just modified files
make lint-modified

# Shows what was linted and any issues found
```

### Full Quality Check
```bash
make check
# Runs all linting and format checks
# Exits with error if issues found
```

## 🔍 Troubleshooting

### Pre-commit hook not running?
```bash
# Reinstall the hook
make hook-install

# Verify it exists
ls -la .git/hooks/pre-commit

# Test it
.git/hooks/pre-commit
```

### Makefile using wrong values?
```bash
# Check what it's using
make show-config

# See if env vars are set
echo $SERVER__PORT
```

### Linting failing?
```bash
# See what's wrong
make lint

# Auto-fix what you can
make format

# Check again
make check
```

## 📝 Summary

✅ **Makefile is fully dynamic** - Configure via ENV or CLI
✅ **Auto-linting set up** - Hooks + Make commands + Scripts
✅ **Agent guidelines documented** - Clear workflow examples
✅ **Multiple linting methods** - Choose what works for you

**Remember**: If you write code, lint it! `make format` is your friend. 🎨
