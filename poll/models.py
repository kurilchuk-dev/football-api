from django.db import models

from teams.models import Team


class Vote(models.Model):
    """One vote of a fan for the team they support.

    Nothing here says who the person is: the visitor id is a random id of the browser, the IP is
    stored only as a salted hash and the fingerprint is a hash of a few browser properties.
    """

    team = models.ForeignKey(
        Team, on_delete=models.CASCADE, related_name="votes", verbose_name="команда"
    )
    visitor_id = models.CharField("ID відвідувача", max_length=36, unique=True)
    ip_hash = models.CharField("хеш IP", max_length=64, db_index=True)
    fingerprint = models.CharField("відбиток браузера", max_length=64, blank=True, db_index=True)
    created_at = models.DateTimeField("час", auto_now_add=True)

    class Meta:
        verbose_name = "голос"
        verbose_name_plural = "голоси"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.team} ({self.created_at:%Y-%m-%d})"
