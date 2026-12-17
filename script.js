
const uploadForm = document.getElementById("uploadForm");

uploadForm.addEventListener("submit", async function(e) {

    e.preventDefault();

    const file = document.getElementById("reportFile").files[0];

    if (!file) {
        alert("Please upload a medical report");
        return;
    }

    const formData = new FormData();
    formData.append("report", file);

    document.getElementById("status").innerText =
        "Analyzing your medical report...";

    try {
        const response = await fetch("/analyze", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Analysis failed");
        }

        document.getElementById("result").innerHTML =
            data.explanation;

        document.getElementById("status").innerText =
            "Analysis completed successfully!";

    } catch (error) {
        document.getElementById("status").innerText =
            error.message;
    }
});


async function sendMessage() {

    const input = document.getElementById("question");
    const question = input.value.trim();

    if (!question) return;

    const chat = document.getElementById("chatMessages");

    const userMessage = document.createElement("p");
    userMessage.className = "user";
    userMessage.textContent = question;
    chat.appendChild(userMessage);

    input.value = "";

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({question: question})
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Chat failed");
        }

        const botMessage = document.createElement("p");
        botMessage.className = "bot";
        botMessage.textContent = data.answer;
        chat.appendChild(botMessage);

    } catch (error) {
        const botMessage = document.createElement("p");
        botMessage.className = "bot";
        botMessage.textContent = error.message;
        chat.appendChild(botMessage);
    }
}
