import pandas as pd


from db_utils import connect_database, get_database_schema
from llms_utils import get_query_from_llm
import streamlit as st

def initialize_state_for_table(state):
    """Initialize database connection for plotting queries."""
    db = connect_database("root", "3306", "localhost", "Puttaparthi180799", "production_line")
    schema = get_database_schema(db)
    return {**state, "db": db, "schema": schema}

def generate_sql_query_for_table(state):
    """Generate SQL query for retrieving data for plotting."""
    history = "\n".join([f"{chat['role']}: {chat['content']}" for chat in state["history"]])
    query = get_query_from_llm(state["schema"], history, state["question"])
    query = query.replace('sql', '').replace('```', '')
    return {"query": query}

def execute_query_for_table(state):
    """Execute the generated SQL query and return a DataFrame."""
    connection = state["db"]._engine.raw_connection()
    df = pd.read_sql(state["query"], con=connection)
    return {"df": df}

def display_for_table(state):
    result = state["df"]
    print(result)
    st.write(result)
    return{}