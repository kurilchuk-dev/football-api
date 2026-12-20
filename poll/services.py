import hashlib

from django.conf import settings
from django.db.models import Count, Q

from teams.models import Team

from .models import Vote


def hash_ip(ip):
    """The IP as a salted hash: enough to compare votes, not enough to find the person."""
    return hashlib.sha256(f"{settings.SECRET_KEY}:{ip}".encode()).hexdigest()


def my_votes(visitor_id, ip_hash, fingerprint):
    """The votes that belong to this person: the same browser id, or the same browser properties
    from the same network (a cleared storage, a private window or another profile)."""
    query = Q(visitor_id=visitor_id)
    if fingerprint:
        query |= Q(ip_hash=ip_hash, fingerprint=fingerprint)
    return Vote.objects.filter(query)


def find_my_vote(visitor_id, ip_hash, fingerprint):
    return my_votes(visitor_id, ip_hash, fingerprint).first()


def is_duplicate(visitor_id, ip_hash, fingerprint):
    """Layered check; any one match means this person has most likely voted already.

    1. the same browser id (a cleared storage makes a new id, so it is not enough alone),
    2. the same browser properties from the same network (incognito / another profile),
    3. too many votes from one network (a shared Wi-Fi gets a few, a script gets stopped).
    """
    if my_votes(visitor_id, ip_hash, fingerprint).exists():
        return True
    limit = settings.POLL_MAX_VOTES_PER_IP
    return limit > 0 and Vote.objects.filter(ip_hash=ip_hash).count() >= limit


def get_results(my_vote=None):
    """Every team with its votes, the most supported first, the total and the team of `my_vote`."""
    counts = dict(Vote.objects.values_list("team").annotate(n=Count("id")))
    rows = [{"team": team.id, "votes": counts.get(team.id, 0)} for team in Team.objects.only("id")]
    rows.sort(key=lambda row: (-row["votes"], row["team"]))
    return {"total": sum(row["votes"] for row in rows), "results": rows, "my_vote": my_vote}
