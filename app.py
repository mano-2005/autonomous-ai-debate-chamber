"""
app.py
======

Flask REST API Gateway for the Autonomous AI Debate Chamber.

Flow:

    Browser
        ↓
    Flask API
        ↓
    DebateConductor
        ↓
    Ollama / Mistral
        ↓
    Agent A / Agent B
        ↓
    10 Debate Rounds
        ↓
    RandomForestRegressor ML Judge
"""

from pathlib import Path

from flask import Flask, jsonify, request

from flask_cors import CORS

from services.aiService import DebateConductor

from services.mlJudge import DebateRegressionJudge


# ============================================================================
# APPLICATION CONFIGURATION
# ============================================================================

app = Flask(__name__)

CORS(app)


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "historical_debates.csv"


# ============================================================================
# SERVICES
# ============================================================================

conductor = DebateConductor()

ml_judge = DebateRegressionJudge()


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.route("/", methods=["GET"])
def home():

    return jsonify(

        {

            "status": "online",

            "service": "Autonomous AI Debate Chamber",

        }

    )


# ============================================================================
# START DEBATE
# ============================================================================

@app.route(

    "/api/debate/start",

    methods=["POST"]

)
def start_debate():

    data = request.get_json(

        silent=True

    ) or {}


    topic = str(

        data.get(

            "topic",

            ""

        )

    ).strip()


    if not topic:

        return jsonify(

            {

                "error": "A debate topic is required."

            }

        ), 400


    try:

        # Clear all previous debate memory.
        conductor.reset_debate()


        # Agent A always opens the debate.
        first_message = (

            conductor.generate_agent_a_response(

                topic

            )

        )


        return jsonify(

            {

                "status": "active",

                "topic": topic,

                "agent": "A",

                "round": 1,

                "message": first_message,

                "history": conductor.get_history(),

            }

        )


    except Exception as error:

        return jsonify(

            {

                "error": str(error)

            }

        ), 500


# ============================================================================
# NEXT TURN
# ============================================================================

@app.route(

    "/api/debate/next-turn",

    methods=["POST"]

)
def next_turn():

    data = request.get_json(

        silent=True

    ) or {}


    topic = str(

        data.get(

            "topic",

            ""

        )

    ).strip()


    last_speaker = str(

        data.get(

            "last_speaker",

            ""

        )

    ).upper().strip()


    if not topic:

        return jsonify(

            {

                "error": "A debate topic is required."

            }

        ), 400


    if last_speaker not in {

        "A",

        "B",

    }:

        return jsonify(

            {

                "error": "last_speaker must be A or B."

            }

        ), 400


    try:

        if last_speaker == "A":

            next_agent = "B"


            message = (

                conductor.generate_agent_b_response(

                    topic

                )

            )


        else:

            next_agent = "A"


            message = (

                conductor.generate_agent_a_response(

                    topic

                )

            )


        # Each pair of A+B arguments represents one complete round.
        history_length = len(

            conductor.get_history()

        )


        round_number = (

            (history_length + 1) // 2

        )


        return jsonify(

            {

                "status": "active",

                "agent": next_agent,

                "round": round_number,

                "message": message,

                "history": conductor.get_history(),

            }

        )


    except Exception as error:

        return jsonify(

            {

                "error": str(error)

            }

        ), 500


# ============================================================================
# TRAIN ML MODEL
# ============================================================================

@app.route(

    "/api/machine-learning/train",

    methods=["POST"]

)
def trigger_training():

    try:

        metrics = (

            ml_judge.train_model(

                DATASET_PATH

            )

        )


        return jsonify(

            {

                "status": "Training Completed",

                "metrics": metrics,

            }

        )


    except Exception as error:

        return jsonify(

            {

                "error": str(error)

            }

        ), 500


# ============================================================================
# EVALUATE COMPLETED DEBATE
# ============================================================================

@app.route(

    "/api/machine-learning/evaluate",

    methods=["POST"]

)
def evaluate_debate():

    data = request.get_json(

        silent=True

    ) or {}


    advocate_text = data.get(

        "advocate_text",

        []

    )


    challenger_text = data.get(

        "challenger_text",

        []

    )


    if isinstance(

        advocate_text,

        str

    ):

        advocate_text = [

            advocate_text

        ]


    if isinstance(

        challenger_text,

        str

    ):

        challenger_text = [

            challenger_text

        ]


    if not advocate_text:

        return jsonify(

            {

                "error": "No Agent A arguments provided."

            }

        ), 400


    if not challenger_text:

        return jsonify(

            {

                "error": "No Agent B arguments provided."

            }

        ), 400


    try:

        # Automatically train the model if it has not yet been trained.
        if ml_judge.model is None:

            ml_judge.train_model(

                DATASET_PATH

            )


        advocate_scores = [

            ml_judge.predict_score(

                text

            )

            for text in advocate_text

        ]


        challenger_scores = [

            ml_judge.predict_score(

                text

            )

            for text in challenger_text

        ]


        advocate_score = round(

            sum(

                advocate_scores

            ) / len(

                advocate_scores

            ),

            2

        )


        challenger_score = round(

            sum(

                challenger_scores

            ) / len(

                challenger_scores

            ),

            2

        )


        if advocate_score > challenger_score:

            winner = "Agent A"


        elif challenger_score > advocate_score:

            winner = "Agent B"


        else:

            winner = "Draw"


        return jsonify(

            {

                "status": "Evaluation Completed",

                "winner": winner,

                "advocate_score": advocate_score,

                "challenger_score": challenger_score,

                "advocate_round_scores": advocate_scores,

                "challenger_round_scores": challenger_scores,

                "metrics": {

                    "model": "RandomForestRegressor",

                    "features": ml_judge.feature_names,

                    "mse": ml_judge.mse,

                    "r2_score": ml_judge.r2_score,

                },

            }

        )


    except Exception as error:

        return jsonify(

            {

                "error": str(error)

            }

        ), 500


# ============================================================================
# APPLICATION ENTRY POINT
# ============================================================================

if __name__ == "__main__":

    print()

    print(

        "🚀 Autonomous AI Debate Chamber"

    )

    print(

        "🌐 Flask API: http://127.0.0.1:5000"

    )

    print(

        "🤖 Ollama endpoint: http://127.0.0.1:11434"

    )

    print(

        "📊 Maximum debate rounds: 10"

    )

    print(

        "⏱️ Debate duration: 5 minutes"

    )

    print()


    app.run(

        host="127.0.0.1",

        port=5000,

        debug=True,

    )