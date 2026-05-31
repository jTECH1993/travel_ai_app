import operator
from typing import TypedDict, Annotated, List, Dict, Any, Literal
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver

from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from .config import GROQ_API_KEY, OPENAI_API_KEY
from .tools import get_weather, convert_currency, get_attractions, calculate_budget
from .rag import travel_safety_rag_tool
from .database import save_trip_plan, get_previous_trips, search_trip_by_city

# Initialize LLM
if GROQ_API_KEY and GROQ_API_KEY != "your_groq_api_key_here":
    llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=GROQ_API_KEY)
elif OPENAI_API_KEY and OPENAI_API_KEY != "your_openai_api_key_here_optional":
    llm = ChatOpenAI(model="gpt-4o-mini", api_key=OPENAI_API_KEY)
else:
    # Fallback to dummy
    llm = ChatGroq(model="llama-3.1-8b-instant", api_key="dummy")

class TravelAgentState(TypedDict):
    messages: Annotated[list, add_messages]
    country: str
    city: str
    days: int
    adults: int
    children: int
    currency: str
    travel_style: str
    purpose: str
    tool_activity: list
    final_plan: str
    approval_required: bool
    save_approved: bool

def supervisor_node(state: TravelAgentState):
    last_message = state["messages"][-1].content.lower() if state.get("messages") else ""
    activity = state.get("tool_activity", [])
    activity.append("✅ Supervisor Agent: Analyzing request routing...")
    return {"tool_activity": activity}

def route_from_supervisor(state: TravelAgentState) -> str:
    last_message = state["messages"][-1].content.lower() if state.get("messages") else ""

    if "complete plan" in last_message or "full plan" in last_message:
        return "weather_node"
    elif "weather" in last_message:
        return "weather_node"
    elif "convert" in last_message or "currency" in last_message:
        return "currency_node"
    elif "attraction" in last_message or "places" in last_message:
        return "attractions_node"
    elif "budget" in last_message or "cost" in last_message:
        return "budget_node"
    elif "safety" in last_message or "packing" in last_message:
        return "rag_safety_node"
    elif "save" in last_message or "previous" in last_message or "history" in last_message:
        return "database_node"
    else:
        return "final_planner_node"

def check_continue_complete_plan(state: TravelAgentState, current_node: str) -> str:
    last_message = state["messages"][-1].content.lower() if state.get("messages") else ""
    is_complete = "complete plan" in last_message or "full plan" in last_message
    
    flow = ["weather_node", "currency_node", "attractions_node", "budget_node", "rag_safety_node", "final_planner_node"]
    
    if is_complete and current_node in flow:
        current_idx = flow.index(current_node)
        if current_idx + 1 < len(flow):
            return flow[current_idx + 1]
            
    return "final_planner_node"

def weather_node(state: TravelAgentState):
    city = state.get("city", "Unknown")
    country = state.get("country", "Unknown")
    weather_info = get_weather(city, country)
    activity = state.get("tool_activity", [])
    activity.append("✅ Weather Tool: API called")
    return {
        "messages": [AIMessage(content=f"Weather Data: {weather_info}")],
        "tool_activity": activity
    }

def currency_node(state: TravelAgentState):
    target_currency = state.get("currency", "USD")
    conversion_info = convert_currency(1000, "USD", target_currency)
    activity = state.get("tool_activity", [])
    activity.append("✅ Currency Tool: API called")
    return {
        "messages": [AIMessage(content=f"Currency Data: {conversion_info}")],
        "tool_activity": activity
    }

def attractions_node(state: TravelAgentState):
    city = state.get("city", "Unknown")
    country = state.get("country", "Unknown")
    attractions_info = get_attractions(city, country)
    activity = state.get("tool_activity", [])
    activity.append("✅ Attractions Tool: Places API called")
    return {
        "messages": [AIMessage(content=f"Attractions Data: {attractions_info}")],
        "tool_activity": activity
    }

def budget_node(state: TravelAgentState):
    days = state.get("days", 3)
    currency = state.get("currency", "USD")
    adults = state.get("adults", 1)
    children = state.get("children", 0)
    travel_style = state.get("travel_style", "Standard")
    budget_info = calculate_budget(days, adults, children, 150, 50, 100, 200, currency, travel_style)
    activity = state.get("tool_activity", [])
    activity.append("✅ Budget Agent: Budget calculated")
    return {
        "messages": [AIMessage(content=f"Budget Data: {budget_info}")],
        "tool_activity": activity
    }

def rag_safety_node(state: TravelAgentState):
    city = state.get("city", "Unknown")
    safety_info = travel_safety_rag_tool(f"safety and packing tips for {city}")
    activity = state.get("tool_activity", [])
    activity.append("✅ RAG Safety Agent: Safety guide searched")
    return {
        "messages": [AIMessage(content=f"Safety Data: {safety_info}")],
        "tool_activity": activity
    }

def database_node(state: TravelAgentState):
    activity = state.get("tool_activity", [])
    last_message = state["messages"][-1].content.lower() if state.get("messages") else ""
    
    if "previous" in last_message or "history" in last_message:
        history = get_previous_trips()
        activity.append("✅ Database Tool: Retrieved history")
        return {
            "messages": [AIMessage(content=f"Previous Trips:\n{history}")],
            "tool_activity": activity
        }
    
    if state.get("save_approved"):
        city = state.get("city", "Unknown")
        country = state.get("country", "Unknown")
        days = state.get("days", 1)
        currency = state.get("currency", "USD")
        style = state.get("travel_style", "Standard")
        purpose = state.get("purpose", "Tourism")
        plan = state.get("final_plan", "No plan generated.")
        
        save_trip_plan(city, country, days, currency, style, purpose, plan)
        activity.append("✅ Database Tool: Plan saved")
        return {
            "messages": [AIMessage(content="Trip plan successfully saved to database.")],
            "tool_activity": activity,
            "save_approved": False,
            "approval_required": False
        }
        
    return {"tool_activity": activity}

def final_planner_node(state: TravelAgentState):
    messages = state["messages"]
    context = "\n".join([m.content for m in messages if isinstance(m, AIMessage)])
    
    user_request = messages[-1].content.lower() if messages else ""
    is_complete_plan = "plan" in user_request
    
    if is_complete_plan:
        prompt = f"""
        You are an expert AI Travel Planner. Based on the user request and the gathered context, 
        generate a complete, structured travel plan.
        
        User Request: {messages[-1].content if messages else "Generate a travel plan"}
        Context: {context}
        
        Details provided by user:
        - Destination: {state.get("city", "")}, {state.get("country", "")}
        - Days: {state.get("days", "")}
        - Travelers: {state.get("adults", 1)} Adults, {state.get("children", 0)} Children
        - Travel Style: {state.get("travel_style", "")}
        - Purpose: {state.get("purpose", "")}
        - Currency: {state.get("currency", "")}
        
        Use this exact markdown format (do not deviate from the bracketed titles):
        # AI Travel Plan for [City], [Country]
        
        ## Trip Summary [Supervisor Agent]
        - Destination: {state.get("city", "")}, {state.get("country", "")}
        - Number of Days: {state.get("days", "")}
        - Travel Style: {state.get("travel_style", "")}
        - Travel Purpose: {state.get("purpose", "")}
        - Currency: {state.get("currency", "")}
        
        ## Weather Overview [Weather Agent + OpenWeather RapidAPI Tool]
        (List the temperature, condition, humidity, wind speed, and travel advice from context. Temperature MUST be shown in °C and °F)
        
        ## Top Attractions [Attractions Agent + Booking/Places RapidAPI Tool]
        (List top 5 attractions with a short description as a numbered list)
        
        ## Estimated Budget [Budget Agent + Custom Python Calculator Tool]
        (Create a Markdown table with Category and Estimated Cost. Below the table, explicitly state that this budget is customized for {state.get("adults", 1)} Adults and {state.get("children", 0)} Children, and mention the number of hotel rooms calculated. If currency conversion was used, add a note saying [Currency Agent + Currency RapidAPI Tool])
        
        ## Safety and Travel Checklist [RAG Safety Agent + FAISS Travel Safety Guide]
        (Create a bulleted list of 5 safety/travel tips)
        
        ## Suggested Day-by-Day Itinerary [Final Planner Agent]
        (For each day, include specific activities AND explicitly recommend local restaurants for breakfast, lunch, and dinner. For each restaurant, you MUST provide estimated prices AND specific real-world street/area locations so the user can trace them on Google Maps. Also, explicitly recommend a hotel on Day 1 that perfectly matches the travel purpose: {state.get("purpose", "")}.)
        ### Day 1
        ...
        
        ## Final Recommendations [Final Planner Agent]
        (Give practical advice)
        
        ## Tools Used Summary
        (Create a markdown table with headers: Agent / Tool | Purpose | Status. Use the context and your knowledge of the workflow to fill it accurately.)
        """
    else:
        prompt = f"""
        You are a helpful travel assistant. Please answer the user's specific question using ONLY the provided context data.
        
        User Question: {messages[-1].content if messages else ""}
        Context Data from Tools:
        {context}
        
        Do NOT generate a full travel plan unless explicitly asked. Just answer the question concisely using the data.
        """
    
    try:
        response = llm.invoke([SystemMessage(content=prompt)])
        final_plan = response.content
    except Exception as e:
        final_plan = f"Error generating plan with LLM: {str(e)}. Please check API keys."
    
    activity = state.get("tool_activity", [])
    activity.append("✅ Final Planner Agent: Final response generated")
    
    approval_required = True if state.get("city") else False
    
    return {
        "final_plan": final_plan,
        "messages": [AIMessage(content=final_plan)],
        "tool_activity": activity,
        "approval_required": approval_required
    }

def human_approval_node(state: TravelAgentState):
    return state

workflow = StateGraph(TravelAgentState)

workflow.add_node("supervisor_node", supervisor_node)
workflow.add_node("weather_node", weather_node)
workflow.add_node("currency_node", currency_node)
workflow.add_node("attractions_node", attractions_node)
workflow.add_node("budget_node", budget_node)
workflow.add_node("rag_safety_node", rag_safety_node)
workflow.add_node("database_node", database_node)
workflow.add_node("final_planner_node", final_planner_node)
workflow.add_node("human_approval_node", human_approval_node)

workflow.set_entry_point("supervisor_node")

workflow.add_conditional_edges("supervisor_node", route_from_supervisor)

workflow.add_conditional_edges("weather_node", lambda s: check_continue_complete_plan(s, "weather_node"))
workflow.add_conditional_edges("currency_node", lambda s: check_continue_complete_plan(s, "currency_node"))
workflow.add_conditional_edges("attractions_node", lambda s: check_continue_complete_plan(s, "attractions_node"))
workflow.add_conditional_edges("budget_node", lambda s: check_continue_complete_plan(s, "budget_node"))
workflow.add_conditional_edges("rag_safety_node", lambda s: check_continue_complete_plan(s, "rag_safety_node"))

workflow.add_edge("final_planner_node", "human_approval_node")

def route_from_approval(state: TravelAgentState):
    if state.get("save_approved"):
        return "database_node"
    return END

workflow.add_conditional_edges("human_approval_node", route_from_approval)
workflow.add_edge("database_node", END)

memory = MemorySaver()
graph = workflow.compile(checkpointer=memory)
