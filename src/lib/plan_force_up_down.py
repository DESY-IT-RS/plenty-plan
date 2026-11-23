import logging

from .helpers import get_watts


def all_up_ondemand(hs23_results):
    # keep hosts in dict keys to deduplicate
    hosts_up = {}
    hosts_down = {}

    all_hosts = {}
    for res in hs23_results:
        hostname = res["hostname"]
        all_hosts[hostname] = True

    for res in hs23_results:
        hostname = res["hostname"]
        res["condor_start_condition"] = "true"
        if hostname in hosts_up.keys():
            # we already have a "more efficient" version of this host
            continue

        if res["cpu_governor"] == "ondemand":
            hosts_up[hostname] = res
        else:
            logging.debug(f"skipping host {res}")

    missing_hosts = set(all_hosts.keys()) - set(hosts_up.keys())
    if missing_hosts:
        logging.error("missing 'ondemand' result for hosts: %s", missing_hosts)

    return list(hosts_up.values()), list(hosts_down.values())


def plan_all_up_ondemand(hs23_ordered) -> dict:
    # for now, only use the next forecast slot
    hosts_up, hosts_down = all_up_ondemand(hs23_ordered)

    logging.debug(f"final watt usage: {get_watts(hosts_up)}")

    result = dict(
        hosts_up=hosts_up,
        hosts_down=hosts_down,
        watt_usage=get_watts(hosts_up),
        power_budget=-1,
    )
    return result


def plan_all_up_maintenance(hs23_ordered) -> dict:
    # like all_up_ondemand, but without starting jobs
    hosts_up, hosts_down = all_up_ondemand(hs23_ordered)

    for host in hosts_up:
        host["condor_start_condition"] = "false"

    # hosts down should be empty in this case
    logging.debug(f"final watt usage: {get_watts(hosts_up)}")

    result = dict(
        hosts_up=hosts_up,
        hosts_down=hosts_down,
        watt_usage=get_watts(hosts_up),
        power_budget=-1,
    )
    return result


def plan_force_down(hs23_ordered) -> dict:
    pass
