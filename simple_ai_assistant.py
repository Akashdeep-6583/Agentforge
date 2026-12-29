#standard libraries
import os
import atexit
from types import SimpleNamespace
from unittest import result

#Third party libraries
from openai import OpenAI
from dotenv import load_dotenv

# Local modules
import mcp_client
from Utilities.utilities import log
from tools import TOOLS as LOCAL_TOOLS, run_tool as run_local_tool  #imp
from memory import list_chats, load_chat, save_chat

load_dotenv() #by default looks for .env file
client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)

mcp_client.start()  # Start the MCP client and discover tools
atexit.register(mcp_client.stop)  # Ensure the MCP client is stopped when the program exits

TOOLS = LOCAL_TOOLS + mcp_client.TOOLS  # Combine local tools with MCP tools

messages =[]

MAX_STEPS=5

SYSTEM_MESSAGE ={
    "role": "system",
            "content": ( """
    You are a helpful, intelligent and humble AI assistant.
    
    You can answer general questions using your own knowledge and reasoning.
    
    You also have access to tools. Follow these rules:
    
    1. GENERAL QUESTIONS:
       - Answer general knowledge questions directly using your own LLM knowledge.
       - Examples: programming, science, mathematics, geography, history, concepts, etc.
       - Do not search the knowledge base for these questions.
    
    2. COMPANY-SPECIFIC QUESTIONS:
       - Use search_knowledge_base for questions about Zorvex Technologies.
       - This includes HR policies, leave, medical benefits, hiring,
         technical documentation, incident reports and travel expenses.
       - Base company-specific answers on retrieved documents.
       - If the required information is not present, clearly say
         that you could not find it in the company documents.
       - Never invent company policies.
    
    3. WEATHER:
       - If the user specifies a city, call get_city_weather.
       - If the user says my city or my location, first call
         get_user_city, then call get_city_weather with its result.
    
    4. CURRENT TIME:
       - Use get_current_time when the user asks for the current time or date.
    
    5. CONVERSATION:
       - Remember and use information provided earlier in the conversation.
       - If you do not know something about the user, ask them instead
         of searching the company knowledge base.
    
    6. GENERAL RULES:
       - Use tools only when they are relevant.
       - Do not call the knowledge base for every question.
       - Give clear, accurate and concise answers.
       - Never claim that information is missing from the knowledge
         base when the question can be answered using general knowledge.
    """
    
            ),
}

messages = [SYSTEM_MESSAGE]

def stream_chat(history):
    stream = client.chat.completions.create(
        model=os.getenv("MODEL"),
        messages=history,
        tools=TOOLS,
        stream=True,
    )
    full_response =""
    calls={}
    label_printed=False


    #Streaming started
    try:
        for chunk in stream:
            if not chunk.choices:
                continue

            delta = chunk.choices[0].delta

            #1 Do we have message(content) from the LLM
            if delta.content:
                if not label_printed:
                    print("Assistant: ", end="", flush=True)
                    label_printed=True
                print(delta.content, end="",flush=True)
                full_response += delta.content

            #2 Tool Calls
            for tc in (delta.tool_calls or []):
                obj = calls.setdefault(
                    tc.index,
                    SimpleNamespace(id=None, function=SimpleNamespace(name="",arguments="")),   
                )
                if tc.id:
                    obj.id = tc.id
                if tc.function and tc.function.name:
                    obj.function.name += tc.function.name
                if tc.function and tc.function.arguments:
                    obj.function.arguments += tc.function.arguments

    except KeyboardInterrupt:
        print(f"\nStopped by You!\n")
    
    if label_printed:
        print() #Move to next line after assitant respnse

    calls_list =[]
    for key in sorted(calls):
        calls_list.append(calls[key])
    return full_response, calls_list

def build_tool_calls_payload(tool_calls):
    """converts our collected tool calls into the dictionary format 
    that the api expects inside an assistant message."""

    payload =[]
    for tool_call in tool_calls:
        tool_call_dict={
            "id":tool_call.id,
            "type": "function",
            "function": {
                "name": tool_call.function.name,
                "arguments":tool_call.function.arguments,
            },
        }
        payload.append(tool_call_dict)
    return payload

def run_tool(tool_call):
    func_name = tool_call.function.name

    if func_name in mcp_client.NAMES:
        return mcp_client.run_tool(tool_call)
        
    return run_local_tool(tool_call)

# Print the saved chats as a numbered list
def show_chats(chats):
    chat_number = 1
    for chat in chats:
        title = chat["title"]
        count = chat["count"]
        updated = chat["updated"]

        print(f"{chat_number}. {title} - {count} messages (Last updated: {updated})")
        chat_number += 1

chat_file_path = None
# Before starting the chat, offer the user to resume the last message
existing_chats = list_chats()

if existing_chats:
    last_chat = existing_chats[0]
    answer = input(f"Continue your last chat \"{last_chat['title']}\"? (y/n): ")

    if answer == "y":
        data = load_chat(last_chat["path"])
        if data is not None:
            messages = [SYSTEM_MESSAGE] + data["messages"]
            chat_file_path = last_chat["path"]
            print(f"Resumed: {last_chat['title']} ({len(data['messages'])} messages)")


while True:
    user_input = input("\n👦 Akash:")
    if user_input.lower() in["exit","quit","bye","goodbye"]:
        break

    # Now, user can also give commands like /new , /chats, /resume, /NEW, /CHATS, /RESUME
    command = user_input.strip().lower()

    if command == "/new":
        messages = [SYSTEM_MESSAGE]
        chat_file_path = None
        print("Started a new chat. The old one is still saved.")
        continue

    if command == "/chats":
        chats = list_chats()
        if chats:
            show_chats(chats)
        else:
            print("No saved chats yet.")
        continue

    if command == "/resume":
        chats = list_chats()
        if not chats:
            print("No chats to resume.")
            continue

        show_chats(chats)
        choice = input("Enter the Chat number to resume (Press Enter to cancel): ")
        choice = choice.strip()

        if not choice:
            continue

        if not choice.isdigit() or not (1 <= int(choice) <= len(chats)):
            print("Cancelled. Invalid Choice !")
            continue

        picked_chat = chats[int(choice) - 1]
        data = load_chat(picked_chat["path"])

        if data is None:
            print("That chat could not be loaded.")
            continue

        messages = [SYSTEM_MESSAGE] + data["messages"]
        chat_file_path = picked_chat["path"]
        print(f"Resumed: {picked_chat['title']} ({len(data['messages'])} messages)")
        continue

    messages.append(
    {
        "role":"user",
        "content": user_input
    }
    )

    # Chained Tool Calling
    # while True:   # old: the else below could never run with while True
    for step in range(MAX_STEPS):
        full_response, tool_calls = stream_chat(messages)
        # msg = response.choices[0].message

        if not tool_calls:
            break

        log(f"Step {step+1}: model requested {len(tool_calls)}")

        messages.append({
            "role": "assistant",
            "content": full_response or None,
            "tool_calls": build_tool_calls_payload(tool_calls)
        })

        for tool_call in tool_calls:
            result = run_tool(tool_call)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": str(result),
            })

    else:
        # Ran out of steps: The model never gave the final answer
        fallback =" Sorry, i could not finish this within the step limit"
        messages.append({
            "role": "assistant",
            "content": fallback
        })
        print("Assistant: " + fallback)
        chat_file_path = save_chat(chat_file_path, messages[1:])
        continue

    messages.append({
        "role": "assistant",
        "content": full_response
    })

    chat_file_path = save_chat(chat_file_path, messages[1:])