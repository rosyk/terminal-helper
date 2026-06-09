import sys
import os
import codecs
import requests
import re
import yaml
from pathlib import Path
SCRIPT_DIR = Path(__file__).parent
CONFIG_PATH = SCRIPT_DIR / "config.yaml"

CONFIG = None
COLORS = None


class ConfigError(Exception):
    pass


class OllamaNotRunningError(Exception):
    pass


def normalize_ansi(code):
    if "\x00" in code:
        # YAML double-quoted "\033..." parses \0 as null, leaving "33..."
        code = "\x1b" + code.split("\x00", 1)[1][2:]
    elif "\\" in code:
        code = codecs.decode(code, "unicode_escape")
    return code


def load_config():
    if not CONFIG_PATH.exists():
        raise ConfigError(f"Config file not found: {CONFIG_PATH}")

    with open(CONFIG_PATH) as f:
        config = yaml.safe_load(f)

    if not config:
        raise ConfigError(f"Config file is empty: {CONFIG_PATH}")

    if "colors" in config:
        config["colors"] = {
            name: normalize_ansi(value)
            for name, value in config["colors"].items()
        }

    return config


def ollama_post(url, payload):
    try:
        res = requests.post(url, json=payload, timeout=60)
        res.raise_for_status()
        return res.json()
    except requests.RequestException as e:
        raise OllamaNotRunningError(
            f"Ollama is unreachable at {url}. Start it with: ollama serve"
        ) from e


def load_prompt(filename):
    with open(SCRIPT_DIR / filename) as f:
        return f.read().strip()


def clean_simple_command(text):
    text = re.sub(r"```[\w]*", "", text)
    return text.replace("`", "").strip()


def confirm_execution(prompt):
    while True:
        answer = input(prompt).strip().lower()
        if answer in ("", "y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please enter Y (or Enter) to confirm, or N to cancel.")


# --- MODE 1: SIMPLE ---
def run_simple_mode(query):
    prompt = load_prompt(CONFIG["system_prompt_file"])
    res = ollama_post(CONFIG["ollama_url_gen"], {
        "model": CONFIG["model"],
        "prompt": f"{prompt}\n\nUser request: {query}",
        "stream": False,
    })
    command = clean_simple_command(res["response"])

    c = COLORS
    print(f"\n{c['suggested']}> Suggested:{c['reset']} {command}")
    if confirm_execution("Press Enter or Y to run, N to cancel: "):
        os.system(command)


# --- MODE 2: AGENT ---
def run_agent_mode(query):
    system_prompt = load_prompt(CONFIG["agent_prompt_file"])
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": query},
    ]

    c = COLORS
    print(f"{c['agent']}[Agent Mode Active]{c['reset']} Task: {query}")

    for _ in range(CONFIG["max_steps"]):
        res = ollama_post(CONFIG["ollama_url_chat"], {
            "model": CONFIG["model"],
            "messages": messages,
            "stream": False,
        })

        content = res["message"]["content"]
        messages.append({"role": "assistant", "content": content})

        thought = re.search(r"THOUGHT:(.*)", content, re.IGNORECASE)
        command = re.search(r"COMMAND:(.*)", content, re.IGNORECASE)

        if thought:
            print(f"\n{c['thought']}[*] Thought:{c['reset']} {thought.group(1).strip()}")

        if command:
            cmd = clean_simple_command(command.group(1))
            print(f"{c['action']}[!] Action:{c['reset']} {cmd}")

            if not confirm_execution("    Execute? [Y/n]: "):
                print("Aborted by user.")
                return

            output = os.popen(cmd).read()
            print(f"{c['output']}{output}{c['reset']}")
            messages.append({"role": "user", "content": f"Command output:\n{output}"})

        if "DONE" in content.upper():
            summary = content.split("DONE")[-1].strip(": ")
            print(f"\n{c['done']}[✔] Task Finished:{c['reset']} {summary}")
            break


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print("Usage: ask [-a] <query>")
        sys.exit(1)

    try:
        CONFIG = load_config()
        COLORS = CONFIG["colors"]

        if args[0] == "-a":
            run_agent_mode(" ".join(args[1:]))
        else:
            run_simple_mode(" ".join(args))
    except ConfigError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except OllamaNotRunningError as e:
        print(f"Error: {e}")
        sys.exit(1)
