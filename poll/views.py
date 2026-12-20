from django.conf import settings
from drf_spectacular.utils import extend_schema
from ipware import get_client_ip
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from visitors.limits import allow

from .models import Vote
from .serializers import (
    IdentitySerializer,
    MyVoteSerializer,
    ResultsSerializer,
    VoteRequestSerializer,
)
from .services import find_my_vote, get_results, hash_ip, is_duplicate, my_votes


def _identity(request):
    """The validated id and fingerprint of the sender, and the hash of the sender's network."""
    ip, _ = get_client_ip(request)
    return ip, hash_ip(ip)


class PollView(APIView):
    """The current results of the poll "which team do you support"."""

    @extend_schema(responses=ResultsSerializer)
    def get(self, request):
        return Response(get_results())


class MyVoteView(APIView):
    """Which team this person voted for (null when they have not).

    A POST and not a GET: the answer is personal, so it must never be cached by a CDN.
    """

    @extend_schema(request=IdentitySerializer, responses=MyVoteSerializer)
    def post(self, request):
        ip, ip_hash = _identity(request)
        if not allow(
            "vote-status", ip, settings.POLL_STATUS_LIMIT_PER_IP, settings.POLL_STATUS_LIMIT_TOTAL
        ):
            return Response(status=status.HTTP_429_TOO_MANY_REQUESTS)
        serializer = IdentitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        vote = find_my_vote(data["visitor_id"], ip_hash, data["fingerprint"])
        return Response({"my_vote": vote.team_id if vote else None})


class VoteView(APIView):
    """POST adds one vote, DELETE takes this person's vote back so that they can vote again."""

    @extend_schema(
        request=VoteRequestSerializer,
        responses={201: ResultsSerializer, 409: ResultsSerializer},
    )
    def post(self, request):
        ip, ip_hash = _identity(request)
        if not allow("vote", ip, settings.POLL_LIMIT_PER_IP, settings.POLL_LIMIT_TOTAL):
            return Response(status=status.HTTP_429_TOO_MANY_REQUESTS)

        serializer = VoteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if is_duplicate(data["visitor_id"], ip_hash, data["fingerprint"]):
            existing = find_my_vote(data["visitor_id"], ip_hash, data["fingerprint"])
            mine = existing.team_id if existing else None
            return Response(get_results(mine), status=status.HTTP_409_CONFLICT)

        Vote.objects.create(
            team=data["team"],
            visitor_id=data["visitor_id"],
            ip_hash=ip_hash,
            fingerprint=data["fingerprint"],
        )
        return Response(get_results(data["team"].id), status=status.HTTP_201_CREATED)

    @extend_schema(request=IdentitySerializer, responses=ResultsSerializer)
    def delete(self, request):
        ip, ip_hash = _identity(request)
        if not allow("vote", ip, settings.POLL_LIMIT_PER_IP, settings.POLL_LIMIT_TOTAL):
            return Response(status=status.HTTP_429_TOO_MANY_REQUESTS)

        serializer = IdentitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        my_votes(data["visitor_id"], ip_hash, data["fingerprint"]).delete()
        return Response(get_results())
