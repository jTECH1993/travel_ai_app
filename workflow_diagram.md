```mermaid
graph TD
    User([User Request]) --> UI[Gradio UI]
    UI --> Supervisor[Supervisor Agent]
    
    Supervisor --> |route| Router{Determine Intent}
    
    Router --> |"weather"| Weather[Weather Agent]
    Router --> |"currency"| Currency[Currency Agent]
    Router --> |"attractions"| Attractions[Attractions Agent]
    Router --> |"budget"| Budget[Budget Agent]
    Router --> |"safety"| RAG[RAG Safety Agent]
    Router --> |"history/save"| DB_Node[Database Agent]
    Router --> |"complete plan"| Complete_Flow[Sequential Tools]
    Router --> |"other"| Planner[Final Planner Agent]
    
    Weather -.-> |data| Planner
    Currency -.-> |data| Planner
    Attractions -.-> |data| Planner
    Budget -.-> |data| Planner
    RAG -.-> |data| Planner
    Complete_Flow -.-> |context| Planner
    
    Planner --> HumanLoop{Human Approval?}
    
    HumanLoop --> |Approve| DB_Save[Save to SQLite]
    HumanLoop --> |Reject| Output[Final Output to User]
    DB_Save --> Output
    DB_Node --> Output
```
