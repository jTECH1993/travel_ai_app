import gradio as gr
import uuid
import time
from langchain_core.messages import HumanMessage

from utils.agents import graph
from utils.database import get_previous_trips, search_trip_by_city

# We'll use a single thread_id for the session memory
SESSION_ID = str(uuid.uuid4())
config = {"configurable": {"thread_id": SESSION_ID}}

def process_request(country, city, days, adults, children, currency, style, purpose, question, chat_history):
    # Auto-generate prompt if user leaves it empty
    if not question or not question.strip():
        question = f"Generate a complete travel plan for {city}, {country}."
        
    # Initialize state
    state_input = {
        "messages": [HumanMessage(content=question)],
        "country": country,
        "city": city,
        "days": int(days) if days else 1,
        "adults": int(adults) if adults else 1,
        "children": int(children) if children else 0,
        "currency": currency,
        "travel_style": style,
        "purpose": purpose,
        "tool_activity": [],
        "approval_required": False,
        "save_approved": False
    }
    
    # Stream events to show progress
    activity_log = []
    final_response = ""
    approval_req = False
    
    current_history = chat_history + [{"role": "user", "content": question}, {"role": "assistant", "content": "Analyzing your travel request..."}]
    yield current_history, "\n".join(activity_log), gr.update(visible=False), gr.update(visible=False), gr.update(visible=False)
    
    for event in graph.stream(state_input, config, stream_mode="values"):
        if "tool_activity" in event and event["tool_activity"]:
            # Get latest activity
            latest_activities = event["tool_activity"]
            new_activities = [a for a in latest_activities if a not in activity_log]
            
            for act in new_activities:
                activity_log.append(act)
                current_history[-1]["content"] = f"Thinking... ({act})"
                yield current_history, "\n".join(activity_log), gr.update(visible=False), gr.update(visible=False), gr.update(visible=False)
                time.sleep(0.5) # Fake delay for visual effect
                
        if "messages" in event and event["messages"]:
            final_response = event["messages"][-1].content
            
        if "approval_required" in event:
            approval_req = event["approval_required"]
            
    # Final output
    current_history[-1]["content"] = final_response
    
    save_visible = approval_req
    approval_msg = "### Do you want to save this plan?" if approval_req else ""
    
    yield current_history, "\n".join(activity_log), gr.update(visible=save_visible), gr.update(visible=save_visible), gr.update(value=approval_msg, visible=save_visible)

def save_plan():
    # Update state to approve saving and run graph again
    graph.update_state(config, {"save_approved": True})
    
    for event in graph.stream(None, config, stream_mode="values"):
        pass
        
    return gr.update(visible=False), gr.update(visible=False), "Plan saved successfully! Check the 'Saved Trips' tab."

def do_not_save():
    return gr.update(visible=False), gr.update(visible=False), "Plan not saved."

def refresh_history():
    return get_previous_trips()

def clear_session():
    global SESSION_ID
    global config
    SESSION_ID = str(uuid.uuid4())
    config = {"configurable": {"thread_id": SESSION_ID}}
    return [], "", "Session cleared."

# Gradio UI Layout
with gr.Blocks() as demo:
    
    # Splash Screen
    with gr.Column(visible=True) as splash_screen:
        gr.Image("logo.png", show_label=False, height=250, container=False)
        gr.Markdown("<h1 style='text-align: center;'>🌍 AI Smart Travel Planner</h1>")
        gr.Markdown("<p style='text-align: center; font-size: 1.2em;'>Plan your perfect trip with intelligent agents!</p>")
        start_btn = gr.Button("Start Planning", variant="primary", size="lg")
        
    # Main App (hidden initially)
    with gr.Column(visible=False) as main_app:
        gr.Markdown("# 🌍 AI Smart Travel Planner: A Multi-Agent LangGraph Application")
        gr.Markdown("Plan your trips with AI agents using real-time Weather, Currency, Places APIs, and RAG Safety guidelines.")
        
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("🟢 **Weather API**: Connected | 🟢 **Currency API**: Connected | 🟢 **Places API**: Connected | 🟢 **RAG**: Ready | 🟢 **Database**: Connected")
                gr.Markdown("### Trip Information Panel")
                country_input = gr.Textbox(label="Country", placeholder="e.g., UAE")
                city_input = gr.Textbox(label="City", placeholder="e.g., Dubai")
                days_input = gr.Number(label="Number of travel days", value=5, precision=0)
                
                with gr.Row():
                    adults_input = gr.Number(label="Adults", value=1, precision=0)
                    children_input = gr.Number(label="Children", value=0, precision=0)
                
                currency_input = gr.Dropdown(
                    choices=["PKR", "USD", "AED", "EUR", "GBP"], 
                    value="USD", 
                    label="Currency"
                )
                
                style_input = gr.Dropdown(
                    choices=["Budget", "Standard", "Luxury"], 
                    value="Standard", 
                    label="Travel Style"
                )
                
                purpose_input = gr.Dropdown(
                    choices=["Tourism", "Business", "Study", "Family"], 
                    value="Tourism", 
                    label="Travel Purpose"
                )
                
            with gr.Column(scale=2):
                gr.Markdown("### Chatbot")
                chatbot = gr.Chatbot(height=400)
                question_input = gr.Textbox(label="User Question", placeholder="e.g., Make a complete 5-day Dubai travel plan...")
                
                with gr.Row():
                    generate_plan_btn = gr.Button("Generate Complete Plan", variant="primary")
                    ask_btn = gr.Button("Ask Question")
                    clear_btn = gr.Button("Clear Chat")
                    
                with gr.Row():
                    quick_weather_btn = gr.Button("Check Weather")
                    quick_currency_btn = gr.Button("Convert Currency")
                    
                approval_msg = gr.Markdown("")
                with gr.Row(visible=False) as approval_row:
                    save_btn = gr.Button("✅ Yes, Save Plan", variant="primary")
                    dont_save_btn = gr.Button("❌ Do Not Save")
                    
        with gr.Row():
            with gr.Column():
                gr.Markdown("### Tool Activity Panel")
                activity_box = gr.Textbox(label="Agent Activity / Tool Execution Log", lines=10, interactive=False)
                workflow_btn = gr.Button("Show LangGraph Workflow")
                workflow_img = gr.Markdown(
                    "**LangGraph Workflow:**\n`START → Supervisor → Weather/Currency/Attractions/Budget/RAG → Final Planner → END`",
                    visible=False
                )
                
            with gr.Column():
                gr.Markdown("### Saved Trips Panel")
                with gr.Row():
                    search_city_input = gr.Textbox(show_label=False, placeholder="Search by City (e.g., Dubai)", scale=2)
                    search_btn = gr.Button("Search Trip", scale=1)
                history_box = gr.Textbox(label="Database History", lines=8, interactive=False)
                refresh_btn = gr.Button("Show All Previous Trips")

    # Event handlers
    
    # Hide splash screen and show main app
    start_btn.click(
        lambda: (gr.update(visible=False), gr.update(visible=True)),
        outputs=[splash_screen, main_app]
    )
    
    generate_plan_btn.click(
        lambda: "",
        outputs=[question_input]
    ).then(
        process_request,
        inputs=[country_input, city_input, days_input, adults_input, children_input, currency_input, style_input, purpose_input, question_input, chatbot],
        outputs=[chatbot, activity_box, save_btn, dont_save_btn, approval_msg]
    )
    
    ask_btn.click(
        process_request,
        inputs=[country_input, city_input, days_input, adults_input, children_input, currency_input, style_input, purpose_input, question_input, chatbot],
        outputs=[chatbot, activity_box, save_btn, dont_save_btn, approval_msg]
    )
    
    # Quick buttons
    quick_weather_btn.click(
        lambda: "What is the weather like?", 
        outputs=[question_input]
    ).then(
        process_request,
        inputs=[country_input, city_input, days_input, adults_input, children_input, currency_input, style_input, purpose_input, question_input, chatbot],
        outputs=[chatbot, activity_box, save_btn, dont_save_btn, approval_msg]
    )
    
    quick_currency_btn.click(
        lambda: "Convert 1000 USD to local currency", 
        outputs=[question_input]
    ).then(
        process_request,
        inputs=[country_input, city_input, days_input, adults_input, children_input, currency_input, style_input, purpose_input, question_input, chatbot],
        outputs=[chatbot, activity_box, save_btn, dont_save_btn, approval_msg]
    )
    
    clear_btn.click(clear_session, outputs=[chatbot, activity_box, approval_msg])
    
    save_btn.click(save_plan, outputs=[save_btn, dont_save_btn, approval_msg])
    dont_save_btn.click(do_not_save, outputs=[save_btn, dont_save_btn, approval_msg])
    
    refresh_btn.click(refresh_history, outputs=[history_box])
    
    workflow_btn.click(lambda: gr.update(visible=True), outputs=[workflow_img], queue=False)
    
    search_btn.click(
        lambda city: search_trip_by_city(city) if city else get_previous_trips(),
        inputs=[search_city_input],
        outputs=[history_box]
    )
    
    # Load initial history
    demo.load(refresh_history, outputs=[history_box])

if __name__ == "__main__":
    demo.launch(theme=gr.themes.Soft())
