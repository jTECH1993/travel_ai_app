# AI Smart Travel Planner

## 1. Project Title
**AI Smart Travel Planner: A Multi-Agent LangGraph Application**

## 2. Selected Use Case
The AI Smart Travel Planner is an autonomous, agentic travel planning application. It is designed to assist users in creating highly detailed, realistic, and safe travel itineraries. The system leverages a multi-agent architecture where specialized AI agents handle different aspects of travel planning—such as weather forecasting, currency conversion, attraction recommendations, budget calculation, and travel safety—all orchestrated by a Supervisor agent.

## 3. Tools Used
- **Core Framework**: Python 3.11+
- **Agent Orchestration**: LangChain, LangGraph
- **User Interface**: Gradio (v6.0+)
- **Large Language Model (LLM)**: Groq (`llama-3.3-70b-versatile` & `llama-3.1-8b-instant`)
- **RAG & Vector Database**: FAISS (Facebook AI Similarity Search), Langchain Community Document Loaders
- **Database**: SQLite3 (for Human-in-the-loop Saved Trips)
- **Monitoring & Tracing**: LangSmith

## 4. APIs Integrated
The application integrates multiple real-time tools to fetch live data rather than relying on stale LLM training data:
- **Groq API**: High-speed LLM inference.
- **OpenWeather API (via RapidAPI)**: Provides live weather conditions, temperature, humidity, and wind speed.
- **Currency Conversion API (via RapidAPI)**: Provides real-time exchange rates for realistic budgeting.
- **Booking.com/Places API (via RapidAPI)**: Fetches real-world attractions and points of interest for the destination.

## 5. LangGraph Workflow Explanation
The system operates using a state machine (`StateGraph`) architecture:
1. **START**: The user's input and trip parameters (City, Days, Adults, etc.) are passed into the graph state.
2. **Supervisor Agent**: Analyzes the `user_request` and routes the flow to the appropriate tool node. If the user asks for a "complete plan", it routes to the start of the full chain.
3. **Tool Nodes**:
   - `weather_node`: Fetches weather data.
   - `currency_node`: Fetches exchange rates.
   - `attractions_node`: Fetches top places to visit.
   - `budget_node`: Calculates trip costs based on `travel_style`, `adults`, and `children`.
   - `rag_safety_node`: Retrieves safety guidelines from a local FAISS index.
4. **Conditional Edges**: After each tool executes, a conditional edge checks if a "complete plan" is being generated. If yes, it proceeds to the next tool in the chain. If no, it skips directly to the Final Planner.
5. **Final Planner Agent**: Compiles all gathered context into a beautifully structured Markdown itinerary, explicitly citing which tools were used.
6. **Human Approval**: The system asks the user if they wish to save the plan, demonstrating human-in-the-loop interaction before committing data to the SQLite database.

## 6. Memory Implementation
Conversational context is maintained across turns using LangGraph's `MemorySaver` checkpointer. 
```python
from langgraph.checkpoint.memory import MemorySaver

memory = MemorySaver()
workflow = StateGraph(TravelAgentState)
# ... graph setup ...
graph = workflow.compile(checkpointer=memory)
```
A unique `SESSION_ID` (thread_id) is passed in the `config` dictionary every time the graph is invoked. This allows the AI to remember previous context, meaning if a user asks "What is the weather?" after generating a plan for Dubai, the agent already knows they are talking about Dubai.

## 7. How to Run the Application
1. **Clone the repository** and open a terminal.
2. **Create and activate a conda environment**:
   ```bash
   conda create -n hr python=3.11 -y
   conda activate hr
   ```
3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure Environment Variables**:
   Add your API keys to the `.env` file (Groq API, RapidAPI, LangSmith).
5. **Run the Application**:
   ```bash
   python app.py
   ```
   *(If using PowerShell, use the absolute path to your conda python executable: `C:\Users\DELL\.conda\envs\hr\python.exe app.py`)*

## 8. Example Prompts
To test the system, try the following prompts sequentially to demonstrate full capabilities:
- **Full Routing:** Leave the chat box empty, fill the left panel (e.g., Pakistan, Multan, 5 Days, Standard, 2 Adults, 3 Children), and click *Generate Complete Plan*.
- **Memory & Specific Tool:** "What is the weather there?"
- **Human Approval:** "Save this plan."

## 9. Challenges Faced
- **API Model Deprecations:** Groq suddenly decommissioned the `llama3-70b-8192` model during development. This caused sudden 400 Bad Request errors. The fix required migrating the agent logic to the newly supported `llama-3.3-70b-versatile`.
- **Gradio 6.0 Compatibility:** Gradio 6 changed how `Chatbot` tuple formatting worked, transitioning to dictionary-based messaging. The streaming UI logic had to be rewritten to prevent type errors.
- **LLM Prompt Formatting Adherence:** Forcing the LLM to strictly output the exact Markdown format (with tool citation brackets and tables) without hallucinating required heavily engineered system prompts and dynamic string replacement.

## 10. Future Improvements
- **Interactive Map UI:** Integrating a real-time mapping API (like Google Maps) to visually plot the itinerary.
- **Flight & Hotel Booking:** Adding functionality for the agent to execute real bookings via airline and hotel APIs.
- **Multi-language Support:** Using LLMs to translate the final itinerary into the user's native language dynamically.
