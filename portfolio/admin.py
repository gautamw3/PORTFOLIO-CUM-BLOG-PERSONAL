from django.contrib import admin

from .models import (
    ClientLead,
    PortfolioUser,
    PortfolioUserAddress,
    PortfolioUserSocialMediaLink,
    Resume,
    Skill,
    SkillCategory,
    TechnicalProject,
    UserSkill,
)


@admin.register(SkillCategory)
class SkillCategoryAdmin(admin.ModelAdmin):
    list_display = ("category_name", "created_at", "updated_at")
    search_fields = ("category_name",)
    ordering = ("category_name",)


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("category_item_name", "skill_category", "updated_at")
    list_filter = ("skill_category",)
    search_fields = ("category_item_name", "skill_category__category_name")
    ordering = ("category_item_name",)


@admin.register(UserSkill)
class UserSkillAdmin(admin.ModelAdmin):
    list_display = ("skill", "skill_category", "user", "rating_out_of_five")
    list_filter = ("skill_category", "rating_out_of_five")
    search_fields = ("skill__category_item_name", "skill_category__category_name")
    fields = (
        "user",
        "skill",
        "summary",
        "description",
        "rating_out_of_five",
        "total_experience_in_year",
        "last_used",
    )

    def save_model(self, request, obj, form, change):
        obj.skill_category = obj.skill.skill_category
        super().save_model(request, obj, form, change)


admin.site.register(PortfolioUser)
admin.site.register(PortfolioUserSocialMediaLink)
admin.site.register(PortfolioUserAddress)
admin.site.register(ClientLead)
admin.site.register(TechnicalProject)
admin.site.register(Resume)
