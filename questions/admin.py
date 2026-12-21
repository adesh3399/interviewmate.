from django.contrib import admin
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet

from .models import Category, Option, Question


class OptionFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        live = [f for f in self.forms if f.cleaned_data and not f.cleaned_data.get("DELETE")]
        if len(live) < 2:
            raise ValidationError("Add at least two options.")
        if sum(1 for f in live if f.cleaned_data.get("is_correct")) != 1:
            raise ValidationError("Mark exactly one option as correct.")


class OptionInline(admin.TabularInline):
    model = Option
    formset = OptionFormSet
    extra = 4


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("short_text", "category", "difficulty", "is_active")
    list_filter = ("category", "difficulty", "is_active")
    search_fields = ("text",)
    inlines = [OptionInline]

    @admin.display(description="Question")
    def short_text(self, obj):
        return obj.text[:80]
