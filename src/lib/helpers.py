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

        if hosts_up.get(hostname, False):
            if hosts_up[hostname]["pwr_iqr_avg"] < res["pwr_iqr_avg"]:
                hosts_up[hostname] = res
        else:
            hosts_up[hostname] = res

    return get_watts(list(hosts_up.values()))


def sort_stats_by_hs_w(node_stats: list[dict]) -> dict:
    """
    sort stats by hs/w, most hs/w first.

    input:
    [
      {
        "hostname": "batch-preprod002.desy.de",
        "score": 334.2055,
        "pwr_iqr_avg": 301.11845102505697,
        "hs_w": 1.1098805100195928,
        "cpu_governor": "ondemand"
      },
      {
        "hostname": "batch-preprod003.desy.de",
        "score": 336.6435,
        "pwr_iqr_avg": 295.304435483871,
        "hs_w": 1.1399879566603628,
        "cpu_governor": "ondemand"
      },
      {
        "hostname": "batch0950.desy.de",
        "score": 341.9467,
        "pwr_iqr_avg": 286.11670020120727,
    """
    stats_by_hs_w = sorted(node_stats, key=lambda d: d["hs_w"], reverse=True)
    return stats_by_hs_w
