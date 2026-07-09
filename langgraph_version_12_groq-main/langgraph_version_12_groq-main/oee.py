import streamlit as st
from langchain_groq import ChatGroq
from datetime import datetime, time
import os
from langchain_openai import ChatOpenAI
import ast
from decimal import Decimal
from dotenv import load_dotenv
load_dotenv()
from db_utils import connect_database, run_query,get_database_schema,result_converter
from llms_utils import get_query_from_llm, get_response_for_query_result
# Load API Keys
# api_key = os.getenv("OPENAI_API_KEY")
# if not api_key:
#     raise ValueError("Missing OpenAI API Key")

# llm = ChatOpenAI(api_key=api_key, model_name="gpt-4",temperature=0.3)

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("Missing Groq API Key")

llm = ChatGroq(api_key=api_key, model_name="llama-3.3-70b-versatile")


# give me oee for time period 8 tp 9AM on date 25-March-2025
import json

def create_query_for_oee(state):
    """Create a Query for OEE with Date and Time Period extracted separately"""
    quest = state["question"]
    prompt = f"""
    You are a helpful assistant who is an expert in parsing queries related to OEE (Overall Equipment Effectiveness).
    If asked for a day consider time from 8AM to 8PM.
    Keep in mind  production line works for 8AM to 8PM only in a day.
    Extract the date and time period from the following user query:

    "{quest}"

    Provide the output in valid JSON format like this:
    {{
        "date": "YYYY-MM-DD",
        "start_time": "HH:MM",
        "end_time": "HH:MM"
    }}
    """
    try:
        response = llm.invoke(prompt).content.strip()
        result = json.loads(response)  # safer than eval

        print("date:::::::::::", result["date"])
        print("start time:::::", result["start_time"])
        print("end time:::::::", result["end_time"])

        return {
            "date": result["date"],
            "start_time": result["start_time"],
            "end_time": result["end_time"]
        }
    except Exception as e:
        print("Error parsing response:", e)
        return {"date": None, "start_time": None, "end_time": None}



def initialize_state_for_oee(state):
    """Initialize database connection for plotting queries."""
    db = connect_database("root", "3306", "localhost", "Puttaparthi180799", "production_line")
    schema = get_database_schema(db)
    return {**state, "db": db, "schema": schema}


def quality_calculation(state):
    """query Data extraction for quality calculations"""
    date = state["date"]
    start_time = state["start_time"]
    end_time = state["end_time"]
    db = state["db"]  # Already initialized via `initialize_state_for_oee`

    # Combine date and time into full timestamps
    start_timestamp = f"{date} {start_time}:00"
    end_timestamp = f"{date} {end_time}:00"

    # Query 1: Total Units from M001 (Packer)
    query1=f"""
        SELECT SUM(Total_Products_units)
        FROM product_rejection
        WHERE Machine_ID = 'M001'
        AND Timestamp >='{start_timestamp}' AND  Timestamp < '{end_timestamp}';
    """

    total_units = run_query(db,query1)
    
    total_units = result_converter(total_units)
   


    # Query 2: Good Units from M005 (Final station)
    query2 = f"""
        SELECT SUM(Good_Products_units)
        FROM product_rejection
        WHERE Machine_ID = 'M005'
        AND Timestamp >='{start_timestamp}' AND  Timestamp < '{end_timestamp}';
    """
    good_units = run_query(db,query2)
    good_units = result_converter(good_units)

    # Query 3: Downtime across all machines
    query3 = f"""
        SELECT SUM(Downtime_min)
        FROM machine_downtime
        WHERE timestamp >= '{start_timestamp}' AND timestamp < '{end_timestamp}';
    """
    downtime = run_query(db,query3)
    downtime = result_converter(downtime)

    # Convert to datetime.time objects
    start_dt = datetime.strptime(start_timestamp, "%Y-%m-%d %H:%M:%S")
    end_dt = datetime.strptime(end_timestamp, "%Y-%m-%d %H:%M:%S")

    # Handle time range across midnight
    if end_dt < start_dt:
        end_dt = end_dt.replace(day=end_dt.day + 1)

    # Compute duration in minutes
    planned_time_min = int((end_dt - start_dt).total_seconds() / 60)

    print("Total Units:", total_units)
    print("Good Units:", good_units)
    print("Downtime:", downtime)
    print("Planned time in minutes: ",planned_time_min)

    return {
        **state,
        "total_units": total_units,
        "good_units": good_units,
        "downtime": downtime,
        "planned_time_min":planned_time_min
    }




def calculate_oee(state):
    """Calculate OEE using values from previous state."""

    total_units = int(state["total_units"])  if state["total_units"] else 0
    good_units = int(state["good_units"])  if state["good_units"] else 0
    downtime = int(state["downtime"])  if state["downtime"] else 0

    # Constants
    planned_time_min = state["planned_time_min"]  
    ideal_units_per_min = 10
    #ideal_output = planned_time_min * ideal_units_per_min

    # Quality
    quality = (good_units / total_units) * 100 

    # Availability
    actual_run_time = planned_time_min - downtime
    availability = (actual_run_time/planned_time_min)*100

    # Performance
    actual_prod_rate = total_units/actual_run_time
    performance = (actual_prod_rate/ideal_units_per_min)*100
    

    # Final OEE
    oee = round(((availability * performance * quality) / 10000),2)

    print(f"Availability: {availability:.2f}%")
    print(f"Performance: {performance:.2f}%")
    print(f"Quality: {quality:.2f}%")
    print(f"OEE: {oee:.4f}")

    return {
        **state,
        "availability": availability,
        "performance": performance,
        "quality": quality,
        "answer": f"The OEE of system is : {oee}"
    }
