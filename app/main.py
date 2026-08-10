import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from openai import OpenAI


MODEL = "anthropic/claude-haiku-4.5"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
MAX_TURNS = 50

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "Read",
            "description": "Read and return the contents of a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path to the file to read",
                    }
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Write",
            "description": "Write content to a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path of the file to write to",
                    },
                    "content": {
                        "type": "string",
                        "description": "The content to write to the file",
                    },
                },
                "required": ["file_path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "Bash",
            "description": "Execute a shell command",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The command to execute",
                    }
                },
                "required": ["command"],
            },
        },
    },
]


def workspace_path(file_path: str) -> Path:
    path = (PROJECT_ROOT / file_path).resolve()
    try:
        path.relative_to(PROJECT_ROOT)
    except ValueError as error:
        raise ValueError("file path must stay inside the project directory") from error
    return path


def read_file(file_path: str) -> str:
    return workspace_path(file_path).read_text(encoding="utf-8")


def write_file(file_path: str, content: str) -> str:
    workspace_path(file_path).write_text(content, encoding="utf-8")
    return "File written successfully"


def run_command(command: str) -> str:
    try:
        result = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            shell=True,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as error:
        return f"Command could not be started: {error}"

    output = result.stdout + result.stderr
    if result.returncode:
        return f"Command failed with exit code {result.returncode}\n{output}"
    return output


def execute_tool(tool_call) -> str:
    try:
        arguments = json.loads(tool_call.function.arguments)
        name = tool_call.function.name

        if name == "Read":
            return read_file(arguments["file_path"])
        if name == "Write":
            return write_file(arguments["file_path"], arguments["content"])
        if name == "Bash":
            return run_command(arguments["command"])
        return f"Unknown tool: {name}"
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        return f"Tool error: {error}"


def assistant_message(message) -> dict:
    result = {"role": "assistant", "content": message.content}
    if message.tool_calls:
        result["tool_calls"] = [
            {
                "id": tool_call.id,
                "type": "function",
                "function": {
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments,
                },
            }
            for tool_call in message.tool_calls
        ]
    return result


def run_agent(client: OpenAI, prompt: str) -> str:
    messages = [{"role": "user", "content": prompt}]

    for _ in range(MAX_TURNS):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
        )
        if not response.choices:
            raise RuntimeError("the model returned no choices")

        message = response.choices[0].message
        messages.append(assistant_message(message))
        if not message.tool_calls:
            return message.content or ""

        for tool_call in message.tool_calls:
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": execute_tool(tool_call),
                }
            )

    raise RuntimeError("the agent exceeded the maximum number of turns")


def main() -> int:
    parser = argparse.ArgumentParser(description="A small local coding agent")
    parser.add_argument("-p", "--prompt", required=True)
    args = parser.parse_args()

    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("OPENROUTER_API_KEY is not set", file=sys.stderr)
        return 1

    try:
        client = OpenAI(
            api_key=api_key,
            base_url=os.getenv(
                "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"
            ),
        )
        print(run_agent(client, args.prompt))
    except Exception as error:
        print(f"Agent error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
