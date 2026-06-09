# terminal-helper

A terminal tool for generating command syntax and executing small tasks. There are two modes: single-query mode and agent mode. Single-query mode generates a response immediately, while agent mode supports “think-and-execute”. This distinction is primarily intended for small models, to prevent them from overthinking in agent mode.

## Requirements

- **Python 3.10+**
- **Ollama** running locally with a compatible model pulled

Install Ollama from [ollama.com](https://ollama.com), then start the service and pull a model:

```bash
ollama pull qwen2.5-coder:3b
```

## Install

```bash
git clone <repo-url> terminal-helper
cd terminal-helper

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Optional: add a shell alias or symlink so you can run `ask` from anywhere:

```bash
# alias (add to ~/.bashrc or ~/.config/fish/config.fish)
alias ask='/path/to/terminal-helper/venv/bin/python /path/to/terminal-helper/ask.py'

# or symlink
ln -s /path/to/terminal-helper/ask.py ~/.local/bin/ask
chmod +x /path/to/terminal-helper/ask.py
```

`config.yaml` must exist next to `ask.py`. Copy or edit the provided file before first use.

## Usage

### Simple mode

Suggests one command for your request. You must confirm before it runs.

```bash
ask list files larger than 100MB in current directory
ask show disk usage by folder in /home
```

Press **Enter** or **Y** to run the suggested command. Press **N** to cancel.

### Agent mode

Runs a multi-step loop: the model thinks, proposes a command, waits for output, then continues until the task is done or `max_steps` is reached. Each command requires your approval.

```bash
ask -a check active services on this computer
ask -a find the 10 largest files in my home directory
```

## Configuration

All settings live in `config.yaml` beside `ask.py`. The file is required.

| Key | Description |
|-----|-------------|
| `model` | Ollama model name (e.g. `qwen2.5-coder:3b`) |
| `ollama_url_gen` | Ollama `/api/generate` endpoint for simple mode |
| `ollama_url_chat` | Ollama `/api/chat` endpoint for agent mode |
| `system_prompt_file` | Path to the system prompt for simple mode (relative to script dir) |
| `agent_prompt_file` | Path to the system prompt for agent mode (relative to script dir) |
| `max_steps` | Maximum agent loop iterations |
| `colors` | ANSI color codes for terminal output (see below) |

### Color keys

| Key | Used for |
|-----|----------|
| `suggested` | Suggested command label (simple mode) |
| `agent` | Agent mode header |
| `thought` | Agent thought lines |
| `action` | Agent command lines |
| `output` | Command stdout/stderr |
| `done` | Task finished message |
| `reset` | Reset terminal styling |

Use `\x1b[...]` for ANSI escapes in YAML double-quoted strings. Avoid `\033` in double quotes — YAML treats `\0` as a null byte and breaks colors.

### Prompt files

- `system_prompt.txt` — instructions for single-query mode
- `agent_prompt.txt` — instructions for agent mode

You can edit these files to change model behaviour.

## Safety

Every command requires explicit confirmation (**Y** / **Enter** to run, **N** to cancel). Prompts include basic guardrails against destructive commands, but review each suggestion before approving.
