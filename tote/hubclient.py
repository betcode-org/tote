import json
import uuid
import collections
import requests
from typing import Any, Dict, Iterable, List, Optional

from .exceptions import ToteAPIError
from .utils import Enum

ENUM_ARGS = {"betType", "betTypes", "sellingStatus", "currencyCode"}


class HubClient:

    API_URLS = collections.defaultdict(
        lambda: "https://hub.production.racing.tote.co.uk/partner/gateway/graphql/",
        playground="https://playground.edge.tote.digital/partner/gateway/test/graphql/",
    )

    def __init__(
        self, username: str, api_key: str, api: str = None, timeout: float = 30.0
    ):
        self.username = username
        self.api_key = api_key
        self.api_uri = self.API_URLS[api]
        self.timeout = timeout
        self.session = requests.Session()

    def get_events(self, **args) -> dict:
        """
        Concept	Description
        Event Groups	Where events are related to each other, they can be grouped together, event groups could span multiple days, or simply group events together for a given day depending on the sport. Different sports may use alternative terms such as competitions, meetings, torunments, leagues but in effect are all a group of events.
        Event	Provide information about the event such as the competitors involved, the results and misc statisics
        Venue	The location the event is taking place.
        Event Competitors	Those who are involved in the event, such as runners, players etc. The data provided will be related to the competitor at this given event, as such when quering the same competitor at different events the values maybe different such as their official ratings.
        """
        query = f"""
                query GetEvents {{
                    events{self._args(args)} {{
                        pageInfo {{ startCursor endCursor hasNextPage hasPreviousPage }}
                        nodes {{
                            id
                            name
                            status
                            venue {{
                                id
                                name
                                country {{ name alpha2Code }}
                            }}
                            scheduledStartDateTime {{ iso8601 }}
                            result {{
                                status
                                results {{
                                    nodes {{ id finishingPosition }}
                                }}
                            }}
                            eventCompetitors {{
                                nodes {{
                                    id
                                    name
                                    entryStatus
                                    details {{
                                        ... on HorseDetails {{ clothNumber }}
                                        ... on GreyhoundDetails {{ trapNumber }}
                                    }}
                                }}
                            }}
                        }}
                    }}
                }}
                """
        return self._make_request(query)

    def get_products(self, **args) -> dict:
        """
        Concept	Description
        Product	Provide information about the product that can be bet on with details such as the selections, bet type, rules, odds and dividends
        Pool	Contains all the details pool including totals (net and gross amounts), carry in, takeout rates and carry out
        Bet Type	The bet type unique bet code defines all of the rules and constraints about how you can bet.
        Rules	The rules for the bet type include in the minimum and maximum bet amounts. Also the minimum and maximum line amounts with the increments that can bet on
        Lines	Contains a each selection combination and an odd for each the odds do not include the enhanced rate
        Line History	A link to history of a lines on a betting product currently these are only for win and place products
        Leg	A product contains one or more legs. Each leg contains a id and selections
        Selection	A leg contains one or more selections. Each selection contains a id
        """
        money = "{ decimalAmount currency { code name symbol } }"
        query = f"""
         query GetProducts {{
             products{self._args(args)} {{
                 pageInfo {{ startCursor endCursor hasNextPage hasPreviousPage }}
                 nodes {{
                     id
                     name
                     type {{
                         ... on BettingProduct {{
                             pool {{
                                 total {{
                                     grossAmount {{ decimalAmount }}
                                     netAmount {{ decimalAmount }}
                                 }}
                                 takeout {{
                                     percentage
                                     amount {{ decimalAmount }}
                                 }}
                                 carryIn {{
                                     grossAmount {{ decimalAmount }}
                                     netAmount {{ decimalAmount }}
                                 }}
                             }}
                             betType {{
                                 id
                                 code
                                 rules {{
                                     bet {{ min {money} max {money} }}
                                     line {{ min {money} max {money} increment {money} }}
                                 }}
                             }}
                             selling {{ status }}
                             lineHistory
                             lines {{
                                 nodes {{
                                     legs {{
                                         legId
                                         lineSelections {{ selectionId }}
                                     }}
                                     odds {{ name decimal status type }}
                                 }}
                             }}
                             legs {{
                                 nodes {{
                                     id
                                     placeTerms {{ numberOfPlaces }}
                                     event {{
                                         id
                                         name
                                         status
                                         scheduledStartDateTime {{ iso8601 }}
                                         venue {{
                                             id
                                             name
                                             country {{ name alpha2Code }}
                                         }}
                                         result {{
                                           status
                                           results {{ nodes {{ id finishingPosition }} }}
                                        }}
                                     }}
                                     selections {{
                                         nodes {{
                                             id
                                             name
                                             competitor {{
                                                 id
                                                 name
                                                 entryStatus
                                                 details {{
                                                     ... on HorseDetails {{ clothNumber }}
                                                     ... on GreyhoundDetails {{ trapNumber }}
                                                 }}
                                             }}
                                         }}
                                     }}
                                 }}
                             }}
                         }}
                     }}
                 }}
             }}
         }}
         """
        return self._make_request(query)

    def get_product(self, product_id: str) -> Optional[dict]:
        products = self.get_products(id=product_id)["products"]
        if products:
            return products["nodes"][0]
        return None

    def get_bets(
        self,
        bet_id: Optional[str] = None,
        tote_id: Optional[str] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
        first: Optional[int] = None,
        last: Optional[int] = None,
        after: Optional[str] = None,
        before: Optional[str] = None,
    ) -> dict:
        """
        Retrieve bets by your own `bet_id`, by the Tote-assigned `tote_id`, or
        by a `since`/`until` date range (YYYY-MM-DD) with cursor pagination.
        Defaults to 250 results per page if neither `first` nor `last` is set.
        """
        args = {
            "id": bet_id,
            "toteId": tote_id,
            "since": since,
            "until": until,
            "first": first,
            "last": last,
            "after": after,
            "before": before,
        }
        money = "{ decimalAmount currency { code } }"
        query = f"""
        query GetBets {{
            bets{self._args(args)} {{
                pageInfo {{ startCursor endCursor hasNextPage hasPreviousPage }}
                nodes {{
                    id
                    toteId
                    betType {{ code }}
                    ticket {{ id toteId }}
                    placement {{
                        status
                        rejectionReason
                        stake {money}
                        legs {{
                            productLegId
                            selections {{ productLegSelectionID position }}
                        }}
                    }}
                    resulting {{
                        status
                        returns {{
                            totalAmount {money}
                            returnAmount {money}
                            refundAmount {money}
                        }}
                    }}
                    settlement {{ status }}
                }}
            }}
        }}
        """
        return self._make_request(query)

    @staticmethod
    def build_bet(
        product_id: str,
        legs: List[Dict[str, Any]],
        stake: float,
        currency_code: str = "GBP",
        bet_id: Optional[str] = None,
    ) -> dict:
        """
        Build a single bet input.

        `legs` is a list of dicts::

            [{"productLegId": "...",
              "selections": [{"productLegSelectionID": "...", "position": 1}, ...]}]

        `position` is optional (only needed for ordered bet types such as
        Exacta / Trifecta).
        """
        return {
            "betId": bet_id or f"bet-{uuid.uuid4()}",
            "productId": product_id,
            "stake": {"currencyCode": currency_code, "totalAmount": stake},
            "legs": legs,
        }

    def place_bets(self, bets: Iterable[dict], ticket_id: Optional[str] = None) -> dict:
        """
        Synchronously place one or more bets on a single ticket.

        `ticket_id` must be unique per request (used for idempotency); one is
        generated if not supplied. Each bet's `betId` must be unique for the
        customer, otherwise the whole ticket is rejected.
        """
        return self._place(mutation="placeBets", bets=bets, ticket_id=ticket_id)

    def place_bets_async(
        self, bets: Iterable[dict], ticket_id: Optional[str] = None
    ) -> dict:
        """
        Asynchronously place bets. Input matches `place_bets`; the placement
        status will typically be PLACED until the bet provider responds - poll
        `get_bets(tote_id=...)` or use the subscription to find out whether it
        was ACCEPTED / REJECTED / FAILED.
        """
        return self._place(mutation="placeBetsAsync", bets=bets, ticket_id=ticket_id)

    def _place(
        self, mutation: str, bets: Iterable[dict], ticket_id: Optional[str]
    ) -> dict:
        if isinstance(bets, dict):
            bets = [bets]
        variables = {
            "input": {
                "ticketId": ticket_id or f"ticket-{uuid.uuid4()}",
                "bets": list(bets),
            }
        }
        query = f"""
        mutation PlaceBets($input: PlaceBetsInput!) {{
            {mutation}(input: $input) {{
                ticket {{
                    id
                    toteId
                    idempotent
                    bets {{
                        nodes {{
                            id
                            toteId
                            placement {{
                                status
                                rejectionReason
                            }}
                        }}
                    }}
                }}
            }}
        }}
        """
        return self._make_request(query, variables)

    def customer(self):
        """
        Concept	Description
        Balances	Provide the balances in the customers wallet
        """
        query = """
        query Customer {
            customer {
                wallet {
                    balances {
                        currency {
                            code
                            name
                            symbol
                        }
                        decimalAmount
                        minorUnitsTotalAmount
                    }
                }
            }
        }
        """
        return self._make_request(query)

    def query(self, query: str, variables: Optional[dict] = None) -> dict:
        """Run an arbitrary GraphQL query/mutation."""
        return self._make_request(query, variables)

    def _make_request(self, query: str, variables: Optional[dict] = None) -> dict:
        payload = {"query": query}
        if variables:
            payload["variables"] = variables

        try:
            response = self.session.post(
                self.api_uri, json=payload, headers=self.headers, timeout=self.timeout
            )
        except requests.RequestException as e:
            raise ToteAPIError(f"Request failed: {e}") from e

        try:
            body = response.json()
        except ValueError:
            raise ToteAPIError(
                f"Non-JSON response ({response.status_code}): {response.text[:500]}",
                response=response,
            )

        if not response.ok:
            raise ToteAPIError(
                f"HTTP {response.status_code}: {body}",
                errors=body.get("errors"),
                response=response,
            )
        if body.get("errors"):
            raise ToteAPIError(
                "; ".join(e.get("message", str(e)) for e in body["errors"]),
                errors=body["errors"],
                response=response,
            )
        return body.get("data", body)

    @staticmethod
    def _args(args: Dict[str, Any]) -> str:
        """Render kwargs as an inline GraphQL argument list, skipping Nones."""
        parts = []
        for key, value in args.items():
            if value is None:
                continue
            if key in ENUM_ARGS:
                rendered = (
                    "[" + ", ".join(str(v) for v in value) + "]"
                    if isinstance(value, (list, tuple))
                    else str(value)
                )
            elif isinstance(value, bool):
                rendered = "true" if value else "false"
            elif isinstance(value, (int, float)):
                rendered = str(value)
            elif isinstance(value, (list, tuple)):
                if value and isinstance(value[0], Enum):
                    rendered = "[" + ", ".join(str(v) for v in value) + "]"
                else:
                    rendered = json.dumps(list(value))
            else:
                rendered = json.dumps(str(value))
            parts.append(f"{key}: {rendered}")
        return f"({', '.join(parts)})" if parts else ""

    @property
    def headers(self) -> dict:
        return {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json",
        }
