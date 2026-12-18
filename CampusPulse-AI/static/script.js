
// ===================================
// 1. UPLOAD CSV FILE
// ===================================

async function uploadFile() {

    const fileInput = document.getElementById("csvFile");
    const message = document.getElementById("uploadMessage");

    if (!fileInput.files || fileInput.files.length === 0) {
        message.textContent = "Please select a CSV file first.";
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    message.textContent = "Uploading dataset...";

    try {
        const response = await fetch("/upload", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Upload failed");
        }

        message.textContent =
            "SUCCESS! Dataset uploaded successfully! Total Students: " + data.rows;

        console.log("Upload successful:", data);

    } catch (error) {
        message.textContent = "UPLOAD ERROR: " + error.message;
        console.error(error);
    }
}


// ===================================
// 2. ANALYSE STUDENT DATA
// ===================================

async function analyzeQuestion() {

    const questionInput = document.getElementById("questionInput");
    const resultBox = document.getElementById("result");

    const question = questionInput.value.trim();

    if (!question) {
        resultBox.textContent = "Please enter a question.";
        return;
    }

    resultBox.textContent = "CampusPulse AI is analysing your data...";

    try {

        const response = await fetch("/ask", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                question: question
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Analysis failed");
        }

        // Display normal English explanation
        let output = data.explanation || "Analysis completed successfully.";

        resultBox.textContent = output;

        console.log("Analysis result:", data);

        // Display agent information if available
        const traceBox = document.getElementById("agentTrace");

        if (traceBox) {
            traceBox.textContent =
                "Analysis tool used: " + data.tool_name;
        }

        // Refresh analysis history
        loadHistory();

    } catch (error) {

        resultBox.textContent = "ANALYSIS ERROR: " + error.message;

        console.error("Analysis error:", error);
    }
}


// ===================================
// 3. LOAD ANALYSIS HISTORY
// ===================================

async function loadHistory() {

    try {

        const response = await fetch("/history");
        const data = await response.json();

        const historyBox = document.getElementById("history");

        if (!historyBox) return;

        historyBox.innerHTML = "";

        data.history.forEach(item => {

            const div = document.createElement("div");

            div.className = "result-item";

            div.textContent =
                item.question + " - " + item.result;

            historyBox.appendChild(div);

        });

    } catch (error) {
        console.error("History error:", error);
    }
}
