
def get_watt_usage_metrics_file(promised_budget) -> str:
    metrics = f"""
# HELP promised budget, based on state and forecast
# TYPE plenty_plan_hosts_up_watt_usage gauge
plenty_plan_hosts_up_watt_usage {promised_budget}

"""
    return metrics
