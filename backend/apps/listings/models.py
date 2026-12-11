import uuid
from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    class Kind(models.TextChoices):
        TOOL = "tool", "Tool"
        SKILL = "skill", "Skill"

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.TOOL)
    icon = models.CharField(max_length=40, default="wrench")
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["kind", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.kind})"


class Listing(models.Model):
    class Kind(models.TextChoices):
        TOOL = "tool", "Precision Tool / Equipment"
        SKILL = "skill", "Verified Skill Session"

    class Condition(models.TextChoices):
        MINT = "mint", "Mint / Studio Grade"
        EXCELLENT = "excellent", "Excellent"
        GOOD = "good", "Good"
        FAIR = "fair", "Fair"
        NA = "na", "Not Applicable (Skill)"

    class UnitLabel(models.TextChoices):
        DAY = "day", "Per Day"
        HOUR = "hour", "Per Hour"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="listings",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="listings",
    )
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.TOOL)
    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    subtitle = models.CharField(max_length=180, blank=True)
    description = models.TextField()
    condition = models.CharField(
        max_length=16, choices=Condition.choices, default=Condition.EXCELLENT
    )
    credits_per_unit = models.PositiveIntegerField(default=2)
    unit_label = models.CharField(
        max_length=10, choices=UnitLabel.choices, default=UnitLabel.DAY
    )
    deposit_credits = models.PositiveIntegerField(default=3)
    neighborhood = models.CharField(max_length=100, default="Indiranagar")
    city = models.CharField(max_length=100, default="Bengaluru")
    image = models.ImageField(upload_to="listings/", blank=True, null=True)
    image_url = models.URLField(blank=True)
    safety_notes = models.TextField(blank=True)
    specifications = models.JSONField(default=dict, blank=True)
    is_available = models.BooleanField(default=True)
    featured = models.BooleanField(default=False)
    times_shared = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-featured", "-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:140] or "listing"
            self.slug = f"{base}-{str(self.id)[:8]}"
        if self.kind == self.Kind.SKILL and self.condition != self.Condition.NA:
            self.condition = self.Condition.NA
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.title} ({self.get_kind_display()})"

    @property
    def resolved_image(self) -> str:
        if self.image:
            return self.image.url
        return self.image_url

    @property
    def display_owner_name(self) -> str:
        return self.owner.full_name or self.owner.email.split("@")[0]
