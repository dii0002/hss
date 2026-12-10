// Power Query M: replace the server and database with the local SQL Server values.
let
    Source = Sql.Database(
        "YOUR_SERVER_NAME",
        "SANSALON",
        [Query = "SELECT finance_date, revenue_kzt, expenses_kzt, recorded_result_kzt FROM bi.vw_finance_daily"]
    ),
    Typed = Table.TransformColumnTypes(
        Source,
        {
            {"finance_date", type date},
            {"revenue_kzt", Currency.Type},
            {"expenses_kzt", Currency.Type},
            {"recorded_result_kzt", Currency.Type}
        }
    )
in
    Typed
