from django.db import models
from django.contrib.auth.hashers import make_password

class Sample(models.Model):
    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]

    first_name = models.CharField(max_length=50, null=True, blank=True)
    last_name = models.CharField(max_length=50, null=True, blank=True)
    email = models.EmailField(unique=True, null=False, blank=False, default='example@example.com')
    password = models.CharField(
        max_length=128,
        null=False,
        blank=False,
        default=make_password('default123')  # hashed default password
    )
    contact = models.CharField(max_length=15, null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)

    def __str__(self):
        return self.email
    

class MCQ(models.Model):
    id = models.BigAutoField(primary_key=True)
    topic = models.CharField(max_length=100, null=True, blank=True)
    sub_topic = models.CharField(max_length=100, null=True, blank=True)
    difficulty = models.CharField(max_length=50, null=True, blank=True)

    question = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)

    correct_answer = models.CharField(max_length=1, choices=[
        ('A', 'Option A'),
        ('B', 'Option B'),
        ('C', 'Option C'),
        ('D', 'Option D'),
    ])

    def get_option_text(self, letter):
        """Return the text corresponding to A/B/C/D"""
        return {
            'A': self.option_a,
            'B': self.option_b,
            'C': self.option_c,
            'D': self.option_d,
        }.get(letter, '')

    @property
    def all_options(self):
        """Return list of option texts"""
        return [self.option_a, self.option_b, self.option_c, self.option_d]

    def __str__(self):
        return f"{self.topic} - {self.sub_topic} ({self.difficulty}): {self.question[:30]}"



from django.utils import timezone
class QuizResult(models.Model):
    user = models.ForeignKey(Sample, on_delete=models.CASCADE)
    topic = models.CharField(max_length=200)
    sub_topic = models.CharField(max_length=200)
    difficulty = models.CharField(max_length=50)
    date_attempted = models.DateTimeField(default=timezone.now)
    total_questions = models.IntegerField()
    correct_questions = models.IntegerField()
    wrong_questions = models.IntegerField()
    score = models.FloatField()

    def __str__(self):
        return f"{self.user.first_name} - {self.topic} ({self.difficulty})"