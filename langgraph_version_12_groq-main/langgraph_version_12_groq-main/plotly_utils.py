import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from db_utils import connect_database, run_query,get_database_schema
from llms_utils import get_query_from_llm,get_plotly_code

def initialize_state_for_plot(state):
    """Initialize database connection for plotting queries."""
    db = connect_database("root", "3306", "localhost", "Puttaparthi180799", "production_line")
    schema = get_database_schema(db)
    return {**state, "db": db, "schema": schema}

def generate_sql_query_for_plot(state):
    """Generate SQL query for retrieving data for plotting."""
    history = "\n".join([f"{chat['role']}: {chat['content']}" for chat in state["history"]])
    query = get_query_from_llm(state["schema"], history, state["question"])
    query = query.replace('sql', '').replace('```', '')
    return {"query": query}

def execute_query_for_plot(state):
    """Execute the generated SQL query and return a DataFrame."""
    connection = state["db"]._engine.raw_connection()
    df = pd.read_sql(state["query"], con=connection)
    return {"df": df}

def generate_plotly_code(state):
    df_cols = state["df"].columns.to_list()
    question = state["question"]
    plotly_code = get_plotly_code(df_cols, question).strip()
    plotly_code = plotly_code.replace('python', '').replace('```', '')
    return {"plotly_code": plotly_code }

def execute_and_display_plot(state):
    """Execute query, generate a plot, and return it persistently."""
    
    fig = display_plot(state)
    return {"fig":fig}


def display_plot(state):
    """Generate Plotly figure from query results"""
    try:
        # Execute the generated Plotly code safely
        local_vars = {"df": state["df"]}
        exec(state["plotly_code"], globals(), local_vars)
        return local_vars["fig"]
    except Exception as e:
        st.error(f"Plot generation failed: {str(e)}")
        st.code(state["plotly_code"]) 
        return go.Figure()

def execute_and_display_plot(state):
    fig = display_plot(state)
    if "plot_history" not in st.session_state:
        st.session_state.plot_history = []
    st.session_state.plot_history.append(fig)
    return {"fig": fig}

