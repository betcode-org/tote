class Enum(str):
    """
    Marks a value as a GraphQL enum literal so it renders unquoted.

    The schema takes enums for `betType` / `betTypes` (BetTypeCode),
    `sellingStatus` (BettingProductSellingStatus) and `currencyCode`
    (CurrencyCode). Passing a plain str would quote them and the
    server would reject the query.

        get_products(betType=Enum("WIN"), sellingStatus=Enum("OPEN"))
    """

    __slots__ = ()
