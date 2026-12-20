from django.urls import path

from .views import MyVoteView, PollView, VoteView

urlpatterns = [
    path("poll/", PollView.as_view(), name="poll"),
    path("poll/me/", MyVoteView.as_view(), name="poll-me"),
    path("poll/vote/", VoteView.as_view(), name="poll-vote"),
]
