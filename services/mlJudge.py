"""
mlJudge.py
==========

Machine Learning Judge for the Autonomous AI Debate Chamber.

The ML Judge converts generated debate text into numerical features and
uses a Scikit-Learn RandomForestRegressor to predict a persuasiveness score
between 1 and 10.

The model is trained on historical_debates.csv.

Important feature design:

- word_count:
  Measures the amount of developed content.

- vocabulary_richness:
  Measures lexical diversity.

- avg_sentence_length:
  Provides a lightweight complexity indicator.

- complexity_score:
  Combines sentence length and vocabulary diversity.

- sentiment:
  Measures the balance between positive and negative debate language.

- citation_count:
  Detects citation-style references.

- evidence_keyword_count:
  Detects evidence-oriented language.

- question_count:
  Captures rhetorical questioning.

- exclamation_count:
  Captures emphasis.

The exact same features are extracted during training and live prediction.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np

import pandas as pd

from sklearn.ensemble import RandomForestRegressor

from sklearn.metrics import (

    mean_squared_error,

    r2_score,

)

from sklearn.model_selection import train_test_split


class DebateRegressionJudge:

    """
    RandomForest-based ML Judge.
    """

    feature_names = [

        "word_count",

        "vocabulary_richness",

        "avg_sentence_length",

        "complexity_score",

        "sentiment",

        "citation_count",

        "evidence_keyword_count",

        "question_count",

        "exclamation_count",

    ]


    def __init__(self):

        self.model = None

        self.mse = None

        self.r2_score = None


    # ========================================================================
    # SENTIMENT
    # ========================================================================

    @staticmethod
    def _sentiment_score(

        text: str

    ) -> float:

        positive_words = {

            "benefit",

            "benefits",

            "effective",

            "strong",

            "improve",

            "improves",

            "success",

            "successful",

            "evidence",

            "solution",

            "progress",

            "opportunity",

            "advantage",

            "supports",

            "better",

            "growth",

            "create",

            "creates",

            "innovation",

            "efficient",

            "positive",

            "important",

        }


        negative_words = {

            "risk",

            "risks",

            "problem",

            "problems",

            "fail",

            "failure",

            "danger",

            "dangerous",

            "weak",

            "harm",

            "harmful",

            "cost",

            "loss",

            "threat",

            "disadvantage",

            "uncertain",

            "crisis",

            "destroy",

            "destroys",

            "unemployment",

            "negative",

        }


        words = re.findall(

            r"[A-Za-z']+",

            text.lower(),

        )


        if not words:

            return 0.0


        positive_count = sum(

            word in positive_words

            for word in words

        )


        negative_count = sum(

            word in negative_words

            for word in words

        )


        raw_score = (

            positive_count

            -

            negative_count

        )


        # Normalize sentiment so longer texts do not automatically receive
        # larger values merely because they contain more words.

        normalized_score = (

            raw_score

            /

            np.sqrt(

                len(words)

            )

        )


        return round(

            float(

                normalized_score

            ),

            4

        )


    # ========================================================================
    # FEATURE EXTRACTION
    # ========================================================================

    def extract_NLP_features(

        self,

        text: str

    ) -> dict:

        """
        Extract numerical features from actual LLM-generated text.
        """

        text = str(

            text

        ).strip()


        words = re.findall(

            r"[A-Za-z']+",

            text.lower(),

        )


        word_count = len(

            words

        )


        unique_words = len(

            set(

                words

            )

        )


        vocabulary_richness = (

            unique_words

            /

            word_count

            if word_count > 0

            else 0.0

        )


        sentences = [

            sentence.strip()

            for sentence in re.split(

                r"[.!?]+",

                text

            )

            if sentence.strip()

        ]


        sentence_count = len(

            sentences

        )


        avg_sentence_length = (

            word_count

            /

            sentence_count

            if sentence_count > 0

            else 0.0

        )


        # Complexity combines sentence length and lexical diversity.
        complexity_score = (

            avg_sentence_length

            *

            vocabulary_richness

        )


        citation_patterns = [

            r"\baccording to\b",

            r"\bresearch\b",

            r"\bstudy\b",

            r"\bstudies\b",

            r"\bdata\b",

            r"\bstatistics\b",

            r"\bevidence\b",

            r"\breport\b",

        ]


        citation_count = sum(

            len(

                re.findall(

                    pattern,

                    text.lower(),

                )

            )

            for pattern in citation_patterns

        )


        evidence_keywords = {

            "because",

            "therefore",

            "evidence",

            "research",

            "study",

            "data",

            "shows",

            "demonstrates",

            "according",

            "example",

            "reason",

            "fact",

        }


        evidence_keyword_count = sum(

            word in evidence_keywords

            for word in words

        )


        return {

            "word_count": float(

                word_count

            ),

            "vocabulary_richness": round(

                vocabulary_richness,

                4

            ),

            "avg_sentence_length": round(

                avg_sentence_length,

                4

            ),

            "complexity_score": round(

                complexity_score,

                4

            ),

            "sentiment": self._sentiment_score(

                text

            ),

            "citation_count": float(

                citation_count

            ),

            "evidence_keyword_count": float(

                evidence_keyword_count

            ),

            "question_count": float(

                text.count(

                    "?"

                )

            ),

            "exclamation_count": float(

                text.count(

                    "!"

                )

            ),

        }


    # ========================================================================
    # TRAINING
    # ========================================================================

    def train_model(

        self,

        dataset_path

    ) -> dict:

        """
        Loads the historical debate dataset and trains the
        RandomForestRegressor.
        """

        dataset_path = Path(

            dataset_path

        )


        if not dataset_path.exists():

            raise FileNotFoundError(

                f"Dataset not found: {dataset_path}"

            )


        dataframe = pd.read_csv(

            dataset_path

        )


        required_columns = {

            "text",

            "human_persuasiveness_score",

        }


        missing_columns = (

            required_columns

            -

            set(

                dataframe.columns

            )

        )


        if missing_columns:

            raise ValueError(

                "Dataset is missing required columns: "

                f"{sorted(missing_columns)}"

            )


        feature_rows = [

            self.extract_NLP_features(

                text

            )

            for text in dataframe["text"].fillna("")

        ]


        X = pd.DataFrame(

            feature_rows

        )[

            self.feature_names

        ]


        y = dataframe[

            "human_persuasiveness_score"

        ].astype(

            float

        )


        # Hold out 20% of the dataset for testing.
        #
        # This demonstrates that the model is evaluated on examples that
        # were not used during training.

        X_train, X_test, y_train, y_test = train_test_split(

            X,

            y,

            test_size=0.20,

            random_state=42,

        )


        self.model = RandomForestRegressor(

            n_estimators=300,

            random_state=42,

            min_samples_leaf=1,

            n_jobs=-1,

        )


        self.model.fit(

            X_train,

            y_train,

        )


        predictions = self.model.predict(

            X_test

        )


        self.mse = float(

            mean_squared_error(

                y_test,

                predictions,

            )

        )


        self.r2_score = float(

            r2_score(

                y_test,

                predictions,

            )

        )


        return {

            "mse": round(

                self.mse,

                4

            ),

            "r2_score": round(

                self.r2_score,

                4

            ),

            "training_rows": int(

                len(

                    dataframe

                )

            ),

            "test_rows": int(

                len(

                    X_test

                )

            ),

        }


    # ========================================================================
    # LIVE PREDICTION
    # ========================================================================

    def predict_score(

        self,

        text: str

    ) -> float:

        """
        Extracts features from an actual LLM-generated argument and predicts
        a persuasiveness score between 1 and 10.
        """

        if self.model is None:

            raise RuntimeError(

                "Model is not trained yet."

            )


        features = self.extract_NLP_features(

            text

        )


        feature_dataframe = pd.DataFrame(

            [

                features

            ]

        )[

            self.feature_names

        ]


        raw_score = float(

            self.model.predict(

                feature_dataframe

            )[0]

        )


        final_score = np.clip(

            raw_score,

            1.0,

            10.0,

        )


        return round(

            float(

                final_score

            ),

            2

        )