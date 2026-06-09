import sys
import os
import requests
import re
from pathlib import Path

# Конфигурация
SCRIPT_DIR = Path(__file__).parent
MODEL = "qwen2.5-coder:3b"
OLLAMA_URL_GEN = "http://localhost:11434/api/generate"
OLLAMA_URL_CHAT = "http://localhost:11434/api/chat"

def load_prompt(filename):
    with open(SCRIPT_DIR / filename, 'r') as f:
        return f.read().strip()

def clean_simple_command(text):
    text = re.sub(r'```[\w]*', '', text)
    return text.replace('`', '').strip()

# --- РЕЖИМ 1: ОБЫЧНЫЙ ---
def run_simple_mode(query):
    prompt = load_prompt("system_prompt.txt")
    try:
        res = requests.post(OLLAMA_URL_GEN, json={
            "model": MODEL,
            "prompt": f"{prompt}\n\nUser request: {query}",
            "stream": False
        }).json()
        command = clean_simple_command(res['response'])
        
        print(f"\033[1;32m> Suggested:\033[0m {command}")
        if input("Press Enter to run, or 'n' to cancel: ").lower() != 'n':
            os.system(command)
    except Exception as e:
        print(f"Error: {e}")

# --- РЕЖИМ 2: АГЕНТ ---
def run_agent_mode(query):
    system_prompt = load_prompt("agent_prompt.txt")
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": query}
    ]
    
    print(f"\033[1;35m[Agent Mode Active]\033[0m Task: {query}")

    for i in range(7):  # Лимит 7 шагов
        try:
            res = requests.post(OLLAMA_URL_CHAT, json={
                "model": MODEL, "messages": messages, "stream": False
            }).json()
            
            content = res['message']['content']
            messages.append({"role": "assistant", "content": content})

            # Ищем мысли, команды и завершение
            thought = re.search(r"THOUGHT:(.*)", content, re.IGNORECASE)
            command = re.search(r"COMMAND:(.*)", content, re.IGNORECASE)
            
            if thought:
                print(f"\n\033[1;34m[*] Thought:\033[0m {thought.group(1).strip()}")
            
            if command:
                cmd = clean_simple_command(command.group(1))
                print(f"\033[1;32m[!] Action:\033[0m {cmd}")
                
                if input("    Execute? [Y/n]: ").lower() == 'n':
                    print("Aborted by user.")
                    return

                # Выполнение и захват вывода
                output = os.popen(cmd).read()
                print(f"\033[0;37m{output}\033[0m")
                messages.append({"role": "user", "content": f"Command output:\n{output}"})
            
            if "DONE" in content.upper():
                summary = content.split("DONE")[-1].strip(": ")
                print(f"\n\033[1;32m[✔] Task Finished:\033[0m {summary}")
                break
        except Exception as e:
            print(f"Error: {e}")
            break

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print("Usage: ask [-a] <query>")
        sys.exit(1)

    if args[0] == "-a":
        run_agent_mode(" ".join(args[1:]))
    else:
        run_simple_mode(" ".join(args))
