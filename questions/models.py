from django.db import models


class Category(models.Model):
    KINDS = [("language", "Programming Language"), ("framework", "Framework"), ("database", "Database"),
             ("tool", "Tool"), ("domain", "Domain")]
    kind = models.CharField(max_length=10, choices=KINDS, default="language")
    icon = models.CharField(max_length=8, blank=True, default="📘")
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(unique=True)
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["kind", "name"]

    def __str__(self):
        return self.name


class Question(models.Model):
    EASY, MEDIUM, HARD = "E", "M", "H"
    DIFFICULTY_CHOICES = [(EASY, "Easy"), (MEDIUM, "Medium"), (HARD, "Hard")]

    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="questions")
    text = models.TextField()
    difficulty = models.CharField(max_length=1, choices=DIFFICULTY_CHOICES, default=EASY)
    explanation = models.TextField(blank=True, help_text="Shown after the test is submitted.")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.text[:80]

    def shuffled_options(self):
        return self.options.order_by("?")

    @property
    def correct_option(self):
        return self.options.filter(is_correct=True).first()


class Option(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="options")
    text = models.CharField(max_length=300)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return self.text
