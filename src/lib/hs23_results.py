import requests
import csv
import io
import logging

# url = (
#     "https://rf20.pages.desy.de/benchmark_wrapper/raw/hs23_series_benchmarks_latest.csv"
# )


def parse_csv(csv_file) -> []:
    pass


def _fetch(url):
    """
    fetch current benchmark db as list of dicts

    {
        "id": "244",
        "hostname": "batch-preprod002.desy.de",
        "timestamp": "2025-04-15 21:25:42",
        "timestamp_end": "2025-04-15 21:59:19",
        "duration": "0:33:37",
        "cpu_model": "Intel(R) Xeon(R) CPU E5-2640 v3 @ 2.60GHz",
        "cpu_max_speed_mhz": "3400.0",
        "cpu_min_speed_mhz": "1200.0",
        "cpufreq_mean": "1421.9105882352942",
        "cpufreq_set": "-1.0",
        "cpu_governor": "userspace",
        "smt_enabled": "True",
        "score": "109.7404",
        "series_timestamp": "2025-04-15 22:42:08.742669",
        "online_cpus": "0-31",
        "num_sockets": "2",
        "cores_socket": "8",
        "threads_core": "2",
        "n_cores": "32",
        "l2_cache": "4 MiB (16 instances)",
        "l3_cache": "40 MiB (2 instances)",
        "ram": "98217432",
        "swap": "8191996",
        "pwr_iqr_avg": "198.5581395348837",
        "pwr_max": "206.0",
        "pwr_min": "155.0",
        "benchmark_name": "hepscore",
        "benchmark_version": "v2.0",
        "is_debug": "False",
        "comment": "",
        "raw_benchmark_result": "raw/benchmark/batch-preprod002.desy.de1744752342_benchmark.json",
        "raw_additional": "raw/additional/batch-preprod002.desy.de1744752342_additional.json",
    }
    """
    results = []
    res = requests.get(url)
    reader = csv.DictReader(io.StringIO(res.text), delimiter=",")
    for d in reader:
        results.append(d)
    return results


def format_results(results, hostslist=None) -> []:
    """
    get a list of the latest result for every hostname/cpu_governor combination
    """
    formatted = {}

    # we sort from oldest to newest, so that we override
    # old results when iterating later
    results_sorted = sorted(results, key=lambda d: d["timestamp"])

    for r in results_sorted:
        # logging.info(r)
        hostname = r["hostname"]

        cpu_governor = r["cpu_governor"]

        identifier = f"{hostname}_{cpu_governor}"

        score = float(r["score"])
        pwr_iqr_avg = float(r["pwr_iqr_avg"])

        # filter out invalid results
        if pwr_iqr_avg <= 0:
            continue
        if score <= 0:
            continue

        # skip everything not in hostlist
        # (if there is a hostlist)
        if hostslist is not None and hostname not in hostslist:
            continue

        hs_w = score / pwr_iqr_avg

        # we ignore things like "userspace" (where we explicitly set cpu freq)
        if cpu_governor in ["powersave", "ondemand", "performance"]:

            # use "hostname_governor" as identifier
            # to deduplicate results
            # (this key is stripped out later)
            formatted[identifier] = dict(
                hostname=hostname,
                score=score,
                pwr_iqr_avg=pwr_iqr_avg,
                hs_w=hs_w,
                cpu_governor=cpu_governor,
            )

    for i in formatted.values():
        logging.info(i)
    # strip the keys, return list
    return list(formatted.values())


def find_in_metrics(hs23_metrics, hostname, cpu_governor):
    for d in hs23_metrics:
        if d["hostname"] == hostname and d["cpu_governor"] == cpu_governor:
            return d
    return False


def fetch(benchmark_url, hostlist: list[str] = None):
    results = _fetch(benchmark_url)
    if hostlist:
        formatted_results = format_results(results, hostlist)
    else:
        formatted_results = format_results(results)
    #print(formatted_results)
    return formatted_results
