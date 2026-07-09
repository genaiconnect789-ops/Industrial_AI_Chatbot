from typing import Literal
from typing_extensions import TypedDict
import pandas as pd
import streamlit as st
from db_utils import connect_database, run_query, get_database_schema
from llms_utils import get_query_from_llm, get_response_for_query_result
from sql_utils import initialize_state, generate_sql_query, execute_query, generate_response, display_response
from rag_utils import retrieve, generate, initialize_vector_store
from plotly_utils import initialize_state_for_plot, generate_sql_query_for_plot, execute_query_for_plot, generate_plotly_code, execute_and_display_plot
from table_utils import initialize_state_for_table, generate_sql_query_for_table, execute_query_for_table, display_for_table
from oee import create_query_for_oee,initialize_state_for_oee,quality_calculation,calculate_oee
from langgraph.graph import START,END,StateGraph
from langchain_groq import ChatGroq
import os
import plotly.graph_objects as go
from langchain_openai import ChatOpenAI
import os
from dataclasses import dataclass
from typing import List, Optional
from dotenv import load_dotenv
load_dotenv()
# Load API Key
# Load API Key - Changed to use OpenAI
# api_key = os.getenv("OPENAI_API_KEY")
# if not api_key:
#     raise ValueError("Missing OpenAI API Key")

# # Changed to use OpenAI model
# llm = ChatOpenAI(api_key=api_key, model_name="gpt-4",temperature=0.3)

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("Missing Groq API Key")

llm = ChatGroq(api_key=api_key, model_name="llama-3.3-70b-versatile")


class PlotDescriptor:
    df_columns :List[str]
    chart_type: str
    x_col : str
    y_col : Optional[str] = None
    title: str=""
    color_col:Optional[str]= None
    
class State(TypedDict):
    question: str
    context: list
    answer: str
    schema: str
    history: list
    query: str
    result: str
    db: object
    df: pd.DataFrame
    plotly_code: str
    vector_store: object 
    fig : Optional[go.Figure]
    date: str
    start_time: str
    end_time : str
    total_units: int
    good_units: int
    downtime: int
    availability: int
    performance: int
    quality: int
    planned_time_min: int

def router(state: State):
    """Determines the type of request: SQL, RAG, PLOT, TABLE or OEE"""
    question = state["question"]
    prompt = f"""
            You are an expert task classifier. Analyze the following user query and classify it into exactly one of these categories:

            1. "SQL" - If the query requires extracting specific data from a database using filters, aggregations, or joins
            Examples: 
            - "Show me sales from last quarter"
            - "What's the average customer age by region?"

            2. "RAG" - If the query requires general knowledge or document-based information retrieval
            Examples:
            - "Explain how our refund policy works"
            - "What are the benefits of our premium plan?"

            3. "PLOT" - If the query explicitly asks for a chart/graph/visualization or implies visual representation
            Examples:
            - "Show me a trend of monthly sales"
            - "Graph the relationship between price and demand"
            - "Visualize our customer distribution"

            4. "TABLE" - If the query asks for:
            - Tabular output explicitly ("show as table", "in table format")
            - Raw data without processing ("give me the raw numbers")
            - Complete datasets ("export all customer records")
            - Comparisons that are better shown in tables ("compare features side by side")
            
            5. "OEE" - If the Query asks for OEE calculations

            Examples:
            - "Display the results in a table"
            - "Give me all order records from last week"
            - "Show a comparison of product specs in tabular form"

            Query: "{question}"

            Important Rules:
            - Choose the most specific matching category
            - Prefer "TABLE" over "SQL" when raw data or explicit table format is requested
            - Prefer "PLOT" when visualization terms are used
            - Respond with exactly one word: SQL, RAG, PLOT, TABLE or OEE
            """
    classify_query = llm.invoke(prompt).content.strip()
    return {"answer": classify_query}

def sql_bot(state:State):
    print("SQL Bot Returning State:", state)
    print("I am SQL Chatbot, do you have any questions for me")
    return state

def rag_bot(state: State):
    print("RAG bot activated..........Processing your query...")
    return {}

def plot_bot(state: State):
    print("Plot bot activate.................ploting the curve")
    return {}

def table_bot(state: State):
    print("This is your table bot............making your table")
    return {}

def oee_bot(state: State):
    print("This is your oee bot............making your calculations.")
    return {}

builder_graph = StateGraph(State)


builder_graph.add_node("router", router)


builder_graph.add_node("RAG_bot", rag_bot)
builder_graph.add_node("Init_VectorStore", initialize_vector_store)
builder_graph.add_node("retrieve", retrieve)
builder_graph.add_node("generate",generate)

builder_graph.add_node("SQL_bot", sql_bot)
builder_graph.add_node("initialize_state", initialize_state)
builder_graph.add_node("generate_sql_query",generate_sql_query)
builder_graph.add_node("execute_query",execute_query)
builder_graph.add_node("Generate_response", generate_response)
builder_graph.add_node("display_response",display_response)

builder_graph.add_node("PLOT_bot",plot_bot)
builder_graph.add_node("Initialize_state_for_plot", initialize_state_for_plot)
builder_graph.add_node("generate_sql_query_for_plot",generate_sql_query_for_plot)
builder_graph.add_node("execute_query_for_plot",execute_query_for_plot)
builder_graph.add_node("generate_plotly_code",generate_plotly_code)
builder_graph.add_node("execute_and_display_plot",execute_and_display_plot)

builder_graph.add_node("TABLE_bot",table_bot)
builder_graph.add_node("Table_initialization",initialize_state_for_table)
builder_graph.add_node("Table_query",generate_sql_query_for_table)
builder_graph.add_node("Table_execute",execute_query_for_table)
builder_graph.add_node("Table_result",display_for_table)

builder_graph.add_node("OEE_bot",oee_bot)
builder_graph.add_node("OEE_query",create_query_for_oee)
builder_graph.add_node("Initialize_for_OEE",initialize_state_for_oee)
builder_graph.add_node("Quantity_fetched",quality_calculation)
builder_graph.add_node("Calcuate_OEE",calculate_oee)

builder_graph.add_edge(START, "router")
builder_graph.add_conditional_edges("router", lambda state: state["answer"], {
    "SQL": "SQL_bot",
    "RAG": "RAG_bot",
    "PLOT": "PLOT_bot",
    "TABLE": "TABLE_bot",
    "OEE": "OEE_bot"
})

# SQL Execution Flow
builder_graph.add_edge("SQL_bot", "initialize_state")
builder_graph.add_edge("initialize_state","generate_sql_query")
builder_graph.add_edge("generate_sql_query", "execute_query")
builder_graph.add_edge("execute_query", "Generate_response")
builder_graph.add_edge("Generate_response", "display_response")
builder_graph.add_edge("display_response", END)

# RAG Execution Flow
builder_graph.add_edge("RAG_bot", "Init_VectorStore")
builder_graph.add_edge("Init_VectorStore","retrieve")
builder_graph.add_edge("retrieve","generate")
builder_graph.add_edge("generate", END)

# PLOT Execution Flow
builder_graph.add_edge("PLOT_bot", "Initialize_state_for_plot")
builder_graph.add_edge("Initialize_state_for_plot","generate_sql_query_for_plot")
builder_graph.add_edge("generate_sql_query_for_plot", "execute_query_for_plot")
builder_graph.add_edge("execute_query_for_plot", "generate_plotly_code")
builder_graph.add_edge("generate_plotly_code", "execute_and_display_plot")
builder_graph.add_edge("execute_and_display_plot", END)

# Table Execution Flow
builder_graph.add_edge("TABLE_bot","Table_initialization")
builder_graph.add_edge("Table_initialization","Table_query")
builder_graph.add_edge("Table_query","Table_execute")
builder_graph.add_edge("Table_execute","Table_result")
builder_graph.add_edge("Table_result",END)

# OEE Execution Flow
builder_graph.add_edge("OEE_bot","OEE_query")
builder_graph.add_edge("OEE_query","Initialize_for_OEE")
builder_graph.add_edge("Initialize_for_OEE","Quantity_fetched")
builder_graph.add_edge("Quantity_fetched","Calcuate_OEE")
builder_graph.add_edge("Calcuate_OEE",END)

graph = builder_graph.compile()


################Display############
from IPython.display import Image, display
try:
    display(Image(graph.get_graph().draw_mermaid_png(output_file_path=r".\Router_langgraph_v8.png")))
except Exception:
    pass



def main():
    st.title("Conversational Chatbot with SQL, RAG, PLOT and TABLE")

    # Initialize chat history
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    
    
    # Display chat history
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            if isinstance(msg["content"], dict):
                if msg["content"]["type"] == "plot":
                    st.plotly_chart(msg["content"]["data"], use_container_width=True)
                elif msg["content"]["type"] == "table":
                    st.dataframe(msg["content"]["data"])
            else:
                st.write(msg["content"])


    # User input field
    user_ques = st.chat_input("Enter your question:", key="user_input")

    if user_ques:
        # Add user message to history
        st.session_state.chat_history.append({"role": "user", "content": user_ques})
        
        # Process through graph
        response = graph.invoke({
            "question": user_ques,
            "history": st.session_state.chat_history
        })
        
        # Handle response
        if "fig" in response:  # Plot response
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": {
                    "type": "plot",
                    "data": response["fig"]
                }
            })
            st.rerun()
        elif "df" in response:  # Table response
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": {
                    "type": "table",
                    "data": response["df"]
                }
            })
            st.rerun()
        elif "answer" in response:  # Text response
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": response["answer"]
            })
            st.rerun()

if __name__ == "__main__":
    main()