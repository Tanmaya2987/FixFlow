import re
import joblib
import numpy as np

from pathlib import Path
from functools import lru_cache

from ml_models.embedding_service import embedding_service


MODEL_PATH = Path(__file__).resolve().parent / "priority_model.joblib"


class PriorityService:

    def __init__(self):
        self._loaded = False

        self.classes = None
        self.minilm_name = None

        self.tfidf = None
        self.minilm = None

        self.use_rule = False
        self.rules = []

    def _load_model(self):
        """
        Load the trained priority ensemble only when needed.
        """

        if self._loaded:
            return

        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Priority model not found: {MODEL_PATH}"
            )

        print("Loading priority ensemble...")

        d = joblib.load(MODEL_PATH)

        self.classes = list(d["classes"])
        self.minilm_name = d["encoders"]["minilm"]

        members = {
            m["name"]: m["clf"]
            for m in d["members"]
        }

        self.tfidf = members["tfidf"]
        self.minilm = members["minilm_C2"]

        for clf in (self.tfidf, self.minilm):
            if list(clf.classes_) != self.classes:
                raise ValueError(
                    "Priority model class order mismatch."
                )

        self.use_rule = d.get("use_rule", False)

        self.rules = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in d.get("critical_patterns", [])
        ]

        self._loaded = True

        print("Loaded ensemble:", d["winner"])

    def _rule_hit(self, text):
        return self.use_rule and any(
            rule.search(text)
            for rule in self.rules
        )

    def predict_priority(self, ticket_text):

        if not ticket_text or not str(ticket_text).strip():
            raise ValueError(
                "Ticket text cannot be empty."
            )

        self._load_model()

        ticket_text = str(ticket_text).strip()

        # Generate embeddings using the same MiniLM model
        # used during training.
        emb = embedding_service.generate_embeddings(
            [ticket_text],
            model_name=self.minilm_name
        )

        # Average TF-IDF and MiniLM probabilities.
        probabilities = (
            self.tfidf.predict_proba([ticket_text])
            + self.minilm.predict_proba(emb)
        ) / 2

        probs = probabilities[0]

        idx = int(np.argmax(probs))

        priority = self.classes[idx]
        confidence = float(probs[idx])

        rule_applied = False

        # Apply critical-ticket rules.
        if (
            priority != "Critical"
            and self._rule_hit(ticket_text)
        ):
            priority = "Critical"
            rule_applied = True

            confidence = float(
                probs[self.classes.index("Critical")]
            )

        return {
            "priority": priority,
            "confidence": round(confidence, 4),
            "probs": {
                category: round(float(probability), 3)
                for category, probability in zip(
                    self.classes,
                    probs
                )
            },
            "rule_applied": rule_applied
        }


# Create the service without loading the model at startup.
priority_service = PriorityService()