
import pandas as pd


def dataset_summary(df):
    """Generate basic information about the uploaded dataset."""

    return {
        "total_records": int(len(df)),
        "total_columns": int(len(df.columns)),
        "columns": list(df.columns),
        "missing_values": int(df.isnull().sum().sum()),
        "numeric_columns": list(
            df.select_dtypes(include="number").columns
        )
    }


def department_analysis(df):
    """Calculate average marks for each department."""

    required = ["department", "marks"]

    if not all(col in df.columns.str.lower() for col in required):
        return {"error": "Dataset must contain department and marks columns."}

    data = df.copy()
    data.columns = data.columns.str.lower()

    data["marks"] = pd.to_numeric(
        data["marks"], errors="coerce"
    )

    result = (
        data.dropna(subset=["department", "marks"])
        .groupby("department")["marks"]
        .mean()
        .round(2)
        .sort_values(ascending=False)
    )

    if result.empty:
        return {"error": "No valid department marks found."}

    return {
        "department_averages": result.to_dict(),
        "highest_department": str(result.index[0]),
        "highest_average": float(result.iloc[0])
    }


def attendance_analysis(df, threshold=75):
    """Find students with attendance below the threshold."""

    data = df.copy()
    data.columns = data.columns.str.lower()

    if "attendance" not in data.columns:
        return {"error": "Attendance column not found."}

    data["attendance"] = pd.to_numeric(
        data["attendance"], errors="coerce"
    )

    low_attendance = data[
        data["attendance"] < threshold
    ]

    return {
        "threshold": threshold,
        "students_below_threshold": int(len(low_attendance)),
        "average_attendance": round(
            float(data["attendance"].mean()), 2
        ) if data["attendance"].notna().any() else None,
        "records": low_attendance.fillna("").to_dict(
            orient="records"
        )
    }


def analyze_dataset(df, question):
    """Select an analysis operation based on the question."""

    question = question.lower()

    if "department" in question or "highest marks" in question:
        return department_analysis(df)

    if "attendance" in question:
        return attendance_analysis(df)

    return dataset_summary(df)
