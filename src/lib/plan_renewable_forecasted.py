import logging
from .helpers import get_watts
import json

import time
import datetime

from lib.plan_renewable import get_fitting_hosts
from lib.hs23_results import find_in_metrics


def load_state():
    # {
    #   hostname: {up_until: 123456789},
    #   hostname: {up_until: 234578900},
    #   ...
    # }
    try:
        with open("state.json", "r") as f:
            s = json.load(f)
    except Exception as e:
        logging.error(e)
        return False
    return s


def save_state(s):
    with open("state.json", "w+") as f:
        json.dump(s, f)


def get_hosts_by_forecast_steps(hs23_ordered, budget_forecast):
    """
    for every step in the forecast, generate hosts_up and hosts_down

    # {
    # 1: {  # timestamp
    #   hosts_up: {...},
    #   hosts_down: {...},
    #   },
    # 2: {
    #   hosts_up: {...},
    #   hosts_down: {...},
    #   },
    # }

    """

    hosts_updown_at_time = {}
    logging.info(f"processing {len(budget_forecast)} steps...")
    logging.info(f"{budget_forecast}")
    for fc in budget_forecast:
        unix_seconds = fc["unix_seconds"]
        power_budget = fc["power_budget"]

        hosts_up, hosts_down = get_fitting_hosts(hs23_ordered, power_budget)
        hosts_updown_at_time[unix_seconds] = dict()
        hosts_updown_at_time[unix_seconds]["hosts_up"] = hosts_up
        hosts_updown_at_time[unix_seconds]["hosts_down"] = hosts_down
    return hosts_updown_at_time


def get_up_until_for_current_forecast(hs23_ordered, host_forecast_steps):
    """
    find out how long each host will be up, based on the current forecast
    """
    all_hostnames = set()
    for result in hs23_ordered:
        all_hostnames.add(result["hostname"])

    hosts_up_until = dict()
    # initialize hosts_up_until
    # -1 for hosts that are currently down
    for hostname in all_hostnames:
        hosts_up_until[hostname] = -1

    hostnames_seen_down = set()
    # set up_until for all hosts from the forecast
    for timestamp, hosts_updown in host_forecast_steps.items():
        for host in all_hostnames:
            if host in hostnames_seen_down:
                continue

            if host in hosts_updown["hosts_up"].keys():
                # logging.debug(f"{host} is up at {timestamp}")
                hosts_up_until[host] = timestamp
            else:
                # logging.debug(f"{host} is down at {timestamp}")
                # if we have seen this host "down", take it out of all_hostnames,
                # otherwise, if it is currently down but would be up later, we would pick up this uptime.
                # -> we want to stop looking for this host, as soon as weve seen it being down
                hostnames_seen_down.add(host)

    return hosts_up_until


def update_state(hosts_up_until, state_hosts_up_until, epoch_now):
    """
    hosts_up_until: based on current forecast
    state: dict with same structure, updated every update-cycle
    """
    logging.debug(f"comparing state")
    logging.debug(f"{state_hosts_up_until}")
    logging.debug(f"with current")
    logging.debug(f"{hosts_up_until}")

    logging.info("updating state - reseting outdated up_untils...")
    for host, up_until in state_hosts_up_until.items():
        if up_until != -1 and up_until < epoch_now:
            logging.info(f"host {host} up_until {up_until}, now is {epoch_now} - reseting")
            state_hosts_up_until[host] = -1

    logging.info("updating state - compare to new forecast...")
    for host, up_until in hosts_up_until.items():
        # if we changed the host list, a new host might appear in the state
        # - initialize with -1!
        if state_hosts_up_until.get(host, False) is False:
            state_hosts_up_until[host] = -1

        if state_hosts_up_until[host] > up_until:
            # we promised this node will be up for longer than our forecast permits
            # - do nothing - environment sad, scientists happy :(
            logging.info(
                f"forecast for host {host} changed, should shut down earlier - doing nothing"
            )
            pass
        elif state_hosts_up_until[host] == up_until:
            # forecast didnt change
            pass
        elif state_hosts_up_until[host] < up_until:
            # forecast changed for the better
            # - update state, host can be up longer everybody happy!
            state_hosts_up_until[host] = up_until
            logging.info(f"forecast for host {host} changed, can be up longer \
                        until {datetime.datetime.utcfromtimestamp(up_until)}!")
    return state_hosts_up_until


def plan_renewable_forecast(hs23_ordered, budget_forecast) -> dict:

    hosts_updown_at_time = get_hosts_by_forecast_steps(hs23_ordered, budget_forecast)
    hosts_up_until = get_up_until_for_current_forecast(
        hs23_ordered, hosts_updown_at_time
    )

    # get and update state with the current forecasted hosts_up_until
    state_hosts_up_until = load_state()
    if not state_hosts_up_until:
        logging.info(
            "no state found, initializing with hosts_up_until from current forecast alone"
        )
        save_state(hosts_up_until)
        state_hosts_up_until = load_state()

    state_hosts_up_until = update_state(hosts_up_until, state_hosts_up_until, time.time())
    logging.info(f"new state: {state_hosts_up_until}")
    save_state(state_hosts_up_until)
    logging.debug("finished updating state!")

    current_forecast = budget_forecast[0]
    power_budget_now = current_forecast["power_budget"]
    logging.info(
        f"getting hosts_up for current forecast (t={current_forecast['unix_seconds']}, \
        {datetime.datetime.utcfromtimestamp(current_forecast['unix_seconds'])}), budget {power_budget_now}"
    )
    hosts_up, hosts_down = get_fitting_hosts(hs23_ordered, power_budget_now)

    logging.info(f"hosts_up based on current forecast: {list(hosts_up.keys())}")
    logging.info(
        f"hosts_down: {list(hosts_down.keys())}, checking which should be up...."
    )
    for hostname in list(hosts_down.keys()):
        t = time.time()
        up_until = state_hosts_up_until[hostname]
        # host should be up!
        if up_until > t:
            logging.info(f"{state_hosts_up_until[hostname]} > {t}")
            logging.info(
                f"host {hostname} should be up, based on state. will move it over to hosts_up..."
            )
            # our state says this host should be up!
            # set hosts to hosts_up
            # (put host in powersave at least)
            host_hs23 = find_in_metrics(hs23_ordered, hostname, "powersave")
            if host_hs23:
                hosts_up[hostname] = host_hs23
            else:
                logging.warning(
                    f"cant find powersave hs23 results for {hostname}! falling back to whatever is in our dict..."
                )
                hosts_up[hostname] = hosts_down[hostname]

            # remove from hosts_down
            del hosts_down[hostname]

    logging.info("setting start condition for all hosts")
    for hostname in list(hosts_up.keys()):
        up_until = state_hosts_up_until[hostname]
        # hosts_up[hostname]["condor_start_condition"] = "true"
        hosts_up[hostname][
            "condor_start_condition"
        ] = f"(time() + Target.JobRuntime) < {up_until}"

    hosts_up, hosts_down = list(hosts_up.values()), list(hosts_down.values())

    logging.debug(f"final watt usage: {get_watts(hosts_up)}")

    result = dict(
        hosts_up=hosts_up,
        hosts_down=hosts_down,
        watt_usage=get_watts(hosts_up),
        power_budget=power_budget_now,
    )
    return result
