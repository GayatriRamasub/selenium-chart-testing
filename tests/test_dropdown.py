from pytest_bdd import scenario, scenarios

from tests import test_definitions

pytest_plugins = (test_definitions.__name__,)




@scenario(
    "wpc_ui/wpc_private_market_benchmarks_chart_change.feature",
    "Verify the chart updates after two changes to the same control",
)
def test_verify_chart_updates():
    pass