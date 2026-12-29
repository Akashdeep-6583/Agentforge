# AgentForge 🤖

**A Python-based Agentic AI Assistant powered by Ollama.**

AgentForge is a local AI assistant that uses an agentic workflow to understand requests, select tools, execute multi-step tasks, and generate contextual responses.

It combines local LLM inference, tool calling, MCP, RAG, and conversation memory to provide an interactive AI experience.

## ✨ Features

- **Local LLM Integration:** Runs language models locally using Ollama.
- **Agentic Workflow:** Handles tasks through multi-step reasoning and execution.
- **Tool Calling:** Selects and executes tools based on user requests.
- **MCP Integration:** Connects with external tools using Model Context Protocol.
- **RAG:** Retrieves relevant information from a knowledge base.
- **Conversation Memory:** Maintains context across conversations.
- **Persistent Knowledge:** Stores information for future retrieval.
- **Streaming Responses:** Displays responses progressively.

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core application |
| Ollama | Local LLM inference |
| Qwen 2.5 | Language model |
| MCP | Tool integration |
| RAG | Knowledge retrieval |
| Embeddings | Semantic search |
| JSON | Data storage |

## 🏗️ Architecture

1. **User Input:** Receives the user's request.
2. **LLM Processing:** Understands the request and determines the required action.
3. **Tool Selection:** Identifies relevant tools.
4. **Tool Execution:** Executes tools, including MCP-connected tools.
5. **Knowledge Retrieval:** Retrieves relevant information using RAG when required.
6. **Memory:** Maintains conversation context.
7. **Response Generation:** Returns the final response.

## 🔮 Future Improvements

- Web search integration.
- Additional MCP tool integrations.
- Improved memory and planning.
- Support for multiple LLM providers.
- Enhanced user interface.

---

**Built with Python, Ollama, and Agentic AI.**
