
import os
import json
from typing import TypedDict, Any

from dotenv import load_dotenv
from google import genai
from langgraph.graph import StateGraph, END

from analysis_tools import (
    dataset_summary,
    department_analysis,
    attendance_analysis
)

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=API_KEY) if API_KEY else None

MODEL = "gemini-2.5-flash"


# Agent state
class AgentState(TypedDict, total=False):
    df: Any
    question: str
    plan: list
    tool_name: str
    tool_result: dict
    explanation: str
    trace: list
    error: str


# 1. PLANNER AGENT
def planner_agent(state: AgentState):

    question = state["question"]
    df = state["df"]

    columns = list(df.columns)

    allowed_tools = [
        "dataset_summary",
        "department_analysis",
        "attendance_analysis"
    ]

    plan = [
        "Understand the user's question",
        "Select the appropriate analysis tool",
        "Execute the analysis",
        "Explain the results"
    ]

    tool_name = "dataset_summary"

    if client:
        prompt = f"""
        You are a data analysis planning agent.

        Dataset columns: {columns}

        User question: {question}

        Choose exactly one tool from:
        {allowed_tools}

        Rules:
        - For department marks questions use department_analysis.
        - For attendance questions use attendance_analysis.
        - For general dataset questions use dataset_summary.

        Return only valid JSON:
        {{
            "plan": ["step 1", "step 2", "step 3"],
            "tool": "tool_name"
        }}
        """

        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt
            )

            raw = response.text.strip()
            raw = raw.replace("```json", "").replace("```", "").strip()

            result = json.loads(raw)

            if result.get("tool") in allowed_tools:
                tool_name = result["tool"]

            if isinstance(result.get("plan"), list):
                plan = result["plan"]

        except Exception:
            # Safe fallback if Gemini is unavailable
            pass

    else:
        question_lower = question.lower()

        if "attendance" in question_lower:
            tool_name = "attendance_analysis"
        elif "department" in question_lower or "highest marks" in question_lower:
            tool_name = "department_analysis"

    trace = [
        {
            "agent": "Planner",
            "status": "completed",
            "message": f"Selected {tool_name}"
        }
    ]

    return {
        "plan": plan,
        "tool_name": tool_name,
        "trace": trace
    }


# 2. ANALYSIS AGENT
def analysis_agent(state: AgentState):

    df = state["df"]
    tool_name = state["tool_name"]

    try:
        if tool_name == "department_analysis":
            result = department_analysis(df)

        elif tool_name == "attendance_analysis":
            result = attendance_analysis(df)

        else:
            result = dataset_summary(df)

        trace = state.get("trace", []) + [
            {
                "agent": "Analyst",
                "status": "completed",
                "message": f"Executed {tool_name}"
            }
        ]

        return {
            "tool_result": result,
            "trace": trace,
            "error": ""
        }

    except Exception as error:
        return {
            "tool_result": {},
            "error": str(error),
            "trace": state.get("trace", []) + [
                {
                    "agent": "Analyst",
                    "status": "failed",
                    "message": str(error)
                }
            ]
        }


# 3. EXPLANATION AGENT
def explanation_agent(state: AgentState):

    result = state.get("tool_result", {})
    question = state["question"]

    if state.get("error"):
        explanation = "Analysis failed: " + state["error"]

    elif "error" in result:
        explanation = result["error"]

    elif client:
        try:
            prompt = f"""
            You are CampusPulse AI.

            User question: {question}

            Verified analysis results:
            {json.dumps(result, default=str)}

            Explain the findings in simple English.
            Only use the supplied results.
            Do not invent statistics.
            Keep the answer clear and concise.
            """

            response = client.models.generate_content(
                model=MODEL,
                contents=prompt
            )

            explanation = response.text.strip()

        except Exception:
            explanation = (
                "Analysis completed successfully. Results: "
                + json.dumps(result, default=str)
            )

    else:
        explanation = (
            "Analysis completed successfully. Results: "
            + json.dumps(result, default=str)
        )

    trace = state.get("trace", []) + [
        {
            "agent": "Explainer",
            "status": "completed",
            "message": "Generated final explanation"
        }
    ]

    return {
        "explanation": explanation,
        "trace": trace
    }


# BUILD LANGGRAPH WORKFLOW
workflow = StateGraph(AgentState)

workflow.add_node("planner", planner_agent)
workflow.add_node("analyst", analysis_agent)
workflow.add_node("explainer", explanation_agent)

workflow.set_entry_point("planner")

workflow.add_edge("planner", "analyst")
workflow.add_edge("analyst", "explainer")
workflow.add_edge("explainer", END)

agent_graph = workflow.compile()


# MAIN FUNCTION
def run_agent(df, question):

    initial_state = {
        "df": df,
        "question": question
    }

    result = agent_graph.invoke(initial_state)

    return {
        "plan": result.get("plan", []),
        "tool_name": result.get("tool_name", ""),
        "tool_result": result.get("tool_result", {}),
        "explanation": result.get("explanation", ""),
        "trace": result.get("trace", []),
        "error": result.get("error", "")
    }
