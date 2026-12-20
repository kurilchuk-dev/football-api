from django.urls import path

from .views import PollView, VoteView

urlpatterns = [
    path("poll/", PollView.as_view(), name="poll"),
    path("poll/vote/", VoteView.as_view(), name="poll-vote"),
]
