# 06_function_calling.py
# Goal: give the model a fake weather tool, then ask two questions: one that needs the tool,
# and one that does not. For each, see whether the model chose to use the tool, and print the answer.

# Load Python's system tools, used here for printing and for reading JSON text.
# Why: sys fixes how text is printed; json turns the tool's arguments into a usable value.
import sys
import json

# Tell the terminal to print in UTF-8, which can show every character the model sends.
# Why: same fix as scripts 03 to 05; the "°" in the weather answer needs it on Windows.
sys.stdout.reconfigure(encoding="utf-8")

# Load the tool that reads secret values from the .env file.
# Why: keeps the API key out of the code, same as the earlier scripts.
from dotenv import load_dotenv

# Load the official Mistral client library.
# Why: same library as the earlier scripts, so the setup is the same.
from mistralai.client import Mistral

# Read MISTRAL_API_KEY from the .env file into the environment.
# Why: the client below needs the key before it can make any call.
load_dotenv()

# Create the client. It reads the key from the environment that load_dotenv() filled.
# Why: one client is enough for all calls in this script.
client = Mistral()

# Name of the model. "-latest" means Mistral's current small model.
# Why small: the cheapest model that does the job, as CLAUDE.md asks.
MODEL_NAME = "mistral-small-latest"

# The fake tool. This is the real Python function the script runs when the model asks for it.
# Why fake: it returns the same answer for any city, so no real weather service is needed.
def get_weather(city):
    # Return a fixed answer for any city.
    # Why: the point of this script is the tool-calling flow, not real weather data.
    return "22°C and sunny"

# The description of the tool that we send to the model.
# Why: the model never sees the Python function. It only sees this description, and decides from it.
WEATHER_TOOL = {
    # Say this is a function the model is allowed to ask us to run.
    "type": "function",
    "function": {
        # The name the model uses when it asks for this tool.
        "name": "get_weather",
        # A plain-English description of what the tool does and when to use it.
        # Why: this is the main clue the model uses to decide whether the tool fits the question.
        "description": "Get the current weather for a city. Use this only for questions about weather.",
        # The inputs the tool expects, written as a JSON schema.
        # Why: this tells the model the tool needs one text value called "city".
        "parameters": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "The name of the city, for example Paris",
                },
            },
            "required": ["city"],
        },
    },
}

# Ask one question, let the model decide whether to use the tool, and print what happened.
def ask_with_tool(question):
    # Start the conversation with the user's question.
    # Why: this list grows as we add the model's tool request and the tool's result.
    messages = [{"role": "user", "content": question}]

    # Send the question together with the tool description.
    # Why: this is where the model decides. With tool_choice="auto" (the default), it may answer
    # directly or ask us to run the tool.
    first_response = client.chat.complete(
        model=MODEL_NAME,
        messages=messages,
        tools=[WEATHER_TOOL],
        tool_choice="auto",
        max_tokens=200,
    )

    # Look at the model's reply.
    first_message = first_response.choices[0].message

    # Print the question first so the output is easy to follow.
    print("Question:", question)

    # If the model did not ask for any tool, it answered on its own.
    if not first_message.tool_calls:
        # Say the tool was not used.
        print("Model decided to call the tool: NO")
        # Print the model's direct answer.
        print("Final answer:", first_message.content)
        print()
        # Stop here; there is nothing else to do for this question.
        return

    # Otherwise the model asked for the tool. Say so.
    print("Model decided to call the tool: YES")

    # Add the model's tool request to the conversation, so the model can see it later.
    # Why: the model needs to know what it asked for before it reads the result.
    messages.append({
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": call.id,
                "type": "function",
                "function": {"name": call.function.name, "arguments": call.function.arguments},
            }
            for call in first_message.tool_calls
        ],
    })

    # Go through each tool request the model made.
    for call in first_message.tool_calls:
        # Print which tool was requested and with what inputs.
        print("Tool requested:", call.function.name, "with arguments", call.function.arguments)

        # The arguments may come back as text; turn them into a dictionary if so.
        # Why: we need to read the "city" value out of them.
        arguments = call.function.arguments
        if isinstance(arguments, str):
            arguments = json.loads(arguments)

        # Run our fake Python function with the city the model asked for.
        # Why: this is the step where our code does the work; the model only asked for it.
        result = get_weather(arguments["city"])

        # Print the tool's result so you can see what the model received.
        print("Tool result:", result)

        # Send the result back to the model, linked to its request by the id.
        # Why: the model needs the result to write its final answer.
        messages.append({
            "role": "tool",
            "name": call.function.name,
            "content": result,
            "tool_call_id": call.id,
        })

    # Send the whole conversation back to the model so it can write the final answer.
    # Why: the model now has the question, its tool request, and the tool result.
    final_response = client.chat.complete(
        model=MODEL_NAME,
        messages=messages,
        tools=[WEATHER_TOOL],
        max_tokens=200,
    )

    # Print the final answer.
    print("Final answer:", final_response.choices[0].message.content)
    print()

# Question 1: needs the weather tool.
ask_with_tool("What's the weather in Paris?")

# Question 2: does not need the weather tool; the model should answer directly.
ask_with_tool("What's the capital of France?")
