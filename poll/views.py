from django.conf import settings
from drf_spectacular.utils import extend_schema
from ipware import get_client_ip
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from visitors.limits import allow

from .models import Vote
from .serializers import ResultsSerializer, VoteRequestSerializer
from .services import get_results, hash_ip, is_duplicate


class PollView(APIView):
    """The current results of the poll "which team do you support"."""

    @extend_schema(responses=ResultsSerializer)
    def get(self, request):
        return Response(get_results())


class VoteView(APIView):
    """Adds one vote. 201 with the new results, or 409 with the results when it is a repeat."""

    @extend_schema(
        request=VoteRequestSerializer,
        responses={201: ResultsSerializer, 409: ResultsSerializer},
    )
    def post(self, request):
        ip, _ = get_client_ip(request)
        if not allow("vote", ip, settings.POLL_LIMIT_PER_IP, settings.POLL_LIMIT_TOTAL):
            return Response(status=status.HTTP_429_TOO_MANY_REQUESTS)

        serializer = VoteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        ip_hash = hash_ip(ip)

        if is_duplicate(data["visitor_id"], ip_hash, data["fingerprint"]):
            return Response(get_results(), status=status.HTTP_409_CONFLICT)

        Vote.objects.create(
            team=data["team"],
            visitor_id=data["visitor_id"],
            ip_hash=ip_hash,
            fingerprint=data["fingerprint"],
        )
        return Response(get_results(), status=status.HTTP_201_CREATED)
