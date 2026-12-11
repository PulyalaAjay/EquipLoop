from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom member model supporting Time-Bank credits, trust score, and locality."""

    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=120, blank=True)
    neighborhood = models.CharField(max_length=100, default="Indiranagar")
    city = models.CharField(max_length=100, default="Bengaluru")
    bio = models.TextField(blank=True)
    avatar_url = models.URLField(blank=True)
    credit_balance = models.PositiveIntegerField(default=10)
    trust_score = models.DecimalField(max_digits=3, decimal_places=2, default=5.00)
    completed_exchanges = models.PositiveIntegerField(default=0)
    verified_neighbor = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def __str__(self) -> str:
        return self.full_name or self.email
