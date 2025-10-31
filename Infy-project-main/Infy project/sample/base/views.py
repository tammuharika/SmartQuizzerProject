from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from .models import Sample,MCQ
from .utils import extract_mcqs_from_pdf

# Home page
def home(request):
    return render(request, "home.html")

# Registration
def register(request):
    if request.method == "POST":
        first_name = request.POST.get("firstname")
        last_name = request.POST.get("lastname")
        email = request.POST.get("email")
        password = request.POST.get("password")
        repassword = request.POST.get("cpassword")
        contact = request.POST.get("contact")
        gender = request.POST.get("gender")

        if password != repassword:
            messages.error(request, "Passwords do not match")
            return redirect("register")

        if Sample.objects.filter(email=email).exists():
            messages.error(request, "Email already registered")
            return redirect("register")

        user = Sample(
            first_name=first_name,
            last_name=last_name,
            email=email,
            password=make_password(password),
            contact=contact,
            gender=gender
        )
        user.save()
        messages.success(request, "Registration successful! Please login.")
        return redirect("login")

    return render(request, "register.html")

# User Login
def login(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")

        try:
            user = Sample.objects.get(email=email)
            if check_password(password, user.password):
                # Save session info
                request.session['user_id'] = user.id
                request.session['user_name'] = user.first_name
                messages.success(request, f"Welcome {user.first_name}!")
                return redirect("userdashboard")  # Redirect to user dashboard
            else:
                messages.error(request, "Invalid password")
                return redirect("login")
        except Sample.DoesNotExist:
            messages.error(request, "Email not registered")
            return redirect("login")

    return render(request, "login.html")




import os, json, joblib, pandas as pd
from django.shortcuts import render, redirect
from django.db.models import Count, Avg
from base.models import Sample, QuizResult, MCQ

def userdashboard(request):
    if 'user_id' not in request.session:
        return redirect('login')

    user = Sample.objects.get(id=request.session['user_id'])
    results = QuizResult.objects.filter(user=user).order_by('-date_attempted')

    # Topic → Subtopic map
    topics = MCQ.objects.values_list("topic", "sub_topic").distinct()
    topic_sub_map = {}
    for t, s in topics:
        topic_sub_map.setdefault(t, []).append(s)

    # Quiz history summary
    history_summary = (
        QuizResult.objects.filter(user=user)
        .values("topic", "sub_topic", "difficulty")
        .annotate(
            quizzes_taken=Count("id"),
            average_score=Avg("score")
        )
        .order_by("topic", "sub_topic", "difficulty")
    )

    # ---------------- AI Suggestions ----------------
    suggestions = []
    model_path = "ml_models/suggestion_model.pkl"
    label_encoder_path = "ml_models/label_encoder.pkl"
    feature_encoders_path = "ml_models/feature_encoders.pkl"

    if os.path.exists(model_path) and os.path.exists(label_encoder_path) and os.path.exists(feature_encoders_path):
        try:
            model = joblib.load(model_path)
            le_label = joblib.load(label_encoder_path)
            feature_encoders = joblib.load(feature_encoders_path)

            user_results = QuizResult.objects.filter(user=user)
            if user_results.exists():
                df = pd.DataFrame(user_results.values())
                difficulty_order = ["Easy", "Medium", "Hard"]

                for topic, subtopic in df[['topic', 'sub_topic']].drop_duplicates().values:
                    # Compute avg per difficulty
                    diff_avgs = {}
                    attempted_diffs = set()
                    for diff in difficulty_order:
                        diff_df = df[(df['topic'] == topic) & (df['sub_topic'] == subtopic) & (df['difficulty'] == diff)]
                        if len(diff_df) > 0:
                            diff_avgs[diff] = diff_df['score'].mean()
                            attempted_diffs.add(diff)

                    # Only consider the highest difficulty where user has not yet moved to next
                    eligible_diff = None
                    next_diff = None
                    for i, diff in enumerate(difficulty_order):
                        if diff in diff_avgs and diff_avgs[diff] >= 80:
                            # User satisfied this difficulty
                            if i < len(difficulty_order) - 1 and difficulty_order[i+1] not in attempted_diffs:
                                eligible_diff = diff
                                next_diff = difficulty_order[i+1]
                                break
                            elif i == len(difficulty_order) - 1 or difficulty_order[i+1] in attempted_diffs:
                                # User already moved to higher difficulty
                                eligible_diff = None
                                next_diff = None
                        elif diff not in diff_avgs or diff_avgs[diff] < 80:
                            # Current diff not satisfied
                            eligible_diff = None
                            next_diff = None

                    if eligible_diff:
                        message = f"🎉 Excellent! You can try next difficulty in {topic} - {subtopic}." if next_diff else f"👍 Good job! Keep practicing {eligible_diff} in {topic} - {subtopic}."
                        suggestions.append({
                            "topic": topic,
                            "sub_topic": subtopic,
                            "difficulty": eligible_diff,
                            "next_difficulty": next_diff,
                            "message": message,
                            "avg_score": diff_avgs[eligible_diff]
                        })

        except Exception as e:
            print("AI suggestion error:", e)
            suggestions = []

    return render(request, "userdashboard.html", {
        "results": results,
        "user": user,
        "topics": sorted(topic_sub_map.keys()),
        "topic_sub_map_json": json.dumps(topic_sub_map),
        "history_summary": history_summary,
        "suggestions": suggestions
    })














def user_profile(request):
    if 'user_id' not in request.session:
        return redirect('login')
    user = Sample.objects.get(id=request.session['user_id'])
    return render(request, "profile.html", {"user": user})

from django.shortcuts import render, redirect
from .models import QuizResult  # adjust if your model name is different

def user_results(request):
    if 'user_id' not in request.session:
        return redirect('login')

    results = QuizResult.objects.filter(user_id=request.session['user_id']).order_by("topic", "sub_topic", "-date_attempted")

    grouped = []
    for r in results:
        # find topic entry
        topic_entry = next((t for t in grouped if t["topic"] == r.topic), None)
        if not topic_entry:
            topic_entry = {"topic": r.topic, "subtopics": []}
            grouped.append(topic_entry)

        # find subtopic entry
        sub_entry = next((s for s in topic_entry["subtopics"] if s["subtopic"] == r.sub_topic), None)
        if not sub_entry:
            sub_entry = {"subtopic": r.sub_topic, "rows": []}
            topic_entry["subtopics"].append(sub_entry)

        # add row to subtopic
        sub_entry["rows"].append(r)

    return render(request, "results.html", {
        "grouped_results": grouped
    })



# User Logout (matches URL: path("userlogout/", views.userlogout, name="userlogout"))
def userlogout(request):
    request.session.flush()
    return redirect('login')

# Admin Login (matches URL: path("admin/", views.admin, name="admin"))
def admin(request):
    if request.method == "POST":
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            return redirect('admindashboard')
        else:
            return render(request, 'admin.html', {'error': 'Invalid credentials'})
    return render(request, 'admin.html')

# Admin Dashboard
from django.db.models import Count,Min

def admindashboard(request):
    if not request.user.is_authenticated:
        return redirect('admin')

    # Handle Add Topic form submission
    if request.method == "POST":
        topic = request.POST.get("topic_name")
        sub_topic = request.POST.get("sub_topic_name")
        difficulty = request.POST.get("difficulty")
        pdf_file = request.FILES.get("document")

        if not pdf_file:
            messages.error(request, "Please upload a PDF file")
            return redirect("admindashboard")

        try:
            mcq_list = extract_mcqs_from_pdf(pdf_file)

            if not mcq_list:
                messages.error(request, "❌ No MCQs extracted. Please check PDF format.")
                return redirect("admindashboard")

            for mcq in mcq_list:
                MCQ.objects.create(
                    topic=topic,
                    sub_topic=sub_topic,
                    difficulty=difficulty,
                    question=mcq["question"],
                    option_a=mcq["option_a"],
                    option_b=mcq["option_b"],
                    option_c=mcq["option_c"],
                    option_d=mcq["option_d"],
                    correct_answer=mcq["correct_answer"],
                )

            messages.success(
                request,
                f"✅ Stored {len(mcq_list)} MCQs for {topic} - {sub_topic} ({difficulty})"
            )

        except Exception as e:
            messages.error(request, f"Error while processing PDF: {e}")

        return redirect("admindashboard")

    # 🔹 Dashboard stats
    total_users = Sample.objects.count()
    total_topics = MCQ.objects.values("topic").distinct().count()
    total_subtopics = MCQ.objects.values("topic", "sub_topic").distinct().count()
    total_mcqs = MCQ.objects.count()

    # 🔹 Dashboard: topics overview
    topics_summary = []
    topics_grouped = MCQ.objects.values("topic").distinct()
    for t in topics_grouped:
        topic_name = t["topic"]
        subtopics_qs = MCQ.objects.filter(topic=topic_name).values("sub_topic").distinct()
        subtopics_list = [s["sub_topic"] for s in subtopics_qs]
        total_questions = MCQ.objects.filter(topic=topic_name).count()
        topics_summary.append({
            "name": topic_name,
            "subtopics": subtopics_list,
            "total_questions": total_questions,
        })

    # 🔹 Uploaded Topics
    uploaded_topics = []
    topic_list = MCQ.objects.values("topic").distinct()
    for t in topic_list:
        topic_name = t["topic"]
        subtopics = (
            MCQ.objects.filter(topic=topic_name)
            .values("sub_topic", "difficulty")
            .annotate(total_mcqs=Count("id"), id=Min("id"))
            .order_by("sub_topic")
        )
        uploaded_topics.append({
            "topic": topic_name,
            "subtopics": list(subtopics),
        })

    # 🔹 Registered Users
    users = Sample.objects.all()

    return render(
        request,
        "admindashboard.html",
        {
            "total_users": total_users,
            "total_topics": total_topics,
            "total_subtopics": total_subtopics,
            "total_mcqs": total_mcqs,
            "topics_summary": topics_summary,
            "topics": uploaded_topics,
            "users": users,
        }
    )


# Admin Logout (matches URL: path("logout/", views.user_logout, name="logout"))
def user_logout(request):
    auth_logout(request)
    return redirect('admin')

from django.db import models
class Topic(models.Model):
    topic_name = models.CharField(max_length=200)
    sub_topic_name = models.CharField(max_length=200)
    difficulty = models.CharField(max_length=50, choices=[("Easy","Easy"),("Medium","Medium"),("Hard","Hard")])
    document = models.FileField(upload_to="documents/")


import random
from django.utils import timezone
# Start Quiz
def start_quiz(request):
    # Determine topic, sub_topic, difficulty from POST or GET (for retake)
    if request.method == "POST":
        topic = request.POST.get("topic")
        sub_topic = request.POST.get("sub_topic")
        difficulty = request.POST.get("difficulty")
    elif request.method == "GET":
        topic = request.GET.get("topic")
        sub_topic = request.GET.get("sub_topic")
        difficulty = request.GET.get("difficulty")
    else:
        return redirect("userdashboard")

    if not (topic and sub_topic and difficulty):
        messages.error(request, "Please select a topic, subtopic, and difficulty.")
        return redirect("userdashboard")

    # Get all questions for this selection
    questions = list(MCQ.objects.filter(
        topic=topic,
        sub_topic=sub_topic,
        difficulty=difficulty
    ))

    if not questions:
        messages.error(request, "No questions available for this selection.")
        return redirect("userdashboard")

    # Shuffle once and pick unique questions (5)
    selected_questions = random.sample(questions, min(len(questions), 5))

    # Save in session
    request.session['quiz_questions'] = [q.id for q in selected_questions]
    request.session['quiz_topic'] = topic
    request.session['quiz_sub_topic'] = sub_topic
    request.session['quiz_difficulty'] = difficulty

    return render(request, "quiz.html", {"questions": selected_questions})


# Submit Quiz
from django.utils import timezone
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import MCQ, Sample, QuizResult

def submit_quiz(request):
    if 'user_id' not in request.session:
        messages.error(request, "Session expired. Please login again.")
        return redirect('login')

    if request.method != "POST":
        return redirect("userdashboard")

    # Get quiz question IDs from session
    raw_ids = request.session.get('quiz_questions', [])
    if not raw_ids:
        messages.error(request, "No quiz in progress.")
        return redirect('userdashboard')

    ids = [int(x) for x in raw_ids]
    qs = MCQ.objects.filter(id__in=ids)
    qmap = {q.id: q for q in qs}
    ordered_questions = [qmap[i] for i in ids if i in qmap]

    correct = 0
    wrong = 0
    answers = []

    # Map letters to option text
    option_map = lambda q: {'A': q.option_a, 'B': q.option_b, 'C': q.option_c, 'D': q.option_d}

    for q in ordered_questions:
        user_answer_letter = request.POST.get(f"q{q.id}")  # 'A', 'B', etc.
        sel_text = option_map(q).get(user_answer_letter) if user_answer_letter else None
        corr_letter = q.correct_answer
        corr_text = option_map(q).get(corr_letter)

        if sel_text == corr_text:
            correct += 1
            result_flag = "correct"
        else:
            wrong += 1
            result_flag = "wrong"

        answers.append({
            "id": q.id,
            "question": q.question,
            "selected": sel_text,           # Actual selected answer text
            "correct_answer_text": corr_text,  # Actual correct answer text
            "result": result_flag
        })

    total = correct + wrong
    score = round((correct / total) * 100, 2) if total > 0 else 0

    # Save result to DB
    user = get_object_or_404(Sample, id=request.session['user_id'])
    QuizResult.objects.create(
        user=user,
        topic=request.session.get('quiz_topic'),
        sub_topic=request.session.get('quiz_sub_topic'),
        difficulty=request.session.get('quiz_difficulty'),
        total_questions=total,
        correct_questions=correct,
        wrong_questions=wrong,
        score=score,
        date_attempted=timezone.now()
    )

    # Keep topic info for template
    quiz_topic = request.session.get('quiz_topic')
    quiz_sub_topic = request.session.get('quiz_sub_topic')
    quiz_difficulty = request.session.get('quiz_difficulty')

    # Clear quiz session
    for k in ('quiz_questions','quiz_topic','quiz_sub_topic','quiz_difficulty'):
        request.session.pop(k, None)

    return render(request, "quiz.html", {
        "show_result": True,
        "correct": correct,
        "wrong": wrong,
        "score": score,
        "answers": answers,
        "quiz_topic": quiz_topic,
        "quiz_sub_topic": quiz_sub_topic,
        "quiz_difficulty": quiz_difficulty
    })

from django.http import JsonResponse
from .models import MCQ  # assuming MCQ is your model with topic & subtopic

def get_subtopics(request):
    topic = request.GET.get("topic")
    subtopics = list(
        MCQ.objects.filter(topic=topic)
        .values_list("sub_topic", flat=True)
        .distinct()
    )
    return JsonResponse({"subtopics": subtopics})


from django.shortcuts import get_object_or_404, redirect
def delete_topic(request, topic_id):
    if not request.user.is_authenticated:
        return redirect('admin')

    # Fetch one MCQ to get topic, sub_topic, difficulty
    mcq_obj = get_object_or_404(MCQ, id=topic_id)
    topic = mcq_obj.topic
    sub_topic = mcq_obj.sub_topic
    difficulty = mcq_obj.difficulty

    # Delete all MCQs of this topic/subtopic/difficulty
    deleted_count, _ = MCQ.objects.filter(
        topic=topic, sub_topic=sub_topic, difficulty=difficulty
    ).delete()

    messages.success(request, f"✅ Deleted {deleted_count} MCQs for {topic} - {sub_topic} ({difficulty})")
    return redirect("admindashboard")
