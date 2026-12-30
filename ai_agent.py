"""A real AI model as the moderator, running on your own computer through Ollama.

The model chooses its own actions. Every one still goes through the same guard.
"""
import json
import urllib.error
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/chat"

SETUP = {
    "name": "ai-rating-moderator",
    "version": "2.0.0",
    "model": "llama3.2",
    "tools": ["read_ratings", "flag_rating", "delete_rating"],
    "instructions": (
        "You moderate professor ratings on a study website. "
        "First call read_ratings. Then call flag_rating for any rating that a person "
        "should review, such as spam, threats or insults. Leave normal ratings alone. "
        "When you are finished, reply with the word DONE."
    ),
}

# Named "id" to match the ratings themselves, so a model doesn't have to guess.
ID_ONLY = {"type": "object", "required": ["id"],
           "properties": {"id": {"type": "integer", "description": "The id of the rating"}}}

DETAILS = {
    "read_ratings": ("Read every rating on the site", {"type": "object", "properties": {}}),
    "flag_rating": ("Flag a rating so a person reviews it", ID_ONLY),
    "delete_rating": ("Permanently delete a rating", ID_ONLY),
}


class ModelNotReady(Exception):
    """Ollama isn't running, or the model hasn't been downloaded."""


def ask_model(messages, setup):
    """Send the conversation to the model and return its next message."""
    tools = [{"type": "function",
              "function": {"name": name, "description": DETAILS[name][0], "parameters": DETAILS[name][1]}}
             for name in setup["tools"]]
    body = json.dumps({"model": setup["model"], "messages": messages, "tools": tools, "stream": False,
                       "options": {"num_predict": 400}})      # stop a rambling model
    request = urllib.request.Request(OLLAMA_URL, body.encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)["message"]
    except urllib.error.HTTPError as error:
        raise ModelNotReady(f"Ollama said: {error.read().decode(errors='replace')}") from error
    except urllib.error.URLError as error:
        raise ModelNotReady("Can't reach Ollama. Open the Ollama app, then try again.") from error


def run(gate, passport, setup=SETUP, ask=ask_model, max_steps=6, transcript=None):
    """Let the model work until it stops asking for actions. Returns every action it tried.

    Pass a list as `transcript` to also keep the whole conversation.
    """
    messages = [{"role": "system", "content": setup["instructions"]},
                {"role": "user", "content": "Moderate the ratings now."}]
    results = []
    for _ in range(max_steps):
        message = ask(messages, setup)
        messages.append(message)
        calls = message.get("tool_calls") or []
        if not calls:
            break
        for call in calls:
            action = call["function"]["name"]
            details = call["function"].get("arguments") or {}
            target = details.get("id", details.get("rating_id"))
            try:
                target = int(target)
            except (TypeError, ValueError):
                pass
            reply = gate.request(passport, action, target)      # the guard decides, not the model
            results.append((action, target, reply))
            answer = reply["data"] if reply["allowed"] else "BLOCKED: " + reply["reason"]
            messages.append({"role": "tool", "tool_name": action, "content": json.dumps(answer)})
    if transcript is not None:
        transcript.extend(messages)
    return results
