def get_watts(hs23_results):
    watts = 0
    for r in hs23_results:
        watts += r["pwr_iqr_avg"]
    return watts


def get_max_watt_usage(hs23_results):
    """
    get the version using most power for all hosts in hs23_results
    return summed up watts
    """
    # keep hosts in dict keys to deduplicate
    hosts_up = {}

    for res in hs23_results:
        hostname = res["hostname"]
        if hostname in hosts_up.keys():
            # we already have a "more efficient" version of this host
            continue

        # we need a copy of hosts_up, so if we get over `max_watts`, we can roll back
        if hosts_up.get(hostname, False):
            if hosts_up[hostname]["pwr_iqr_avg"] < res["pwr_iqr_avg"]:
                hosts_up[hostname] = res
        else:
            hosts_up[hostname] = res

    return get_watts(list(hosts_up.values()))
