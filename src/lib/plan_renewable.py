import logging
from .helpers import get_watts


def get_fitting_hosts(hs23_results, max_watts):
    # keep hosts in dict keys to deduplicate
    hosts_up = {}
    hosts_down = {}

    all_hostnames = set()

    for res in hs23_results:
        hostname = res["hostname"]
        all_hostnames.add(hostname)

        # add starting condition for htcondor
        res["condor_start_condition"] = "true"

        if hostname in hosts_up.keys():
            # we already have a "more efficient" version of this host
            logging.info(f"host {hostname} already in list, skip!")
            continue

        # we need a copy of hosts_up, so if we get over `max_watts`, we can roll back
        new_hosts = dict(**hosts_up)
        new_hosts[hostname] = res
        new_watts = get_watts(new_hosts.values())

        # logging.debug(f"trying to add host {res}")
        # logging.debug(f"new watts would be {new_watts}")
        if new_watts <= max_watts:
            logging.debug("adding...")
            hosts_up = new_hosts

    # make the hosts_down dict *after* creating hosts_up,
    # otherwise hosts may appear in both dicts
    hostnames_down = all_hostnames - set(hosts_up.keys())
    for hostname in hostnames_down:
        # dummydata for unbooted hosts
        hosts_down[hostname] = dict(
            hostname=hostname,
            score=-1,
            pwr_iqr_avg=-1,
            hs_w=-1,
            cpu_governor="",
            condor_start_condition="false",
        )
    return hosts_up, hosts_down


def plan_renewable(hs23_ordered, budget_forecast) -> dict:
    # only use the first (upcoming) forecast slot,
    # and scale the cluster according to this value
    power_budget = budget_forecast[0]["power_budget"]
    hosts_up, hosts_down = get_fitting_hosts(hs23_ordered, power_budget)

    logging.info(f"hosts_up based on current forecast: {list(hosts_up.keys())}")
    logging.info(f"hosts_down: {list(hosts_down.keys())}")

    hosts_up, hosts_down = list(hosts_up.values()), list(hosts_down.values())

    logging.debug(f"final watt usage: {get_watts(hosts_up)}")

    result = dict(
        hosts_up=hosts_up,
        hosts_down=hosts_down,
        watt_usage=get_watts(hosts_up),
        power_budget=power_budget,
    )
    return result
