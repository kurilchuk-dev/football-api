from rest_framework import serializers

from teams.models import Team

HEX64 = r"^[0-9a-f]{64}$"
UUID = r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"


class IdentitySerializer(serializers.Serializer):
    """Who is asking: the id of the browser and the hash of its properties."""

    visitor_id = serializers.RegexField(UUID)
    fingerprint = serializers.RegexField(HEX64, required=False, allow_blank=True, default="")

    def validate_visitor_id(self, value):
        return value.lower()


class VoteRequestSerializer(IdentitySerializer):
    team = serializers.PrimaryKeyRelatedField(queryset=Team.objects.all())


class ResultRowSerializer(serializers.Serializer):
    team = serializers.IntegerField()
    votes = serializers.IntegerField()


class ResultsSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    results = ResultRowSerializer(many=True)
    my_vote = serializers.IntegerField(allow_null=True, help_text="The team this person voted for.")


class MyVoteSerializer(serializers.Serializer):
    my_vote = serializers.IntegerField(allow_null=True)
