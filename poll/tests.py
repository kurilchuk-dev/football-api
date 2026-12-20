import uuid

from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from teams.models import Team

from .models import Vote

FP = "a" * 64
FP2 = "b" * 64


def vid():
    return str(uuid.uuid4())


class PollTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.a = Team.objects.create(name="Alpha")
        self.b = Team.objects.create(name="Beta")

    def vote(self, team=None, visitor_id=None, fingerprint=FP, ip="1.1.1.1"):
        return self.client.post(
            "/api/poll/vote/",
            {
                "team": (team or self.a).id,
                "visitor_id": visitor_id or vid(),
                "fingerprint": fingerprint,
            },
            format="json",
            REMOTE_ADDR=ip,
        )

    def test_results_start_empty_and_list_every_team(self):
        data = self.client.get("/api/poll/").json()
        self.assertEqual(data["total"], 0)
        self.assertEqual({row["team"] for row in data["results"]}, {self.a.id, self.b.id})

    def test_vote_is_counted_and_results_are_sorted(self):
        response = self.vote(team=self.b)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["results"][0], {"team": self.b.id, "votes": 1})

    def test_same_browser_id_cannot_vote_twice(self):
        v = vid()
        self.assertEqual(self.vote(visitor_id=v).status_code, 201)
        response = self.vote(visitor_id=v, team=self.b, fingerprint=FP2, ip="2.2.2.2")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.json()["total"], 1)

    def test_cleared_storage_with_same_fingerprint_and_ip_is_a_repeat(self):
        self.assertEqual(self.vote().status_code, 201)
        self.assertEqual(self.vote().status_code, 409)  # new visitor id, same fingerprint and IP
        self.assertEqual(Vote.objects.count(), 1)

    def test_same_fingerprint_from_another_network_is_allowed(self):
        self.assertEqual(self.vote().status_code, 201)
        self.assertEqual(self.vote(ip="2.2.2.2").status_code, 201)

    def test_shared_network_is_capped(self):
        for n in range(3):
            self.assertEqual(self.vote(fingerprint=f"{n}" * 64).status_code, 201)
        self.assertEqual(self.vote(fingerprint="9" * 64).status_code, 409)

    def test_rejects_bad_input(self):
        for payload in (
            {"team": 9999, "visitor_id": vid()},
            {"team": self.a.id, "visitor_id": "not-a-uuid"},
            {"team": self.a.id, "visitor_id": vid(), "fingerprint": "short"},
        ):
            response = self.client.post("/api/poll/vote/", payload, format="json")
            self.assertEqual(response.status_code, 400, payload)
        self.assertEqual(Vote.objects.count(), 0)

    def test_ip_is_stored_only_as_a_hash(self):
        self.vote(ip="8.8.8.8")
        self.assertNotIn("8.8.8.8", Vote.objects.get().ip_hash)

    def test_too_many_attempts_are_limited(self):
        with self.settings(POLL_LIMIT_PER_IP=2):
            codes = [self.vote(ip="3.3.3.3", fingerprint=f"{n}" * 64).status_code for n in range(4)]
        self.assertEqual(codes[-1], 429)


class MyVoteTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.a = Team.objects.create(name="Alpha")
        self.b = Team.objects.create(name="Beta")

    def call(self, method, path, visitor_id, fingerprint=FP, ip="1.1.1.1", **extra):
        body = {"visitor_id": visitor_id, "fingerprint": fingerprint, **extra}
        return getattr(self.client, method)(path, body, format="json", REMOTE_ADDR=ip)

    def vote(self, team, visitor_id, **kwargs):
        return self.call("post", "/api/poll/vote/", visitor_id, team=team.id, **kwargs)

    def test_me_is_null_before_voting_and_the_team_after(self):
        v = vid()
        self.assertIsNone(self.call("post", "/api/poll/me/", v).json()["my_vote"])
        self.vote(self.b, v)
        self.assertEqual(self.call("post", "/api/poll/me/", v).json()["my_vote"], self.b.id)

    def test_me_recognises_a_cleared_storage(self):
        self.vote(self.b, vid())
        response = self.call("post", "/api/poll/me/", vid())  # a new id, same device and network
        self.assertEqual(response.json()["my_vote"], self.b.id)

    def test_me_does_not_mix_up_other_networks(self):
        self.vote(self.b, vid())
        response = self.call("post", "/api/poll/me/", vid(), ip="2.2.2.2")
        self.assertIsNone(response.json()["my_vote"])

    def test_results_carry_my_vote(self):
        v = vid()
        self.assertEqual(self.vote(self.a, v).json()["my_vote"], self.a.id)
        repeat = self.vote(self.b, v)
        self.assertEqual(repeat.status_code, 409)
        self.assertEqual(repeat.json()["my_vote"], self.a.id)
        self.assertIsNone(self.client.get("/api/poll/").json()["my_vote"])

    def test_cancelling_removes_the_vote_and_allows_a_new_one(self):
        v = vid()
        self.vote(self.a, v)
        response = self.call("delete", "/api/poll/vote/", v)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 0)
        self.assertEqual(Vote.objects.count(), 0)
        self.assertEqual(self.vote(self.b, v).status_code, 201)

    def test_cancelling_without_a_vote_is_harmless(self):
        self.vote(self.a, vid(), ip="5.5.5.5")
        response = self.call("delete", "/api/poll/vote/", vid(), fingerprint=FP2, ip="6.6.6.6")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Vote.objects.count(), 1)

    def test_me_is_limited(self):
        with self.settings(POLL_STATUS_LIMIT_PER_IP=2):
            codes = [
                self.call("post", "/api/poll/me/", vid(), ip="7.7.7.7").status_code
                for _ in range(3)
            ]
        self.assertEqual(codes, [200, 200, 429])
