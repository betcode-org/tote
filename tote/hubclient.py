import collections
import requests


class HubClient:

    API_URLS = collections.defaultdict(
        lambda: "https://hub.production.racing.tote.co.uk/partner/gateway/graphql/",
        playground="https://playground.edge.tote.digital/partner/gateway/test/graphql/",
    )

    def __init__(self, api_key: str, api: str = None):
        self.api_key = api_key
        self.api_uri = self.API_URLS[api]
        self.session = requests.Session()

    def get_events(self):
        """
        Concept	Description
        Event Groups	Where events are related to each other, they can be grouped together, event groups could span multiple days, or simply group events together for a given day depending on the sport. Different sports may use alternative terms such as competitions, meetings, torunments, leagues but in effect are all a group of events.
        Event	Provide information about the event such as the competitors involved, the results and misc statisics
        Venue	The location the event is taking place.
        Event Competitors	Those who are involved in the event, such as runners, players etc. The data provided will be related to the competitor at this given event, as such when quering the same competitor at different events the values maybe different such as their official ratings.
        """
        pass

    def get_products(self):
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
        pass

    def get_bets(self):
        pass

    def place_bets(self):
        pass

    def place_bets_async(self):
        pass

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

    def _make_request(self, query):
        payload = {"query": query}
        response = self.session.post(self.api_uri, json=payload, headers=self.headers)
        print(response, response.content)
        return response.json()

    @property
    def headers(self) -> dict:
        return {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json",
        }
