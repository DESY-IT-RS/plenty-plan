from lib.plan_renewable_forecasted import get_up_until_for_current_forecast


def test_get_up_until_for_current_forecast():
    hostname = "host1"
    hs23_ordered = [dict(hostname=hostname)]

    # host should be up_until 3
    host_forecast_steps = {
        1: {
            "hosts_up": {
                hostname: {},
            }
        },
        2: {
            "hosts_up": {
                hostname: {},
            }
        },
        3: {
            "hosts_up": {
                hostname: {},
            }
        },
    }

    hosts_up_until = get_up_until_for_current_forecast(
        hs23_ordered, host_forecast_steps
    )
    assert hosts_up_until[hostname] == 3

    # host should be up_until 1, not 3!!
    host_forecast_steps = {
        1: {
            "hosts_up": {
                hostname: {},
            }
        },
        2: {"hosts_up": {}},
        3: {
            "hosts_up": {
                hostname: {},
            }
        },
    }

    hosts_up_until = get_up_until_for_current_forecast(
        hs23_ordered, host_forecast_steps
    )
    assert hosts_up_until[hostname] == 1
