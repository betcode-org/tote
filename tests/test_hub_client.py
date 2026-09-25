import unittest
from unittest import mock

from tote.exceptions import ToteAPIError
from tote.hubclient import HubClient


class HubClientInitTest(unittest.TestCase):
    def setUp(self):
        self.client = HubClient("username", "test-key")

    def test_init(self):
        self.assertEqual(self.client.username, "username")
        self.assertEqual(self.client.api_key, "test-key")
        self.assertIsNotNone(self.client.api_uri)

    def test_headers(self):
        self.assertEqual(
            self.client.headers,
            {
                "Authorization": "Api-Key test-key",
                "Content-Type": "application/json",
            },
        )


class ArgsTest(unittest.TestCase):
    def setUp(self):
        self.args = HubClient._args

    def test_empty(self):
        self.assertEqual(self.args({}), "")

    def test_none_skipped(self):
        self.assertEqual(self.args({"first": None}), "")
        self.assertEqual(self.args({"first": 10, "last": None}), "(first: 10)")

    def test_string_quoted(self):
        self.assertEqual(
            self.args({"venue": "KEMPTON PARK"}), '(venue: "KEMPTON PARK")'
        )

    def test_int(self):
        self.assertEqual(self.args({"first": 250}), "(first: 250)")

    def test_bool(self):
        self.assertEqual(self.args({"live": True}), "(live: true)")
        self.assertEqual(self.args({"live": False}), "(live: false)")

    def test_string_list(self):
        self.assertEqual(
            self.args({"countryCodes": ["GB", "IE"]}),
            '(countryCodes: ["GB", "IE"])',
        )

    def test_enum_unquoted(self):
        """BetTypeCode / BettingProductSellingStatus / CurrencyCode are enums."""
        self.assertEqual(self.args({"betType": "WIN"}), "(betType: WIN)")

    def test_enum_list_unquoted(self):
        self.assertEqual(
            self.args({"betTypes": ["WIN", "PLACE"]}),
            "(betTypes: [WIN, PLACE])",
        )

    def test_multiple(self):
        self.assertEqual(
            self.args({"date": "2026-09-24", "betType": "WIN", "first": 50}),
            '(date: "2026-09-24", betType: WIN, first: 50)',
        )


class MakeRequestTest(unittest.TestCase):
    def setUp(self):
        self.client = HubClient("username", "test-key")

    def _response(self, status_code=200, json_data=None):
        response = mock.Mock()
        response.status_code = status_code
        response.json.return_value = json_data or {}
        return response

    @mock.patch("tote.hubclient.requests.Session.post")
    def test_success_returns_data(self, mock_post):
        mock_post.return_value = self._response(
            json_data={"data": {"products": {"nodes": []}}}
        )
        response = self.client._make_request("query { products { nodes { id } } }")
        self.assertEqual(response, {"products": {"nodes": []}})

    @mock.patch("tote.hubclient.requests.Session.post")
    def test_posts_json_payload(self, mock_post):
        mock_post.return_value = self._response(json_data={"data": {}})
        self.client._make_request("query Q { echo }", {"id": "abc"})
        _, kwargs = mock_post.call_args
        self.assertEqual(
            kwargs["json"], {"query": "query Q { echo }", "variables": {"id": "abc"}}
        )

    @mock.patch("tote.hubclient.requests.Session.post")
    def test_no_variables_key_when_none(self, mock_post):
        mock_post.return_value = self._response(json_data={"data": {}})
        self.client._make_request("query Q { echo }")
        _, kwargs = mock_post.call_args
        self.assertNotIn("variables", kwargs["json"])

    @mock.patch("tote.hubclient.requests.Session.post")
    def test_http_error_raises(self, mock_post):
        mock_post.return_value = self._response(
            status_code=400, json_data={"errors": [{"message": "bad"}]}
        )
        with self.assertRaises(ToteAPIError) as cm:
            self.client._make_request("query Q { echo }")
        self.assertEqual(cm.exception.errors, [{"message": "bad"}])

    @mock.patch("tote.hubclient.requests.Session.post")
    def test_graphql_errors_raise_on_200(self, mock_post):
        """A GraphQL error can come back with a 200."""
        mock_post.return_value = self._response(
            json_data={"errors": [{"message": "nope"}], "data": None}
        )
        with self.assertRaises(ToteAPIError):
            self.client._make_request("query Q { echo }")


class BuildBetTest(unittest.TestCase):
    def setUp(self):
        self.legs = [
            {
                "productLegId": "leg-1",
                "selections": [{"productLegSelectionID": "sel-1"}],
            }
        ]

    def test_structure(self):
        bet = HubClient.build_bet(
            product_id="prod-1",
            legs=self.legs,
            stake=0.10,
        )
        self.assertEqual(bet["productId"], "prod-1")
        self.assertEqual(bet["stake"], {"currencyCode": "GBP", "totalAmount": 0.10})
        self.assertEqual(bet["legs"], self.legs)

    def test_bet_id_generated(self):
        a = HubClient.build_bet("p", self.legs, 0.10)
        b = HubClient.build_bet("p", self.legs, 0.10)
        self.assertNotEqual(a["betId"], b["betId"])
        self.assertTrue(a["betId"].startswith("bet-"))

    def test_bet_id_honoured(self):
        bet = HubClient.build_bet("p", self.legs, 0.10, bet_id="mine")
        self.assertEqual(bet["betId"], "mine")

    def test_positions_passed_through(self):
        """Ordered bet types (Exacta / Trifecta) carry a position per selection."""
        legs = [
            {
                "productLegId": "leg-1",
                "selections": [
                    {"productLegSelectionID": "s1", "position": 1},
                    {"productLegSelectionID": "s2", "position": 2},
                ],
            }
        ]
        bet = HubClient.build_bet("p", legs, 0.10)
        self.assertEqual(bet["legs"], legs)

    def test_currency_code(self):
        bet = HubClient.build_bet("p", self.legs, 1.0, currency_code="EUR")
        self.assertEqual(bet["stake"]["currencyCode"], "EUR")


class PlaceBetsTest(unittest.TestCase):
    def setUp(self):
        self.client = HubClient("username", "test-key")
        self.bet = {
            "betId": "bet-1",
            "productId": "prod-1",
            "stake": {"currencyCode": "GBP", "totalAmount": 0.01},
            "legs": [
                {
                    "productLegId": "leg-1",
                    "selections": [{"productLegSelectionID": "sel-1"}],
                }
            ],
        }

    @mock.patch("tote.hubclient.HubClient._make_request")
    def test_bets_sent_as_list(self, mock_request):
        self.client.place_bets([self.bet])
        _, kwargs = mock_request.call_args
        variables = kwargs.get("variables") or mock_request.call_args[0][1]
        self.assertIsInstance(variables["input"]["bets"], list)
        self.assertEqual(variables["input"]["bets"][0], self.bet)

    @mock.patch("tote.hubclient.HubClient._make_request")
    def test_single_dict_coerced_to_list(self, mock_request):
        """A bare dict must not be iterated into its keys."""
        self.client.place_bets(self.bet)
        variables = mock_request.call_args[0][1]
        self.assertEqual(variables["input"]["bets"], [self.bet])

    @mock.patch("tote.hubclient.HubClient._make_request")
    def test_ticket_id_generated(self, mock_request):
        self.client.place_bets([self.bet])
        variables = mock_request.call_args[0][1]
        self.assertTrue(variables["input"]["ticketId"])

    @mock.patch("tote.hubclient.HubClient._make_request")
    def test_ticket_id_honoured(self, mock_request):
        self.client.place_bets([self.bet], ticket_id="ticket-1")
        variables = mock_request.call_args[0][1]
        self.assertEqual(variables["input"]["ticketId"], "ticket-1")

    @mock.patch("tote.hubclient.HubClient._make_request")
    def test_async_uses_async_mutation(self, mock_request):
        self.client.place_bets_async([self.bet])
        query = mock_request.call_args[0][0]
        self.assertIn("placeBetsAsync", query)


class QueryBuilderTest(unittest.TestCase):
    """The query builders should pass their filters through to the request."""

    def setUp(self):
        self.client = HubClient("username", "test-key")

    @mock.patch("tote.hubclient.HubClient._make_request")
    def test_get_products_filters(self, mock_request):
        self.client.get_products(date="2026-09-24", venue="KEMPTON PARK", betType="WIN")
        query = mock_request.call_args[0][0]
        self.assertIn('date: "2026-09-24"', query)
        self.assertIn('venue: "KEMPTON PARK"', query)
        self.assertIn("betType: WIN", query)

    @mock.patch("tote.hubclient.HubClient._make_request")
    def test_get_products_by_id(self, mock_request):
        self.client.get_products(id="prod-1")
        self.assertIn('id: "prod-1"', mock_request.call_args[0][0])

    @mock.patch("tote.hubclient.HubClient._make_request")
    def test_get_events_filters(self, mock_request):
        self.client.get_events(
            since="2026-09-24T00:00:00Z", until="2026-09-25T00:00:00Z", country="GB"
        )
        query = mock_request.call_args[0][0]
        self.assertIn('since: "2026-09-24T00:00:00Z"', query)
        self.assertIn('country: "GB"', query)

    @mock.patch("tote.hubclient.HubClient._make_request")
    def test_get_bets_by_tote_id(self, mock_request):
        self.client.get_bets(tote_id="tote-1")
        self.assertIn('toteId: "tote-1"', mock_request.call_args[0][0])

    @mock.patch("tote.hubclient.HubClient._make_request")
    def test_customer_takes_no_args(self, mock_request):
        self.client.customer()
        self.assertIn("customer", mock_request.call_args[0][0])


if __name__ == "__main__":
    unittest.main()
