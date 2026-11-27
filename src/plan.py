import json
import logging
import pathlib

from lib.plan_renewable import plan_renewable
from lib.plan_renewable_forecasted import plan_renewable_forecast
from lib.plan_force_up_down import plan_all_up_ondemand, plan_all_up_maintenance
from lib.helpers import get_max_watt_usage
from lib.metrics import get_watt_usage_metrics_file

logging.basicConfig(level=logging.DEBUG)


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


def to_ansible_inventory(results):

    _hosts = {}
    for r in results["hosts_up"]:
        _hosts[r["hostname"]] = {}
        _hosts[r["hostname"]]["ansible_host"] = r["hostname"]
        _hosts[r["hostname"]]["ansible_user"] = "root"
        _hosts[r["hostname"]]["boot_state"] = "up"
        _hosts[r["hostname"]]["cpu_governor"] = r["cpu_governor"]
        _hosts[r["hostname"]]["condor_start_condition"] = r["condor_start_condition"]

    for r in results["hosts_down"]:
        _hosts[r["hostname"]] = {}
        _hosts[r["hostname"]]["ansible_host"] = r["hostname"]
        _hosts[r["hostname"]]["ansible_user"] = "root"
        _hosts[r["hostname"]]["boot_state"] = "down"
        _hosts[r["hostname"]]["cpu_governor"] = r["cpu_governor"]
        _hosts[r["hostname"]]["condor_start_condition"] = ""

    all_hosts = {}
    all_hosts["all"] = {}

    all_hosts["all"]["hosts"] = _hosts
    return all_hosts


import click
from dotenv import load_dotenv

cli = click.Group()

load_dotenv()


@cli.command(help="""\
        just fetch and print the benchmark results for the current host list
            """)
@click.option("--hostlist", type=click.Path(exists=True))
def host_results(hostlist: pathlib.Path):
    from lib import hs23_results

    if hostlist:
        with open(hostlist, "r") as f:
            hostlist = f.read().splitlines()
            try:
                results = hs23_results.fetch(hostlist)
            except Exception as e:
                logging.error("error fetching hepscore results")
                logging.error(e)
                exit(1)
    else:
        results = hs23_results.fetch()

    preprocessed_results = sort_stats_by_hs_w(results)
    print(json.dumps(preprocessed_results, indent=2))


@cli.command(help="""\
            query benchmark results from hostlist.txt, \
            compile a list of machine configurations to fit as best as possible into `power_budget`\
            """)
@click.option(
    "--ansible",
    is_flag=True,
    default=False,
    envvar="ANSIBLE",
)
@click.option(
    "--policy",
    type=str,
    help="policy to apply for the cluster. one of ['renewable', 'force_down', 'all_up_ondemand', 'all_down', 'all_maintenance']",
    envvar="POLICY",
)
@click.option(
    "--hostlist",
    type=click.Path(exists=True),
    envvar="HOSTLIST",
)
@click.option(
    "--budget-forecast",
    type=click.Path(exists=True),
    envvar="BUDGET_FORECAST",
)
@click.option(
    "--output-path",
    type=click.Path(exists=False),
    envvar="OUTPUT_PATH",
)
@click.option(
    "--watt-usage-metrics-file",
    type=click.Path(),
    envvar="WATT_USAGE_METRICS_FILE",
    help="path to write prometheus watt usage metrics to",
)
@click.option(
    "--benchmark-url",
    type=str,
    envvar="BENCHMARK_URL",
    help="url to the benchmark result csv",
)
def plan(
    ansible: bool,
    policy,
    hostlist: pathlib.Path,
    budget_forecast,
    output_path,
    watt_usage_metrics_file,
    benchmark_url,
):
    from lib import hs23_results

    if hostlist:
        with open(hostlist, "r") as f:
            hostlist = f.read().splitlines()
            try:
                results = hs23_results.fetch(benchmark_url, hostlist)
            except Exception as e:
                logging.error("error fetching hepscore results")
                logging.error(e)
                exit(1)
    else:
        results = hs23_results.fetch(benchmark_url)

    hs23_ordered = sort_stats_by_hs_w(results)
    watt_usage_all_hosts = get_max_watt_usage(hs23_ordered)

    if policy == "renewable":
        with open(budget_forecast, "r") as f:
            budget_forecast = json.load(f)

        renewable = plan_renewable(hs23_ordered, budget_forecast)
        result = dict(
            watt_usage_all_hosts=watt_usage_all_hosts,
            **renewable,
        )
        # write metrics
        if watt_usage_metrics_file:
            watt_usage = get_watt_usage_metrics_file(renewable["watt_usage"])
            with open(watt_usage_metrics_file, "w+") as f:
                f.write(watt_usage)

    elif policy == "renewable_forecast":
        with open(budget_forecast, "r") as f:
            budget_forecast = json.load(f)

        renewable_forecast = plan_renewable_forecast(hs23_ordered, budget_forecast)
        result = dict(
            watt_usage_all_hosts=watt_usage_all_hosts,
            **renewable_forecast,
        )
        # write metrics
        if watt_usage_metrics_file:
            watt_usage = get_watt_usage_metrics_file(renewable_forecast["watt_usage"])
            with open(watt_usage_metrics_file, "w+") as f:
                f.write(watt_usage)

    elif policy == "all_up_ondemand":
        result = dict(
            watt_usage_all_hosts=watt_usage_all_hosts,
            **plan_all_up_ondemand(hs23_ordered),
        )
    elif policy == "all_maintenance":
        result = dict(
            watt_usage_all_hosts=watt_usage_all_hosts,
            **plan_all_up_maintenance(hs23_ordered),
        )
    elif policy == "force_down":
        raise NotImplementedError
    elif policy == "all_down":
        raise NotImplementedError
    else:
        logging.error("no policy specified or unknown policy")
        exit(1)

    if ansible:
        with open(output_path, "w+") as f:
            json.dump(to_ansible_inventory(result), f, indent=2)
    else:
        with open(output_path, "w+") as f:
            json.dump(result, f, indent=2)
