from django.core.management.base import BaseCommand
from base.models import QuizResult
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import joblib
import os

class Command(BaseCommand):
    help = "Train AI suggestion model"

    def handle(self, *args, **kwargs):
        results = QuizResult.objects.all().values()
        if not results:
            self.stdout.write(self.style.ERROR("No quiz results found."))
            return

        df = pd.DataFrame(results)

        # Features
        df['attempts_level_total'] = df.groupby(['user_id','topic','sub_topic','difficulty']).cumcount() + 1
        df['avg_accuracy_level'] = df.groupby(['user_id','topic','sub_topic','difficulty'])['score'].transform('mean')
        df['last3_avg'] = df.groupby('user_id')['score'].transform(lambda x: x.rolling(3, min_periods=1).mean())
        df['std_accuracy_level'] = df.groupby(['user_id','topic'])['score'].transform('std').fillna(0)
        df['overall_topic_avg'] = df.groupby(['user_id','topic'])['score'].transform('mean')
        df['user_total_attempts'] = df.groupby('user_id').cumcount() + 1

        # Target = next difficulty recommendation
        def recommend_difficulty(score):
            if score < 50: return "Easy"
            elif score < 80: return "Medium"
            else: return "Hard"

        df['target'] = df['score'].apply(recommend_difficulty)

        feature_cols = [
            "user_id", "topic", "sub_topic", "difficulty",
            "attempts_level_total", "avg_accuracy_level",
            "last3_avg", "std_accuracy_level",
            "overall_topic_avg", "user_total_attempts"
        ]

        X = df[feature_cols]
        y = df['target']

        # Encode categoricals
        feature_encoders = {}
        for col in ["topic", "sub_topic", "difficulty"]:
            le = LabelEncoder()
            X[col] = le.fit_transform(X[col].astype(str))
            feature_encoders[col] = le

        # Encode target
        le_label = LabelEncoder()
        y = le_label.fit_transform(y)

        # Train model
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X, y)

        # Save model + encoders
        os.makedirs("ml_models", exist_ok=True)
        joblib.dump(model, "ml_models/suggestion_model.pkl")
        joblib.dump(le_label, "ml_models/label_encoder.pkl")
        joblib.dump(feature_encoders["topic"], "ml_models/topic_encoder.pkl")
        joblib.dump(feature_encoders["sub_topic"], "ml_models/subtopic_encoder.pkl")
        joblib.dump(feature_encoders["difficulty"], "ml_models/difficulty_encoder.pkl")

        self.stdout.write(self.style.SUCCESS("✅ AI Suggestion model trained and saved!"))
