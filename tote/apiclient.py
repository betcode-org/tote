import collections
import requests


class APIClient:

    API_URLS = collections.defaultdict(
        lambda: "https://api.production.racing.tote.co.uk",
    )

    def __init__(
        self,
        username: str,
        password: str,
        api_key: str = "",
        api: str = "",
        token: str = "",
    ):
        self.username = username
        self.password = password
        self.api_key = api_key
        self.token = token
        self.api_uri = self.API_URLS[api]
        self.session = requests.Session()

    def login(self):
        payload = {
            "distinctId": "",
            "loginName": self.username,
            "loginType": "Tote",
            "password": self.password,
        }
        return self._make_post_request("account/login", payload=payload)

    def get_pools(self, today=False, date: str = ""):
        if date:
            return self._make_get_request(f"race-card/pools/{date}")
        elif today:
            return self._make_get_request("race-card/pools/today")
        else:
            raise NotImplementedError()

    def get_pool(self, pool_id: int):
        return self._make_get_request(f"race-card/pool/{pool_id}")

    def get_cards(self, today=False, date: str = ""):
        if date:
            return self._make_get_request(f"race-card/cards/{date}")
        elif today:
            return self._make_get_request("race-card/cards/today")
        else:
            raise NotImplementedError()

    def get_bets(self, settled: bool = False, date: str = ""):
        params = {"settled": settled}
        return self._make_get_request(f"bet/bets", params=params)

    def place_bets(self, bets: list):
        payload = {
            "bets": bets,
            "multibets": [],
            "totalStake": sum(i["stake"] for i in bets),
            "platformSource": 2,
        }
        return self._make_post_request(f"bet/place", payload=payload)

    def place_bets_async(self):
        pass

    def user(self):
        # params = {"settled": settled}
        return self._make_get_request(f"account/user")

    def _make_post_request(self, endpoint, payload=None, params=None):
        if params is None:
            params = {"key": self.api_key}
        else:
            params["key"] = self.api_key
        response = self.session.post(
            f"{self.api_uri}/{endpoint}",
            json=payload,
            params=params,
            headers=self.headers,
        )
        return response.json()

    def _make_get_request(self, endpoint, params=None):
        if params is None:
            params = {"key": self.api_key}
        else:
            params["key"] = self.api_key
        response = self.session.get(
            f"{self.api_uri}/{endpoint}", params=params, headers=self.headers
        )
        return response.json()

    @property
    def headers(self) -> dict:
        return {
            "Accept": "*/*",
            "Authorization": f"Bearer {self.token}" if self.token else None,
            "Content-Type": "application/json",
        }
