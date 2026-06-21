const state = {
    sessionId: null,
    questions: [],
    assessment: null,
    level: null
};

const names = {
    confidence: "Confidence",
    grammar: "Readable language",
    clarity: "Clarity",
    structure: "Structure",
    technical_explanation: "Technical explanation",
    relevance: "Relevance"
};

function showScreen(screenName, journeyStep = screenName) {
    document.querySelectorAll(".screen").forEach((screen) => {
        screen.classList.toggle("active", screen.id === screenName);
    });
    document.querySelectorAll(".journey-item").forEach((step) => {
        step.classList.toggle("active", step.dataset.step === journeyStep);
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
}

async function request(path, options = {}) {
    const response = await fetch(path, {
        headers: { "Content-Type": "application/json" },
        ...options
    });
    const responseText = await response.text();
    let payload = {};
    if (responseText) {
        try {
            payload = JSON.parse(responseText);
        } catch {
            payload = {
                error: response.ok
                    ? "The server returned an invalid response."
                    : `Server error (${response.status}).`
            };
        }
    }
    if (!response.ok) {
        throw new Error(payload.error || "The request could not be completed.");
    }
    return payload;
}

function busy(button, active, text) {
    if (!button.dataset.defaultText) {
        button.dataset.defaultText = button.textContent;
    }
    button.disabled = active;
    button.textContent = active ? text : button.dataset.defaultText;
}

async function beginAssessment() {
    const button = document.getElementById("begin-button");
    busy(button, true, "Preparing...");
    try {
        const data = await request("/api/sessions", { method: "POST", body: "{}" });
        state.sessionId = data.sessionId;
        state.questions = data.questions;
        renderQuestions();
        showScreen("assessment");
    } catch (error) {
        window.alert(error.message);
    } finally {
        busy(button, false, "");
    }
}

function renderQuestions() {
    const list = document.getElementById("question-list");
    list.textContent = "";
    state.questions.forEach((question, index) => {
        const card = document.createElement("article");
        card.className = "question-card";

        const number = document.createElement("span");
        number.className = "question-number";
        number.textContent = String(index + 1).padStart(2, "0");

        const content = document.createElement("div");
        const label = document.createElement("label");
        label.htmlFor = `answer-${question.id}`;
        label.textContent = question.prompt;
        const guidance = document.createElement("small");
        guidance.textContent = question.guidance;
        const answer = document.createElement("textarea");
        answer.id = `answer-${question.id}`;
        answer.rows = 4;
        answer.placeholder = "Type your response here...";
        answer.dataset.question = question.id;

        content.append(label, guidance, answer);
        card.append(number, content);
        list.appendChild(card);
    });
}

async function submitAssessment(event) {
    event.preventDefault();
    const errorBox = document.getElementById("assessment-error");
    const submit = document.getElementById("assessment-submit");
    const answers = {};
    state.questions.forEach((question) => {
        answers[question.id] = document.getElementById(`answer-${question.id}`).value.trim();
    });
    errorBox.textContent = "";
    busy(submit, true, "Reviewing responses...");
    try {
        const result = await request(`/api/sessions/${state.sessionId}/assessment`, {
            method: "POST",
            body: JSON.stringify({ answers })
        });
        state.assessment = result;
        state.level = result.level;
        renderLevelResult(result);
        showScreen("level", "assessment");
    } catch (error) {
        errorBox.textContent = error.message;
    } finally {
        busy(submit, false, "");
    }
}

function renderLevelResult(result) {
    document.getElementById("level-score").textContent = result.overall;
    document.getElementById("level-name").textContent = result.level;
    document.getElementById("level-message").textContent = result.message;
    const scoreStack = document.getElementById("assessment-scores");
    scoreStack.textContent = "";
    result.scores.forEach((score, index) => {
        const item = document.createElement("article");
        item.className = "mini-score";
        const top = document.createElement("div");
        top.className = "mini-score-top";
        const title = document.createElement("strong");
        title.textContent = `Response ${index + 1}`;
        const value = document.createElement("span");
        value.textContent = `${score.overall}/100 - ${score.label}`;
        top.append(title, value);
        const meter = document.createElement("div");
        meter.className = "meter";
        const bar = document.createElement("i");
        bar.style.width = `${score.overall}%`;
        meter.appendChild(bar);
        item.append(top, meter);
        scoreStack.appendChild(item);
    });
}

async function enterRoom() {
    const button = document.getElementById("enter-room-button");
    busy(button, true, "Opening meeting...");
    try {
        const room = await request(`/api/sessions/${state.sessionId}/start`, {
            method: "POST",
            body: "{}"
        });
        document.getElementById("room-level").textContent = `${room.level} room`;
        setTurn(room.turnNumber, room.totalTurns);
        renderConversation(room.messages);
        showScreen("simulation");
        document.getElementById("reply-input").focus();
    } catch (error) {
        window.alert(error.message);
    } finally {
        busy(button, false, "");
    }
}

function setTurn(current, total) {
    document.getElementById("turn-count").textContent = `Turn ${current} of ${total}`;
}

function renderConversation(messages) {
    const conversation = document.getElementById("conversation");
    conversation.textContent = "";
    messages.forEach((message) => {
        const item = document.createElement("div");
        item.className = `message ${message.role === "You" ? "you" : ""}`;
        const role = document.createElement("span");
        role.className = "message-role";
        role.textContent = message.role;
        const text = document.createElement("p");
        text.textContent = message.text;
        item.append(role, text);
        conversation.appendChild(item);
    });
    conversation.scrollTop = conversation.scrollHeight;
}

async function submitReply(event) {
    event.preventDefault();
    const input = document.getElementById("reply-input");
    const errorBox = document.getElementById("reply-error");
    const button = document.getElementById("reply-submit");
    errorBox.textContent = "";
    busy(button, true, "Sending...");
    try {
        const response = await request(`/api/sessions/${state.sessionId}/reply`, {
            method: "POST",
            body: JSON.stringify({ answer: input.value.trim() })
        });
        input.value = "";
        renderConversation(response.messages);
        renderFeedback(response.latestScore);
        setTurn(response.turnNumber, response.totalTurns);
        if (response.completed) {
            renderSummary(response.summary);
            window.setTimeout(() => showScreen("summary"), 520);
        } else {
            input.focus();
        }
    } catch (error) {
        errorBox.textContent = error.message;
    } finally {
        busy(button, false, "");
    }
}

function renderFeedback(score) {
    document.getElementById("feedback-empty").classList.add("hidden");
    document.getElementById("feedback-card").classList.remove("hidden");
    document.getElementById("latest-score").textContent = score.overall;
    document.getElementById("latest-label").textContent = score.label;
    document.getElementById("improve-tip").textContent =
        score.improvements[0] || "Good work. Keep your answer precise and actionable.";
    renderCriteria("criteria-bars", score.criteria);
}

function renderCriteria(targetId, criteria) {
    const target = document.getElementById(targetId);
    target.textContent = "";
    Object.entries(criteria).forEach(([name, value]) => {
        const row = document.createElement("div");
        row.className = "criterion-row";
        const labels = document.createElement("div");
        const skill = document.createElement("span");
        skill.textContent = names[name] || name;
        const number = document.createElement("span");
        number.textContent = value;
        labels.append(skill, number);
        const meter = document.createElement("div");
        meter.className = "meter";
        const bar = document.createElement("i");
        bar.style.width = `${value}%`;
        meter.appendChild(bar);
        row.append(labels, meter);
        target.appendChild(row);
    });
}

function renderSummary(summary) {
    document.getElementById("final-score").textContent = summary.simulationScore;
    document.getElementById("final-level").textContent = `${summary.level} room`;
    document.getElementById("progress-hint").textContent = summary.progressHint;
    document.getElementById("strongest-skill").textContent = summary.strongestSkill;
    document.getElementById("weakest-skill").textContent = summary.weakestSkill;
    document.getElementById("next-suggestion").textContent = summary.nextSuggestion;
    document.getElementById("weakest-prompt").textContent = summary.weakestPrompt || "";
    document.getElementById("rewritten-answer").textContent = summary.rewrittenBetterVersion || "";
    renderCriteria("summary-bars", summary.criteria);
}

function restart() {
    state.sessionId = null;
    state.questions = [];
    state.assessment = null;
    state.level = null;
    document.getElementById("feedback-empty").classList.remove("hidden");
    document.getElementById("feedback-card").classList.add("hidden");
    showScreen("welcome");
}

document.getElementById("begin-button").addEventListener("click", beginAssessment);
document.getElementById("assessment-form").addEventListener("submit", submitAssessment);
document.getElementById("enter-room-button").addEventListener("click", enterRoom);
document.getElementById("reply-form").addEventListener("submit", submitReply);
document.getElementById("restart-button").addEventListener("click", restart);
