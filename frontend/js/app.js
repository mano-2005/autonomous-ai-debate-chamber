// ============================================================
// AUTONOMOUS AI DEBATE CHAMBER
// PRODUCTION FRONTEND
// ============================================================
//
// Flow:
//
// Start Debate
//      ↓
// Agent A - Round 1
//      ↓
// Agent B - Round 1
//      ↓
// Agent A - Round 2
//      ↓
// Agent B - Round 2
//      ↓
// ...
//      ↓
// Agent A - Round 10
//      ↓
// Agent B - Round 10
//      ↓
// ML Judge
//
// The Pass Turn button is not required.
// The debate progresses automatically.
// ============================================================


// ============================================================
// CONFIGURATION
// ============================================================

const API_BASE_URL =
    "http://127.0.0.1:5000/api";

const TOTAL_ROUNDS =
    10;

const TOTAL_SECONDS =
    5 * 60;


// ============================================================
// DOM ELEMENTS
// ============================================================

const topicInput =
    document.getElementById(
        "topicInput"
    );

const startBtn =
    document.getElementById(
        "startBtn"
    );

const nextBtn =
    document.getElementById(
        "nextTurnBtn"
    );

const feedA =
    document.getElementById(
        "feedA"
    );

const feedB =
    document.getElementById(
        "feedB"
    );

const displayTopic =
    document.getElementById(
        "displayTopic"
    );

const networkStatus =
    document.getElementById(
        "networkStatus"
    );

const statusText =
    document.getElementById(
        "statusText"
    );

const dotA =
    document.getElementById(
        "dotA"
    );

const dotB =
    document.getElementById(
        "dotB"
    );

const globalDot =
    document.getElementById(
        "globalDot"
    );

const judgeOverlay =
    document.getElementById(
        "judgeOverlay"
    );

const roundCounter =
    document.getElementById(
        "roundCounter"
    );


// ============================================================
// APPLICATION STATE
// ============================================================

let currentTopic =
    "";

let lastSpeaker =
    null;

let currentRound =
    0;

let timeRemaining =
    TOTAL_SECONDS;

let timerInterval =
    null;

let debateActive =
    false;

let processingTurn =
    false;

let advocateArguments =
    [];

let challengerArguments =
    [];


// ============================================================
// TIMER
// ============================================================

function formatTime(

    seconds

) {

    const minutes =
        Math.floor(

            seconds / 60

        );


    const remainingSeconds =
        seconds % 60;


    return (

        String(

            minutes

        ).padStart(

            2,

            "0"

        )

        +

        ":"

        +

        String(

            remainingSeconds

        ).padStart(

            2,

            "0"

        )

    );

}


function startTimer() {

    stopTimer();


    timeRemaining =
        TOTAL_SECONDS;


    networkStatus.textContent =
        formatTime(

            timeRemaining

        );


    networkStatus.style.color =
        "#22c55e";


    timerInterval =
        setInterval(

            () => {

                timeRemaining--;


                networkStatus.textContent =
                    formatTime(

                        timeRemaining

                    );


                if (

                    timeRemaining <= 60

                ) {

                    networkStatus.style.color =
                        "#ef4444";

                }


                if (

                    timeRemaining <= 0

                ) {

                    stopTimer();


                    if (

                        debateActive

                    ) {

                        finishDebate();

                    }

                }

            },

            1000

        );

}


function stopTimer() {

    if (

        timerInterval !== null

    ) {

        clearInterval(

            timerInterval

        );


        timerInterval =
            null;

    }

}


// ============================================================
// UI STATE
// ============================================================

function setActiveAgent(

    agent

) {

    if (

        agent === "A"

    ) {

        dotA.classList.add(

            "active"

        );


        dotB.classList.remove(

            "active"

        );


        statusText.textContent =
            `Agent A is generating. Round ${currentRound} / ${TOTAL_ROUNDS}`;

    }


    else {

        dotB.classList.add(

            "active"

        );


        dotA.classList.remove(

            "active"

        );


        statusText.textContent =
            `Agent B is challenging. Round ${currentRound} / ${TOTAL_ROUNDS}`;

    }

}


function clearActiveAgent() {

    dotA.classList.remove(

        "active"

    );


    dotB.classList.remove(

        "active"

    );

}


function updateRoundCounter() {

    if (

        roundCounter

    ) {

        roundCounter.textContent =

            `Round ${currentRound} / ${TOTAL_ROUNDS}`;

    }

}


function setProcessing(

    value

) {

    processingTurn =
        value;


    topicInput.disabled =
        value;


    startBtn.disabled =
        value ||
        debateActive;


    // The debate is fully automatic.
    nextBtn.disabled =
        true;


    if (

        value

    ) {

        networkStatus.textContent =
            "AI COMPUTING";


        networkStatus.style.color =
            "#eab308";

    }

}


// ============================================================
// TYPING INDICATOR
// ============================================================

function showTypingIndicator(

    agent

) {

    removeTypingIndicator();


    const feed =

        agent === "A"

            ? feedA

            : feedB;


    const typing =
        document.createElement(

            "div"

        );


    typing.id =
        "typingIndicator";


    typing.className =
        "typing-wrapper";


    typing.innerHTML = `

        <div class="typing-indicator">

            <div class="typing-dot"></div>

            <div class="typing-dot"></div>

            <div class="typing-dot"></div>

        </div>

    `;


    feed.appendChild(

        typing

    );


    feed.scrollTop =
        feed.scrollHeight;

}


function removeTypingIndicator() {

    const indicator =
        document.getElementById(

            "typingIndicator"

        );


    if (

        indicator

    ) {

        indicator.remove();

    }

}


// ============================================================
// MESSAGE RENDERING
// ============================================================

function escapeHTML(

    text

) {

    const div =
        document.createElement(

            "div"

        );


    div.textContent =
        text;


    return div.innerHTML;

}


function appendMessage(

    agent,

    message,

    round

) {

    removeTypingIndicator();


    const messageElement =
        document.createElement(

            "div"

        );


    messageElement.classList.add(

        "msg",

        agent === "A"

            ? "msg-adv"

            : "msg-chal"

    );


    const role =

        agent === "A"

            ? "Advocate"

            : "Challenger";


    messageElement.innerHTML = `

        <div class="round-tag">

            Round ${round} · ${role}

        </div>


        <div class="msg-text">

            ${escapeHTML(

                message

            )}

        </div>

    `;


    const feed =

        agent === "A"

            ? feedA

            : feedB;


    feed.appendChild(

        messageElement

    );


    feed.scrollTop =
        feed.scrollHeight;

}


// ============================================================
// START DEBATE
// ============================================================

startBtn.addEventListener(

    "click",

    async () => {

        const topic =
            topicInput.value.trim();


        if (

            !topic

        ) {

            alert(

                "Please enter a debate topic first."

            );


            return;

        }


        currentTopic =
            topic;


        currentRound =
            1;


        lastSpeaker =
            null;


        advocateArguments =
            [];


        challengerArguments =
            [];


        debateActive =
            true;


        processingTurn =
            true;


        feedA.innerHTML =
            "";


        feedB.innerHTML =
            "";


        displayTopic.textContent =
            `"${topic}"`;


        startBtn.disabled =
            true;


        startBtn.textContent =
            "● LIVE";


        globalDot.classList.add(

            "live"

        );


        updateRoundCounter();


        startTimer();


        setActiveAgent(

            "A"

        );


        showTypingIndicator(

            "A"

        );


        try {

            const response =
                await fetch(

                    `${API_BASE_URL}/debate/start`,

                    {

                        method:
                            "POST",


                        headers: {

                            "Content-Type":
                                "application/json"

                        },


                        body:

                            JSON.stringify(

                                {

                                    topic:
                                        currentTopic

                                }

                            )

                    }

                );


            const data =
                await response.json();


            if (

                !response.ok

            ) {

                throw new Error(

                    data.error

                    ||

                    "Failed to start debate."

                );

            }


            lastSpeaker =
                data.agent;


            advocateArguments.push(

                data.message

            );


            appendMessage(

                data.agent,

                data.message,

                1

            );


            processingTurn =
                false;


            clearActiveAgent();


            // Automatically continue to Agent B.
            setTimeout(

                () => {

                    generateNextTurn();

                },

                500

            );

        }


        catch (

            error

        ) {

            handleError(

                error

            );

        }

    }

);


// ============================================================
// AUTOMATIC NEXT TURN
// ============================================================

async function generateNextTurn() {

    if (

        !debateActive

        ||

        processingTurn

    ) {

        return;

    }


    // After Agent B completes Round 10, the debate ends.
    if (

        currentRound >= TOTAL_ROUNDS

        &&

        lastSpeaker === "B"

    ) {

        await finishDebate();


        return;

    }


    processingTurn =
        true;


    const nextAgent =

        lastSpeaker === "A"

            ? "B"

            : "A";


    if (

        nextAgent === "A"

    ) {

        currentRound++;

    }


    updateRoundCounter();


    setActiveAgent(

        nextAgent

    );


    showTypingIndicator(

        nextAgent

    );


    networkStatus.textContent =
        "AI COMPUTING";


    try {

        const response =
            await fetch(

                `${API_BASE_URL}/debate/next-turn`,

                {

                    method:
                        "POST",


                    headers: {

                        "Content-Type":
                            "application/json"

                    },


                    body:

                        JSON.stringify(

                            {

                                topic:
                                    currentTopic,

                                last_speaker:
                                    lastSpeaker

                            }

                        )

                }

            );


        const data =
            await response.json();


        if (

            !response.ok

        ) {

            throw new Error(

                data.error

                ||

                "Failed to generate next debate turn."

            );

        }


        lastSpeaker =
            data.agent;


        if (

            data.agent === "A"

        ) {

            advocateArguments.push(

                data.message

            );

        }


        else {

            challengerArguments.push(

                data.message

            );

        }


        appendMessage(

            data.agent,

            data.message,

            currentRound

        );


        clearActiveAgent();


        processingTurn =
            false;


        // If Agent B just completed Round 10, evaluate immediately.
        if (

            currentRound >= TOTAL_ROUNDS

            &&

            data.agent === "B"

        ) {

            statusText.textContent =
                "10 rounds completed. ML Judge evaluating...";


            await finishDebate();


            return;

        }


        // Automatically continue to the next agent.
        setTimeout(

            () => {

                generateNextTurn();

            },

            500

        );

    }


    catch (

        error

    ) {

        handleError(

            error

        );

    }

}


// ============================================================
// OPTIONAL MANUAL BUTTON
// ============================================================
//
// The normal debate is automatic. This is kept as a fallback.
// ============================================================

nextBtn.addEventListener(

    "click",

    async () => {

        if (

            debateActive

            &&

            !processingTurn

        ) {

            await generateNextTurn();

        }

    }

);


// ============================================================
// FINISH DEBATE
// ============================================================

async function finishDebate() {

    if (

        !debateActive

    ) {

        return;

    }


    debateActive =
        false;


    processingTurn =
        true;


    stopTimer();


    removeTypingIndicator();


    clearActiveAgent();


    nextBtn.disabled =
        true;


    topicInput.disabled =
        true;


    statusText.textContent =
        "Debate concluded. ML Judge computing verdict...";


    try {

        const response =
            await fetch(

                `${API_BASE_URL}/machine-learning/evaluate`,

                {

                    method:
                        "POST",


                    headers: {

                        "Content-Type":
                            "application/json"

                    },


                    body:

                        JSON.stringify(

                            {

                                advocate_text:
                                    advocateArguments,

                                challenger_text:
                                    challengerArguments

                            }

                        )

                }

            );


        const data =
            await response.json();


        if (

            !response.ok

        ) {

            throw new Error(

                data.error

                ||

                "ML evaluation failed."

            );

        }


        showJudgeVerdict(

            data

        );


        processingTurn =
            false;

    }


    catch (

        error

    ) {

        handleError(

            error

        );

    }

}


// ============================================================
// ML JUDGE VERDICT
// ============================================================

function showJudgeVerdict(

    data

) {

    const advocateScore =
        Number(

            data.advocate_score

        );


    const challengerScore =
        Number(

            data.challenger_score

        );


    const scoreA =
        document.getElementById(

            "scoreA"

        );


    const scoreB =
        document.getElementById(

            "scoreB"

        );


    const barA =
        document.getElementById(

            "barA"

        );


    const barB =
        document.getElementById(

            "barB"

        );


    const verdictBox =
        document.getElementById(

            "verdictBox"

        );


    const judgeMetrics =
        document.getElementById(

            "judgeMetrics"

        );


    if (

        scoreA

    ) {

        scoreA.textContent =

            `${advocateScore.toFixed(2)} / 10`;

    }


    if (

        scoreB

    ) {

        scoreB.textContent =

            `${challengerScore.toFixed(2)} / 10`;

    }


    if (

        barA

    ) {

        barA.style.width =

            `${advocateScore * 10}%`;

    }


    if (

        barB

    ) {

        barB.style.width =

            `${challengerScore * 10}%`;

    }


    let winnerName;


    if (

        data.winner === "Agent A"

    ) {

        winnerName =
            "Agent A · The Advocate";

    }


    else if (

        data.winner === "Agent B"

    ) {

        winnerName =
            "Agent B · The Challenger";

    }


    else {

        winnerName =
            "Draw";

    }


    verdictBox.innerHTML = `

        <strong>

            Winner: ${winnerName}

        </strong>


        <br><br>


        The RandomForestRegressor analyzed

        ${

            advocateArguments.length

            +

            challengerArguments.length

        }

        generated arguments across

        ${TOTAL_ROUNDS}

        debate rounds.


        <br><br>


        Agent A received

        ${advocateScore.toFixed(2)}

        / 10.


        <br>


        Agent B received

        ${challengerScore.toFixed(2)}

        / 10.

    `;


    const metrics =
        data.metrics || {};


    judgeMetrics.innerHTML = `

        <div class="metric">

            <div class="label">

                Model Used

            </div>


            <div class="val">

                ${

                    metrics.model

                    ||

                    "RandomForestRegressor"

                }

            </div>

        </div>


        <div class="metric">

            <div class="label">

                Features Extracted

            </div>


            <div class="val">

                Word Count · Vocabulary · Complexity · Sentiment · Evidence

            </div>

        </div>


        <div class="metric">

            <div class="label">

                Mean Squared Error

            </div>


            <div class="val">

                ${

                    Number(

                        metrics.mse || 0

                    ).toFixed(

                        4

                    )

                }

            </div>

        </div>


        <div class="metric">

            <div class="label">

                R² Score

            </div>


            <div class="val">

                ${

                    Number(

                        metrics.r2_score || 0

                    ).toFixed(

                        4

                    )

                }

            </div>

        </div>

    `;


    judgeOverlay.style.display =
        "flex";


    statusText.textContent =
        "Debate completed. ML verdict available.";

}


// ============================================================
// ERROR HANDLING
// ============================================================

function handleError(

    error

) {

    console.error(

        error

    );


    stopTimer();


    debateActive =
        false;


    processingTurn =
        false;


    removeTypingIndicator();


    clearActiveAgent();


    startBtn.disabled =
        false;


    startBtn.textContent =
        "▶ Start Debate";


    nextBtn.disabled =
        true;


    topicInput.disabled =
        false;


    globalDot.classList.remove(

        "live"

    );


    networkStatus.textContent =
        "ERROR";


    networkStatus.style.color =
        "#ef4444";


    statusText.textContent =
        "Backend error. Check Flask and Ollama.";


    alert(

        error.message

        ||

        "An unexpected error occurred."

    );

}