from django.core.management.base import BaseCommand
from base.models import QuizResult
import pandas as pd
import os

class Command(BaseCommand):
    help = "Export user quiz performance data and generate AI suggestions"

    def handle(self, *args, **kwargs):
        data = []

        # Loop over distinct users
        for user_id in QuizResult.objects.values_list("user_id", flat=True).distinct():
            user_results = QuizResult.objects.filter(user_id=user_id).order_by("date_attempted")
            if not user_results.exists():
                continue

            scores = [r.score for r in user_results]
            topics = set(r.topic for r in user_results)

            for topic in topics:
                topic_results = [r for r in user_results if r.topic == topic]
                subtopics = set(r.sub_topic for r in topic_results)

                for subtopic in subtopics:
                    sub_results = [r for r in topic_results if r.sub_topic == subtopic]
                    difficulties = set(r.difficulty for r in sub_results)

                    for difficulty in difficulties:
                        diff_results = [r for r in sub_results if r.difficulty == difficulty]
                        scores_diff = [r.score for r in diff_results]

                        # Skip if not enough data
                        if len(scores_diff) < 2:
                            continue

                        avg_score = sum(scores_diff) / len(scores_diff)
                        last3_avg = sum(scores_diff[-3:]) / min(3, len(scores_diff))
                        trend = (scores_diff[-1] - scores_diff[0]) / max(1, len(scores_diff) - 1)
                        std_dev = pd.Series(scores_diff).std()
                        overall_topic_avg = sum(r.score for r in topic_results) / len(topic_results)
                        user_total_attempts = len(user_results)

                        # Label logic for AI behavior
                        if avg_score >= 80 and difficulty == "Easy":
                            label = "suggest_next_level"
                        elif 50 <= avg_score < 80:
                            label = "suggest_same_level"
                        elif avg_score < 50:
                            label = "suggest_next_topic"
                        else:
                            label = "no_suggestion"

                        # Motivational message based on performance
                        if avg_score >= 85:
                            message = "Excellent performance! Keep it up and challenge yourself with harder quizzes."
                        elif avg_score >= 70:
                            message = "Good job! You’re improving well. Keep practicing this level."
                        elif avg_score >= 50:
                            message = "Fair attempt. Review this topic and try again for better results."
                        else:
                            message = "Don’t give up! Try revising the basics and retake easier quizzes."

                        data.append({
                            "user_id": user_id,
                            "topic": topic,
                            "sub_topic": subtopic,
                            "difficulty": difficulty,
                            "attempts_level_total": len(scores_diff),
                            "avg_accuracy_level": round(avg_score, 2),
                            "last3_avg": round(last3_avg, 2),
                            "trend": round(trend, 2),
                            "std_accuracy_level": round(std_dev, 2) if std_dev else 0,
                            "overall_topic_avg": round(overall_topic_avg, 2),
                            "user_total_attempts": user_total_attempts,
                            "label": label,
                            "message": message
                        })

        # Create folder and export CSV
        os.makedirs("training_data", exist_ok=True)
        if not data:
            self.stdout.write(self.style.WARNING("No sufficient quiz data found to export!"))
            return

        df = pd.DataFrame(data)
        csv_path = "training_data/suggestions.csv"
        df.to_csv(csv_path, index=False)

        self.stdout.write(self.style.SUCCESS(f"✅ Exported {len(df)} AI suggestion records to {csv_path}"))
