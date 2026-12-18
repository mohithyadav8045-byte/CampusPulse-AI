
from flask import Flask, render_template, request, jsonify
import pandas as pd
import os

from agent import run_agent
from database import (
    initialize_database,
    save_analysis,
    save_dataset,
    get_history
)

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

current_df = None

initialize_database()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():

    global current_df

    if "file" not in request.files:
        return jsonify({"error": "No file selected"}), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({"error": "Please select a file"}), 400

    if not file.filename.lower().endswith(".csv"):
        return jsonify({"error": "Only CSV files are allowed"}), 400

    try:
        df = pd.read_csv(file)

        if df.empty:
            return jsonify({"error": "The CSV file is empty"}), 400

        if len(df.columns) == 0:
            return jsonify({"error": "No columns found"}), 400

        current_df = df
        save_dataset(file.filename)

        return jsonify({
            "message": "Dataset uploaded successfully!",
            "filename": file.filename,
            "rows": len(df),
            "columns": list(df.columns),
            "summary": {
                "total_records": len(df),
                "total_columns": len(df.columns),
                "missing_values": int(df.isnull().sum().sum())
            }
        })

    except Exception as error:
        return jsonify({"error": str(error)}), 400


@app.route("/ask", methods=["POST"])
def ask():

    global current_df

    print("Analyse button clicked!")

    if current_df is None:
        print("No dataset found!")
        return jsonify({"error": "Please upload a CSV file first"}), 400

    data = request.get_json(silent=True) or {}
    question = data.get("question", "").strip()

    print("Question received:", question)

    if not question:
        return jsonify({"error": "Please enter a question"}), 400

    try:
        result = run_agent(current_df, question)

        print("Agent result:", result)

        if result.get("error"):
            return jsonify({
                "error": result["error"],
                "trace": result.get("trace", [])
            }), 400

        save_analysis(question, result.get("tool_result", {}))

        return jsonify({
            "success": True,
            "question": question,
            "plan": result["plan"],
            "tool_name": result["tool_name"],
            "result": result["tool_result"],
            "explanation": result["explanation"],
            "trace": result["trace"]
        })

    except Exception as error:
        print("ANALYSIS ERROR:", str(error))
        return jsonify({"error": str(error)}), 500


@app.route("/history")
def history():

    records = get_history()

    return jsonify({
        "history": [
            {
                "id": row[0],
                "question": row[1],
                "result": row[2],
                "created_at": row[3]
            }
            for row in records
        ]
    })


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "error": "File is too large. Maximum size is 10 MB."
    }), 413


if __name__ == "__main__":
    app.run(debug=True)
